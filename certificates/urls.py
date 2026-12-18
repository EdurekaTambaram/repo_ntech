
from django.urls import path
from certificates.api import certificate_views
from certificates.api import verification_views

# Authentication views
from certificates.views.auth_views import (
    register_view,
    login_view,
    logout_view,
    current_user_view
)

# Student Management views
from certificates.api import student_views


urlpatterns = [

    # =====================================
    # AUTHENTICATION
    # =====================================

    path(
        "auth/register/",
        register_view,
        name="register"
    ),

    path(
        "auth/login/",
        login_view,
        name="login"
    ),

    path(
        "auth/logout/",
        logout_view,
        name="logout"
    ),

    path(
        "auth/me/",
        current_user_view,
        name="current_user"
    ),


    # =====================================
    # STUDENT MANAGEMENT
    # =====================================

    path(
        "students/",
        student_views.create_student_api,
        name="create_student"
    ),

    path(
        "students/list/",
        student_views.list_students_api,
        name="list_students"
    ),

    path(
        "students/me/",
        student_views.my_student_profile_api,
        name="my_student_profile"
    ),

    path(
        "students/<int:student_id>/",
        student_views.student_detail_api,
        name="student_detail"
    ),

    path(
        "students/<int:student_id>/update/",
        student_views.update_student_api,
        name="update_student"
    ),
# =====================================
# CERTIFICATE MANAGEMENT
# =====================================

path(
    "certificates/issue/",
    certificate_views.issue_certificate_api,
    name="issue_certificate"
),

path(
    "certificates/list/",
    certificate_views.list_certificates_api,
    name="list_certificates"
),

path(
    "certificates/me/",
    certificate_views.my_certificates_api,
    name="my_certificates"
),

path(
    "certificates/<int:certificate_id>/",
    certificate_views.certificate_detail_api,
    name="certificate_detail"
),

path(
    "certificates/<int:certificate_id>/revoke/",
    certificate_views.revoke_certificate_api,
    name="revoke_certificate"
),
path(
    "certificates/verify/",
    certificate_views.verify_certificate_api,
    name="verify_certificate"
),
path(
    "verification/history/",
    verification_views.verification_history_api,
    name="verification_history"
),
path(
    "certificates/<int:certificate_id>/download/",
    certificate_views.download_my_certificate_api,
    name="download_my_certificate"
),

]
