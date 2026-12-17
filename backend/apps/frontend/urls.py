from django.urls import path

from apps.frontend import views

urlpatterns = [
    path("", views.accueil, name="frontend-accueil"),
    path("espace-pharmacie/", views.espace_pharmacie, name="frontend-espace"),
    path("administration/", views.administration, name="frontend-admin"),
    path("administration/pharmacies/", views.admin_pharmacies_page, name="frontend-admin-pharmacies"),
    path("administration/audit/", views.admin_audit_page, name="frontend-admin-audit"),
    path("pages-legales/", views.pages_legales, name="frontend-legales"),
    path("mentions-legales/", views.index_legales, name="frontend-index-legales"),
    path("i18n/<str:lang>/", views.i18n, name="i18n"),

]
