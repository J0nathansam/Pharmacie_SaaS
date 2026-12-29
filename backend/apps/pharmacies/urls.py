"""Routes du domaine pharmacies."""
from django.urls import path

from apps.pharmacies.license_views import AdminLicenseFileView, AdminLicenseReviewView
from apps.pharmacies.deletion_views import PharmacyDeleteView
from apps.pharmacies.prescription_views import (
    PrescriptionFileView,
    PrescriptionListView,
    PrescriptionReviewView,
)
from apps.pharmacies.views import (
    AdminPharmaciesView,
    AdminPharmacyStatusView,
    PharmacyDetailView,
    PharmacyMeView,
    PharmacyPublicView,
)

urlpatterns = [
    path("pharmacies/me/", PharmacyMeView.as_view(), name="pharmacy-me"),
    path("pharmacies/<int:pk>/", PharmacyDetailView.as_view(), name="pharmacy-detail"),
    path("pharmacies/<int:pk>/public/", PharmacyPublicView.as_view(), name="pharmacy-public"),
    path("admin/pharmacies/", AdminPharmaciesView.as_view(), name="admin-pharmacies"),
    path("admin/pharmacies/<int:pk>/status/", AdminPharmacyStatusView.as_view(), name="admin-pharmacy-status"),
    path("admin/licenses/<int:pk>/file/", AdminLicenseFileView.as_view(), name="admin-license-file"),
    path("admin/licenses/<int:pk>/review/", AdminLicenseReviewView.as_view(), name="admin-license-review"),
    path("pharmacies/me/prescriptions/", PrescriptionListView.as_view(), name="prescription-list"),
    path("pharmacies/me/prescriptions/<int:pk>/file/", PrescriptionFileView.as_view(), name="prescription-file"),
    path("pharmacies/me/prescriptions/<int:pk>/status/", PrescriptionReviewView.as_view(), name="prescription-status"),
    path("pharmacies/me/delete/", PharmacyDeleteView.as_view(), name="pharmacy-delete"),
]
