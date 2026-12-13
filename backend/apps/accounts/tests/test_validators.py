"""Tests unitaires du validateur d'email du pharmacien (RED gates)."""
import pytest

from apps.accounts.validators import normalize_pharmacist_email, validate_pharmacist_email

INVALID = [
    ("", "vide"),
    ("abc", "sans @"),
    ("a@b", "domaine sans point"),
    ("jean@pharmacie..bi", "double point dans le domaine"),
    (" jean@pharmacie.bi ", "espaces autour"),
    ("jean\n@pharmacie.bi", "caractère de contrôle"),
    ("a" * 250 + "@x.bi", "plus de 254 caractères"),
    ("jean@-pharmacie.bi", "tiret en début de domaine"),
    ("jean@pharmacie.bi-", "tiret en fin de domaine"),
]


@pytest.mark.parametrize("value,reason", INVALID)
def test_rejects_invalid_email(value, reason):
    with pytest.raises(ValueError):
        validate_pharmacist_email(value)


@pytest.mark.parametrize(
    "value",
    [
        "jean@pharmacie.bi",
        "jean.dupont+recup@pharmacie.bi",
        "JEAN@PHARMACIE.BI",
        "jean@pharmacie.bi",
    ],
)
def test_accepts_valid_email(value):
    assert validate_pharmacist_email(value) == normalize_pharmacist_email(value)


def test_normalizes_strip_and_lowercase_domain():
    assert normalize_pharmacist_email("  Jean@Pharmacie.BI  ") == "Jean@pharmacie.bi"


def test_normalization_is_idempotent():
    once = normalize_pharmacist_email("  Jean@Pharmacie.BI  ")
    assert normalize_pharmacist_email(once) == once


def test_plus_tag_preserved_in_local_part():
    assert normalize_pharmacist_email("Jean.Dupont+Recup@Pharmacie.BI") == "Jean.Dupont+Recup@pharmacie.bi"
