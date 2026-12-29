import io
import time
import unittest

from PIL import Image, ImageDraw
import numpy as np

from modules.ocr_preprocessing import prepare_label_image


class RapidOCRTests(unittest.TestCase):
    def test_rapidocr_reads_ingredient_label(self):
        try:
            from rapidocr_onnxruntime import RapidOCR
        except Exception as exc:
            self.fail(f"RapidOCR could not be imported: {exc}")

        image = Image.new("RGB", (900, 260), "white")
        draw = ImageDraw.Draw(image)
        draw.text((35, 45), "INGREDIENTS: Sugar, Salt, Refined Wheat Flour", fill="black")
        encoded = io.BytesIO()
        image.save(encoded, format="PNG")
        prepared, _fallback_bytes = prepare_label_image(encoded.getvalue())

        engine = RapidOCR()
        engine(np.zeros((32, 200), dtype=np.uint8))  # match the app's warm-up
        started = time.perf_counter()
        result, _elapsed = engine(np.asarray(prepared))  # app's in-memory primary path
        self.inference_seconds = time.perf_counter() - started
        recognized = " ".join(
            str(item[1]) for item in (result or [])
            if isinstance(item, (list, tuple)) and len(item) > 1 and item[1]
        ).lower()

        self.assertTrue(recognized)
        self.assertIn("sugar", recognized)
        self.assertIn("salt", recognized)
        self.assertIn("wheat", recognized)
        self.assertGreater(self.inference_seconds, 0)


if __name__ == "__main__":
    unittest.main()
