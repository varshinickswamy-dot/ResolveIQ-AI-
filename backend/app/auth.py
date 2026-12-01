from datetime import datetime, timedelta, timezone
import secrets
from hashlib import sha256
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jwt import InvalidTokenError
from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session
from .config import settings
from .database import get_db
from .models import User, AuditEvent, RefreshSession, LoginAttempt, EmailVerificationChallenge
from .schemas import UserCreate, UserOut, RefreshRequest, ChangePasswordRequest
from .security import (create_access_token, create_refresh_token, decode_access_token,
                       decode_refresh_token, hash_token_id, verify_password, hash_password)
from .mailer import send_verification_code

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.api_v1_prefix}/auth/token")
auth_router = APIRouter(prefix="/auth", tags=["authentication"])

def _credentials_error():
    return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication credentials",
        headers={"WWW-Authenticate": "Bearer"})

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    try:
        payload = decode_access_token(token)
        subject = payload.get("sub")
        if not subject:
            raise _credentials_error()
        user_id = int(subject)
    except (InvalidTokenError, ValueError, TypeError):
        raise _credentials_error()
    user = db.get(User, user_id)
    if not user or not user.is_active:
        raise _credentials_error()
    return user

def require_roles(*roles: str):
    def role_guard(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions for this operation")
        return user
    return role_guard

def _token_pair(user: User, db: Session) -> dict:
    refresh_token, token_hash, expires_at = create_refresh_token(str(user.id))
    db.add(RefreshSession(user_id=user.id, token_hash=token_hash, expires_at=expires_at))
    db.flush()
    return {"access_token": create_access_token(str(user.id)), "refresh_token": refresh_token,
            "token_type": "bearer", "expires_in": settings.access_token_expire_minutes * 60,
            "refresh_expires_in": settings.refresh_token_expire_days * 86400}

@auth_router.post("/token")
def login(request: Request, form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    email = form.username.strip().lower()
    client_ip = request.client.host if request.client else "unknown"
    window_start = datetime.now(timezone.utc) - timedelta(minutes=settings.login_lockout_minutes)
    recent_failures = db.scalar(select(func.count(LoginAttempt.id)).where(
        LoginAttempt.email == email, LoginAttempt.client_ip == client_ip,
        LoginAttempt.succeeded.is_(False), LoginAttempt.attempted_at >= window_start)) or 0
    if recent_failures >= settings.login_max_failed_attempts:
        raise HTTPException(status_code=429, detail="Too many sign-in attempts. Try again later.",
                            headers={"Retry-After": str(settings.login_lockout_minutes * 60)})
    lookup_email = settings.admin_email.strip().lower() if email == settings.admin_username.lower() else email
    user = db.scalar(select(User).where(User.email == lookup_email))
    valid = bool(user and user.is_active and verify_password(form.password, user.hashed_password))
    now = datetime.now(timezone.utc)
    db.add(LoginAttempt(email=email, client_ip=client_ip, succeeded=valid, attempted_at=now))
    if not valid:
        db.commit()
        raise HTTPException(status_code=401, detail="Incorrect email or password",
                            headers={"WWW-Authenticate": "Bearer"})
    db.execute(delete(LoginAttempt).where(LoginAttempt.email == email,
        LoginAttempt.client_ip == client_ip, LoginAttempt.succeeded.is_(False)))
    now = datetime.now(timezone.utc)
    active = db.scalars(select(EmailVerificationChallenge).where(
        EmailVerificationChallenge.email == email,
        EmailVerificationChallenge.purpose == "login",
        EmailVerificationChallenge.consumed_at.is_(None))).all()
    for item in active:
        item.consumed_at = now
    code = f"{secrets.randbelow(1_000_000):06d}"
    challenge = EmailVerificationChallenge(
        user_id=user.id, email=user.email, purpose="login",
        code_hash=sha256(f"{settings.secret_key}:{code}".encode()).hexdigest(),
        expires_at=now + timedelta(minutes=10), attempts=0, created_at=now)
    db.add(challenge)
    db.flush()
    try:
        send_verification_code(user.email, code, "login")
    except Exception:
        db.rollback()
        raise HTTPException(status_code=503, detail="Verification email could not be sent. Contact your administrator.")
    db.add(AuditEvent(actor=user.email, action="auth.login_password_verified",
                      entity_type="user", entity_id=user.id,
                      details="Password accepted; second factor required"))
    db.commit()
    result = {"requires_2fa": True, "challenge_id": challenge.id, "verification_email": user.email,
              "message": "A verification code has been sent to your email."}
    if settings.app_env.lower() in {"development", "test"}:
        result["development_code"] = code
    return result

@auth_router.post("/refresh")
def refresh_session(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        claims = decode_refresh_token(payload.refresh_token)
        user_id = int(claims["sub"])
        token_hash = hash_token_id(claims["jti"])
    except (InvalidTokenError, ValueError, TypeError, KeyError):
        raise _credentials_error()
    session = db.scalar(select(RefreshSession).where(
        RefreshSession.token_hash == token_hash).with_for_update())
    now = datetime.now(timezone.utc)
    if not session or session.revoked_at is not None:
        raise _credentials_error()
    expires_at = session.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    user = db.get(User, user_id)
    if session.user_id != user_id or expires_at <= now or not user or not user.is_active:
        raise _credentials_error()
    next_token, next_hash, next_expiry = create_refresh_token(str(user.id))
    session.revoked_at = now
    session.replaced_by_hash = next_hash
    db.add(RefreshSession(user_id=user.id, token_hash=next_hash, expires_at=next_expiry))
    db.add(AuditEvent(actor=user.email, action="auth.refresh", entity_type="user",
                      entity_id=user.id, details="Refresh token rotated"))
    db.commit()
    return {"access_token": create_access_token(str(user.id)), "refresh_token": next_token,
            "token_type": "bearer", "expires_in": settings.access_token_expire_minutes * 60,
            "refresh_expires_in": settings.refresh_token_expire_days * 86400}

@auth_router.post("/logout", status_code=204)
def logout(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        claims = decode_refresh_token(payload.refresh_token)
        token_hash = hash_token_id(claims["jti"])
    except (InvalidTokenError, KeyError):
        return None
    session = db.scalar(select(RefreshSession).where(
        RefreshSession.token_hash == token_hash).with_for_update())
    if session and session.revoked_at is None:
        session.revoked_at = datetime.now(timezone.utc)
        db.add(AuditEvent(actor="user:" + str(session.user_id), action="auth.logout",
                          entity_type="user", entity_id=session.user_id,
                          details="Refresh session revoked"))
        db.commit()
    return None

@auth_router.get("/me", response_model=UserOut)
def read_me(user: User = Depends(get_current_user)):
    return user

@auth_router.get("/users", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db), _: User = Depends(require_roles("admin"))):
    return list(db.scalars(select(User).order_by(User.created_at.desc())))

@auth_router.post("/users", response_model=UserOut, status_code=201)
def create_user(payload: UserCreate, db: Session = Depends(get_db),
                admin: User = Depends(require_roles("admin"))):
    email = payload.email.strip().lower()
    if payload.role == "admin":
        raise HTTPException(status_code=403, detail="Additional administrator accounts must be provisioned out of band.")
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="A user with this email already exists")
    user = User(email=email, hashed_password=hash_password(payload.password), role=payload.role)
    db.add(user)
    db.flush()
    db.add(AuditEvent(actor=admin.email, action="user.created", entity_type="user",
                      entity_id=user.id, details=f"Created account with role {user.role}"))
    db.commit()
    db.refresh(user)
    return user


@auth_router.post("/change-password", status_code=204)
def change_password(payload: ChangePasswordRequest,
                    db: Session = Depends(get_db),
                    user: User = Depends(get_current_user)):
    if not verify_password(payload.current_password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    if payload.current_password == payload.new_password:
        raise HTTPException(status_code=400, detail="New password must be different from the current password")
    now = datetime.now(timezone.utc)
    user.hashed_password = hash_password(payload.new_password)
    db.execute(update(RefreshSession).where(
        RefreshSession.user_id == user.id,
        RefreshSession.revoked_at.is_(None)
    ).values(revoked_at=now))
    db.add(AuditEvent(actor=user.email, action="auth.password_changed",
                      entity_type="user", entity_id=user.id,
                      details="Password changed; active refresh sessions revoked"))
    db.commit()
    return None


@auth_router.patch("/users/{user_id}")
def update_user(user_id: int, payload: dict, db: Session = Depends(get_db),
                admin: User = Depends(require_roles("admin"))):
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    if target.id == admin.id and ("is_active" in payload and payload["is_active"] is False or payload.get("role") not in (None, "admin")):
        raise HTTPException(status_code=400, detail="You cannot disable or demote your own administrator account.")
    if "role" in payload:
        if payload["role"] not in {"viewer", "analyst"}:
            raise HTTPException(status_code=422, detail="Only Viewer and Analyst roles can be assigned from the dashboard.")
        target.role = payload["role"]
    if "is_active" in payload:
        if not isinstance(payload["is_active"], bool):
            raise HTTPException(status_code=422, detail="is_active must be true or false.")
        if target.role == "admin" and payload["is_active"] is False:
            raise HTTPException(status_code=400, detail="The administrator account cannot be disabled here.")
        target.is_active = payload["is_active"]
        if not target.is_active:
            db.execute(update(RefreshSession).where(RefreshSession.user_id == target.id,
                RefreshSession.revoked_at.is_(None)).values(revoked_at=datetime.now(timezone.utc)))
    db.add(AuditEvent(actor=admin.email, action="user.updated", entity_type="user",
        entity_id=target.id, details=f"Updated account controls: {', '.join(payload.keys())}"))
    db.commit()
    db.refresh(target)
    return {"id": target.id, "email": target.email, "role": target.role,
            "is_active": target.is_active, "created_at": target.created_at}


@auth_router.delete("/users/{user_id}", status_code=204)
def delete_user(user_id: int, db: Session = Depends(get_db),
                admin: User = Depends(require_roles("admin"))):
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    if target.id == admin.id or target.role == "admin":
        raise HTTPException(status_code=400, detail="The administrator account cannot be deleted.")
    db.add(AuditEvent(actor=admin.email, action="user.deleted", entity_type="user",
        entity_id=target.id, details=f"Deleted account {target.email}; audit history retained"))
    db.delete(target)
    db.commit()
    return None
