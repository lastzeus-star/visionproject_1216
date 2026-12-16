import unittest

from PIL import Image

from vision_poc.roi import (
    ROI,
    ROIValidationError,
    crop_image,
    draw_roi_overlay,
)


class ROITests(unittest.TestCase):
    def test_full_image_roi_maps_to_all_pixels(self) -> None:
        roi = ROI()
        self.assertEqual(roi.to_pixel_bounds(7, 5), (0, 0, 7, 5))

    def test_partial_roi_uses_floor_for_start_and_ceil_for_end(self) -> None:
        roi = ROI(x=0.25, y=0.2, width=0.5, height=0.4)
        self.assertEqual(roi.to_pixel_bounds(8, 10), (2, 2, 6, 6))

    def test_crop_and_overlay_use_same_roi_without_mutating_source(self) -> None:
        image = Image.new("RGB", (100, 100), (10, 20, 30))
        roi = ROI(x=0.2, y=0.2, width=0.4, height=0.4)

        cropped = crop_image(image, roi)
        overlay = draw_roi_overlay(image, roi)

        self.assertEqual(cropped.size, (40, 40))
        self.assertEqual(image.getpixel((20, 20)), (10, 20, 30))
        self.assertEqual(overlay.getpixel((20, 20)), (255, 0, 0))
        self.assertEqual(overlay.getpixel((50, 50)), (10, 20, 30))

    def test_rejects_non_finite_out_of_bounds_and_empty_roi(self) -> None:
        invalid_values = (
            {"x": -0.1},
            {"y": float("nan")},
            {"width": 0.0},
            {"height": 1.1},
            {"x": 0.8, "width": 0.3},
        )
        for values in invalid_values:
            with self.subTest(values=values):
                with self.assertRaises(ROIValidationError):
                    ROI(**values)

    def test_rejects_zero_sized_images(self) -> None:
        with self.assertRaises(ROIValidationError):
            ROI().to_pixel_bounds(0, 10)


if __name__ == "__main__":
    unittest.main()
