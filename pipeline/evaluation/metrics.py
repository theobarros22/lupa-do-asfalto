"""Contagem de acertos do detector. Só aritmética: não conhece modelo nem imagem."""

from dataclasses import dataclass

Box = tuple[float, float, float, float]


@dataclass(frozen=True)
class Truth:
    class_code: str
    box: Box


@dataclass(frozen=True)
class Prediction:
    class_code: str
    box: Box
    score: float


@dataclass(frozen=True)
class Counts:
    tp: int = 0
    fp: int = 0
    fn: int = 0
    image_tn: int = 0

    def __add__(self, other: "Counts") -> "Counts":
        return Counts(self.tp + other.tp, self.fp + other.fp, self.fn + other.fn, self.image_tn + other.image_tn)

    @property
    def precision(self) -> float | None:
        """None quando não houve previsão: indefinida não é zero."""
        return self.tp / (self.tp + self.fp) if self.tp + self.fp else None

    @property
    def recall(self) -> float | None:
        return self.tp / (self.tp + self.fn) if self.tp + self.fn else None

    @property
    def f1(self) -> float | None:
        total = 2 * self.tp + self.fp + self.fn
        return 2 * self.tp / total if total else None


def iou(a: Box, b: Box) -> float:
    width = min(a[2], b[2]) - max(a[0], b[0])
    height = min(a[3], b[3]) - max(a[1], b[1])
    if width <= 0 or height <= 0:
        return 0.0
    inter = width * height
    return inter / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter)


def match(
    truths: list[Truth], predictions: list[Prediction], *, iou_min: float, score_min: float
) -> tuple[Counts, list[float]]:
    """Pareamento 1:1 na mesma classe, da maior confiança para a menor. Limiares inclusivos.

    Devolve as contagens da imagem e os scores dos acertos.
    """
    free = list(truths)
    kept = sorted((p for p in predictions if p.score >= score_min), key=lambda p: -p.score)
    hits: list[float] = []
    for p in kept:
        best = max((t for t in free if t.class_code == p.class_code), key=lambda t: iou(t.box, p.box), default=None)
        if best is not None and iou(best.box, p.box) >= iou_min:
            free.remove(best)
            hits.append(p.score)
    counts = Counts(len(hits), len(kept) - len(hits), len(free), int(not truths and not kept))
    return counts, hits
