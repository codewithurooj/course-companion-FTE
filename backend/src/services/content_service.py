"""
ContentService — handles R2 content retrieval.
Phase 1: Content is served verbatim with no LLM processing.
"""
import logging
from typing import AsyncGenerator

from botocore.exceptions import ClientError

from src.config import get_settings
from src.storage import get_storage_client

logger = logging.getLogger(__name__)


class ContentServiceError(Exception):
    """Base exception for content service errors."""
    pass


class ContentNotFoundError(ContentServiceError):
    """Content not found in R2."""
    pass


class StorageUnavailableError(ContentServiceError):
    """R2 storage temporarily unavailable."""
    pass


class ContentService:
    """Service for retrieving content from Cloudflare R2."""

    def __init__(self):
        self._client = None
        self._settings = None

    @property
    def client(self):
        """Lazy-load the R2 client."""
        if self._client is None:
            self._client = get_storage_client()
        return self._client

    @property
    def settings(self):
        """Lazy-load settings."""
        if self._settings is None:
            self._settings = get_settings()
        return self._settings

    def get_content(self, content_path: str) -> bytes:
        """
        Retrieve content from R2 bucket.

        Args:
            content_path: The R2 object key (path) to retrieve.

        Returns:
            Raw bytes content exactly as stored.

        Raises:
            ContentNotFoundError: If the object doesn't exist.
            StorageUnavailableError: If R2 is temporarily unavailable.
        """
        try:
            response = self.client.get_object(
                Bucket=self.settings.r2_bucket_name,
                Key=content_path,
            )
            return response["Body"].read()
        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "")
            if error_code in ("NoSuchKey", "404"):
                logger.warning("Content not found: %s", content_path)
                raise ContentNotFoundError(f"Content not found: {content_path}")
            elif error_code in ("503", "ServiceUnavailable", "SlowDown"):
                logger.error("R2 storage unavailable: %s", str(e))
                raise StorageUnavailableError("Content storage temporarily unavailable")
            else:
                logger.error("Failed to get content '%s': %s", content_path, str(e))
                raise StorageUnavailableError(f"Storage error: {error_code}")
        except Exception as e:
            logger.error("Unexpected error getting content '%s': %s", content_path, str(e))
            raise StorageUnavailableError(f"Storage error: {str(e)}")

    def get_content_size(self, content_path: str) -> int:
        """
        Get content size using HEAD request.

        Args:
            content_path: The R2 object key (path).

        Returns:
            Size in bytes.

        Raises:
            ContentNotFoundError: If the object doesn't exist.
            StorageUnavailableError: If R2 is temporarily unavailable.
        """
        try:
            response = self.client.head_object(
                Bucket=self.settings.r2_bucket_name,
                Key=content_path,
            )
            return response.get("ContentLength", 0)
        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "")
            if error_code in ("NoSuchKey", "404"):
                raise ContentNotFoundError(f"Content not found: {content_path}")
            else:
                raise StorageUnavailableError(f"Storage error: {error_code}")

    def stream_content(self, content_path: str, chunk_size: int = 8192) -> AsyncGenerator[bytes, None]:
        """
        Stream content from R2 in chunks for large files.

        Args:
            content_path: The R2 object key (path).
            chunk_size: Size of each chunk in bytes.

        Yields:
            Content chunks as bytes.

        Raises:
            ContentNotFoundError: If the object doesn't exist.
            StorageUnavailableError: If R2 is temporarily unavailable.
        """
        try:
            response = self.client.get_object(
                Bucket=self.settings.r2_bucket_name,
                Key=content_path,
            )
            body = response["Body"]
            while True:
                chunk = body.read(chunk_size)
                if not chunk:
                    break
                yield chunk
        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "")
            if error_code in ("NoSuchKey", "404"):
                raise ContentNotFoundError(f"Content not found: {content_path}")
            else:
                raise StorageUnavailableError(f"Storage error: {error_code}")

    def should_stream(self, content_path: str) -> bool:
        """
        Determine if content should be streamed based on size.

        Args:
            content_path: The R2 object key (path).

        Returns:
            True if content exceeds streaming threshold.
        """
        try:
            size = self.get_content_size(content_path)
            return size > self.settings.content_streaming_threshold_bytes
        except ContentServiceError:
            # If we can't determine size, don't stream
            return False


# Singleton instance
_content_service: ContentService | None = None


def get_content_service() -> ContentService:
    """Get or create singleton ContentService instance."""
    global _content_service
    if _content_service is None:
        _content_service = ContentService()
    return _content_service
