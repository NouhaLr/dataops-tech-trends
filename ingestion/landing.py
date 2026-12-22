"""Immutable landing zone: keep the raw API answers exactly as received, before any check or transformation."""
import datetime as dt
import gzip
import json
import os
from pathlib import Path


def save_landing(source, records, base_dir=None, now=None):
    """Write one run's records to {base}/source={source}/date={YYYY-MM-DD}/{source}_{time}.json.gz.

    A new file for every run: what was received is never overwritten.
    """
    base_dir = base_dir or os.environ.get("LANDING_DIR", "landing")
    now = now or dt.datetime.now(dt.timezone.utc)
    folder = Path(base_dir) / f"source={source}" / f"date={now:%Y-%m-%d}"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{source}_{now:%Y%m%dT%H%M%S%fZ}.json.gz"
    if path.exists():
        raise FileExistsError(f"{path} already exists: the landing zone is append-only")
    with gzip.open(path, "wt", encoding="utf-8") as f:
        json.dump(records, f)
    return path
