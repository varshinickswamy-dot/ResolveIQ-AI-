import argparse
from getpass import getpass
from sqlalchemy import select
from app.database import Base, engine, SessionLocal
from app.models import User
from app.security import hash_password

def main():
    parser = argparse.ArgumentParser(description="Create the first ResolveIQ administrator.")
    parser.add_argument("--email", required=True)
    args = parser.parse_args()
    password = getpass("Admin password (minimum 12 characters): ")
    confirm = getpass("Confirm password: ")
    if password != confirm or len(password) < 12:
        raise SystemExit("Passwords must match and contain at least 12 characters.")
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        email = args.email.strip().lower()
        if db.scalar(select(User).where(User.email == email)):
            raise SystemExit("That user already exists.")
        db.add(User(email=email, hashed_password=hash_password(password), role="admin"))
        db.commit()
    print(f"Administrator created: {email}")

if __name__ == "__main__":
    main()
