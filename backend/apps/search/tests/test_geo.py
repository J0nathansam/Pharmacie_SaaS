"""Tests du calcul de distance (D3) — RED gates."""
import pytest

from apps.pharmacies.models import Pharmacy
from apps.search.geo import UNKNOWN_DISTANCE, coords, distance_for, haversine, sort_key


def test_haversine_same_point_is_zero():
    assert haversine(-3.3822, 29.3586, -3.3822, 29.3586) == 0.0


def test_haversine_bujumbura_to_gitega():
    # Bujumbura (-3.3822, 29.3586) → Gitega (-3.4259, 29.9311) ≈ 63 km.
    distance = haversine(-3.3822, 29.3586, -3.4259, 29.9311)
    assert 60 <= distance <= 66


@pytest.mark.parametrize("lat,lon", [(None, None), (0, 0), (91, 0), (-3.38, 181), ("abc", 1)])
def test_coords_rejects_invalid(lat, lon):
    assert coords(Pharmacy(latitude=lat, longitude=lon)) is None


def test_coords_accepts_valid():
    assert coords(Pharmacy(latitude=-3.38, longitude=29.35)) == (-3.38, 29.35)


def test_distance_for_pharmacy_without_coords_is_sentinel():
    assert distance_for(Pharmacy(), -3.3822, 29.3586) == UNKNOWN_DISTANCE


def test_distance_for_has_floor_against_zero():
    distance = distance_for(Pharmacy(latitude=-3.3822, longitude=29.3586), -3.3822, 29.3586)
    assert distance == 0.001  # 1 m minimum, jamais 0 m ni un plancher de 50 m


def test_sort_key_puts_unknown_last():
    near = {"found": 1, "f": True, "d": 1.2, "id": 1}
    far = {"found": 1, "f": True, "d": 4.5, "id": 2}
    unknown = {"found": 1, "f": True, "d": UNKNOWN_DISTANCE, "id": 3}
    assert sorted([unknown, far, near], key=sort_key) == [near, far, unknown]


def test_sort_key_keeps_found_and_freshness_before_distance():
    fewer_but_fresh = {"found": 1, "f": True, "d": 9.0, "id": 1}
    more_but_stale = {"found": 2, "f": False, "d": 0.5, "id": 2}
    assert sorted([fewer_but_fresh, more_but_stale], key=sort_key)[0] == more_but_stale
