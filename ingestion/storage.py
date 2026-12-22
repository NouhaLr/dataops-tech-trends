"""Object storage: MinIO on your PC (docker compose), Amazon S3 in the cloud.

The same code talks to both: MinIO speaks the S3 language, only the address changes.
  S3_ENDPOINT_URL set   -> MinIO at that address (http://minio:9000 in docker compose)
  S3_ENDPOINT_URL empty -> the real Amazon S3
  WAREHOUSE_BUCKET empty -> no object storage at all: files stay on disk (your PC without Docker)
"""
import os
from pathlib import Path

import boto3
from botocore.exceptions import ClientError

WAREHOUSE_KEY = "warehouse.duckdb"   # the published warehouse, read by the online dashboard


def bucket():
    return os.environ.get("WAREHOUSE_BUCKET") or None


def _client():
    endpoint = os.environ.get("S3_ENDPOINT_URL") or None   # None = real AWS S3
    s3 = boto3.client("s3", endpoint_url=endpoint)
    if endpoint:
        _create_bucket_if_missing(s3)   # a brand-new MinIO is empty; never done on AWS
    return s3


def _create_bucket_if_missing(s3):
    try:
        s3.head_bucket(Bucket=bucket())
    except ClientError:
        s3.create_bucket(Bucket=bucket())


def upload(local_path, key):
    """Copy one file to the bucket. Returns the key, or None when there is no bucket."""
    if not bucket():
        return None
    _client().upload_file(str(local_path), bucket(), key)
    return key


def download_if_exists(key, local_path):
    """Copy one file from the bucket. Returns True if it was found."""
    if not bucket():
        return False
    try:
        _client().download_file(bucket(), key, str(local_path))
        return True
    except ClientError as error:
        if error.response["Error"]["Code"] in ("404", "NoSuchKey"):
            return False
        raise


def landing_key(path, base_dir=None):
    """landing/source=hn/date=.../hn_...json.gz : the same layout in the bucket as on disk."""
    base = Path(base_dir or os.environ.get("LANDING_DIR", "landing"))
    return "landing/" + Path(path).relative_to(base).as_posix()
