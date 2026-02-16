"""
Unit tests for R2 storage health check and client.
TDD: Write FIRST, verify FAIL before implementation.
"""
import pytest
from unittest.mock import MagicMock, patch, call

from botocore.config import Config
from botocore.exceptions import ClientError


class TestCheckStorageHealth:
    """Test check_storage_health function."""

    def test_returns_healthy_when_r2_reachable(self):
        """Healthy R2 returns status=healthy with latency_ms."""
        mock_client = MagicMock()
        mock_client.head_bucket = MagicMock(return_value={})

        with patch("src.storage.get_storage_client", return_value=mock_client):
            from src.storage import check_storage_health
            result = check_storage_health()

        assert result["status"] == "healthy"
        assert "latency_ms" in result
        assert isinstance(result["latency_ms"], float)

    def test_returns_unhealthy_when_r2_unreachable(self):
        """Unreachable R2 returns status=unhealthy with message."""
        mock_client = MagicMock()
        mock_client.head_bucket = MagicMock(
            side_effect=ClientError(
                {"Error": {"Code": "403", "Message": "Forbidden"}},
                "HeadBucket",
            )
        )

        with patch("src.storage.get_storage_client", return_value=mock_client):
            from src.storage import check_storage_health
            result = check_storage_health()

        assert result["status"] == "unhealthy"
        assert "message" in result

    def test_handles_missing_bucket_gracefully(self):
        """Missing bucket returns unhealthy without crashing."""
        mock_client = MagicMock()
        mock_client.head_bucket = MagicMock(
            side_effect=ClientError(
                {"Error": {"Code": "404", "Message": "Not Found"}},
                "HeadBucket",
            )
        )

        with patch("src.storage.get_storage_client", return_value=mock_client):
            from src.storage import check_storage_health
            result = check_storage_health()

        assert result["status"] == "unhealthy"
        assert "message" in result


class TestCreateR2Client:
    """Test R2 client creation."""

    def test_creates_client_with_correct_endpoint(self):
        """Client uses correct R2 endpoint URL format."""
        with patch("src.storage.boto3") as mock_boto3:
            # Reset singleton
            import src.storage
            src.storage._storage_client = None

            from src.storage import create_r2_client
            create_r2_client()

            mock_boto3.client.assert_called_once()
            call_kwargs = mock_boto3.client.call_args
            endpoint = call_kwargs.kwargs.get("endpoint_url", "")
            assert "r2.cloudflarestorage.com" in endpoint

    def test_client_uses_s3v4_signature(self):
        """Client configured with s3v4 signature version."""
        with patch("src.storage.boto3") as mock_boto3:
            import src.storage
            src.storage._storage_client = None

            from src.storage import create_r2_client
            create_r2_client()

            call_kwargs = mock_boto3.client.call_args
            config = call_kwargs.kwargs.get("config")
            assert config is not None
            assert config.signature_version == "s3v4"

    def test_client_has_retry_config(self):
        """Client has retry configuration with max_attempts=3."""
        with patch("src.storage.boto3") as mock_boto3:
            import src.storage
            src.storage._storage_client = None

            from src.storage import create_r2_client
            create_r2_client()

            call_kwargs = mock_boto3.client.call_args
            config = call_kwargs.kwargs.get("config")
            assert config is not None
            assert config.retries["max_attempts"] == 3
