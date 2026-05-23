import os
import shutil
import logging
from typing import Optional, BinaryIO
from pathlib import Path
from app.config import get_settings

logger = logging.getLogger(__name__)

class StorageService:
    def __init__(self):
        self.settings = get_settings()
        self.storage_type = self.settings.storage_type
        
        # Initialize local storage
        self.local_path = Path(self.settings.local_storage_path)
        self.local_path.mkdir(exist_ok=True, parents=True)
        
        # Initialize S3 if needed
        self.s3_client = None
        if self.storage_type == "s3":
            self._initialize_s3_client()

    def _initialize_s3_client(self):
        """Initialize S3 client with credentials from settings"""
        try:
            import boto3
            from botocore.exceptions import ClientError, NoCredentialsError
            
            if not all([
                self.settings.aws_access_key_id,
                self.settings.aws_secret_access_key,
                self.settings.s3_bucket_name
            ]):
                logger.warning("S3 credentials not fully configured. Falling back to local storage.")
                self.storage_type = "local"
                return
            
            self.s3_client = boto3.client(
                's3',
                aws_access_key_id=self.settings.aws_access_key_id,
                aws_secret_access_key=self.settings.aws_secret_access_key,
                region_name=self.settings.aws_region
            )
            
            # Test connection
            self.s3_client.head_bucket(Bucket=self.settings.s3_bucket_name)
            logger.info(f"Successfully connected to S3 bucket: {self.settings.s3_bucket_name}")
            
        except Exception as e:
            logger.error(f"Error initializing S3: {e}. Falling back to local storage.")
            self.storage_type = "local"
            self.s3_client = None

    def is_available(self) -> bool:
        """Check if storage service is available"""
        if self.storage_type == "s3":
            return self.s3_client is not None
        return True

    def upload_file(self, file_obj: BinaryIO, key: str, content_type: str = None) -> bool:
        """Upload a file to storage"""
        if self.storage_type == "s3" and self.s3_client:
            try:
                from botocore.exceptions import ClientError
                extra_args = {}
                if content_type:
                    extra_args['ContentType'] = content_type
                
                self.s3_client.upload_fileobj(
                    file_obj,
                    self.settings.s3_bucket_name,
                    key,
                    ExtraArgs=extra_args
                )
                logger.info(f"Successfully uploaded file to S3: {key}")
                return True
            except Exception as e:
                logger.error(f"Error uploading file to S3: {e}")
                return False
        else:
            # Local storage
            try:
                file_path = self.local_path / key
                # Create subdirectories if they don't exist
                file_path.parent.mkdir(exist_ok=True, parents=True)
                
                with open(file_path, "wb") as buffer:
                    shutil.copyfileobj(file_obj, buffer)
                
                logger.info(f"Successfully saved file locally: {file_path}")
                return True
            except Exception as e:
                logger.error(f"Error saving file locally: {e}")
                return False

    def download_file(self, key: str) -> Optional[bytes]:
        """Download a file from storage"""
        if self.storage_type == "s3" and self.s3_client:
            try:
                from botocore.exceptions import ClientError
                response = self.s3_client.get_object(
                    Bucket=self.settings.s3_bucket_name,
                    Key=key
                )
                return response['Body'].read()
            except Exception as e:
                logger.error(f"Error downloading file from S3: {e}")
                return None
        else:
            # Local storage
            try:
                file_path = self.local_path / key
                if not file_path.exists():
                    logger.error(f"Local file not found: {file_path}")
                    return None
                
                with open(file_path, "rb") as f:
                    return f.read()
            except Exception as e:
                logger.error(f"Error reading file locally: {e}")
                return None

    def delete_file(self, key: str) -> bool:
        """Delete a file from storage"""
        if self.storage_type == "s3" and self.s3_client:
            try:
                from botocore.exceptions import ClientError
                self.s3_client.delete_object(
                    Bucket=self.settings.s3_bucket_name,
                    Key=key
                )
                logger.info(f"Successfully deleted file from S3: {key}")
                return True
            except Exception as e:
                logger.error(f"Error deleting file from S3: {e}")
                return False
        else:
            # Local storage
            try:
                file_path = self.local_path / key
                if file_path.exists():
                    os.remove(file_path)
                    logger.info(f"Successfully deleted local file: {file_path}")
                    return True
                return False
            except Exception as e:
                logger.error(f"Error deleting file locally: {e}")
                return False

    def file_exists(self, key: str) -> bool:
        """Check if a file exists in storage"""
        if self.storage_type == "s3" and self.s3_client:
            try:
                from botocore.exceptions import ClientError
                self.s3_client.head_object(
                    Bucket=self.settings.s3_bucket_name,
                    Key=key
                )
                return True
            except Exception:
                return False
        else:
            # Local storage
            file_path = self.local_path / key
            return file_path.exists()

    def get_file_url(self, key: str, expiration: int = 3600) -> Optional[str]:
        """Generate a URL for the file"""
        if self.storage_type == "s3" and self.s3_client:
            try:
                from botocore.exceptions import ClientError
                url = self.s3_client.generate_presigned_url(
                    'get_object',
                    Params={'Bucket': self.settings.s3_bucket_name, 'Key': key},
                    ExpiresIn=expiration
                )
                return url
            except Exception as e:
                logger.error(f"Error generating S3 URL: {e}")
                return None
        else:
            # Local storage - return local API endpoint and prefix with /uploads/
            # Assuming FastAPI mounts UPLOAD_DIR as /uploads
            # key might be like 'documents/uuid_filename.pdf'
            return f"{self.settings.base_url}/uploads/{key}"

# Global storage service instance
storage_service = StorageService()
