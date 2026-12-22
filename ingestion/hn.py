import time

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE_URL = "https://hn.algolia.com/api/v1/search_by_date"
HITS_PER_PAGE = 50
# Network problems that usually go away if we wait a bit and try again
TRANSIENT_ERRORS = (requests.exceptions.ConnectionError, requests.exceptions.Timeout)

def _build_session():
    """A session that retries on network errors and on temporary server errors."""
    retry = Retry(
        total=4,
        backoff_factor=2,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
    )
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session

def _get_json(session, params, attempts=4, base_delay=2):
    """Call the API and return the JSON. Retry on network hiccups, waiting longer each time."""
    for attempt in range(1, attempts + 1):
        try:
            response = session.get(BASE_URL, params=params, timeout=(10, 60))
            response.raise_for_status()
            return response.json()
        except TRANSIENT_ERRORS as error:
            if attempt == attempts:
                raise  # still failing after several tries: a real problem, stop loudly
            delay = base_delay * 2 ** (attempt - 1)  # 2s, 4s, 8s...
            print(f"      attempt {attempt}/{attempts} failed ({type(error).__name__}), retrying in {delay}s")
            time.sleep(delay)

def fetch_window(session, start_ts, end_ts, max_pages=20):
    """Fetch every story created in ]start_ts, end_ts], page after page, until an empty page."""
    stories = []
    for page in range(max_pages):
        data = _get_json(
            session,
            {
                "tags": "story",
                "hitsPerPage": HITS_PER_PAGE,
                "page": page,
                "numericFilters": f"created_at_i>{start_ts},created_at_i<={end_ts}",
            },
        )
        hits = data["hits"]
        if not hits:
            return stories
        stories.extend(hits)
    # We never saw an empty page: this window may be truncated. Better to fail loudly.
    raise RuntimeError(f"Window {start_ts}-{end_ts} still had data after {max_pages} pages")


def fetch_stories(since_ts, until_ts=None, window_hours=1):
    """Fetch all stories between since_ts and until_ts, one small time window at a time."""
    if until_ts is None:
        until_ts = int(time.time())
    session = _build_session()
    stories_by_id = {}
    start = since_ts
    while start < until_ts:
        end = min(start + window_hours * 3600, until_ts)
        for story in fetch_window(session, start, end):
            stories_by_id[story["objectID"]] = story  # same id twice = kept once
        start = end
    return list(stories_by_id.values())
