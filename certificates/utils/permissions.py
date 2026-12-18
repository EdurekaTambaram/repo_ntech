
from functools import wraps

from django.http import JsonResponse

from certificates.services.auth_service import get_user_by_id


def require_roles(*allowed_roles):
    """
    Authenticate the user and authorize access
    based on their database role.
    """

    valid_roles = {"ADMIN", "ISSUER", "STUDENT"}

    if not allowed_roles or not set(allowed_roles).issubset(valid_roles):
        raise ValueError("Invalid or missing role configuration.")

    def decorator(view_func):

        @wraps(view_func)
        def wrapper(request, *args, **kwargs):

            # Check whether the user has logged in
            user_id = request.session.get("user_id")

            if not user_id:
                return JsonResponse({
                    "success": False,
                    "message": "Authentication required."
                }, status=401)

            # Fetch the latest user information from MySQL
            user = get_user_by_id(user_id)

            if not user:
                request.session.flush()

                return JsonResponse({
                    "success": False,
                    "message": "User account unavailable."
                }, status=401)

            # Always use the database role, not the session role
            if user["role"] not in allowed_roles:
                return JsonResponse({
                    "success": False,
                    "message": "You do not have permission to access this resource."
                }, status=403)

            # Make authenticated user information available to the view
            request.current_user = user

            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator


def login_required_api(view_func):
    """
    Allow any authenticated and active user.
    """
    return require_roles(
        "ADMIN",
        "ISSUER",
        "STUDENT"
    )(view_func)
