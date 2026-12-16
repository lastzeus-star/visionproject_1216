from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError


MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 25_000_000
SUPPORTED_EXTENSIONS = {
    ".jpeg": "JPEG",
    ".jpg": "JPEG",
    ".png": "PNG",
}


class ImageValidationError(ValueError):
    """Raised when an uploaded file is not a supported, safe-to-process image."""


def load_image(
    image_bytes: bytes,
    filename: str,
    *,
    max_bytes: int = MAX_IMAGE_BYTES,
    max_pixels: int = MAX_IMAGE_PIXELS,
) -> Image.Image:
    if not image_bytes:
        raise ImageValidationError("파일이 비어 있습니다. 이미지 파일을 선택해 주세요.")
    if len(image_bytes) > max_bytes:
        limit_mb = max_bytes / (1024 * 1024)
        raise ImageValidationError(f"파일 크기가 제한({limit_mb:g} MB)을 초과합니다.")

    expected_format = SUPPORTED_EXTENSIONS.get(Path(filename).suffix.lower())
    if expected_format is None:
        raise ImageValidationError("PNG, JPG 또는 JPEG 파일만 사용할 수 있습니다.")

    try:
        with Image.open(BytesIO(image_bytes)) as source:
            if source.format != expected_format:
                raise ImageValidationError(
                    "파일 확장자와 실제 이미지 형식이 일치하지 않습니다."
                )

            width, height = source.size
            if width <= 0 or height <= 0:
                raise ImageValidationError("이미지 크기를 확인할 수 없습니다.")
            if width * height > max_pixels:
                limit_mp = max_pixels / 1_000_000
                raise ImageValidationError(
                    f"이미지 해상도가 제한({limit_mp:g} MP)을 초과합니다."
                )

            source.load()
            oriented = ImageOps.exif_transpose(source)
            return oriented.convert("RGB")
    except ImageValidationError:
        raise
    except (
        Image.DecompressionBombError,
        OSError,
        UnidentifiedImageError,
        ValueError,
    ) as exc:
        raise ImageValidationError(
            "이미지를 읽을 수 없습니다. 파일이 손상되지 않았는지 확인해 주세요."
        ) from exc
