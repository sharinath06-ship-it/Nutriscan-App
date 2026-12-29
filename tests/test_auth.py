import hashlib
import json
import secrets
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from modules import supabase_db

ROOT = Path(__file__).resolve().parent.parent


def hash_password(password):
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        100000,
    ).hex()
    return f"{salt}:{digest}"


def verify_password(password, stored):
    try:
        salt, expected = stored.split(":", 1)
    except ValueError:
        return False
    actual = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        100000,
    ).hex()
    return secrets.compare_digest(actual, expected)


def click_button(test, label):
    for button in test.button:
        if button.label == label:
            button.click()
            return test
    raise AssertionError(f"Button not found: {label}")


class AuthenticationFlowTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.users_path = Path(self.temp_dir.name) / "users.json"
        self.scans_path = Path(self.temp_dir.name) / "scans.json"
        self.users_path.write_text("[]", encoding="utf-8")
        self.scans_path.write_text("[]", encoding="utf-8")

        self.original_users = supabase_db.FALLBACK_USERS
        self.original_scans = supabase_db.FALLBACK_SCANS
        supabase_db.FALLBACK_USERS = str(self.users_path)
        supabase_db.FALLBACK_SCANS = str(self.scans_path)

    def tearDown(self):
        supabase_db.FALLBACK_USERS = self.original_users
        supabase_db.FALLBACK_SCANS = self.original_scans
        self.temp_dir.cleanup()

    def app(self):
        return AppTest.from_file(str(ROOT / "app.py")).run(timeout=45)

    def create_user(self, email="auth.test@example.com", password="StrongPass!42"):
        record = {
            "id": 1,
            "name": "Auth Test",
            "email": email,
            "password_hash": hash_password(password),
        }
        self.users_path.write_text(json.dumps([record]), encoding="utf-8")
        return record

    def test_signup_login_and_logout(self):
        test = self.app()
        click_button(test, "📝 Sign Up").run(timeout=45)

        labels = [field.label for field in test.text_input]
        self.assertEqual(
            labels,
            ["Full Name", "Email", "Password", "Confirm Password"],
        )
        test.text_input[0].set_value("Test User")
        test.text_input[1].set_value("new.user@example.com")
        test.text_input[2].set_value("StrongPass!42")
        test.text_input[3].set_value("StrongPass!42")
        click_button(test, "Create Account").run(timeout=45)

        self.assertFalse(test.exception)
        self.assertEqual([title.value for title in test.title], ["🔐 Login"])

        users = json.loads(self.users_path.read_text(encoding="utf-8"))
        self.assertEqual(len(users), 1)
        self.assertEqual(users[0]["email"], "new.user@example.com")

        # Signup completes at the login page; now verify the new credentials.
        test.text_input[0].set_value("new.user@example.com")
        test.text_input[1].set_value("StrongPass!42")
        click_button(test, "Login").run(timeout=45)
        self.assertEqual([title.value for title in test.title], ["🔍 Scan Food"])
        self.assertTrue(test.session_state["logged_in"])

        click_button(test, "🚪 Logout").run(timeout=45)
        self.assertFalse(test.session_state["logged_in"])

    def test_invalid_login_is_rejected(self):
        self.create_user()
        test = self.app()
        click_button(test, "🔐 Login").run(timeout=45)
        test.text_input[0].set_value("auth.test@example.com")
        test.text_input[1].set_value("wrong-password")
        click_button(test, "Login").run(timeout=45)

        self.assertFalse(test.exception)
        self.assertEqual([title.value for title in test.title], ["🔐 Login"])
        self.assertTrue(any("Invalid email or password" in error.value for error in test.error))

    def test_forgot_password_email_otp_and_reset(self):
        self.create_user()
        captured = {}

        def fake_send(to_email, otp_code, user_name=""):
            captured["email"] = to_email
            captured["otp"] = otp_code
            return True, "sent"

        with patch("modules.email_service.send_otp_email", side_effect=fake_send):
            test = self.app()
            click_button(test, "🔐 Login").run(timeout=45)
            click_button(test, "🔑 Forgot Password?").run(timeout=45)
            test.text_input[0].set_value("auth.test@example.com")
            click_button(test, "Generate OTP").run(timeout=45)

            self.assertEqual([title.value for title in test.title], ["📩 Verify OTP"])
            self.assertEqual(captured["email"], "auth.test@example.com")
            self.assertEqual(len(captured["otp"]), 6)

            test.text_input[0].set_value(captured["otp"])
            click_button(test, "Verify OTP").run(timeout=45)
            self.assertEqual([title.value for title in test.title], ["🔐 Reset Password"])

            test.text_input[0].set_value("NewStrongPass!77")
            test.text_input[1].set_value("NewStrongPass!77")
            click_button(test, "Reset Password").run(timeout=45)
            self.assertEqual([title.value for title in test.title], ["🔐 Login"])

        stored = json.loads(self.users_path.read_text(encoding="utf-8"))[0]
        self.assertTrue(verify_password("NewStrongPass!77", stored["password_hash"]))
        self.assertFalse(verify_password("StrongPass!42", stored["password_hash"]))

    def test_wrong_otp_is_rejected(self):
        self.create_user()
        captured = {}

        def fake_send(to_email, otp_code, user_name=""):
            captured["otp"] = otp_code
            return True, "sent"

        with patch("modules.email_service.send_otp_email", side_effect=fake_send):
            test = self.app()
            click_button(test, "🔐 Login").run(timeout=45)
            click_button(test, "🔑 Forgot Password?").run(timeout=45)
            test.text_input[0].set_value("auth.test@example.com")
            click_button(test, "Generate OTP").run(timeout=45)
            wrong_code = "000000" if captured.get("otp") != "000000" else "000001"
            test.text_input[0].set_value(wrong_code)
            click_button(test, "Verify OTP").run(timeout=45)

        self.assertEqual([title.value for title in test.title], ["📩 Verify OTP"])
        self.assertTrue(any("Invalid or expired OTP" in error.value for error in test.error))

    def test_email_failure_is_shown_to_user(self):
        self.create_user()
        with patch("modules.email_service.send_otp_email", return_value=(False, "SMTP rejected")):
            test = self.app()
            click_button(test, "🔐 Login").run(timeout=45)
            click_button(test, "🔑 Forgot Password?").run(timeout=45)
            test.text_input[0].set_value("auth.test@example.com")
            click_button(test, "Generate OTP").run(timeout=45)

        self.assertEqual([title.value for title in test.title], ["🔑 Forgot Password"])
        self.assertTrue(any("Failed to send OTP email" in error.value for error in test.error))


if __name__ == "__main__":
    unittest.main()
