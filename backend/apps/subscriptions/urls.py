from django.urls import path

from apps.subscriptions.views import PlanListView, SubscriptionMeView

urlpatterns = [
    path("plans/", PlanListView.as_view(), name="subscription-plans"),
    path("me/", SubscriptionMeView.as_view(), name="subscription-me"),
]
