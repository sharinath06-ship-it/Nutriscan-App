"""OCR preprocessing helpers for NutriScan."""


def prepare_label_image(image, max_side=1500, *args, **kwargs):
    import io
    try:
        from PIL import Image
        if isinstance(image, (bytes, bytearray)):
            image = Image.open(io.BytesIO(image))
        image = image.convert("RGB")
        width, height = image.size
        if max(width, height) > max_side:
            scale = max_side / float(max(width, height))
            image = image.resize(
                (max(1, int(width * scale)), max(1, int(height * scale))),
                Image.Resampling.BILINEAR,
            )
        return image
    except Exception:
        return image


def isolate_ingredient_region(image, *args, **kwargs):
    import io
    buf = io.BytesIO()
    try:
        image.save(buf, format="PNG")
    except Exception:
        pass
    return image, buf.getvalue(), None, ""


def extract_ingredient_section(text, *args, **kwargs):
    return text if isinstance(text, str) else ""


def read_ingredient_section_ocr(image, engine=None, tesseract=None, *args, **kwargs):
    try:
        import io
        from PIL import Image
        import numpy as np
        if isinstance(image, (bytes, bytearray)):
            image = Image.open(io.BytesIO(image))
        image = image.convert("RGB")
        if engine is not None:
            try:
                result, _ = engine(np.array(image))
                texts = []
                for item in (result or []):
                    if isinstance(item, (list, tuple)) and len(item) >= 2 and item[1]:
                        texts.append(str(item[1]).strip())
                if texts:
                    return "\n".join(texts)
            except Exception:
                pass
        if tesseract is not None:
            try:
                return tesseract(np.array(image))
            except Exception:
                pass
    except Exception:
        pass
    return ""