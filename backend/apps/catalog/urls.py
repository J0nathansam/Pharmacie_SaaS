from django.urls import path

from apps.catalog.views import MedicineListView

urlpatterns = [path("medicines/", MedicineListView.as_view(), name="medicine-list")]
