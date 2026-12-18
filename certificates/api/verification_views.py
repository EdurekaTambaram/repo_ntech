from django.http import JsonResponse
from django.views.decorators.http import require_GET

from certificates.services.verification_history_service import (
    get_verification_history
)
from certificates.utils.permissions import require_roles


@require_GET
@require_roles("ADMIN")
def verification_history_api(request):
    try:
        records = get_verification_history()

        for record in records:
            verified_at = record.get("verified_at")

            if verified_at:
                record["verified_at"] = verified_at.isoformat()

        return JsonResponse({
            "success": True,
            "history": records
        })

    except Exception:
        return JsonResponse({
            "success": False,
            "message": "Unable to retrieve verification history."
        }, status=500)