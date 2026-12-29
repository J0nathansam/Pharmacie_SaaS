"""Routes de l'API versionnée 1. Les modules de domaine seront inclus au fur et à mesure."""
from django.urls import include, path

from apps.pharmacies.prescription_views import PrescriptionSendView, PrescriptionStatusView
from apps.accounts.oauth_views import google_credential_callback
from apps.accounts.registration import (
    AdminCreateView,
    PharmacyLicenseUploadView,
    PharmacyRegistrationView,
)
from apps.accounts.views import GoogleLoginView, LogoutView, MeView, RecoverConfirmView, RecoverView

urlpatterns = [
    path("auth/google/", GoogleLoginView.as_view(), name="auth-google"),
    path("auth/google/callback/", google_credential_callback, name="auth-google-callback"),

    path("auth/logout/", LogoutView.as_view(), name="auth-logout"),
    path("auth/me/", MeView.as_view(), name="auth-me"),
    path("auth/recover/", RecoverView.as_view(), name="auth-recover"),
    path("auth/recover/confirm/", RecoverConfirmView.as_view(), name="auth-recover-confirm"),
    path("auth/register/pharmacy/", PharmacyRegistrationView.as_view(), name="auth-register-pharmacy"),
    path("auth/register/pharmacy/license/", PharmacyLicenseUploadView.as_view(), name="pharmacy-license-upload"),
    path("auth/admin/create/", AdminCreateView.as_view(), name="auth-admin-create"),
    path("", include("apps.pharmacies.urls")),
    path("pharmacies/me/stocks/", include("apps.stocks.urls")),
    path("subscriptions/", include("apps.subscriptions.urls")),
    path("payments/", include("apps.payments.urls")),
    path("prescriptions/", PrescriptionSendView.as_view(), name="prescription-send"),
    path("prescriptions/status/", PrescriptionStatusView.as_view(), name="prescription-status-patient"),
    path("admin/audit/", include("apps.audit.urls")),
    path("search/", include("apps.search.urls")),
    path("catalog/", include("apps.catalog.urls")),
]
