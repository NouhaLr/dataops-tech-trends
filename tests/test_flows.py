"""The flows, without internet: the two APIs are replaced by small fake answers."""
import json

import duckdb
import pytest
from prefect.testing.utilities import prefect_test_harness

import flows.pipeline as pipeline


@pytest.fixture(scope="module", autouse=True)
def prefect_sandbox():
    with prefect_test_harness():   # a temporary Prefect database, thrown away after the tests
        yield


@pytest.fixture
def fake_world(tmp_path, monkeypatch):
    monkeypatch.setenv("WAREHOUSE_PATH", str(tmp_path / "warehouse.duckdb"))
    monkeypatch.setenv("PUBLISHED_PATH", str(tmp_path / "published.duckdb"))
    monkeypatch.setenv("LANDING_DIR", str(tmp_path / "landing"))
    monkeypatch.delenv("WAREHOUSE_BUCKET", raising=False)
    with open("tests/fixtures/hn_sample.json", encoding="utf-8") as f:
        stories = json.load(f)
    with open("tests/fixtures/wiki_sample.json", encoding="utf-8") as f:
        pageviews = json.load(f)
    monkeypatch.setattr(pipeline, "fetch_stories", lambda since_ts: stories)
    monkeypatch.setattr(pipeline, "tracked_articles", lambda: ["only-one-call"])
    monkeypatch.setattr(pipeline, "fetch_pageviews", lambda session, article, start, end: pageviews)
    monkeypatch.setattr(pipeline.time, "sleep", lambda seconds: None)
    return tmp_path


def test_green_run_is_published_and_recorded(fake_world, monkeypatch):
    monkeypatch.setattr(pipeline.run_dbt, "fn", lambda *args: None)   # dbt itself is tested by the CI
    pipeline.daily_pipeline()

    con = duckdb.connect(str(fake_world / "published.duckdb"), read_only=True)
    assert con.execute("select status from ops.pipeline_runs").fetchall() == [("success",)]
    assert con.execute("select count(*) from raw.hn_stories").fetchone()[0] > 0
    con.close()


def test_red_dbt_publishes_nothing(fake_world, monkeypatch):
    def broken_dbt(*args):
        raise RuntimeError("dbt build failed")

    monkeypatch.setattr(pipeline.run_dbt, "fn", broken_dbt)
    monkeypatch.setattr(pipeline.run_dbt, "retries", 0)
    with pytest.raises(RuntimeError):
        pipeline.daily_pipeline()

    assert not (fake_world / "published.duckdb").exists()   # the users never see this version
    con = duckdb.connect(str(fake_world / "warehouse.duckdb"), read_only=True)
    assert con.execute("select status from ops.pipeline_runs").fetchall() == [("failed",)]
    con.close()


def test_running_twice_creates_no_duplicates(fake_world, monkeypatch):
    monkeypatch.setattr(pipeline.run_dbt, "fn", lambda *args: None)
    pipeline.daily_pipeline()
    pipeline.daily_pipeline()

    con = duckdb.connect(str(fake_world / "published.duckdb"), read_only=True)
    n_rows, n_ids = con.execute("select count(*), count(distinct story_id) from raw.hn_stories").fetchone()
    con.close()
    assert n_rows == n_ids
