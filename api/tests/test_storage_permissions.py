"""O que cada credencial pode no storage. Exige servidor que aplique políticas: roda no CI, com VersityGW.

O moto aceita tudo; localmente, sem VersityGW, tire só este arquivo: --ignore=api/tests/test_storage_permissions.py
"""

import urllib.error
import urllib.request

import pytest
from botocore.exceptions import ClientError

from lupa.bootstrap_storage import bootstrap_storage

from .conftest import A

KEY = f"{A}/{'f' * 32}"
OPERATIONS = {
    "ler": lambda c, bucket: c.get_object(Bucket=bucket, Key=KEY),
    "metadados": lambda c, bucket: c.head_object(Bucket=bucket, Key=KEY),
    "listar": lambda c, bucket: c.list_objects_v2(Bucket=bucket),
    "gravar": lambda c, bucket: c.put_object(Bucket=bucket, Key=KEY, Body=b"y"),
    "apagar": lambda c, bucket: c.delete_object(Bucket=bucket, Key=KEY),
    "politica": lambda c, bucket: c.delete_bucket_policy(Bucket=bucket),
}
ALLOWED = {
    ("api", "raw"): {"gravar"},
    ("api", "redacted"): {"ler", "metadados"},
    ("sanitizer", "raw"): {"ler", "metadados"},
    ("sanitizer", "redacted"): {"gravar"},
    ("detector", "raw"): set(),
    ("detector", "redacted"): {"ler", "metadados"},
    ("janitor", "raw"): {"listar", "apagar"},
    ("janitor", "redacted"): set(),
}


@pytest.fixture(autouse=True)
def objects(storage):
    for bucket in (storage.admin.raw, storage.admin.redacted):
        storage.admin.client.put_object(Bucket=bucket, Key=KEY, Body=b"x")


def refused(call) -> bool:
    try:
        call()
    except ClientError as exc:
        assert exc.response["ResponseMetadata"]["HTTPStatusCode"] == 403, exc
        return True
    return False


@pytest.mark.parametrize(("role", "bucket"), list(ALLOWED), ids="-".join)
def test_sto_01_02_11_each_role_does_only_its_part(storage, role, bucket):
    client, name = getattr(storage, role).client, getattr(storage.admin, bucket)
    done = {op for op, call in OPERATIONS.items() if not refused(lambda call=call: call(client, name))}
    assert done == ALLOWED[role, bucket]


@pytest.mark.parametrize("role", ["api", "detector", "janitor"])
def test_sto_01_02_11_original_does_not_leave_the_quarantine(storage, role):
    """Copiar para onde se lê, ou assinar um endereço, não contorna a política."""
    client, source = getattr(storage, role).client, {"Bucket": storage.admin.raw, "Key": KEY}
    for target in (storage.admin.raw, storage.admin.redacted):
        assert refused(lambda target=target: client.copy_object(Bucket=target, Key=f"{A}/copia", CopySource=source))
    assert status(client.generate_presigned_url("get_object", Params=source)) == 403


def status(url: str) -> int:
    try:
        with urllib.request.urlopen(url, timeout=10) as response:
            return response.status
    except urllib.error.HTTPError as exc:
        return exc.code


def test_sto_04_anonymous_access_is_refused(storage):
    for bucket in (storage.admin.raw, storage.admin.redacted):
        for path in ("", "?list-type=2", f"/{KEY}"):
            assert status(f"{storage.endpoint}/{bucket}{path}") == 403, path


def test_preparation_can_be_repeated_and_restores_the_policy(storage):
    public = """{"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Principal": "*",
      "Action": "s3:GetObject", "Resource": "arn:aws:s3:::%s/*"}]}"""
    raw, url = storage.admin.raw, f"{storage.endpoint}/{storage.admin.raw}/{KEY}"
    storage.admin.client.put_bucket_policy(Bucket=raw, Policy=public % raw)
    assert status(url) == 200  # a prova de que o teste anônimo enxergaria um vazamento
    bootstrap_storage(storage.admin)
    assert status(url) == 403
