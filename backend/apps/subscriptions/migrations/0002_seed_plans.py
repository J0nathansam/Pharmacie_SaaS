"""Crée les formules mensuelle et annuelle (prix BIF configurables via l'admin).

Les montants ci-dessous sont des hypothèses du cahier des charges (§5.1) :
à confirmer après les visites terrain. Ils résident en DB, jamais dans le frontend.
"""
from django.db import migrations


def seed_plans(apps, schema_editor):
    Plan = apps.get_model("subscriptions", "Plan")
    # ~10 USD en BIF ; annuel = prix de 10 mois (cahier §5.1).
    Plan.objects.update_or_create(
        code="mensuel",
        defaults={"price_bif": 25000, "duration_days": 30, "is_active": True},
    )
    Plan.objects.update_or_create(
        code="annuel",
        defaults={"price_bif": 250000, "duration_days": 365, "is_active": True},
    )


def unseed_plans(apps, schema_editor):
    Plan = apps.get_model("subscriptions", "Plan")
    Plan.objects.filter(code__in=("mensuel", "annuel")).delete()


class Migration(migrations.Migration):
    dependencies = [("subscriptions", "0001_initial")]

    operations = [migrations.RunPython(seed_plans, unseed_plans)]
