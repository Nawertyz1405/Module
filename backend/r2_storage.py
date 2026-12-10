"""Optional private S3-compatible result storage for multi-instance experiments.

Object names are unguessable capability URLs, just as with FileImageStore.
Access expires at ttl_seconds; configure a bucket lifecycle for physical deletion.
No source photos or shared source-image cache are stored here.
"""
import os
import secrets
import time

from backend.storage import MIME_EXT, SAFE_NAME, image_type


class R2ImageStore:
    def __init__(self, bucket, endpoint, *, ttl_seconds=900, now=time.time, client=None):
        if not bucket or not endpoint.startswith("https://"):
            raise ValueError("Private R2 bucket and HTTPS endpoint required")
        if client is None:
            import boto3
            from botocore.config import Config
            client = boto3.client("s3", endpoint_url=endpoint, region_name="auto",
                                  config=Config(connect_timeout=3, read_timeout=5,
                                                retries={"total_max_attempts": 2},
                                                signature_version="s3v4"))
        self.client = client
        self.bucket = bucket
        self.ttl_seconds = ttl_seconds
        self.now = now

    @classmethod
    def from_env(cls, ttl_seconds):
        return cls(os.environ["R2_BUCKET"], os.environ["R2_ENDPOINT"],
                   ttl_seconds=ttl_seconds)

    def save(self, data, mime):
        if mime not in MIME_EXT or image_type(data) != mime:
            raise ValueError("Unsupported generated image")
        name = f"{secrets.token_hex(24)}.{MIME_EXT[mime]}"
        self.client.put_object(Bucket=self.bucket, Key="generated/" + name,
                               Body=data, ContentType=mime, CacheControl="no-store",
                               Metadata={"expires-at": str(int(self.now() + self.ttl_seconds))})
        return name

    def read(self, filename):
        if not SAFE_NAME.fullmatch(filename):
            return None
        try:
            obj = self.client.get_object(Bucket=self.bucket, Key="generated/" + filename)
        except Exception as exc:
            code = getattr(exc, "response", {}).get("Error", {}).get("Code")
            if code in ("NoSuchKey", "404", "NotFound"):
                return None
            raise
        body = obj["Body"]
        try:
            if int(obj.get("Metadata", {}).get("expires-at", "0")) <= self.now():
                return None
            if obj.get("ContentLength", 0) > 10 * 1024 * 1024:
                return None
            data = body.read(10 * 1024 * 1024 + 1)
            mime = image_type(data)
            if len(data) > 10 * 1024 * 1024 or not mime or MIME_EXT[mime] != filename.rsplit(".", 1)[1]:
                return None
            return data, mime
        finally:
            body.close()

    def cleanup(self):
        # Bucket lifecycle handles deletion; expired objects are never served.
        pass

    def close(self):
        self.client.close()
