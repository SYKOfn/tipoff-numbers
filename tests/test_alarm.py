from datetime import datetime, timedelta, timezone

from pipeline import alarm

NOW = datetime(2026, 12, 1, 0, 0, tzinfo=timezone.utc)


def _ups(minutes_to_tip):
    t = (NOW + timedelta(minutes=minutes_to_tip)).isoformat().replace("+00:00", "Z")
    return [{"date": t, "home": "BOS", "away": "NY"}]


def _last(minutes_ago, subject="Data update x"):
    return f"{int((NOW - timedelta(minutes=minutes_ago)).timestamp())} {subject}"


def test_stale_when_old_data_before_a_game():
    assert alarm.stale_reason(NOW, _ups(90), _last(60))


def test_fresh_data_is_not_stale():
    assert alarm.stale_reason(NOW, _ups(90), _last(20)) is None


def test_no_game_soon_is_not_stale():
    assert alarm.stale_reason(NOW, _ups(600), _last(300)) is None


def test_failed_alerts_once_per_outage(monkeypatch):
    sent = []
    monkeypatch.setattr(alarm, "send", lambda *a, **k: sent.append(a))
    monkeypatch.setattr(alarm, "previous_conclusion", lambda: "success")
    alarm.main("failed")
    monkeypatch.setattr(alarm, "previous_conclusion", lambda: "failure")
    alarm.main("failed")
    alarm.main("ok")
    assert [a[0] for a in sent] == ["Tip-Off Numbers: data update failed", "Tip-Off Numbers: back to normal"]
