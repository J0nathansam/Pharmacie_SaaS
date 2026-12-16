from django.urls import path

from apps.frontend import views

urlpatterns = [
    path("", views.accueil, name="frontend-accueil"),
    path("espace-pharmacie/", views.espace_pharmacie, name="frontend-espace"),
    path("pages-legales/", views.pages_legales, name="frontend-legales"),
    path("mentions-legales/", views.index_legales, name="frontend-index-legales"),
    path("i18n/<str:lang>/", views.i18n, name="i18n"),
    path("inscription-pharmacie/", views.inscription_pharmacie, name="frontend-inscription"),
    path("inscription-pharmacie/termine/", views.inscription_terminee, name="frontend-inscription-terminee"),
]
