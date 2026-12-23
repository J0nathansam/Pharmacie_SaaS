"""Période pilote : 10 jours au lieu de 60."""
from django.db import migrations


def update_pilote(apps, schema_editor):
    Plan = apps.get_model("subscriptions", "Plan")
    Plan.objects.filter(code="pilote").update(duration_days=10)


def revert_pilote(apps, schema_editor):
    Plan = apps.get_model("subscriptions", "Plan")
    Plan.objects.filter(code="pilote").update(duration_days=60)


class Migration(migrations.Migration):
    dependencies = [("subscriptions", "0003_add_expiry_reminder")]
    operations = [migrations.RunPython(update_pilote, revert_pilote)]
