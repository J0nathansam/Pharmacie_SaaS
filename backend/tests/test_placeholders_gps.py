"""Les formulaires exposent les champs GPS et les placeholders guidés."""
import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db


def test_espace_forms_have_gps_and_placeholders(client):
    html = client.get(reverse("frontend-espace")).content.decode()
    for token in (
        'id="flat"', 'id="flon"', 'id="rlat"', 'id="rlon"',
        'id="fgeo"', 'id="rgeo"', 'data-ph="phAddress"',
        'data-ph="phPhone"', 'data-ph="phPrice"', 'data-ph="phReference"',
    ):
        assert token in html


def test_search_field_has_placeholder(client):
    html = client.get(reverse("frontend-accueil")).content.decode()
    assert 'data-ph="phSearch"' in html
