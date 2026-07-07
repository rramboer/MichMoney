"""Unit tests for pure helpers in michmoney.utils."""

import pytest

from michmoney.utils import eastern_to_utc, format_eastern


def test_format_eastern_in_winter_est():
    # January is EST (UTC-5).
    assert format_eastern("2024-01-15 17:00:00") == "2024-01-15 12:00 PM ET"


def test_format_eastern_in_summer_edt():
    # July is EDT (UTC-4); the old hardcoded -5h offset got this wrong.
    assert format_eastern("2024-07-15 16:00:00") == "2024-07-15 12:00 PM ET"


def test_eastern_to_utc_winter():
    assert eastern_to_utc("2024-01-15 12:00:00") == "2024-01-15 17:00:00"


def test_eastern_to_utc_summer():
    assert eastern_to_utc("2024-07-15 12:00:00") == "2024-07-15 16:00:00"


def test_roundtrip():
    assert format_eastern(eastern_to_utc("2024-03-01 09:30:00")) == "2024-03-01 09:30 AM ET"


def test_format_eastern_rejects_garbage():
    with pytest.raises(ValueError):
        format_eastern("not a timestamp")
