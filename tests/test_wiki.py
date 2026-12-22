import datetime as dt

import duckdb
import pandera.pandas as pa
import pytest

from ingestion import wiki
from ingestion.load import load_wiki


class FakeResponse:
    def __init__(self, status_code, payload=None):
        self.status_code = status_code
        self._payload = payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, response):
        self.response = response
        self.urls = []

    def get(self, url, timeout):
        self.urls.append(url)
        return self.response


def test_fetch_pageviews_keeps_article_day_and_views():
    payload = {"items": [
        {"article": "Rust_(programming_language)", "timestamp": "2026121800", "views": 4210},
    ]}
    session = FakeSession(FakeResponse(200, payload))

    rows = wiki.fetch_pageviews(session, "Rust_(programming_language)", dt.date(2026, 12, 18), dt.date(2026, 12, 18))

    assert rows == [{"article": "Rust_(programming_language)", "day": "20261218", "views": 4210}]
    assert "Rust_%28programming_language%29/daily/20261218/20261218" in session.urls[0]


def test_unknown_article_fails_loudly():
    session = FakeSession(FakeResponse(404))

    with pytest.raises(RuntimeError, match="check its exact title"):
        wiki.fetch_pageviews(session, "Rustt", dt.date(2026, 12, 1), dt.date(2026, 12, 2))


def test_load_wiki_is_idempotent(tmp_path):
    db = str(tmp_path / "test.duckdb")
    rows = [{"article": "Linux", "day": "20261218", "views": 100}]

    load_wiki(rows, db)
    total = load_wiki([{"article": "Linux", "day": "20261218", "views": 120}], db)

    assert total == 1
    con = duckdb.connect(db)
    assert con.execute("select views from raw.wiki_pageviews").fetchone()[0] == 120


def test_negative_views_are_blocked_before_loading(tmp_path):
    with pytest.raises(pa.errors.SchemaErrors):
        load_wiki([{"article": "Linux", "day": "20261218", "views": -3}], str(tmp_path / "t.duckdb"))


def test_duplicate_article_day_is_blocked(tmp_path):
    rows = [{"article": "Linux", "day": "20261218", "views": 1}] * 2

    with pytest.raises(pa.errors.SchemaErrors):
        load_wiki(rows, str(tmp_path / "t.duckdb"))
