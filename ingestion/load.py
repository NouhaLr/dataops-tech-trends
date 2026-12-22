import duckdb
import pandas as pd

from ingestion.schema import hn_batch_schema, wiki_batch_schema

COLUMNS = ["objectID", "title", "url", "author", "points", "num_comments", "created_at_i"]


def load_raw(stories, db_path="warehouse.duckdb"):
    """Load stories into raw.hn_stories. Re-running never creates duplicates."""
    batch = pd.DataFrame(stories).reindex(columns=COLUMNS)
    batch = hn_batch_schema.validate(batch, lazy=True)  # stops here if the batch is bad
    con = duckdb.connect(db_path)
    con.execute("CREATE SCHEMA IF NOT EXISTS raw")
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS raw.hn_stories (
            story_id     VARCHAR PRIMARY KEY,
            title        VARCHAR,
            url          VARCHAR,
            author       VARCHAR,
            points       INTEGER,
            num_comments INTEGER,
            created_at   TIMESTAMP,
            _loaded_at   TIMESTAMP
        )
        """
    )
    con.register("batch", batch)
    con.execute(
        """
        INSERT OR REPLACE INTO raw.hn_stories
        SELECT
            objectID,
            title,
            url,
            author,
            points,
            num_comments,
            epoch_ms(CAST(created_at_i AS BIGINT) * 1000),
            current_timestamp
        FROM batch
        """
    )
    total = con.execute("SELECT count(*) FROM raw.hn_stories").fetchone()[0]
    con.close()
    return total


WIKI_COLUMNS = ["article", "day", "views"]


def load_wiki(rows, db_path="warehouse.duckdb"):
    """Load pageviews into raw.wiki_pageviews. Re-running never creates duplicates."""
    if not rows:
        raise ValueError("Empty Wikipedia batch: refusing to load nothing")
    batch = pd.DataFrame(rows).reindex(columns=WIKI_COLUMNS)
    batch = wiki_batch_schema.validate(batch, lazy=True)  # stops here if the batch is bad

    con = duckdb.connect(db_path)
    con.execute("CREATE SCHEMA IF NOT EXISTS raw")
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS raw.wiki_pageviews (
            article    VARCHAR,
            day        DATE,
            views      BIGINT,
            _loaded_at TIMESTAMP,
            PRIMARY KEY (article, day)
        )
        """
    )
    con.register("batch", batch)
    con.execute(
        """
        INSERT OR REPLACE INTO raw.wiki_pageviews
        SELECT article, strptime(day, '%Y%m%d')::DATE, views, current_timestamp
        FROM batch
        """
    )
    total = con.execute("SELECT count(*) FROM raw.wiki_pageviews").fetchone()[0]
    con.close()
    return total
