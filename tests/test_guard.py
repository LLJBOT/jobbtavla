import pytest

from ungjobb.guard import fetch_failure_too_high, safe_to_publish, with_retries


def test_a_few_failed_fetches_are_tolerated():
    assert not fetch_failure_too_high(failed=3, wanted=400)
    assert not fetch_failure_too_high(failed=0, wanted=0)


def test_many_failed_fetches_stop_the_run():
    assert fetch_failure_too_high(failed=30, wanted=400)


def test_normal_run_is_published():
    ok, _ = safe_to_publish({"jobs": 300, "students": 60}, {"jobs": 320, "students": 63})
    assert ok


def test_big_drop_against_live_site_is_refused():
    ok, why = safe_to_publish({"jobs": 90, "students": 60}, {"jobs": 320, "students": 63})
    assert not ok and "jobs" in why


def test_empty_students_is_refused():
    ok, why = safe_to_publish({"jobs": 300, "students": 0}, {"jobs": 320, "students": 63})
    assert not ok and "students" in why


def test_first_run_without_live_site_uses_absolute_floor():
    assert safe_to_publish({"jobs": 300, "students": 60}, None)[0]
    assert not safe_to_publish({"jobs": 5, "students": 60}, None)[0]


def test_with_retries_recovers_from_a_temporary_error():
    calls = []

    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise OSError("timeout")
        return "ok"

    assert with_retries(flaky, tries=3, wait=lambda s: None) == "ok"
    assert len(calls) == 3


def test_with_retries_gives_up_and_raises():
    def broken():
        raise OSError("down")

    with pytest.raises(OSError):
        with_retries(broken, tries=2, wait=lambda s: None)


def test_deliberate_drop_can_be_allowed_but_floors_still_apply():
    assert safe_to_publish({"jobs": 200, "students": 45}, {"jobs": 320, "students": 63}, allow_drop=True)[0]
    assert not safe_to_publish({"jobs": 5, "students": 45}, {"jobs": 320, "students": 63}, allow_drop=True)[0]
