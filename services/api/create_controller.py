from getpass import getpass

from psycopg.errors import UniqueViolation

from services.api.db import create_controller
from services.api.passwords import hash_password


def main():
    print("Civic Digital Twin - Controller Account Setup")

    email = input("Controller email: ").strip().lower()

    if (
        len(email) > 254
        or email.count("@") != 1
        or not all(email.split("@"))
        or any(c.isspace() for c in email)
    ):
        print("ERROR: Enter a valid email address.")
        return 1

    password = getpass("Password: ")
    confirmation = getpass("Confirm password: ")

    if not 12 <= len(password) <= 256:
        print("ERROR: Password must be 12-256 characters.")
        return 1

    if password != confirmation:
        print("ERROR: Passwords do not match.")
        return 1

    try:
        user = create_controller(
            email=email,
            password_hash=hash_password(password),
        )

    except UniqueViolation:
        print("ERROR: A controller with this email already exists.")
        return 1

    print("\nController account created successfully.")
    print(f"User ID: {user['id']}")
    print(f"Email: {user['email']}")
    print(f"Role: {user['role']}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
