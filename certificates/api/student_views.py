import json
from datetime import date, datetime

from django.http import JsonResponse
from django.views.decorators.http import (
    require_GET,
    require_POST,
    require_http_methods
)
from django.views.decorators.csrf import csrf_protect

from certificates.services.student_service import (
    create_student_account,
    get_all_students,
    get_student_by_id,
    get_student_by_user_id,
    update_student
)

from certificates.utils.permissions import require_roles


def parse_json(request):
    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None

    if not isinstance(data, dict):
        return None

    return data


def valid_date(value):
    if value is None or value == "":
        return None

    if isinstance(value, datetime):
        value = value.date().isoformat()
    elif isinstance(value, date):
        value = value.isoformat()

    if not isinstance(value, str):
        return False

    try:
        parsed_date = date.fromisoformat(value)
    except ValueError:
        return False

    if parsed_date > date.today():
        return False

    return parsed_date


def validate_string_fields(data, fields):
    for field in fields:
        value = data.get(field)

        if not isinstance(value, str) or not value.strip():
            return field

    return None


def validate_batch_year(value):
    return (
        isinstance(value, int)
        and not isinstance(value, bool)
        and 1901 <= value <= 2155
    )


@csrf_protect
@require_POST
@require_roles("ADMIN")
def create_student_api(request):

    data = parse_json(request)

    if data is None:
        return JsonResponse({
            "success": False,
            "message": "Invalid JSON request."
        }, status=400)

    required_fields = [
        "full_name",
        "email",
        "password",
        "register_number",
        "department",
        "course",
        "batch_year"
    ]

    for field in required_fields:
        if field not in data or data[field] is None or data[field] == "":
            return JsonResponse({
                "success": False,
                "message": f"{field} is required."
            }, status=400)

    string_fields = [
        "full_name",
        "email",
        "password",
        "register_number",
        "department",
        "course"
    ]

    invalid_field = validate_string_fields(data, string_fields)

    if invalid_field:
        return JsonResponse({
            "success": False,
            "message": f"Invalid {invalid_field}."
        }, status=400)

    full_name = data["full_name"].strip()
    email = data["email"].strip().lower()
    password = data["password"]
    register_number = data["register_number"].strip()
    department = data["department"].strip()
    course = data["course"].strip()
    batch_year = data["batch_year"]

    if len(full_name) > 150:
        return JsonResponse({
            "success": False,
            "message": "Full name cannot exceed 150 characters."
        }, status=400)

    if len(email) > 255 or "@" not in email:
        return JsonResponse({
            "success": False,
            "message": "Enter a valid email address."
        }, status=400)

    if len(password) < 8:
        return JsonResponse({
            "success": False,
            "message": "Password must contain at least 8 characters."
        }, status=400)

    if len(register_number) > 50:
        return JsonResponse({
            "success": False,
            "message": "Register number cannot exceed 50 characters."
        }, status=400)

    if len(department) > 100:
        return JsonResponse({
            "success": False,
            "message": "Department cannot exceed 100 characters."
        }, status=400)

    if len(course) > 150:
        return JsonResponse({
            "success": False,
            "message": "Course cannot exceed 150 characters."
        }, status=400)

    if not validate_batch_year(batch_year):
        return JsonResponse({
            "success": False,
            "message": "Invalid batch_year."
        }, status=400)

    dob = valid_date(data.get("date_of_birth"))

    if dob is False:
        return JsonResponse({
            "success": False,
            "message": (
                "Invalid date_of_birth. Use YYYY-MM-DD format "
                "and do not enter a future date."
            )
        }, status=400)

    result = create_student_account(
        full_name,
        email,
        password,
        register_number,
        department,
        course,
        batch_year,
        dob
    )

    status_code = 201 if result["success"] else 409

    return JsonResponse(result, status=status_code)


# ADMIN and ISSUER can view students for certificate issuance.
@require_GET
@require_roles("ADMIN", "ISSUER")
def list_students_api(request):

    students = get_all_students()

    return JsonResponse({
        "success": True,
        "students": students
    })


@require_GET
@require_roles("ADMIN")
def student_detail_api(request, student_id):

    student = get_student_by_id(student_id)

    if not student:
        return JsonResponse({
            "success": False,
            "message": "Student not found."
        }, status=404)

    return JsonResponse({
        "success": True,
        "student": student
    })


@require_GET
@require_roles("STUDENT")
def my_student_profile_api(request):

    user_id = request.current_user["id"]

    student = get_student_by_user_id(user_id)

    if not student:
        return JsonResponse({
            "success": False,
            "message": "Student profile not found."
        }, status=404)

    return JsonResponse({
        "success": True,
        "student": student
    })


@csrf_protect
@require_http_methods(["PUT"])
@require_roles("ADMIN")
def update_student_api(request, student_id):

    data = parse_json(request)

    if data is None:
        return JsonResponse({
            "success": False,
            "message": "Invalid JSON request."
        }, status=400)

    student = get_student_by_id(student_id)

    if not student:
        return JsonResponse({
            "success": False,
            "message": "Student not found."
        }, status=404)

    required_fields = [
        "register_number",
        "department",
        "course",
        "batch_year"
    ]

    for field in required_fields:
        if field not in data or data[field] is None or data[field] == "":
            return JsonResponse({
                "success": False,
                "message": f"{field} is required."
            }, status=400)

    batch_year = data["batch_year"]

    if not validate_batch_year(batch_year):
        return JsonResponse({
            "success": False,
            "message": "Invalid batch_year."
        }, status=400)

    invalid_field = validate_string_fields(
        data,
        ["register_number", "department", "course"]
    )

    if invalid_field:
        return JsonResponse({
            "success": False,
            "message": f"Invalid {invalid_field}."
        }, status=400)

    existing_dob = student.get("date_of_birth")

    dob = valid_date(data.get("date_of_birth", existing_dob))

    if dob is False:
        return JsonResponse({
            "success": False,
            "message": (
                "Invalid date_of_birth. Use YYYY-MM-DD format "
                "and do not enter a future date."
            )
        }, status=400)

    result = update_student(
        student_id,
        data["register_number"].strip(),
        data["department"].strip(),
        data["course"].strip(),
        batch_year,
        dob
    )

    status_code = 200 if result["success"] else 409

    return JsonResponse(result, status=status_code)