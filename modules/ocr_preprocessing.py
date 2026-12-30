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


def read_ingredient_section_ocr(image, *args, **kwargs):
    return ""