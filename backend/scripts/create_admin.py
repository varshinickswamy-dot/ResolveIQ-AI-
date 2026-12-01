"""Provision the single ResolveIQ administrator with a strong password."""
import argparse
from getpass import getpass
from sqlalchemy import select
from app.config import settings
from app.database import SessionLocal
from app.models import User
from app.security import hash_password


def main():
    parser = argparse.ArgumentParser(description="Create the single ResolveIQ administrator after migrations.")
    parser.add_argument("--email", default=settings.admin_email, help="Must match ADMIN_EMAIL (default: admin@gmail.com)")
    args = parser.parse_args()
    password = getpass("Administrator password (minimum 16 characters): ")
    confirm = getpass("Confirm password: ")
    if password != confirm or len(password) < 16:
        raise SystemExit("Passwords must match and contain at least 16 characters.")
    with SessionLocal() as db:
        existing_admin = db.scalar(select(User).where(User.role == "admin"))
        if existing_admin:
            raise SystemExit(f"An administrator already exists: {existing_admin.email}. Use account recovery/change-password instead.")
        email = args.email.strip().lower()
        if email != settings.admin_email.strip().lower():
            raise SystemExit(f"Administrator email is fixed by ADMIN_EMAIL: {settings.admin_email}")
        if db.scalar(select(User).where(User.email == email)):
            raise SystemExit("That email already belongs to an account.")
        db.add(User(email=email, full_name="ResolveIQ Administrator",
                    hashed_password=hash_password(password), role="admin", is_active=True))
        db.commit()
    print(f"Administrator created. Sign in with username '{settings.admin_username}' and the password you just set.")


if __name__ == "__main__":
    main()
