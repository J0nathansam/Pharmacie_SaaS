"""Routes de gestion du stock de la pharmacie active."""
from django.urls import path

from apps.stocks.views import (
    StockConfirmAllView,
    StockDetailView,
    StockImportApplyView,
    StockImportPreviewView,
    StockListView,
)

urlpatterns = [
    path("", StockListView.as_view(), name="stock-list"),
    path("<int:pk>/", StockDetailView.as_view(), name="stock-detail"),
    path("confirm-all/", StockConfirmAllView.as_view(), name="stock-confirm-all"),
    path("import/preview/", StockImportPreviewView.as_view(), name="stock-import-preview"),
    path("import/apply/", StockImportApplyView.as_view(), name="stock-import-apply"),
]
