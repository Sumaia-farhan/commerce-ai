"""Create an admin account interactively. Staff/admin accounts are never self-registered."""
import getpass
import sys

from pydantic import ValidationError

from app.core.errors import AppError
from app.database.connection import get_db
from app.modules.auth.schemas import RegisterIn
from app.modules.users.service import create_user

MIN_ADMIN_PASSWORD = 12


def main() -> None:
    email = input("Admin email: ").strip()
    full_name = input("Full name: ").strip()
    password = getpass.getpass(f"Password (min {MIN_ADMIN_PASSWORD} chars): ")
    if len(password) < MIN_ADMIN_PASSWORD:
        sys.exit("Password too short.")
    if password != getpass.getpass("Repeat password: "):
        sys.exit("Passwords do not match.")
    try:
        data = RegisterIn(email=email, password=password, fullName=full_name)
        create_user(get_db(), data.email, data.password, data.fullName, role="admin")
    except ValidationError as exc:
        sys.exit(f"Invalid input: {[e['msg'] for e in exc.errors()]}")
    except AppError as exc:
        sys.exit(exc.message)
    print(f"Admin {data.email} created.")


if __name__ == "__main__":
    main()
