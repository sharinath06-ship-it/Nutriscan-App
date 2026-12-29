"""Diagnose NutriScan's local Python, OCR, email, and data configuration."""
import argparse
import json
import os
import smtplib
import ssl
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def passed(message):
    print(f"[OK]   {message}")


def warning(message):
    print(f"[WARN] {message}")


def failed(message):
    print(f"[FAIL] {message}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--smtp", action="store_true", help="Also verify Gmail SMTP login")
    args = parser.parse_args()

    print(f"NutriScan setup check\nProject: {ROOT}\nPython:  {sys.executable}\n")

    if "venv" in Path(sys.executable).parts:
        passed("Running from the project virtual environment")
    else:
        warning("Not running from NutriScan's venv; select venv\\Scripts\\python.exe in VS Code")

    rapid_ok = False
    try:
        from rapidocr_onnxruntime import RapidOCR

        RapidOCR()
        rapid_ok = True
        passed("RapidOCR imported and initialized (primary OCR engine)")
    except Exception as exc:
        failed(f"RapidOCR: {exc}")

    try:
        import paddleocr  # noqa: F401

        passed("PaddleOCR imported (optional fallback)")
    except Exception as exc:
        warning(f"PaddleOCR unavailable (optional because RapidOCR works): {exc}")

    try:
        import pytesseract

        version = str(pytesseract.get_tesseract_version())
        passed(f"Tesseract fallback available: {version}")
    except Exception as exc:
        warning(f"Tesseract fallback unavailable: {exc}")

    if not rapid_ok:
        failed("No working OCR engine was found")

    csv_path = ROOT / "database" / "ingredients.csv"
    if csv_path.exists():
        passed(f"Ingredient database found ({csv_path.stat().st_size} bytes)")
    else:
        failed("database/ingredients.csv is missing")

    additive_path = ROOT / "database" / "additive_substances.csv"
    if additive_path.exists():
        passed("Additive reference database found")
    else:
        warning("database/additive_substances.csv is missing")

    sys.path.insert(0, str(ROOT))
    try:
        from modules.email_service import (
            GMAIL_USER,
            GMAIL_APP_PASSWORD,
            SMTP_HOST,
            SMTP_PORT,
        )

        if GMAIL_USER and GMAIL_APP_PASSWORD:
            passed(f"Email OTP is configured for {GMAIL_USER}")
            if args.smtp:
                try:
                    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20) as server:
                        server.ehlo()
                        server.starttls(context=ssl.create_default_context())
                        server.ehlo()
                        server.login(GMAIL_USER, GMAIL_APP_PASSWORD)
                    passed("Gmail SMTP login succeeded")
                except Exception as exc:
                    failed(f"Gmail SMTP login failed: {exc}")
        else:
            warning("Email OTP is not configured; password reset will use DEMO MODE")
    except Exception as exc:
        failed(f"Email service import failed: {exc}")

    users_path = ROOT / "data" / "users.json"
    try:
        users = json.loads(users_path.read_text(encoding="utf-8"))
        valid_records = sum(
            1 for user in users
            if user.get("email") and user.get("password_hash")
        )
        passed(f"Local authentication store loaded ({valid_records} user records)")
    except Exception as exc:
        failed(f"Local authentication store could not be read: {exc}")

    print("\nSetup check finished.")


if __name__ == "__main__":
    main()
