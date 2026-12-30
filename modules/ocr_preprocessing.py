"""OCR preprocessing helpers for NutriScan."""


def prepare_label_image(image, *args, **kwargs):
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


def read_ingredient_section_ocr(image, *args, **kwargs):
    return ""