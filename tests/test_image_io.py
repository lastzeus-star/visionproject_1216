import io
import unittest

from PIL import Image

from vision_poc.image_io import ImageValidationError, load_image


def image_bytes(image: Image.Image, image_format: str = "PNG") -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format=image_format)
    return buffer.getvalue()


class LoadImageTests(unittest.TestCase):
    def test_loads_supported_png_and_jpeg_as_rgb(self) -> None:
        for suffix, image_format in (("png", "PNG"), ("jpg", "JPEG")):
            with self.subTest(suffix=suffix):
                result = load_image(
                    image_bytes(Image.new("L", (3, 2), 80), image_format),
                    f"sample.{suffix}",
                )
                self.assertEqual(result.mode, "RGB")
                self.assertEqual(result.size, (3, 2))

    def test_rejects_empty_file_unsupported_extension_and_corrupt_data(self) -> None:
        cases = (
            (b"", "empty.png"),
            (b"not an image", "sample.gif"),
            (b"not an image", "sample.png"),
        )
        for contents, filename in cases:
            with self.subTest(filename=filename, length=len(contents)):
                with self.assertRaises(ImageValidationError):
                    load_image(contents, filename)

    def test_rejects_extension_that_does_not_match_image_format(self) -> None:
        png = image_bytes(Image.new("RGB", (2, 2), "white"), "PNG")
        with self.assertRaisesRegex(ImageValidationError, "확장자"):
            load_image(png, "sample.jpg")

    def test_rejects_file_size_and_pixel_count_over_limits(self) -> None:
        png = image_bytes(Image.new("RGB", (4, 4), "white"))
        with self.assertRaisesRegex(ImageValidationError, "파일 크기"):
            load_image(png, "sample.png", max_bytes=len(png) - 1)

        with self.assertRaisesRegex(ImageValidationError, "해상도"):
            load_image(png, "sample.png", max_pixels=15)


if __name__ == "__main__":
    unittest.main()
