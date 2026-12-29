"""Les ordonnances n'apparaissent plus dans Abonnement, uniquement dans l'onglet Ordonnances."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def test_prescriptions_are_only_in_dedicated_tab():
    html = (ROOT / "templates/espace_pharmacie.html").read_text(encoding="utf-8")
    abonnement = html.split('<div id="p-abonnement"')[1].split('<div id="p-ordonnances"')[0]
    ordonnances = html.split('<div id="p-ordonnances"')[1]
    assert 'id="rxl"' not in abonnement
    assert 'data-i="rxReceived"' not in abonnement
    assert 'id="rxl2"' in ordonnances
    assert 'data-i="rxHint"' in ordonnances
