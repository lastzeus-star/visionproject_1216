from dataclasses import dataclass
from enum import Enum
from math import isfinite
from typing import Mapping, Protocol

from PIL import Image

from vision_poc.roi import ROI


class Decision(str, Enum):
    OK = "OK"
    NG = "NG"


@dataclass(frozen=True)
class InspectionResult:
    decision: Decision
    score: float
    metrics: Mapping[str, float]
    method: str
    explanation: str

    def __post_init__(self) -> None:
        if not isfinite(self.score) or not 0 <= self.score <= 100:
            raise ValueError("검사 점수는 0~100 범위여야 합니다.")
        if not self.method.strip() or not self.explanation.strip():
            raise ValueError("검사 방법과 설명을 입력해야 합니다.")
        if any(not isfinite(value) for value in self.metrics.values()):
            raise ValueError("검사 측정값은 유한한 숫자여야 합니다.")
        object.__setattr__(self, "metrics", dict(self.metrics))


class InspectionEngine(Protocol):
    def inspect(self, image: Image.Image, roi: ROI) -> InspectionResult:
        """Analyze an image region and return an engine-independent result."""
