from dataclasses import dataclass
from math import ceil, floor, isclose, isfinite

from PIL import Image, ImageDraw


class ROIValidationError(ValueError):
    """Raised when a normalized rectangular region is invalid."""


def _pixel_edge(value: float, *, round_up: bool) -> int:
    nearest_pixel = round(value)
    if isclose(value, nearest_pixel, rel_tol=1e-12, abs_tol=1e-9):
        return nearest_pixel
    return ceil(value) if round_up else floor(value)


@dataclass(frozen=True)
class ROI:
    x: float = 0.0
    y: float = 0.0
    width: float = 1.0
    height: float = 1.0

    def __post_init__(self) -> None:
        values = {
            "x": self.x,
            "y": self.y,
            "너비": self.width,
            "높이": self.height,
        }
        for label, value in values.items():
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ROIValidationError(f"ROI {label}는 숫자여야 합니다.")
            if not isfinite(value):
                raise ROIValidationError(f"ROI {label}는 유한한 숫자여야 합니다.")

        if self.x < 0 or self.y < 0:
            raise ROIValidationError("ROI 시작 위치는 0% 이상이어야 합니다.")
        if self.width <= 0 or self.height <= 0:
            raise ROIValidationError("ROI 너비와 높이는 0보다 커야 합니다.")
        if self.x + self.width > 1 + 1e-9:
            raise ROIValidationError("ROI의 오른쪽 경계가 이미지 범위를 벗어납니다.")
        if self.y + self.height > 1 + 1e-9:
            raise ROIValidationError("ROI의 아래쪽 경계가 이미지 범위를 벗어납니다.")

    def to_pixel_bounds(self, image_width: int, image_height: int) -> tuple[int, int, int, int]:
        if image_width <= 0 or image_height <= 0:
            raise ROIValidationError("이미지 너비와 높이는 0보다 커야 합니다.")

        left = _pixel_edge(self.x * image_width, round_up=False)
        top = _pixel_edge(self.y * image_height, round_up=False)
        right = _pixel_edge(
            (self.x + self.width) * image_width,
            round_up=True,
        )
        bottom = _pixel_edge(
            (self.y + self.height) * image_height,
            round_up=True,
        )

        left = min(max(left, 0), image_width - 1)
        top = min(max(top, 0), image_height - 1)
        right = min(max(right, left + 1), image_width)
        bottom = min(max(bottom, top + 1), image_height)
        return left, top, right, bottom


def crop_image(image: Image.Image, roi: ROI) -> Image.Image:
    return image.crop(roi.to_pixel_bounds(*image.size))


def draw_roi_overlay(image: Image.Image, roi: ROI) -> Image.Image:
    overlay = image.convert("RGB").copy()
    left, top, right, bottom = roi.to_pixel_bounds(*overlay.size)
    line_width = max(2, round(min(overlay.size) / 400))
    draw = ImageDraw.Draw(overlay)
    draw.rectangle(
        (left, top, right - 1, bottom - 1),
        outline=(255, 0, 0),
        width=line_width,
    )
    return overlay
