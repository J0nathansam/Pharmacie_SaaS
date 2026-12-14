"""Journal des recherches — anonymisé par conception (§7.4)."""
from django.db import models


class SearchLog(models.Model):
    """Terme cherché et nombre de résultats, sans identité ni position."""

    term = models.CharField(max_length=255, blank=True)
    results_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
