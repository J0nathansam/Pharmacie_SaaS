"""Routes du domaine pharmacies."""
from django.urls import path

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
]
