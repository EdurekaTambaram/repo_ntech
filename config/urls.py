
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
    # Frontend
    path("", home, name="home"),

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
