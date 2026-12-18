
import os
import django
from getpass import getpass

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.contrib.auth.hashers import make_password
from certificates.db import fetch_all, fetch_one, execute

# Display existing ADMIN accounts
admins = fetch_all(
    "SELECT id, full_name, email FROM users WHERE role = 'ADMIN'"
)

print("\nExisting ADMIN accounts:")
for admin in admins:
    print(admin)

admin_id = input("\nEnter the ADMIN user ID to update: ").strip()

if not admin_id.isdigit():
    print("Invalid ADMIN ID.")

else:
    admin = fetch_one(
        "SELECT id, email FROM users WHERE id = %s AND role = 'ADMIN'",
        (int(admin_id),)
    )

    if not admin:
        print("ADMIN account not found.")

    else:
        new_email = input("Enter new ADMIN email: ").strip().lower()
        new_password = getpass("Enter new ADMIN password: ")
        confirm_password = getpass("Confirm new password: ")

        existing = fetch_one(
            "SELECT id FROM users WHERE email = %s AND id != %s",
            (new_email, int(admin_id))
        )

        if not new_email:
            print("Email is required.")

        elif existing:
            print("This email is already used by another account.")

        elif len(new_password) < 8:
            print("Password must contain at least 8 characters.")

        elif new_password != confirm_password:
            print("Passwords do not match.")

        else:
            password_hash = make_password(new_password)

            result = execute(
                """
                UPDATE users
                SET email = %s,
                    password_hash = %s
                WHERE id = %s AND role = 'ADMIN'
                """,
                (new_email, password_hash, int(admin_id))
            )

            print("ADMIN credentials updated successfully.")
            print("New email:", new_email)
            print("ADMIN ID:", admin_id)
