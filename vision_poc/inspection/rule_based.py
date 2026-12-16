from dataclasses import dataclass
from math import isfinite

import numpy as np
from PIL import Image

from vision_poc.models import Decision, InspectionResult
from vision_poc.roi import ROI, crop_image


@dataclass(frozen=True)
class RuleBasedConfig:
    intensity_min: int = 30
    intensity_max: int = 220
    max_defect_ratio: float = 0.05

    def __post_init__(self) -> None:
        if not 0 <= self.intensity_min < self.intensity_max <= 255:
            raise ValueError("밝기 범위는 0~255 안에서 최소값이 최대값보다 작아야 합니다.")
        if not isfinite(self.max_defect_ratio) or not 0 <= self.max_defect_ratio <= 1:
            raise ValueError("허용 결함 비율은 0~1 범위여야 합니다.")


class RuleBasedInspectionEngine:
    method = "규칙 기반: 그레이스케일 밝기 범위"

    def __init__(self, config: RuleBasedConfig | None = None) -> None:
        self.config = config or RuleBasedConfig()

    def inspect(self, image: Image.Image, roi: ROI) -> InspectionResult:
        region = crop_image(image, roi).convert("L")
        gray = np.asarray(region, dtype=np.uint8)
        outside_range = (gray < self.config.intensity_min) | (
            gray > self.config.intensity_max
        )
        outside_pixel_count = int(np.count_nonzero(outside_range))
        total_pixel_count = int(gray.size)
        defect_ratio = outside_pixel_count / total_pixel_count
        score = 100.0 * (1.0 - defect_ratio)
        decision = (
            Decision.NG
            if defect_ratio > self.config.max_defect_ratio
            else Decision.OK
        )
        decision_text = "NG" if decision is Decision.NG else "OK"

        return InspectionResult(
            decision=decision,
            score=score,
            metrics={
                "defect_candidate_ratio": defect_ratio,
                "outside_pixel_count": float(outside_pixel_count),
                "roi_pixel_count": float(total_pixel_count),
                "mean_grayscale": float(np.mean(gray)),
            },
            method=self.method,
            explanation=(
                f"밝기 {self.config.intensity_min}~{self.config.intensity_max} "
                f"범위 밖 픽셀 비율이 {defect_ratio:.1%}입니다. "
                f"허용 비율 {self.config.max_defect_ratio:.1%} 기준으로 {decision_text} 판정했습니다. "
                "데모용 규칙이며 현장 판정 기준으로 검증되지 않았습니다."
            ),
        )
