import argparse
from getpass import getpass

from sqlalchemy import select

from app.core.security import hash_password
from app.database.session import SessionLocal
from app.models.entities import User


def create_admin(email: str) -> None:
    email = email.strip().lower()
    password = getpass("Choose an administrator password (10+ characters): ")
    if len(password) < 10:
        raise SystemExit("Password must contain at least 10 characters.")
    if password != getpass("Repeat the password: "):
        raise SystemExit("The passwords did not match.")
    with SessionLocal() as db:
        if db.scalar(select(User.id).where(User.email == email)):
            raise SystemExit("An account with that email already exists.")
        db.add(User(name="Administrator", email=email, password_hash=hash_password(password), role="admin"))
        db.commit()
    print("Administrator account created. Sign in with the email and password you entered.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Vernacular AI local administration tools")
    commands = parser.add_subparsers(dest="command", required=True)
    admin = commands.add_parser("create-admin", help="Create an admin account without a public registration route")
    admin.add_argument("email")
    args = parser.parse_args()
    if args.command == "create-admin":
        create_admin(args.email)


if __name__ == "__main__":
    main()
