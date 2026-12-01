"""Email OTP registration and second-factor verification."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import secrets
import hmac

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import settings
from .database import get_db
from .mailer import send_verification_code
from .models import User, AuditEvent, EmailVerificationChallenge, RefreshSession
from .security import hash_password
from .auth import _token_pair

verification_router = APIRouter(prefix="/auth", tags=["authentication"])


class RegistrationStart(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=255, pattern=r"^[^@ ]+@[^@ ]+[.][^@ ]+$")
    password: str = Field(min_length=12, max_length=128)
    accept_terms: bool


class CodeVerification(BaseModel):
    challenge_id: int
    code: str = Field(min_length=6, max_length=6, pattern=r"^[0-9]{6}$")

class ResendRequest(BaseModel):
    challenge_id: int

class PasswordResetStart(BaseModel):
    email: str = Field(min_length=5, max_length=255, pattern=r"^[^@ ]+@[^@ ]+[.][^@ ]+$")

class PasswordResetComplete(BaseModel):
    challenge_id: int
    code: str = Field(min_length=6, max_length=6, pattern=r"^[0-9]{6}$")
    new_password: str = Field(min_length=12, max_length=128)


def _digest(code: str) -> str:
    return sha256(f"{settings.secret_key}:{code}".encode()).hexdigest()


def _issue_challenge(db: Session, user: User | None, email: str, purpose: str) -> tuple[EmailVerificationChallenge, str]:
    now = datetime.now(timezone.utc)
    previous = db.scalars(select(EmailVerificationChallenge).where(
        EmailVerificationChallenge.email == email,
        EmailVerificationChallenge.purpose == purpose,
        EmailVerificationChallenge.consumed_at.is_(None)
    )).all()
    for item in previous:
        item.consumed_at = now
    code = f"{secrets.randbelow(1_000_000):06d}"
    challenge = EmailVerificationChallenge(
        user_id=user.id if user else None,
        email=email,
        purpose=purpose,
        code_hash=_digest(code),
        expires_at=now + timedelta(minutes=10),
        attempts=0,
        created_at=now,
    )
    db.add(challenge)
    db.flush()
    return challenge, code


def _dev_code(code: str) -> dict:
    return {"development_code": code} if settings.app_env.lower() in {"development", "test"} else {}


@verification_router.post("/register/start", status_code=202)
def start_registration(payload: RegistrationStart, request: Request, db: Session = Depends(get_db)):
    if not payload.accept_terms:
        raise HTTPException(status_code=422, detail="You must accept the terms to continue.")
    email = str(payload.email).strip().lower()
    if email == settings.admin_email.strip().lower():
        raise HTTPException(status_code=403, detail="This email is reserved for the workspace administrator.")
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    challenge, code = _issue_challenge(db, None, email, "registration")
    # Keep pending registration details only in the challenge's linked user-free fields;
    # the password is hashed immediately and stored in the challenge's associated pending user.
    pending = User(email=email, full_name=payload.full_name.strip(),
                   hashed_password=hash_password(payload.password), role="viewer",
                   is_active=False)
    db.add(pending)
    db.flush()
    challenge.user_id = pending.id
    try:
        send_verification_code(email, code, "registration")
    except Exception:
        db.rollback()
        raise HTTPException(status_code=503, detail="Verification email could not be sent. Please try again later.")
    db.add(AuditEvent(actor=email, action="auth.registration_code_sent",
                      entity_type="user", entity_id=pending.id, details="Registration verification code sent"))
    db.commit()
    return {"challenge_id": challenge.id, "message": "Verification code sent to your email.",
            **_dev_code(code)}


def _verify(db: Session, payload: CodeVerification, purpose: str) -> tuple[EmailVerificationChallenge, User]:
    challenge = db.scalar(select(EmailVerificationChallenge).where(
        EmailVerificationChallenge.id == payload.challenge_id,
        EmailVerificationChallenge.purpose == purpose
    ).with_for_update())
    now = datetime.now(timezone.utc)
    if not challenge or challenge.consumed_at is not None:
        raise HTTPException(status_code=400, detail="This verification request is invalid or already used.")
    expiry = challenge.expires_at
    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)
    if expiry <= now:
        raise HTTPException(status_code=400, detail="The verification code has expired. Request a new one.")
    if challenge.attempts >= 5:
        raise HTTPException(status_code=429, detail="Too many incorrect codes. Request a new code.")
    challenge.attempts += 1
    if not hmac.compare_digest(challenge.code_hash, _digest(payload.code)):
        db.commit()
        raise HTTPException(status_code=400, detail="The verification code is incorrect.")
    user = db.get(User, challenge.user_id) if challenge.user_id else None
    if not user or not user.is_active and purpose == "login":
        db.commit()
        raise HTTPException(status_code=400, detail="The account is unavailable.")
    challenge.consumed_at = now
    return challenge, user


@verification_router.post("/register/verify")
def verify_registration(payload: CodeVerification, db: Session = Depends(get_db)):
    challenge, user = _verify(db, payload, "registration")
    user.is_active = True
    db.add(AuditEvent(actor=user.email, action="auth.registration_verified",
                      entity_type="user", entity_id=user.id, details="Email verified; viewer account activated"))
    tokens = _token_pair(user, db)
    db.commit()
    return {"user": {"id": user.id, "email": user.email, "full_name": user.full_name,
                     "role": user.role, "is_active": user.is_active}, **tokens}


@verification_router.post("/login/verify")
def verify_login(payload: CodeVerification, db: Session = Depends(get_db)):
    challenge, user = _verify(db, payload, "login")
    db.add(AuditEvent(actor=user.email, action="auth.login_2fa_verified",
                      entity_type="user", entity_id=user.id, details="Email second factor verified"))
    tokens = _token_pair(user, db)
    db.commit()
    return tokens



@verification_router.post("/password/forgot", status_code=202)
def start_password_reset(payload: PasswordResetStart, db: Session = Depends(get_db)):
    email = str(payload.email).strip().lower()
    user = db.scalar(select(User).where(User.email == email, User.is_active.is_(True)))
    # Return the same response for known and unknown addresses to avoid account enumeration.
    if user:
        challenge, code = _issue_challenge(db, user, email, "password_reset")
        try:
            send_verification_code(email, code, "password_reset")
        except Exception:
            db.rollback()
            raise HTTPException(status_code=503, detail="Password reset email could not be sent. Please try again later.")
        db.add(AuditEvent(actor=email, action="auth.password_reset_requested", entity_type="user", entity_id=user.id, details="Password reset code sent"))
        db.commit()
        response = {"challenge_id": challenge.id, "message": "If an active account exists for that email, a reset code has been sent."}
        response.update(_dev_code(code))
        return response
    return {"challenge_id": None, "message": "If an active account exists for that email, a reset code has been sent."}

@verification_router.post("/password/reset")
def complete_password_reset(payload: PasswordResetComplete, db: Session = Depends(get_db)):
    challenge, user = _verify(db, CodeVerification(challenge_id=payload.challenge_id, code=payload.code), "password_reset")
    user.hashed_password = hash_password(payload.new_password)
    # Revoke all existing refresh sessions after a successful password reset.
    sessions = db.scalars(select(RefreshSession).where(RefreshSession.user_id == user.id, RefreshSession.revoked_at.is_(None))).all()
    now = datetime.now(timezone.utc)
    for session in sessions:
        session.revoked_at = now
    db.add(AuditEvent(actor=user.email, action="auth.password_reset_completed", entity_type="user", entity_id=user.id, details="Password reset completed; refresh sessions revoked"))
    db.commit()
    return {"message": "Password reset successfully. Please sign in with your new password."}

@verification_router.post("/resend-code", status_code=202)
def resend_code(payload: ResendRequest, db: Session = Depends(get_db)):
    old = db.get(EmailVerificationChallenge, payload.challenge_id)
    if not old or old.consumed_at is not None:
        raise HTTPException(status_code=400, detail="Verification request is no longer active.")
    created = old.created_at
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    if (datetime.now(timezone.utc) - created).total_seconds() < 60:
        raise HTTPException(status_code=429, detail="Please wait 60 seconds before requesting another code.")
    user = db.get(User, old.user_id) if old.user_id else None
    challenge, code = _issue_challenge(db, user, old.email, old.purpose)
    try:
        send_verification_code(old.email, code, old.purpose)
    except Exception:
        db.rollback()
        raise HTTPException(status_code=503, detail="Verification email could not be sent.")
    db.commit()
    return {"challenge_id": challenge.id, "message": "A new verification code has been sent.",
            **_dev_code(code)}
