
from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.conf import settings
from django.conf.urls.static import static

from config.views import home


@ensure_csrf_cookie
def csrf_token_view(request):
    return JsonResponse({
        "success": True,
        "message": "CSRF cookie set."
    })


urlpatterns = [
    # Frontend page routes
    path("", home, name="home"),
    path("login/", home, name="login"),
    path("dashboard/", home, name="dashboard"),
    path("students/", home, name="students"),
    path("certificates/", home, name="certificates"),
    path("my-certificates/", home, name="my_certificates"),
    path("verification/", home, name="verification"),
    path("verification-history/", home, name="verification_history"),

    # Django Admin
    path("admin/", admin.site.urls),

    # CSRF
    path("api/csrf/", csrf_token_view, name="csrf"),

    # Backend APIs
    path("api/", include("certificates.urls")),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
