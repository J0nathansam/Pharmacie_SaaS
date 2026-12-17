from django.urls import path

from apps.subscriptions.views import (
    AdminPlanDetailView,
    PlanListView,
    SubscriptionMeView,
)

urlpatterns = [
    path("plans/", PlanListView.as_view(), name="subscription-plans"),
    path("admin/plans/<str:code>/", AdminPlanDetailView.as_view(), name="admin-plan-detail"),
    path("me/", SubscriptionMeView.as_view(), name="subscription-me"),
]
