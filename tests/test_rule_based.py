import unittest

from PIL import Image

from vision_poc.inspection.rule_based import (
    RuleBasedConfig,
    RuleBasedInspectionEngine,
)
from vision_poc.models import Decision
from vision_poc.roi import ROI


class RuleBasedInspectionTests(unittest.TestCase):
    def test_pixels_on_intensity_boundaries_are_not_defect_candidates(self) -> None:
        image = Image.new("L", (2, 1))
        image.putpixel((0, 0), 30)
        image.putpixel((1, 0), 220)

        result = RuleBasedInspectionEngine().inspect(image, ROI())

        self.assertEqual(result.decision, Decision.OK)
        self.assertEqual(result.score, 100.0)
        self.assertEqual(result.metrics["defect_candidate_ratio"], 0.0)

    def test_allowed_ratio_boundary_is_ok_and_exceeding_it_is_ng(self) -> None:
        image = Image.new("L", (20, 1), 100)
        image.putpixel((0, 0), 0)
        engine = RuleBasedInspectionEngine(RuleBasedConfig(max_defect_ratio=0.05))

        at_boundary = engine.inspect(image, ROI())
        image.putpixel((1, 0), 255)
        above_boundary = engine.inspect(image, ROI())

        self.assertEqual(at_boundary.decision, Decision.OK)
        self.assertAlmostEqual(at_boundary.score, 95.0)
        self.assertEqual(above_boundary.decision, Decision.NG)
        self.assertAlmostEqual(above_boundary.score, 90.0)

    def test_only_pixels_inside_roi_are_measured_and_result_is_deterministic(self) -> None:
        image = Image.new("L", (4, 1), 100)
        image.putpixel((0, 0), 0)
        engine = RuleBasedInspectionEngine()
        roi = ROI(x=0.5, y=0, width=0.5, height=1)

        first = engine.inspect(image, roi)
        second = engine.inspect(image, roi)

        self.assertEqual(first, second)
        self.assertEqual(first.decision, Decision.OK)
        self.assertEqual(first.metrics["roi_pixel_count"], 2.0)
        self.assertEqual(first.metrics["defect_candidate_ratio"], 0.0)

    def test_rejects_invalid_rule_configuration(self) -> None:
        with self.assertRaises(ValueError):
            RuleBasedConfig(intensity_min=220, intensity_max=30)
        with self.assertRaises(ValueError):
            RuleBasedConfig(max_defect_ratio=1.1)


if __name__ == "__main__":
    unittest.main()
