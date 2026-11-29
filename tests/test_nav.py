from ungjobb.nav import plan_events


def item(uuid, status="ACTIVE", municipal="OSLO"):
    return {"url": f"/api/v1/feedentry/{uuid}",
            "_feed_entry": {"uuid": uuid, "status": status, "municipal": municipal}}


def test_ad_moved_out_of_oslo_is_removed():
    events, failed = plan_events({"a": item("a", municipal="DRAMMEN")}, {})
    assert events == [{"uuid": "a", "status": "INACTIVE", "ad": None}]
    assert failed == 0


def test_failed_fetch_is_counted_and_not_turned_into_an_event():
    events, failed = plan_events({"a": item("a"), "b": item("b")}, {"a": {"uuid": "a"}, "b": None})
    assert events == [{"uuid": "a", "status": "ACTIVE", "ad": {"uuid": "a"}}]
    assert failed == 1


def test_inactive_is_removed():
    events, _ = plan_events({"a": item("a", status="INACTIVE")}, {})
    assert events == [{"uuid": "a", "status": "INACTIVE", "ad": None}]


def test_bergen_and_trondheim_are_kept():
    events, failed = plan_events({"b": item("b", municipal="BERGEN"), "t": item("t", municipal="TRONDHEIM")},
                                 {"b": {"uuid": "b"}, "t": {"uuid": "t"}})
    assert sorted(e["uuid"] for e in events if e["status"] == "ACTIVE") == ["b", "t"]
    assert failed == 0


def test_city_outside_the_list_is_removed():
    events, _ = plan_events({"s": item("s", municipal="STAVANGER")}, {})
    assert events == [{"uuid": "s", "status": "INACTIVE", "ad": None}]
