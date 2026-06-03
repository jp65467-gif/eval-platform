"""
S3-compatible storage service for datasets, exports, and artifacts.
Uses MinIO locally, any S3-compatible service in production.
Falls back to local filesystem when S3 is unavailable.
"""
from __future__ import annotations

import io
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import boto3
from botocore.exceptions import ClientError, NoCredentialsError

from app.core.config import get_settings

logger = logging.getLogger(__name__)


# ── In-memory fallback for environments without S3 ──────────────────────────

_local_store: dict[str, bytes] = {}


class StorageService:
    """Unified interface for S3 / MinIO / local-filesystem storage."""

    def __init__(self) -> None:
        settings = get_settings()
        self._bucket = settings.s3_bucket
        self._use_s3 = False

        try:
            self._client = boto3.client(
                "s3",
                endpoint_url=settings.s3_endpoint_url,
                aws_access_key_id=settings.s3_access_key,
                aws_secret_access_key=settings.s3_secret_key,
                region_name=settings.s3_region,
                use_ssl=settings.s3_use_ssl,
            )
            self._client.head_bucket(Bucket=self._bucket)
            self._use_s3 = True
            logger.info(f"Storage: S3 available, bucket={self._bucket}")
        except NoCredentialsError:
            logger.warning("Storage: S3 credentials missing, using in-memory fallback")
            self._use_s3 = False
        except ClientError as e:
            err_code = e.response["Error"]["Code"] if hasattr(e, "response") else ""
            if err_code == "404" or err_code == "NoSuchBucket":
                try:
                    self._client.create_bucket(Bucket=self._bucket)
                    self._use_s3 = True
                    logger.info(f"Storage: created bucket {self._bucket}")
                except Exception:
                    logger.warning("Storage: cannot create bucket, using in-memory fallback")
                    self._use_s3 = False
            else:
                logger.warning(f"Storage: S3 error ({err_code}), using in-memory fallback")
                self._use_s3 = False

    def put(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        """Store data and return a locator key."""
        if self._use_s3:
            self._client.put_object(
                Bucket=self._bucket,
                Key=key,
                Body=data,
                ContentType=content_type,
            )
        else:
            _local_store[key] = data
        return key

    def put_file(self, prefix: str, file_data: bytes, filename: str) -> str:
        """Store an uploaded file under prefix/filename."""
        key = f"{prefix.rstrip('/')}/{filename}"
        return self.put(key, file_data)

    def put_dataset(self, dataset_id: str, version: int, data: bytes, source_format: str = "jsonl") -> str:
        """Store a dataset version blob."""
        ext = {"jsonl": "jsonl", "csv": "csv", "parquet": "parquet"}.get(source_format, "bin")
        key = f"datasets/{dataset_id}/v{version}.{ext}"
        return self.put(key, data)

    def put_export(self, run_id: str, format_type: str, data: bytes) -> str:
        """Store an export file."""
        now = datetime.now(timezone.utc)
        ts = now.strftime("%Y%m%d_%H%M%S")
        ext = {"csv": "csv", "jsonl": "jsonl", "pdf": "pdf"}.get(format_type, "bin")
        key = f"exports/{run_id}/{ts}.{ext}"
        return self.put(key, data, content_type=f"application/{format_type}" if format_type != "pdf" else "application/pdf")

    def get(self, key: str) -> bytes | None:
        """Retrieve stored data by key."""
        if self._use_s3:
            try:
                resp = self._client.get_object(Bucket=self._bucket, Key=key)
                return resp["Body"].read()
            except ClientError:
                return None
        return _local_store.get(key)

    def get_presigned_url(self, key: str, expires_in: int = 3600) -> str | None:
        """Generate a temporary download URL (S3 only)."""
        if self._use_s3:
            return self._client.generate_presigned_url(
                "get_object",
                Params={"Bucket": self._bucket, "Key": key},
                ExpiresIn=expires_in,
            )
        return None

    def delete(self, key: str) -> bool:
        """Delete an object."""
        if self._use_s3:
            try:
                self._client.delete_object(Bucket=self._bucket, Key=key)
                return True
            except ClientError:
                return False
        return _local_store.pop(key, None) is not None

    def list_keys(self, prefix: str) -> list[str]:
        """List all keys under a prefix."""
        if self._use_s3:
            resp = self._client.list_objects_v2(Bucket=self._bucket, Prefix=prefix)
            return [o["Key"] for o in resp.get("Contents", [])]
        return [k for k in _local_store if k.startswith(prefix)]
