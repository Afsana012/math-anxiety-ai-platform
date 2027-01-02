import getpass
import sys

from app.database import Base, SessionLocal, engine
from app.models import User
from app.security import hash_password


def create_admin(name: str, email: str, password: str) -> str:
    if len(password) < 12:
        raise ValueError("Admin password must be at least 12 characters")

    Base.metadata.create_all(bind=engine)
    normalized_email = email.strip().lower()
    with SessionLocal() as db:
        if db.query(User).filter(User.email == normalized_email).first():
            raise ValueError(f"An account already exists for {normalized_email}")
        user = User(
            name=name.strip(),
            email=normalized_email,
            password_hash=hash_password(password),
            role="admin",
        )
        db.add(user)
        db.commit()
    return normalized_email


def main() -> None:
    name = input("Admin name: ").strip()
    email = input("Admin email: ").strip()
    password = getpass.getpass("Admin password (12+ characters): ")
    confirmation = getpass.getpass("Confirm admin password: ")

    if not name or not email:
        print("Name and email are required.", file=sys.stderr)
        raise SystemExit(1)
    if password != confirmation:
        print("Passwords do not match.", file=sys.stderr)
        raise SystemExit(1)

    try:
        created_email = create_admin(name, email, password)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1) from exc

    print(f"Admin account created for {created_email}")


if __name__ == "__main__":
    main()
