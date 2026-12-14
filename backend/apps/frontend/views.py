"""Rendu des pages du prototype existant (contenu non modifié)."""
from django.shortcuts import render


def accueil(request):
    return render(request, "pharmacies-interface-v0-1.html")


def espace_pharmacie(request):
    return render(request, "pharmacies-espace-pharmacie-v0-1.html")


def pages_legales(request):
    return render(request, "pharmacies-pages-legales-v0-1.html")


def index_legales(request):
    return render(request, "index.html")
