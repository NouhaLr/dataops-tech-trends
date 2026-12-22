"""Fetch daily Wikipedia pageviews from the Wikimedia Analytics API."""
import csv
from urllib.parse import quote

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

API_URL = (
    "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
    "en.wikipedia.org/all-access/user/{article}/daily/{start}/{end}"
)
# Wikimedia asks every client to say who it is: tool name/version (contact) library
USER_AGENT = "tech-trends-dataops/1.0 (https://github.com/NouhaLr/dataops-tech-trends) python-requests"
SEED_PATH = "seeds/tracked_topics.csv"


def build_session():
    """A session that identifies itself and retries on temporary errors."""
    retry = Retry(
        total=4,
        backoff_factor=2,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
    )
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


def tracked_articles(path=SEED_PATH):
    """The list of articles to watch: read from the dbt seed, the single source of truth."""
    with open(path, encoding="utf-8", newline="") as f:
        return [row["wikipedia_article"] for row in csv.DictReader(f)]


def fetch_pageviews(session, article, start, end):
    """Daily views of one article between two dates (both included)."""
    url = API_URL.format(
        article=quote(article, safe=""),
        start=start.strftime("%Y%m%d"),
        end=end.strftime("%Y%m%d"),
    )
    response = session.get(url, timeout=(10, 30))
    if response.status_code == 404:
        # Usually a typo or a redirect title: fail loudly instead of loading nothing.
        raise RuntimeError(f"No pageviews for '{article}': check its exact title in {SEED_PATH}")
    response.raise_for_status()
    return [
        {"article": article, "day": item["timestamp"][:8], "views": item["views"]}
        for item in response.json()["items"]
    ]
