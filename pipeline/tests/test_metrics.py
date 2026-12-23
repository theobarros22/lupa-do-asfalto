import json
from fractions import Fraction
from pathlib import Path

import pytest

from pipeline.evaluation.metrics import Counts, Prediction, Truth, match

BENCH = Path(__file__).parents[2] / "benchmarks"


def load(path):
    doc = json.loads((BENCH / path).read_text(encoding="utf-8"))
    for case in doc["cases"]:
        yield pytest.param(doc, case, id=case["id"])


def parse(item):
    if isinstance(item, list):  # formato R1.2: só buraco, caixa sem classe
        return "buraco", tuple(item)
    return item.get("class", "buraco"), tuple(item["box"])


def evaluate(doc, case):
    return match(
        [Truth(*parse(t)) for t in case["ground_truth"]],
        [Prediction(*parse(p), p["score"]) for p in case["predictions"]],
        iou_min=doc["iou_threshold"],
        score_min=doc["confidence_threshold"],
    )


@pytest.mark.parametrize(
    ("doc", "case"), [*load("reference/contract-cases.json"), *load("contract/threshold-cases.json")]
)
def test_contract_case(doc, case):
    counts, hits = evaluate(doc, case)
    assert counts == Counts(**case["expected"])
    if "expected_tp_scores" in case:
        assert hits == case["expected_tp_scores"]


def test_gold_case():
    doc = json.loads((BENCH / "contract/gold-case.json").read_text(encoding="utf-8"))
    total = sum((evaluate(doc, image)[0] for image in doc["images"]), Counts())
    want = doc["expected"]
    assert (total.tp, total.fp, total.fn, total.image_tn) == (want["tp"], want["fp"], want["fn"], want["image_tn"])
    for name in ("precision", "recall", "f1"):
        assert getattr(total, name) == pytest.approx(float(Fraction(want[name])))


def test_undefined_is_not_zero():
    assert Counts(fn=3).precision is None
    assert Counts(fn=3).recall == 0
    assert Counts(image_tn=1).recall is None
    assert Counts().f1 is None
