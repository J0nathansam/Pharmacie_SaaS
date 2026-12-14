from django.urls import path

from apps.payments.views import PaymentListView, PaymentValidateView

urlpatterns = [
    path("", PaymentListView.as_view(), name="payment-list"),
    path("<int:pk>/validate/", PaymentValidateView.as_view(), name="payment-validate"),
]
