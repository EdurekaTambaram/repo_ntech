
from django.contrib.auth.hashers import make_password
from django.db import transaction, IntegrityError

from certificates.db import fetch_one, fetch_all, execute


def create_student_account(
    full_name,
    email,
    password,
    register_number,
    department,
    course,
    batch_year,
    date_of_birth=None
):
    full_name = full_name.strip()
    email = email.strip().lower()
    register_number = register_number.strip()

    # Check whether email already exists
    existing_user = fetch_one(
        "SELECT id FROM users WHERE email = %s",
        (email,)
    )

    if existing_user:
        return {
            "success": False,
            "message": "An account with this email already exists."
        }

    # Check whether register number already exists
    existing_register = fetch_one(
        "SELECT id FROM students WHERE register_number = %s",
        (register_number,)
    )

    if existing_register:
        return {
            "success": False,
            "message": "Register number already exists."
        }

    # Hash the password before storing it
    password_hash = make_password(password)

    try:
        # Create both records in one database transaction
        with transaction.atomic():

            # Create user account
            user_result = execute(
                """
                INSERT INTO users
                (full_name, email, password_hash, role, is_active)
                VALUES (%s, %s, %s, 'STUDENT', 1)
                """,
                (
                    full_name,
                    email,
                    password_hash
                )
            )

            user_id = user_result["last_insert_id"]

            # Create linked student profile
            student_result = execute(
                """
                INSERT INTO students
                (
                    user_id,
                    register_number,
                    department,
                    course,
                    batch_year,
                    date_of_birth
                )
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    user_id,
                    register_number,
                    department,
                    course,
                    batch_year,
                    date_of_birth
                )
            )

        return {
            "success": True,
            "message": "Student account and profile created successfully.",
            "user_id": user_id,
            "student_id": student_result["last_insert_id"]
        }

    except IntegrityError:
        return {
            "success": False,
            "message": "Email or register number already exists."
        }


def create_student(
    user_id,
    register_number,
    department,
    course,
    batch_year,
    date_of_birth=None
):
    # Existing-user student creation retained for compatibility

    existing_user = fetch_one(
        "SELECT id FROM students WHERE user_id = %s",
        (user_id,)
    )

    if existing_user:
        return {
            "success": False,
            "message": "This user already has a student profile."
        }

    existing_register = fetch_one(
        "SELECT id FROM students WHERE register_number = %s",
        (register_number,)
    )

    if existing_register:
        return {
            "success": False,
            "message": "Register number already exists."
        }

    result = execute(
        """
        INSERT INTO students
        (user_id, register_number, department, course, batch_year, date_of_birth)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (
            user_id,
            register_number,
            department,
            course,
            batch_year,
            date_of_birth
        )
    )

    return {
        "success": True,
        "message": "Student registered successfully.",
        "student_id": result["last_insert_id"]
    }



def get_all_students():

    return fetch_all(
        """
        SELECT
            s.id,
            s.user_id,
            u.full_name,
            u.email,
            s.register_number,
            s.department,
            s.course,
            s.batch_year,
            s.date_of_birth,
            s.created_at,
            s.updated_at
        FROM students s
        INNER JOIN users u
            ON s.user_id = u.id
        ORDER BY s.id DESC
        """
    )

    return fetch_all(
        """
        SELECT
            id,
            user_id,
            register_number,
            department,
            course,
            batch_year,
            date_of_birth,
            created_at,
            updated_at
        FROM students
        ORDER BY id DESC
        """
    )


def get_student_by_id(student_id):

    return fetch_one(
        """
        SELECT
            id,
            user_id,
            register_number,
            department,
            course,
            batch_year,
            date_of_birth,
            created_at,
            updated_at
        FROM students
        WHERE id = %s
        """,
        (student_id,)
    )


def update_student(
    student_id,
    register_number,
    department,
    course,
    batch_year,
    date_of_birth=None
):

    # Check whether student exists
    student = get_student_by_id(student_id)

    if not student:
        return {
            "success": False,
            "message": "Student not found."
        }

    # Check whether register number belongs to another student
    existing_register = fetch_one(
        """
        SELECT id
        FROM students
        WHERE register_number = %s AND id != %s
        """,
        (register_number, student_id)
    )

    if existing_register:
        return {
            "success": False,
            "message": "Register number already belongs to another student."
        }

    execute(
        """
        UPDATE students
        SET
            register_number = %s,
            department = %s,
            course = %s,
            batch_year = %s,
            date_of_birth = %s
        WHERE id = %s
        """,
        (
            register_number,
            department,
            course,
            batch_year,
            date_of_birth,
            student_id
        )
    )

    return {
        "success": True,
        "message": "Student updated successfully."
    }


def get_student_by_user_id(user_id):

    return fetch_one(
        """
        SELECT
            id,
            user_id,
            register_number,
            department,
            course,
            batch_year,
            date_of_birth,
            created_at,
            updated_at
        FROM students
        WHERE user_id = %s
        """,
        (user_id,)
    )
