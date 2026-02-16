"""
Unit tests for ContentService.
TDD: Tests for content retrieval from R2.
"""
import pytest
from unittest.mock import MagicMock, patch
from botocore.exceptions import ClientError

from src.services.content_service import (
    ContentService,
    ContentNotFoundError,
    StorageUnavailableError,
)


class TestContentServiceGetContent:
    """Unit tests for ContentService.get_content method (US3)."""

    def test_get_content_returns_raw_bytes(self):
        """get_content returns raw bytes from R2 without modification."""
        service = ContentService()
        mock_client = MagicMock()
        service._client = mock_client

        mock_settings = MagicMock()
        mock_settings.r2_bucket_name = "test-bucket"
        service._settings = mock_settings

        expected_content = b"# Hello World\n\nThis is markdown content."
        mock_response = {"Body": MagicMock(read=MagicMock(return_value=expected_content))}
        mock_client.get_object.return_value = mock_response

        result = service.get_content("courses/python/chapters/1.md")

        assert result == expected_content
        mock_client.get_object.assert_called_once_with(
            Bucket="test-bucket",
            Key="courses/python/chapters/1.md",
        )

    def test_get_content_raises_not_found_for_no_such_key(self):
        """get_content raises ContentNotFoundError for NoSuchKey."""
        service = ContentService()
        mock_client = MagicMock()
        service._client = mock_client

        mock_settings = MagicMock()
        mock_settings.r2_bucket_name = "test-bucket"
        service._settings = mock_settings

        error_response = {"Error": {"Code": "NoSuchKey"}}
        mock_client.get_object.side_effect = ClientError(error_response, "GetObject")

        with pytest.raises(ContentNotFoundError):
            service.get_content("nonexistent/path.md")

    def test_get_content_raises_unavailable_for_503(self):
        """get_content raises StorageUnavailableError for 503."""
        service = ContentService()
        mock_client = MagicMock()
        service._client = mock_client

        mock_settings = MagicMock()
        mock_settings.r2_bucket_name = "test-bucket"
        service._settings = mock_settings

        error_response = {"Error": {"Code": "503"}}
        mock_client.get_object.side_effect = ClientError(error_response, "GetObject")

        with pytest.raises(StorageUnavailableError):
            service.get_content("courses/python/chapters/1.md")

    def test_get_content_preserves_binary_exactly(self):
        """get_content preserves binary content exactly as stored."""
        service = ContentService()
        mock_client = MagicMock()
        service._client = mock_client

        mock_settings = MagicMock()
        mock_settings.r2_bucket_name = "test-bucket"
        service._settings = mock_settings

        # Content with special characters and unicode
        expected_content = "# Python 🐍\n\ndef hello():\n    print('Hello!')\n".encode("utf-8")
        mock_response = {"Body": MagicMock(read=MagicMock(return_value=expected_content))}
        mock_client.get_object.return_value = mock_response

        result = service.get_content("test.md")

        assert result == expected_content
        assert b"\xf0\x9f\x90\x8d" in result  # Snake emoji in UTF-8


class TestContentServiceGetContentSize:
    """Unit tests for ContentService.get_content_size method."""

    def test_get_content_size_returns_content_length(self):
        """get_content_size returns ContentLength from HEAD response."""
        service = ContentService()
        mock_client = MagicMock()
        service._client = mock_client

        mock_settings = MagicMock()
        mock_settings.r2_bucket_name = "test-bucket"
        service._settings = mock_settings

        mock_client.head_object.return_value = {"ContentLength": 1024}

        result = service.get_content_size("test.md")

        assert result == 1024

    def test_get_content_size_raises_not_found(self):
        """get_content_size raises ContentNotFoundError for missing file."""
        service = ContentService()
        mock_client = MagicMock()
        service._client = mock_client

        mock_settings = MagicMock()
        mock_settings.r2_bucket_name = "test-bucket"
        service._settings = mock_settings

        error_response = {"Error": {"Code": "404"}}
        mock_client.head_object.side_effect = ClientError(error_response, "HeadObject")

        with pytest.raises(ContentNotFoundError):
            service.get_content_size("nonexistent.md")


class TestContentServiceShouldStream:
    """Unit tests for ContentService.should_stream method."""

    def test_should_stream_false_for_small_content(self):
        """should_stream returns False for content under threshold."""
        service = ContentService()
        mock_client = MagicMock()
        service._client = mock_client

        mock_settings = MagicMock()
        mock_settings.r2_bucket_name = "test-bucket"
        mock_settings.content_streaming_threshold_bytes = 500 * 1024  # 500KB
        service._settings = mock_settings

        mock_client.head_object.return_value = {"ContentLength": 100 * 1024}  # 100KB

        result = service.should_stream("small.md")

        assert result is False

    def test_should_stream_true_for_large_content(self):
        """should_stream returns True for content over threshold."""
        service = ContentService()
        mock_client = MagicMock()
        service._client = mock_client

        mock_settings = MagicMock()
        mock_settings.r2_bucket_name = "test-bucket"
        mock_settings.content_streaming_threshold_bytes = 500 * 1024  # 500KB
        service._settings = mock_settings

        mock_client.head_object.return_value = {"ContentLength": 1000 * 1024}  # 1MB

        result = service.should_stream("large.md")

        assert result is True
