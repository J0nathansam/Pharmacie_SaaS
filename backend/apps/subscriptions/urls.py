from django.urls import path

from apps.subscriptions.views import SubscriptionMeView

urlpatterns = [path("me/", SubscriptionMeView.as_view(), name="subscription-me")]
