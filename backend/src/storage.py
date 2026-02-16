"""
Cloudflare R2 storage client using boto3 S3-compatible SDK.
"""
import logging
import time

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

from src.config import get_settings

logger = logging.getLogger(__name__)

_storage_client = None


def create_r2_client():
    """Create a boto3 S3 client configured for Cloudflare R2."""
    settings = get_settings()
    return boto3.client(
        "s3",
        endpoint_url=f"https://{settings.r2_account_id}.r2.cloudflarestorage.com",
        aws_access_key_id=settings.r2_access_key_id,
        aws_secret_access_key=settings.r2_secret_access_key,
        config=Config(
            signature_version="s3v4",
            retries={"max_attempts": 3, "mode": "standard"},
        ),
    )


def get_storage_client():
    """Get or create singleton R2 storage client."""
    global _storage_client
    if _storage_client is None:
        _storage_client = create_r2_client()
    return _storage_client


def check_storage_health() -> dict:
    """
    Check R2 storage connectivity by performing HEAD on bucket.
    Returns dict with status, latency_ms, and optional message.
    """
    try:
        client = get_storage_client()
        settings = get_settings()
        start = time.monotonic()
        client.head_bucket(Bucket=settings.r2_bucket_name)
        latency_ms = (time.monotonic() - start) * 1000
        return {
            "status": "healthy",
            "latency_ms": round(latency_ms, 2),
        }
    except ClientError as e:
        logger.warning("Storage health check failed: %s", str(e))
        return {
            "status": "unhealthy",
            "message": str(e),
        }
    except Exception as e:
        logger.warning("Storage health check failed: %s", str(e))
        return {
            "status": "unhealthy",
            "message": str(e),
        }


def list_objects(prefix: str = "") -> list[dict]:
    """List objects in the R2 bucket with optional prefix filter."""
    try:
        client = get_storage_client()
        settings = get_settings()
        response = client.list_objects_v2(
            Bucket=settings.r2_bucket_name,
            Prefix=prefix,
        )
        return response.get("Contents", [])
    except ClientError as e:
        logger.error("Failed to list objects: %s", str(e))
        raise


def get_object(key: str) -> bytes:
    """Retrieve file content from R2 bucket."""
    try:
        client = get_storage_client()
        settings = get_settings()
        response = client.get_object(
            Bucket=settings.r2_bucket_name,
            Key=key,
        )
        return response["Body"].read()
    except ClientError as e:
        logger.error("Failed to get object '%s': %s", key, str(e))
        raise
