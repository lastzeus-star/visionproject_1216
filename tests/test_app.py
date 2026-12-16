import io
import unittest
from pathlib import Path

from PIL import Image
from streamlit.testing.v1 import AppTest


APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def make_png(color: int) -> bytes:
    buffer = io.BytesIO()
    Image.new("L", (8, 8), color).save(buffer, format="PNG")
    return buffer.getvalue()


class AppTests(unittest.TestCase):
    def test_upload_and_inspect_displays_result_and_session_table(self) -> None:
        app = AppTest.from_file(str(APP_PATH)).run()
        app.file_uploader[0].set_value(
            ("sample.png", make_png(100), "image/png")
        ).run()

        self.assertEqual(len(app.exception), 0)
        app.button[0].click().run()

        self.assertEqual(len(app.exception), 0)
        self.assertEqual(app.success[0].value, "판정: OK")
        self.assertIn("100.0 / 100", [metric.value for metric in app.metric])
        self.assertGreaterEqual(len(app.dataframe), 1)

    def test_dark_image_is_marked_ng_with_visible_text(self) -> None:
        app = AppTest.from_file(str(APP_PATH)).run()
        app.file_uploader[0].set_value(
            ("dark.png", make_png(0), "image/png")
        ).run()
        app.button[0].click().run()

        self.assertEqual(len(app.exception), 0)
        self.assertEqual(app.error[0].value, "판정: NG")

    def test_roi_controls_keep_region_inside_image(self) -> None:
        app = AppTest.from_file(str(APP_PATH)).run()
        app.file_uploader[0].set_value(
            ("sample.png", make_png(100), "image/png")
        ).run()
        app.slider(key="roi_x_pct").set_value(50.0).run()
        app.button[0].click().run()

        self.assertEqual(len(app.exception), 0)
        latest = app.session_state["latest_inspection"]
        self.assertEqual(latest["result"].metrics["roi_pixel_count"], 32.0)

    def test_invalid_upload_shows_actionable_error(self) -> None:
        app = AppTest.from_file(str(APP_PATH)).run()
        app.file_uploader[0].set_value(
            ("broken.png", b"not an image", "image/png")
        ).run()

        self.assertEqual(len(app.exception), 0)
        self.assertTrue(
            any("이미지를 읽을 수 없습니다" in error.value for error in app.error)
        )


if __name__ == "__main__":
    unittest.main()
