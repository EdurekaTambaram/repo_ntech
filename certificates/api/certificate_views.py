
import hashlib
import uuid
from datetime import date

from django.core.files.storage import default_storage
from django.http import JsonResponse, FileResponse
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.csrf import csrf_protect

from certificates.services.verification_service import verify_certificate

from certificates.services.certificate_service import (
    create_certificate,
    get_all_certificates,
    get_certificate_by_id,
    get_certificates_by_student,
    revoke_certificate
)

from certificates.services.student_service import (
    get_student_by_id,
    get_student_by_user_id
)

from certificates.utils.permissions import require_roles


MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


def validate_certificate_file(uploaded_file):

    if not uploaded_file:
        return "Certificate file is required."

    if not uploaded_file.name.lower().endswith(".pdf"):
        return "Only PDF files are allowed."

    if uploaded_file.size > MAX_FILE_SIZE:
        return "File size must not exceed 10 MB."

    uploaded_file.seek(0)
    signature = uploaded_file.read(5)
    uploaded_file.seek(0)

    if signature != b"%PDF-":
        return "Invalid PDF file."

    return None


def calculate_file_hash(uploaded_file):

    sha256 = hashlib.sha256()

    for chunk in uploaded_file.chunks():
        sha256.update(chunk)

    uploaded_file.seek(0)

    return sha256.hexdigest()


def validate_issue_date(value):

    try:
        parsed_date = date.fromisoformat(value)
    except (ValueError, TypeError):
        return False

    if parsed_date > date.today():
        return False

    return parsed_date


@csrf_protect
@require_POST
@require_roles("ADMIN", "ISSUER")
def issue_certificate_api(request):

    required_fields = [
        "student_id",
        "certificate_name",
        "issuing_organization",
        "issue_date"
    ]

    for field in required_fields:
        if not request.POST.get(field):
            return JsonResponse({
                "success": False,
                "message": f"{field} is required."
            }, status=400)

    try:
        student_id = int(request.POST.get("student_id"))

        if student_id <= 0:
            raise ValueError

    except (ValueError, TypeError):
        return JsonResponse({
            "success": False,
            "message": "Invalid student_id."
        }, status=400)

    student = get_student_by_id(student_id)

    if not student:
        return JsonResponse({
            "success": False,
            "message": "Student not found."
        }, status=404)

    field_limits = {
        "certificate_name": 150,
        "issuing_organization": 200
    }

    for field, max_length in field_limits.items():

        value = request.POST.get(field, "").strip()

        if not value:
            return JsonResponse({
                "success": False,
                "message": f"{field} cannot be empty."
            }, status=400)

        if len(value) > max_length:
            return JsonResponse({
                "success": False,
                "message": f"{field} exceeds maximum length."
            }, status=400)

    certificate_name = request.POST["certificate_name"].strip()

    issuing_organization = (
        request.POST["issuing_organization"].strip()
    )

    issue_date = validate_issue_date(
        request.POST.get("issue_date")
    )

    if issue_date is False:
        return JsonResponse({
            "success": False,
            "message": (
                "Invalid issue_date. Use YYYY-MM-DD "
                "and do not enter a future date."
            )
        }, status=400)

    uploaded_file = request.FILES.get("certificate_file")

    file_error = validate_certificate_file(uploaded_file)

    if file_error:
        return JsonResponse({
            "success": False,
            "message": file_error
        }, status=400)

    document_hash = calculate_file_hash(uploaded_file)

    storage_name = f"certificates/{uuid.uuid4().hex}.pdf"

    file_path = None

    try:
        file_path = default_storage.save(
            storage_name,
            uploaded_file
        )

        created_by = request.current_user["id"]

        result = create_certificate(
            student_id=student_id,
            certificate_name=certificate_name,
            issuing_organization=issuing_organization,
            issue_date=issue_date,
            file_path=file_path,
            document_hash=document_hash,
            created_by=created_by
        )

        if not result["success"]:
            default_storage.delete(file_path)

            return JsonResponse(result, status=409)

        return JsonResponse(result, status=201)

    except Exception:
        if file_path:
            default_storage.delete(file_path)

        raise


@require_GET
@require_roles("ADMIN", "ISSUER")
def list_certificates_api(request):

    certificates = get_all_certificates()

    return JsonResponse({
        "success": True,
        "certificates": certificates
    })


@require_GET
@require_roles("ADMIN", "ISSUER")
def certificate_detail_api(request, certificate_id):

    certificate = get_certificate_by_id(certificate_id)

    if not certificate:
        return JsonResponse({
            "success": False,
            "message": "Certificate not found."
        }, status=404)

    return JsonResponse({
        "success": True,
        "certificate": certificate
    })


@require_GET
@require_roles("STUDENT")
def my_certificates_api(request):

    user_id = request.current_user["id"]

    student = get_student_by_user_id(user_id)

    if not student:
        return JsonResponse({
            "success": False,
            "message": "Student profile not found."
        }, status=404)

    certificates = get_certificates_by_student(student["id"])

    return JsonResponse({
        "success": True,
        "certificates": certificates
    })


@csrf_protect
@require_POST
@require_roles("ADMIN")
def revoke_certificate_api(request, certificate_id):

    created_by = request.current_user["id"]

    result = revoke_certificate(
        certificate_id,
        created_by=created_by
    )

    status_code = 200 if result["success"] else 404

    if (
        not result["success"]
        and result["message"] == "Certificate is already revoked."
    ):
        status_code = 409

    return JsonResponse(result, status=status_code)


@csrf_protect
@require_POST
def verify_certificate_api(request):

    certificate_number = request.POST.get(
        "certificate_number", ""
    ).strip()

    uploaded_file = request.FILES.get("certificate_file")

    if not certificate_number:
        return JsonResponse({
            "success": False,
            "message": "Certificate number is required."
        }, status=400)

    if len(certificate_number) > 100:
        return JsonResponse({
            "success": False,
            "message": "Certificate number is too long."
        }, status=400)

    if not uploaded_file:
        return JsonResponse({
            "success": False,
            "message": "Certificate PDF is required."
        }, status=400)

    file_error = validate_certificate_file(uploaded_file)

    if file_error:
        return JsonResponse({
            "success": False,
            "message": file_error
        }, status=400)

    submitted_hash = calculate_file_hash(uploaded_file)

    result = verify_certificate(
        certificate_number,
        submitted_hash
    )

    return JsonResponse({
        "success": True,
        "verification": result
    }, status=200)


@require_GET
@require_roles("STUDENT")
def download_my_certificate_api(request, certificate_id):

    user_id = request.current_user["id"]

    student = get_student_by_user_id(user_id)

    if not student:
        return JsonResponse({
            "success": False,
            "message": "Student profile not found."
        }, status=404)

    certificate = get_certificate_by_id(certificate_id)

    if not certificate:
        return JsonResponse({
            "success": False,
            "message": "Certificate not found."
        }, status=404)

    if int(certificate["student_id"]) != int(student["id"]):
        return JsonResponse({
            "success": False,
            "message": "You are not authorized to download this certificate."
        }, status=403)

    if certificate["status"] == "REVOKED":
        return JsonResponse({
            "success": False,
            "message": "This certificate has been revoked."
        }, status=409)

    try:
        certificate_file = default_storage.open(
            certificate["file_path"],
            "rb"
        )
    except (FileNotFoundError, OSError, ValueError):
        return JsonResponse({
            "success": False,
            "message": "Certificate file could not be found."
        }, status=404)

    response = FileResponse(
        certificate_file,
        as_attachment=True,
        filename=f"{certificate['certificate_number']}.pdf",
        content_type="application/pdf"
    )

    response["X-Content-Type-Options"] = "nosniff"

    return response
