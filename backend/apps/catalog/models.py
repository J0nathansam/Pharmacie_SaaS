"""Catalogue central des médicaments et synonymes."""
from django.db import models


class Medicine(models.Model):
    """Un médicament = nom générique + forme + dosage (identité métier)."""

    generic_name = models.CharField(max_length=200)
    brand_name = models.CharField(max_length=200, blank=True)
    form = models.CharField(max_length=100, blank=True)
    dosage = models.CharField(max_length=100, blank=True)
    prescription_only = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["generic_name", "form", "dosage"], name="uniq_medicine_identity"
            ),
        ]
        ordering = ["generic_name", "form", "dosage"]

    def __str__(self):
        parts = [self.generic_name]
        if self.form:
            parts.append(self.form)
        if self.dosage:
            parts.append(self.dosage)
        return " — ".join(parts)

    def clean(self):
        if not self.generic_name.strip():
            raise ValueError("Le nom générique est obligatoire.")

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)


class MedicineSynonym(models.Model):
    """Variante de recherche (langue, orthographe) reliée à un médicament."""

    medicine = models.ForeignKey(Medicine, on_delete=models.CASCADE, related_name="synonyms")
    label = models.CharField(max_length=200)
    language = models.CharField(max_length=10, default="fr")
    validated = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["medicine", "label"], name="uniq_synonym_per_medicine"),
        ]
        ordering = ["label"]

    def __str__(self):
        return self.label
