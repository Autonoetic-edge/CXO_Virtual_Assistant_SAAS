"""
Storage Service for S3/MinIO operations
"""
import boto3
from botocore.exceptions import ClientError
from botocore.config import Config
from app.core.config import settings
import logging
from typing import Optional
from io import BytesIO

logger = logging.getLogger(__name__)


class StorageService:
    """S3/MinIO storage service"""

    def __init__(self):
        self.client = boto3.client(
            's3',
            endpoint_url=settings.S3_ENDPOINT,
            aws_access_key_id=settings.S3_ACCESS_KEY,
            aws_secret_access_key=settings.S3_SECRET_KEY,
            region_name=settings.MINIO_REGION,
            config=Config(signature_version='s3v4')
        )
        self.bucket = settings.S3_BUCKET

    def upload_file(self, file_data: bytes, s3_key: str, content_type: Optional[str] = None) -> bool:
        """
        Upload file to S3/MinIO

        Args:
            file_data: File data as bytes
            s3_key: S3 object key (path)
            content_type: MIME type

        Returns:
            True if successful, False otherwise
        """
        try:
            extra_args = {}
            if content_type:
                extra_args['ContentType'] = content_type

            self.client.put_object(
                Bucket=self.bucket,
                Key=s3_key,
                Body=file_data,
                **extra_args
            )
            logger.info(f"Uploaded file to s3://{self.bucket}/{s3_key}")
            return True
        except ClientError as e:
            logger.error(f"Failed to upload file: {e}")
            return False

    def download_file(self, s3_key: str) -> Optional[bytes]:
        """
        Download file from S3/MinIO

        Args:
            s3_key: S3 object key

        Returns:
            File data as bytes, or None if failed
        """
        try:
            response = self.client.get_object(Bucket=self.bucket, Key=s3_key)
            return response['Body'].read()
        except ClientError as e:
            logger.error(f"Failed to download file: {e}")
            return None

    def delete_file(self, s3_key: str) -> bool:
        """
        Delete file from S3/MinIO

        Args:
            s3_key: S3 object key

        Returns:
            True if successful, False otherwise
        """
        try:
            self.client.delete_object(Bucket=self.bucket, Key=s3_key)
            logger.info(f"Deleted file from s3://{self.bucket}/{s3_key}")
            return True
        except ClientError as e:
            logger.error(f"Failed to delete file: {e}")
            return False

    def get_presigned_url(self, s3_key: str, expiration: int = 3600) -> Optional[str]:
        """
        Generate presigned URL for downloading

        Args:
            s3_key: S3 object key
            expiration: URL expiration in seconds (default 1 hour)

        Returns:
            Presigned URL or None if failed
        """
        try:
            url = self.client.generate_presigned_url(
                'get_object',
                Params={'Bucket': self.bucket, 'Key': s3_key},
                ExpiresIn=expiration
            )
            return url
        except ClientError as e:
            logger.error(f"Failed to generate presigned URL: {e}")
            return None

    def file_exists(self, s3_key: str) -> bool:
        """Check if file exists in S3/MinIO"""
        try:
            self.client.head_object(Bucket=self.bucket, Key=s3_key)
            return True
        except ClientError:
            return False


# Singleton instance
_storage_service = None


def get_storage_service() -> StorageService:
    """Get or create storage service singleton"""
    global _storage_service
    if _storage_service is None:
        _storage_service = StorageService()
    return _storage_service


def get_presigned_url(s3_key: str, expiration: int = 3600) -> Optional[str]:
    """Convenience function to get presigned URL"""
    service = get_storage_service()
    return service.get_presigned_url(s3_key, expiration)
