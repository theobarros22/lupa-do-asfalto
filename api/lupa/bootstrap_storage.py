"""Preparação do storage, com a credencial administradora. Pode ser repetida.

Os quatro usuários precisam existir antes: a política cita o nome deles. Ver README.

    LUPA_STORAGE_ACCESS_KEY=<administrador> LUPA_STORAGE_SECRET_KEY=... python -m lupa.bootstrap_storage
"""

import json

from botocore.exceptions import ClientError

from .settings import StorageSettings
from .storage import READY_KEY, Storage

API, SANITIZER, DETECTOR, JANITOR = "lupa-api", "lupa-sanitizer", "lupa-detector", "lupa-janitor"


def policy(bucket: str, objects: dict[str, str], listers: tuple[str, ...] = ()) -> str:
    """Só concede; o que não está aqui é negado, inclusive acesso anônimo."""
    arn = f"arn:aws:s3:::{bucket}"
    rules = [(user, action, f"{arn}/*") for user, action in objects.items()]
    rules += [(user, "s3:ListBucket", arn) for user in listers]
    return json.dumps(
        {
            "Version": "2012-10-17",
            "Statement": [
                {"Effect": "Allow", "Principal": {"AWS": [user]}, "Action": [action], "Resource": [resource]}
                for user, action, resource in rules
            ],
        }
    )


def bootstrap_storage(storage: Storage) -> None:
    s3 = storage.client
    policies = {
        storage.raw: policy(
            storage.raw,
            {API: "s3:PutObject", SANITIZER: "s3:GetObject", JANITOR: "s3:DeleteObject"},
            listers=(JANITOR,),
        ),
        storage.redacted: policy(
            storage.redacted, {API: "s3:GetObject", SANITIZER: "s3:PutObject", DETECTOR: "s3:GetObject"}
        ),
    }
    for bucket, rules in policies.items():
        try:
            s3.create_bucket(Bucket=bucket)
        except ClientError as exc:
            if exc.response["Error"]["Code"] != "BucketAlreadyOwnedByYou":
                raise
        s3.put_bucket_policy(Bucket=bucket, Policy=rules)
    try:
        versioning = s3.get_bucket_versioning(Bucket=storage.raw).get("Status")
    except ClientError as exc:
        if exc.response["Error"]["Code"] != "VersioningNotConfigured":
            raise
        versioning = None
    if versioning:
        # Com versões, apagar o original só o esconderia, e o prazo de 24 h não seria cumprido.
        raise RuntimeError("A quarentena não pode ter versionamento.")
    s3.put_object(Bucket=storage.redacted, Key=READY_KEY, Body=b"")


def main() -> None:
    bootstrap_storage(Storage(StorageSettings()))
    print("Buckets e políticas prontos.")


if __name__ == "__main__":
    main()
