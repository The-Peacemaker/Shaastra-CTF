from datetime import datetime, timezone

import pytest

from scheduler_utils import next_run, parse_cron


def test_star_step():
    mins, *_ = parse_cron("*/15 * * * *")
    assert mins == {0, 15, 30, 45}


def test_offset_step():
    mins, *_ = parse_cron("5/20 * * * *")
    assert mins == {5, 25, 45}


def test_list_and_range():
    _, hrs, *_ = parse_cron("0 9-11,14 * * *")
    assert hrs == {9, 10, 11, 14}


def test_sunday_is_0_or_7():
    assert parse_cron("0 0 * * 7")[4] == {0}


def test_bad_field():
    with pytest.raises(ValueError):
        parse_cron("61 * * * *")


def test_next_run_weekday_business_hours():
    fri_evening = datetime(2026, 7, 10, 18, 0, tzinfo=timezone.utc)  # 11:00 PDT
    t = next_run("0 9 * * 1-5", fri_evening, tz="America/Los_Angeles")
    assert (t.weekday(), t.hour, t.minute) == (0, 9, 0)  # Monday 09:00


def test_dom_or_dow():
    start = datetime(2026, 7, 1, 12, 0, tzinfo=timezone.utc)
    t = next_run("0 0 13 * 5", start)  # the 13th OR any Friday
    assert t.day == 3  # Fri 3 Jul comes first
