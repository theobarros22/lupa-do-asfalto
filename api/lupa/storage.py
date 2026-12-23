"""Objetos privados em storage compatível com S3. Quem pode o quê: ver bootstrap_storage."""

import base64
import hashlib
from collections.abc import Iterator
from datetime import datetime
from email.utils import parsedate_to_datetime
from functools import lru_cache

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from .settings import StorageSettings, get_settings

READY_KEY = "_pronto"  # gravado pelo preparo no bucket tratado; não é imagem


class StorageError(Exception):
    """Falha recuperável do storage. Sem mensagem: a do provedor traz bucket e chave."""


def connect(endpoint: str, region: str, access_key: str, secret_key: str):
    return boto3.session.Session().client(
        "s3",
        endpoint_url=endpoint,
        region_name=region,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        config=Config(
            connect_timeout=2,
            read_timeout=10,
            retries={"total_max_attempts": 1},  # quem repete é o aparelho, com espera
            s3={"addressing_style": "path"},
            signature_version="s3v4",
            # Só o que é comum aos provedores; o digest do original é enviado de forma explícita.
            request_checksum_calculation="when_required",
            response_checksum_validation="when_required",
        ),
    )


class Storage:
    def __init__(self, s: StorageSettings):
        self.client = connect(
            s.storage_endpoint, s.storage_region, s.storage_access_key, s.storage_secret_key.get_secret_value()
        )
        self.raw, self.redacted = s.storage_raw_bucket, s.storage_redacted_bucket

    def _call(self, operation: str, **params) -> dict:
        try:
            return getattr(self.client, operation)(**params)
        except (BotoCoreError, ClientError) as exc:
            raise StorageError(type(exc).__name__) from None

    def check(self) -> None:
        """Prova rede, credencial e preparo sem tocar na quarentena."""
        self._call("head_object", Bucket=self.redacted, Key=READY_KEY)

    def put_raw(self, key: str, jpeg: bytes) -> None:
        digest = base64.b64encode(hashlib.sha256(jpeg).digest()).decode()
        self._call("put_object", Bucket=self.raw, Key=key, Body=jpeg, ContentType="image/jpeg", ChecksumSHA256=digest)

    def list_raw(self) -> Iterator[tuple[datetime, list[tuple[str, datetime]]]]:
        """Páginas com (hora do storage, [(chave, gravado em)]): os dois instantes são do mesmo relógio."""
        token = {}
        while True:
            page = self._call("list_objects_v2", Bucket=self.raw, **token)
            now = parsedate_to_datetime(page["ResponseMetadata"]["HTTPHeaders"]["date"])
            yield now, [(o["Key"], o["LastModified"]) for o in page.get("Contents", [])]
            if not page.get("IsTruncated"):
                return
            token = {"ContinuationToken": page["NextContinuationToken"]}

    def delete_raw(self, key: str) -> None:
        self._call("delete_object", Bucket=self.raw, Key=key)


@lru_cache
def get_storage() -> Storage:
    return Storage(get_settings())
