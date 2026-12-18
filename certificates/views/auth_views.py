
import json

from django.http import JsonResponse
from django.views.decorators.http import require_POST, require_GET
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.cache import never_cache

from certificates.services.auth_service import (
    register_user,
    authenticate_user,
    get_user_by_id,
)
from django.middleware.csrf import get_token
from django.views.decorators.csrf import ensure_csrf_cookie


@require_GET
@ensure_csrf_cookie
def csrf_token_view(request):
    return JsonResponse({
        "success": True,
        "csrfToken": get_token(request)
    })


@require_POST
@csrf_protect
def register_view(request):
    try:
        data = json.loads(request.body)

        if not isinstance(data, dict):
            return JsonResponse({
                "success": False,
                "message": "Invalid request data."
            }, status=400)

        full_name = data.get("full_name")
        email = data.get("email")
        password = data.get("password")

        if not all(isinstance(value, str) for value in
                   [full_name, email, password]):
            return JsonResponse({
                "success": False,
                "message": "All fields are required."
            }, status=400)

        result = register_user(
            full_name,
            email,
            password
        )

        status_code = 201 if result["success"] else 400

        return JsonResponse(result, status=status_code)

    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({
            "success": False,
            "message": "Invalid JSON request."
        }, status=400)


@require_POST
@csrf_protect
@never_cache
def login_view(request):
    try:
        data = json.loads(request.body)

        if not isinstance(data, dict):
            return JsonResponse({
                "success": False,
                "message": "Invalid request data."
            }, status=400)

        email = data.get("email")
        password = data.get("password")

        if not isinstance(email, str) or not isinstance(password, str):
            return JsonResponse({
                "success": False,
                "message": "Email and password are required."
            }, status=400)

        user = authenticate_user(email, password)

        if not user:
            return JsonResponse({
                "success": False,
                "message": "Invalid email or password."
            }, status=401)

        # Prevent session fixation
        request.session.cycle_key()

        # Store authenticated user information
        request.session["user_id"] = user["id"]
        request.session["user_role"] = user["role"]

        return JsonResponse({
            "success": True,
            "message": "Login successful.",
            "user": user
        })

    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({
            "success": False,
            "message": "Invalid JSON request."
        }, status=400)


@require_POST
@csrf_protect
def logout_view(request):

    # Destroy the current session
    request.session.flush()

    return JsonResponse({
        "success": True,
        "message": "Logout successful."
    })


@require_GET
@never_cache
def current_user_view(request):

    user_id = request.session.get("user_id")

    if not user_id:
        return JsonResponse({
            "success": False,
            "message": "Authentication required."
        }, status=401)

    user = get_user_by_id(user_id)

    if not user:
        request.session.flush()

        return JsonResponse({
            "success": False,
            "message": "User account unavailable."
        }, status=401)

    return JsonResponse({
        "success": True,
        "user": user
    })
