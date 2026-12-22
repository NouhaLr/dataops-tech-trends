import duckdb
import pandera.pandas as pa
import pytest
import requests

from ingestion import hn
from ingestion.load import load_raw


def make_story(story_id, **overrides):
    """Build one fake HN story. Each test only gives the fields it wants to change."""
    story = {
        "objectID": story_id,
        "title": "Rust is fun",
        "url": "https://example.com",
        "author": "nouha",
        "points": 10,
        "num_comments": 2,
        "created_at_i": 1760000000,
    }
    return {**story, **overrides}


def test_loading_twice_creates_no_duplicates(tmp_path):
    db = str(tmp_path / "test.duckdb")
    stories = [make_story("1"), make_story("2")]
    load_raw(stories, db)
    total = load_raw(stories, db)
    assert total == 2


def test_reloading_updates_the_score_instead_of_duplicating(tmp_path):
    db = str(tmp_path / "test.duckdb")
    load_raw([make_story("1", points=10)], db)
    load_raw([make_story("1", points=99)], db)

    con = duckdb.connect(db, read_only=True)
    rows = con.execute("select story_id, points from raw.hn_stories").fetchall()
    con.close()
    assert rows == [("1", 99)]


def test_missing_field_does_not_crash(tmp_path):
    db = str(tmp_path / "test.duckdb")
    story = make_story("1")
    del story["url"]
    assert load_raw([story], db) == 1


class FakeResponse:
    def __init__(self, hits):
        self._hits = hits

    def raise_for_status(self):
        pass

    def json(self):
        return {"hits": self._hits}


class FakeSession:
    """Pretends to be the API: gives the pages one by one, then empty pages."""

    def __init__(self, pages):
        self.pages = pages
        self.calls = 0

    def get(self, *args, **kwargs):
        hits = self.pages[self.calls] if self.calls < len(self.pages) else []
        self.calls += 1
        return FakeResponse(hits)


def test_fetch_window_stops_on_empty_page():
    session = FakeSession([[{"objectID": "1"}], [{"objectID": "2"}], []])

    stories = hn.fetch_window(session, 0, 3600)

    assert len(stories) == 2
    assert session.calls == 3


def test_fetch_window_fails_loudly_when_truncated():
    session = FakeSession([[{"objectID": str(i)}] for i in range(5)])

    with pytest.raises(RuntimeError):
        hn.fetch_window(session, 0, 3600, max_pages=3)


def test_fetch_stories_cuts_time_into_hourly_windows(monkeypatch):
    windows = []

    def fake_fetch_window(session, start_ts, end_ts):
        windows.append((start_ts, end_ts))
        return [{"objectID": "same-story"}]

    monkeypatch.setattr(hn, "_build_session", lambda: None)
    monkeypatch.setattr(hn, "fetch_window", fake_fetch_window)

    stories = hn.fetch_stories(0, until_ts=3 * 3600)

    assert windows == [(0, 3600), (3600, 7200), (7200, 10800)]
    assert len(stories) == 1


class FlakySession:
    """Pretends to be an API that times out a few times, then answers."""

    def __init__(self, failures):
        self.failures = failures
        self.calls = 0

    def get(self, *args, **kwargs):
        self.calls += 1
        if self.calls <= self.failures:
            raise requests.exceptions.ConnectionError("Read timed out.")
        return FakeResponse([])


def test_network_hiccup_is_retried(monkeypatch):
    monkeypatch.setattr(hn.time, "sleep", lambda seconds: None)
    session = FlakySession(failures=2)

    stories = hn.fetch_window(session, 0, 3600)

    assert stories == []
    assert session.calls == 3


def test_gives_up_after_too_many_failures(monkeypatch):
    monkeypatch.setattr(hn.time, "sleep", lambda seconds: None)

    with pytest.raises(requests.exceptions.ConnectionError):
        hn.fetch_window(FlakySession(failures=10), 0, 3600)

def test_negative_points_are_blocked_before_loading(tmp_path):
    db = str(tmp_path / "test.duckdb")

    with pytest.raises(pa.errors.SchemaErrors):
        load_raw([make_story("1", points=-5)], db)
