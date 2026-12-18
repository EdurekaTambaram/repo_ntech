
from getpass import getpass
import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.contrib.auth.hashers import make_password
from certificates.db import fetch_one, execute

print("CREATE ISSUER ACCOUNT")

full_name = input("Issuer full name: ").strip()
email = input("Issuer email: ").strip().lower()
password = getpass("Issuer password: ")
confirm = getpass("Confirm password: ")

if not full_name or not email:
    print("Name and email are required.")

elif len(password) < 8:
    print("Password must contain at least 8 characters.")

elif password != confirm:
    print("Passwords do not match.")

else:
    existing = fetch_one(
        "SELECT id FROM users WHERE email = %s",
        (email,)
    )

    if existing:
        print("This email is already registered.")

    else:
        password_hash = make_password(password)

        result = execute(
            """
            INSERT INTO users (
                full_name,
                email,
                password_hash,
                role,
                is_active
            )
            VALUES (%s, %s, %s, 'ISSUER', 1)
            """,
            (full_name, email, password_hash)
        )

        print("ISSUER account created successfully.")
        print("User ID:", result["last_insert_id"])
        print("Email:", email)
