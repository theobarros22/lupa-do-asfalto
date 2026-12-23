"""O arquivo openapi.yaml é a fonte; aqui se prova que a API o cumpre."""

import copy
import hashlib
import json
from pathlib import Path

import pytest
import yaml
from fastapi.routing import APIRoute
from jsonschema import Draft202012Validator, FormatChecker
from openapi_spec_validator import validate
from pydantic import ValidationError

from lupa import schemas
from lupa.main import app

PROTOCOLS = Path(__file__).parents[2] / "docs/protocols"
SPEC = yaml.safe_load((PROTOCOLS / "openapi.yaml").read_text(encoding="utf-8"))
FIXTURES = json.loads((PROTOCOLS / "fixtures/capture-metadata.json").read_text(encoding="utf-8"))
METHODS = {"get", "post", "put", "patch", "delete"}
OPERATIONS = {(m.upper(), p): op for p, item in SPEC["paths"].items() for m, op in item.items() if m in METHODS}


def validator(name: str) -> Draft202012Validator:
    root = {"$ref": f"#/components/schemas/{name}", "components": SPEC["components"]}
    return Draft202012Validator(root, format_checker=FormatChecker())


def accepts(name: str, payload) -> tuple[bool, bool]:
    """(contrato aceita, API aceita)"""
    try:
        getattr(schemas, name).model_validate(payload)
        api = True
    except ValidationError:
        api = False
    return validator(name).is_valid(payload), api


def test_spec_is_valid_and_digest_is_archived():
    validate(SPEC)
    # Normaliza fim de linha: o checkout no Windows pode trazer CRLF.
    content = (PROTOCOLS / "openapi.yaml").read_bytes().replace(b"\r\n", b"\n")
    archived = (PROTOCOLS / "openapi.sha256").read_text().split()[0]
    assert hashlib.sha256(content).hexdigest() == archived, "Contrato mudou: exige ADR, versão e novo digest."


def test_every_operation_declares_state_and_task():
    assert len(OPERATIONS) == 22
    for key, op in OPERATIONS.items():
        assert op["x-estado"] in ("congelado", "provisorio"), key
        assert op["x-tarefa"] in {f"T0{n}" for n in range(1, 9)}, key


def test_served_routes_are_exactly_the_delivered_ones():
    served = {(m, r.path) for r in app.routes if isinstance(r, APIRoute) for m in r.methods}
    included = {
        (m, r.path)
        for router in app.routes
        for r in getattr(getattr(router, "original_router", None), "routes", [])
        if isinstance(r, APIRoute)
        for m in r.methods
    }
    assert served | included == {k for k, op in OPERATIONS.items() if op["x-tarefa"] in ("T01", "T03")}


def variation(change: dict) -> dict:
    payload = copy.deepcopy(FIXTURES["valid"])
    if "unset" in change:
        *path, last = change["unset"].split(".")
        target = payload
        for part in path:
            target = target[part]
        del target[last]
    for dotted, value in change.get("set", {}).items():
        *path, last = dotted.split(".")
        target = payload
        for part in path:
            target = target[part]
        target[last] = value
    return payload


def cases(kind):
    return [pytest.param(c, id=c["name"]) for c in FIXTURES[kind]]


@pytest.mark.parametrize("change", [pytest.param({}, id="valid"), *cases("accepted")])
def test_capture_metadata_accepted(change):
    assert accepts("CaptureMetadata", variation(change)) == (True, True)


@pytest.mark.parametrize("change", cases("rejected"))
def test_capture_metadata_rejected(change):
    assert accepts("CaptureMetadata", variation(change)) == (False, False)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_numbers_are_refused(value):
    payload = variation({"set": {"position.accuracy_m": value}})
    with pytest.raises(ValidationError):
        schemas.CaptureMetadata.model_validate(payload)


COUNTS = dict.fromkeys(SPEC["components"]["schemas"]["DiscardCounts"]["required"], 0)
SHIFT = {
    "shift_id": "e7ad652a-2197-48c3-ac65-7d91d5ce6911",
    "started_at": "2026-12-07T14:00:00Z",
    "camera_profile": "front-fixed-v1",
    "app_version": "0.1.0",
}


@pytest.mark.parametrize(
    ("name", "payload", "ok"),
    [
        ("DeviceEnrollRequest", {"enrollment_code": "x" * 8}, True),
        ("DeviceEnrollRequest", {"enrollment_code": "x" * 7}, False),
        ("DeviceEnrollRequest", {"enrollment_code": "x" * 129}, False),
        ("DeviceEnrollRequest", {"enrollment_code": "x" * 8, "tenant_id": "b"}, False),
        ("DeviceTokenRequest", {"device_public_id": "d", "device_key": "k"}, True),
        ("DeviceTokenRequest", {"device_public_id": "", "device_key": "k"}, False),
        ("DeviceTokenRequest", {"device_public_id": "d"}, False),
        ("EnrollmentCodeRequest", {}, True),
        ("EnrollmentCodeRequest", {"camera_profile": None}, False),
        ("EnrollmentCodeRequest", {"camera_profile": "x" * 65}, False),
        ("DeviceRevokeRequest", {"reason": "r"}, True),
        ("DeviceRevokeRequest", {"reason": ""}, False),
        ("DeviceRevokeRequest", {"reason": "r" * 501}, False),
        ("ShiftCreateRequest", SHIFT, True),
        ("ShiftCreateRequest", {**SHIFT, "app_version": ""}, False),
        ("ShiftCreateRequest", {**SHIFT, "device_id": SHIFT["shift_id"]}, False),
        ("ShiftCloseRequest", {"ended_at": "2026-12-07T17:00:00Z", "discard_counts": COUNTS}, True),
        ("ShiftCloseRequest", {"ended_at": "2026-12-07T17:00:00Z"}, False),
        (
            "ShiftCloseRequest",
            {"ended_at": "2026-12-07T17:00:00Z", "discard_counts": {**COUNTS, "sem_fix": -1}},
            False,
        ),
        (
            "ShiftCloseRequest",
            {"ended_at": "2026-12-07T17:00:00Z", "discard_counts": {**COUNTS, "distancia": 1}},
            False,
        ),
        ("ShiftCloseRequest", {"ended_at": "2026-12-07T17:00:00Z", "discard_counts": {"sem_fix": 1}}, False),
    ],
)
def test_other_inputs_match_contract(name, payload, ok):
    assert accepts(name, payload) == (ok, ok)


def test_output_models_have_the_contract_fields():
    names = ["DeviceEnrollResponse", "DeviceTokenResponse", "EnrollmentCode", "Device", "DevicePage", "Me"]
    names += ["DepartmentList", "Health", "PhotoAck", "PhotoStatus", "Shift"]
    for name in names:
        contract = SPEC["components"]["schemas"][name]
        assert set(getattr(schemas, name).model_fields) == set(contract["properties"]), name
        assert set(contract["required"]) == set(contract["properties"]), name


def test_examples_in_the_contract_are_valid():
    checked = 0

    def walk(node):
        nonlocal checked
        if isinstance(node, dict):
            if "schema" in node and ("example" in node or "examples" in node):
                values = [node["example"]] if "example" in node else [e["value"] for e in node["examples"].values()]
                root = {**node["schema"], "components": SPEC["components"]}
                for value in values:
                    Draft202012Validator(root).validate(value)
                    checked += 1
            for child in node.values():
                walk(child)
        elif isinstance(node, list):
            for child in node:
                walk(child)

    walk(SPEC["paths"])
    walk(SPEC["components"]["responses"])
    assert checked > 20


def test_shared_capture_is_consistent():
    """A mesma captura é usada pelo app e pelo servidor (ADR-0003 J-01)."""
    shared = json.loads((PROTOCOLS / "fixtures/captura-sintetica.json").read_text(encoding="utf-8"))
    image = (PROTOCOLS / "fixtures" / shared["image_file"]).read_bytes()
    assert len(image) == shared["image_bytes"]
    assert hashlib.sha256(image).hexdigest() == shared["metadata"]["image"]["sha256"]
    assert shared["metadata"]["shift_id"] == shared["shift"]["shift_id"]
    assert accepts("ShiftCreateRequest", shared["shift"]) == (True, True)
    assert accepts("CaptureMetadata", shared["metadata"]) == (True, True)
    assert accepts("ShiftCloseRequest", shared["close"]) == (True, True)
    assert validator("PhotoAck").is_valid(shared["expected"]["first_upload"]["body"])
