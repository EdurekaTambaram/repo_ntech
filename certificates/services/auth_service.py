
from django.contrib.auth.hashers import make_password, check_password
from django.db import connection, IntegrityError


def register_user(full_name, email, password):
    """
    Register a new student using raw SQL.
    """

    full_name = full_name.strip()
    email = email.strip().lower()

    if not full_name or not email or not password:
        return {
            "success": False,
            "message": "All fields are required."
        }

    if len(password) < 8:
        return {
            "success": False,
            "message": "Password must contain at least 8 characters."
        }

    password_hash = make_password(password)

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO users
                (full_name, email, password_hash, role)
                VALUES (%s, %s, %s, %s)
                """,
                [full_name, email, password_hash, "STUDENT"]
            )

            user_id = cursor.lastrowid

        return {
            "success": True,
            "message": "Registration successful.",
            "user_id": user_id
        }

    except IntegrityError:
        return {
            "success": False,
            "message": "Email address is already registered."
        }


def authenticate_user(email, password):
    """
    Authenticate a user using email and password.
    """

    email = email.strip().lower()

    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT id, full_name, email, password_hash,
                   role, is_active
            FROM users
            WHERE email = %s
            """,
            [email]
        )

        user = cursor.fetchone()

    if not user:
        return None

    user_id, full_name, email, password_hash, role, is_active = user

    if not is_active:
        return None

    if not check_password(password, password_hash):
        return None

    update_last_login(user_id)

    return {
        "id": user_id,
        "full_name": full_name,
        "email": email,
        "role": role
    }


def get_user_by_id(user_id):
    """
    Retrieve an active user using their ID.
    """

    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT id, full_name, email, role
            FROM users
            WHERE id = %s AND is_active = 1
            """,
            [user_id]
        )

        user = cursor.fetchone()

    if not user:
        return None

    return {
        "id": user[0],
        "full_name": user[1],
        "email": user[2],
        "role": user[3]
    }


def update_last_login(user_id):
    """
    Update the user's last successful login time.
    """

    with connection.cursor() as cursor:
        cursor.execute(
            """
            UPDATE users
            SET last_login_at = CURRENT_TIMESTAMP
            WHERE id = %s
            """,
            [user_id]
        )
