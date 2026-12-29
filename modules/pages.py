import streamlit as st
import os
import hashlib
import time
from pathlib import Path
from datetime import datetime
from modules.ocr_preprocessing import (
    isolate_ingredient_region,
    extract_ingredient_section,
    read_ingredient_section_ocr,
)

# app.py injects its live module globals here (see the PAGES ROUTER section).
# We expose them through a proxy so page functions can use app-level names
# directly without importing app (which breaks under Streamlit's runner).
APP_NAMESPACE = {}


class _RestoredUpload:
    """Small upload-like wrapper for a mobile image restored after reload."""

    def __init__(self, data, name):
        self._data = bytes(data)
        self.name = str(name or "restored_food_label.jpg")

    def getvalue(self):
        return self._data


def _save_pdf_to_downloads(pdf_bytes, filename):
    """Save a generated report without invoking the browser's Save As dialog.

    Try Downloads first, then the writable Codex documents workspace used by
    this local deployment, then the process temporary directory.
    """
    if not isinstance(pdf_bytes, (bytes, bytearray)) or not pdf_bytes:
        raise ValueError("The PDF report is empty.")
    import tempfile

    safe_name = Path(filename).name
    candidates = [
        Path.home() / "Downloads",
        Path.home() / "Documents" / "Codex" / "NutriScan_Reports",
        Path(tempfile.gettempdir()) / "NutriScan_Reports",
    ]
    errors = []
    for output_dir in candidates:
        try:
            output_dir.mkdir(parents=True, exist_ok=True)
            target = output_dir / safe_name
            if target.exists():
                stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                target = output_dir / f"{target.stem}_{stamp}{target.suffix}"
                counter = 2
                while target.exists():
                    target = output_dir / f"{Path(filename).stem}_{stamp}_{counter}{Path(filename).suffix}"
                    counter += 1
            target.write_bytes(pdf_bytes)
            return target
        except OSError as exc:
            errors.append(f"{output_dir}: {exc}")
    raise PermissionError("Could not save the report in any available folder. " + " | ".join(errors))


class _AppProxy:
    def __getattr__(self, name):
        try:
            return APP_NAMESPACE[name]
        except KeyError:
            raise AttributeError(f"app module has no attribute {name!r}")


app_mod = _AppProxy()


# ============================================================
# PASSWORD RESET OTP STORE
# ------------------------------------------------------------
# Kept server-side so an OTP survives a normal Streamlit rerun and
# remains verifiable for 10 minutes. Only a SHA-256 hash is stored.
# A short-lived reset grant is issued after successful OTP entry.
# ============================================================

@st.cache_resource
def _password_reset_state():
    return {"otps": {}, "grants": {}}


def _issue_password_reset_otp(email):
    import secrets

    key = str(email or "").strip().lower()
    code = f"{secrets.randbelow(1_000_000):06d}"
    state = _password_reset_state()
    now = time.time()

    # Remove expired OTP and grant records.
    state["otps"] = {
        k: v for k, v in state["otps"].items()
        if v.get("expires_at", 0) > now
    }
    state["grants"] = {
        k: v for k, v in state["grants"].items()
        if v.get("expires_at", 0) > now
    }

    state["otps"][key] = {
        "code_hash": hashlib.sha256(code.encode("utf-8")).hexdigest(),
        "expires_at": now + 10 * 60,
        "attempts": 0,
    }
    return code


def _verify_password_reset_otp(email, code):
    import secrets

    key = str(email or "").strip().lower()
    state = _password_reset_state()
    record = state["otps"].get(key)
    now = time.time()

    if not record or record.get("expires_at", 0) <= now:
        state["otps"].pop(key, None)
        return False

    if record.get("attempts", 0) >= 5:
        state["otps"].pop(key, None)
        return False

    supplied_hash = hashlib.sha256(str(code or "").encode("utf-8")).hexdigest()
    if not secrets.compare_digest(supplied_hash, record.get("code_hash", "")):
        record["attempts"] = record.get("attempts", 0) + 1
        return False

    state["otps"].pop(key, None)
    state["grants"][key] = {"expires_at": now + 10 * 60}
    return True


def _has_password_reset_grant(email):
    key = str(email or "").strip().lower()
    grant = _password_reset_state()["grants"].get(key)
    return bool(grant and grant.get("expires_at", 0) > time.time())


def _consume_password_reset_grant(email):
    key = str(email or "").strip().lower()
    state = _password_reset_state()
    grant = state["grants"].get(key)
    if not grant or grant.get("expires_at", 0) <= time.time():
        state["grants"].pop(key, None)
        return False
    state["grants"].pop(key, None)
    return True


def _bind():
    names = {
        "CSV_PATH": getattr(app_mod, "CSV_PATH", None),
        "RAPID_AVAILABLE": getattr(app_mod, "RAPID_AVAILABLE", None),
        "PADDLE_AVAILABLE": getattr(app_mod, "PADDLE_AVAILABLE", None),
        "EMAIL_AVAILABLE": getattr(app_mod, "EMAIL_AVAILABLE", None),
        "is_configured": getattr(app_mod, "is_configured", None),
        "load_ingredients": getattr(app_mod, "load_ingredients", None),
        "create_user": getattr(app_mod, "create_user", None),
        "authenticate_user": getattr(app_mod, "authenticate_user", None),
        "change_password": getattr(app_mod, "change_password", None),
        "save_scan_history": getattr(app_mod, "save_scan_history", None),
        "get_scan_history": getattr(app_mod, "get_scan_history", None),
        "make_scan_pdf": getattr(app_mod, "make_scan_pdf", None),
        "make_health_pdf": getattr(app_mod, "make_health_pdf", None),
        "issue_login_token": getattr(app_mod, "issue_login_token", None),
        "drop_login_token": getattr(app_mod, "drop_login_token", None),
        "get_product_specific_alternatives": getattr(app_mod, "get_product_specific_alternatives", None),
        "match_ingredients": getattr(app_mod, "match_ingredients", None),
        "find_high_concern_keywords": getattr(app_mod, "find_high_concern_keywords", None),
        "analyze_risk": getattr(app_mod, "analyze_risk", None),
        "calculate_grade": getattr(app_mod, "calculate_grade", None),
        "display_analysis": getattr(app_mod, "display_analysis", None),
        "run_ocr": getattr(app_mod, "run_ocr", None),
        "get_ocr": getattr(app_mod, "get_ocr", None),
        "get_rapid_ocr": getattr(app_mod, "get_rapid_ocr", None),
        "_cached_ocr": getattr(app_mod, "_cached_ocr", None),
        "_fast_tesseract_ocr": getattr(app_mod, "_fast_tesseract_ocr", None),
    }
    return names

def render_home():
    
    st = app_mod.st
    CSV_PATH = app_mod.CSV_PATH
    RAPID_AVAILABLE = app_mod.RAPID_AVAILABLE
    PADDLE_AVAILABLE = app_mod.PADDLE_AVAILABLE
    EMAIL_AVAILABLE = app_mod.EMAIL_AVAILABLE
    is_configured = app_mod.is_configured
    load_ingredients = app_mod.load_ingredients
    create_user = app_mod.create_user
    authenticate_user = app_mod.authenticate_user
    change_password = app_mod.change_password
    save_scan_history = app_mod.save_scan_history
    get_scan_history = app_mod.get_scan_history
    make_scan_pdf = app_mod.make_scan_pdf
    make_health_pdf = app_mod.make_health_pdf
    issue_login_token = app_mod.issue_login_token
    drop_login_token = app_mod.drop_login_token
    get_product_specific_alternatives = app_mod.get_product_specific_alternatives
    match_ingredients = app_mod.match_ingredients
    find_high_concern_keywords = app_mod.find_high_concern_keywords
    analyze_risk = app_mod.analyze_risk
    calculate_grade = app_mod.calculate_grade
    display_analysis = app_mod.display_analysis
    run_ocr = app_mod.run_ocr
    get_ocr = app_mod.get_ocr
    get_rapid_ocr = app_mod.get_rapid_ocr
    _cached_ocr = app_mod._cached_ocr
    _fast_tesseract_ocr = app_mod._fast_tesseract_ocr


    st.markdown(
        """
        <section class="home-hero">
            <h1>NutriScan</h1>
            <div class="subtitle">Understand what is inside your food.</div>
            <p>Scan packaged-food ingredient labels, extract text with OCR, and explore ingredient and nutrition insights in one place.</p>
        </section>
        """,
        unsafe_allow_html=True,
    )

    st.divider()

    # Database status
    from modules.supabase_db import _test_supabase_connection
    if _test_supabase_connection():
        st.success("🔹 Database: Supabase (Cloud)")
    else:
        st.info(" Database: Local Storage (Supabase will auto-connect in cloud)")

    st.divider()

    col1, col2, col3 = st.columns(3)

    with col1:

        if st.button(
            "📷 Scan Food",
            width="stretch",
            key="btn_13"
        ):

            if st.session_state.logged_in:

                st.session_state.page = "Scan"

            else:

                st.session_state.page = "Login"

            st.rerun()

    with col2:

        if st.button(
            "🔐 Login",
            width="stretch",
            key="btn_14"
        ):

            st.session_state.page = "Login"
            st.rerun()

    st.divider()

    # CSV check
    if os.path.exists(CSV_PATH):

        try:

            df = load_ingredients()

            st.success(
                "🔹 Ingredient database connected"
            )

            st.info(
                f"Database contains "
                f"**{len(df)} ingredients**."
            )

        except Exception as e:

            st.error(
                "CSV error: " + str(e)
            )

    else:

        st.error(
            "ingredients.csv was not found."
        )

        st.info(
            "Put ingredients.csv inside the "
            "'database' folder next to app.py."
        )

    if RAPID_AVAILABLE:

        st.success(
            "🔹 RapidOCR is available (primary engine, ~1.5 sec per scan)"
        )

    elif PADDLE_AVAILABLE:

        st.success(
            "🔹 PaddleOCR is available"
        )

    elif app_mod.TESSERACT_AVAILABLE:

        st.success(
            "🔹 Tesseract OCR is available (fallback engine)"
        )

    else:

        st.error(
            "🔴 No OCR engine could be imported."
        )
        st.caption("Python: " + str(app_mod.sys.executable))
        st.code(
            "Activate the project venv, then run:\n"
            "pip install -r requirements.txt"
        )

    if EMAIL_AVAILABLE and is_configured():
        st.success(
            "🔹 Email service is configured"
        )
    elif EMAIL_AVAILABLE:
        st.warning(
            "🟡 Email service available but not configured"
        )
    else:
        st.error(
            "🔴 Email service could not be imported."
        )


# ============================================================
# SIGNUP
# ============================================================


def render_signup():
    
    st = app_mod.st
    CSV_PATH = app_mod.CSV_PATH
    RAPID_AVAILABLE = app_mod.RAPID_AVAILABLE
    PADDLE_AVAILABLE = app_mod.PADDLE_AVAILABLE
    EMAIL_AVAILABLE = app_mod.EMAIL_AVAILABLE
    is_configured = app_mod.is_configured
    load_ingredients = app_mod.load_ingredients
    create_user = app_mod.create_user
    authenticate_user = app_mod.authenticate_user
    change_password = app_mod.change_password
    save_scan_history = app_mod.save_scan_history
    get_scan_history = app_mod.get_scan_history
    make_scan_pdf = app_mod.make_scan_pdf
    make_health_pdf = app_mod.make_health_pdf
    issue_login_token = app_mod.issue_login_token
    drop_login_token = app_mod.drop_login_token
    get_product_specific_alternatives = app_mod.get_product_specific_alternatives
    match_ingredients = app_mod.match_ingredients
    find_high_concern_keywords = app_mod.find_high_concern_keywords
    analyze_risk = app_mod.analyze_risk
    calculate_grade = app_mod.calculate_grade
    display_analysis = app_mod.display_analysis
    run_ocr = app_mod.run_ocr
    get_ocr = app_mod.get_ocr
    get_rapid_ocr = app_mod.get_rapid_ocr
    _cached_ocr = app_mod._cached_ocr
    _fast_tesseract_ocr = app_mod._fast_tesseract_ocr


    st.title(
        "📝 Create Account"
    )

    name = st.text_input(
        "Full Name"
    )

    email = st.text_input(
        "Email"
    )

    password = st.text_input(
        "Password",
        type="password"
    )

    confirm = st.text_input(
        "Confirm Password",
        type="password"
    )

    if st.button(
        "Create Account",
        width="stretch",
        key="btn_15"
    ):

        email = email.lower().strip()

        if not name or not email or not password:

            st.error(
                "Please fill in all fields."
            )

        elif password != confirm:

            st.error(
                "Passwords do not match."
            )

        elif len(password) < 6:

            st.error(
                "Password must contain at least 6 characters."
            )

        else:

            success, message = create_user(
                name,
                email,
                password
            )

            if success:

                st.success(
                    message
                )

                st.session_state.page = "Login"

                st.rerun()

            else:

                st.error(
                    message
                )


# ============================================================
# LOGIN
# ============================================================


def render_login():
    
    st = app_mod.st
    CSV_PATH = app_mod.CSV_PATH
    RAPID_AVAILABLE = app_mod.RAPID_AVAILABLE
    PADDLE_AVAILABLE = app_mod.PADDLE_AVAILABLE
    EMAIL_AVAILABLE = app_mod.EMAIL_AVAILABLE
    is_configured = app_mod.is_configured
    load_ingredients = app_mod.load_ingredients
    create_user = app_mod.create_user
    authenticate_user = app_mod.authenticate_user
    change_password = app_mod.change_password
    save_scan_history = app_mod.save_scan_history
    get_scan_history = app_mod.get_scan_history
    make_scan_pdf = app_mod.make_scan_pdf
    make_health_pdf = app_mod.make_health_pdf
    issue_login_token = app_mod.issue_login_token
    drop_login_token = app_mod.drop_login_token
    get_product_specific_alternatives = app_mod.get_product_specific_alternatives
    match_ingredients = app_mod.match_ingredients
    find_high_concern_keywords = app_mod.find_high_concern_keywords
    analyze_risk = app_mod.analyze_risk
    calculate_grade = app_mod.calculate_grade
    display_analysis = app_mod.display_analysis
    run_ocr = app_mod.run_ocr
    get_ocr = app_mod.get_ocr
    get_rapid_ocr = app_mod.get_rapid_ocr
    _cached_ocr = app_mod._cached_ocr
    _fast_tesseract_ocr = app_mod._fast_tesseract_ocr


    st.title(
        "🔐 Login"
    )

    email = st.text_input(
        "Email"
    )

    password = st.text_input(
        "Password",
        type="password"
    )

    if st.button(
        "Login",
        width="stretch",
        key="btn_16"
    ):

        if not email or not password:

            st.error(
                "Enter email and password."
            )

        else:

            user = authenticate_user(
                email,
                password
            )

            if user:

                st.session_state.logged_in = True
                st.session_state.user = user
                st.session_state.page = "Scan"

                # Stay logged in even if the phone reloads the page:
                # the token lives in the URL and restores this session.
                try:
                    _token = issue_login_token(user)
                    st.session_state.login_token = _token
                    st.query_params["auto_login"] = _token
                except Exception:
                    pass

                st.success(
                    "Login successful."
                )

                st.rerun()

            else:

                st.error(
                    "Invalid email or password."
                )

    st.divider()

    if st.button(
        "🔑 Forgot Password?",
        key="btn_17"
    ):

        st.session_state.page = "Forgot"
        st.rerun()

    if st.button(
        "📝 Create new account",
        key="btn_18"
    ):

        st.session_state.page = "Signup"
        st.rerun()


# ============================================================
# FORGOT PASSWORD
# ============================================================


def render_forgot():
    
    st = app_mod.st
    CSV_PATH = app_mod.CSV_PATH
    RAPID_AVAILABLE = app_mod.RAPID_AVAILABLE
    PADDLE_AVAILABLE = app_mod.PADDLE_AVAILABLE
    EMAIL_AVAILABLE = app_mod.EMAIL_AVAILABLE
    is_configured = app_mod.is_configured
    load_ingredients = app_mod.load_ingredients
    create_user = app_mod.create_user
    authenticate_user = app_mod.authenticate_user
    change_password = app_mod.change_password
    save_scan_history = app_mod.save_scan_history
    get_scan_history = app_mod.get_scan_history
    make_scan_pdf = app_mod.make_scan_pdf
    make_health_pdf = app_mod.make_health_pdf
    issue_login_token = app_mod.issue_login_token
    drop_login_token = app_mod.drop_login_token
    get_product_specific_alternatives = app_mod.get_product_specific_alternatives
    match_ingredients = app_mod.match_ingredients
    find_high_concern_keywords = app_mod.find_high_concern_keywords
    analyze_risk = app_mod.analyze_risk
    calculate_grade = app_mod.calculate_grade
    display_analysis = app_mod.display_analysis
    run_ocr = app_mod.run_ocr
    get_ocr = app_mod.get_ocr
    get_rapid_ocr = app_mod.get_rapid_ocr
    _cached_ocr = app_mod._cached_ocr
    _fast_tesseract_ocr = app_mod._fast_tesseract_ocr


    st.title(
        "🔑 Forgot Password"
    )

    st.write(
        "Enter the email registered with NutriScan."
    )

    email = st.text_input(
        "Registered Email"
    )

    if st.button(
        "Generate OTP",
        width="stretch",
        key="btn_19"
    ):

        user = sb_user_exists(email)

        if not user:

            st.error(
                "No account found with this email."
            )

        else:

            otp = _issue_password_reset_otp(email)

            # Email mode validates against the hashed server-side OTP store.
            st.session_state.reset_email = (
                email.lower().strip()
            )

            st.session_state.otp_verified = False

            # ------------------------------------------------
            # SEND OTP VIA EMAIL
            # ------------------------------------------------

            if EMAIL_AVAILABLE and is_configured():
                user_name = sb_get_user_name(email)
                success, message = send_otp_email(
                    email.lower().strip(),
                    otp,
                    user_name
                )
                if success:
                    st.success(
                        "OTP sent! Please check your email."
                    )
                    st.session_state.page = "Verify OTP"
                    st.rerun()
                else:
                    st.error(
                        "Failed to send OTP email: " + message
                    )
            else:
                st.warning(
                    "EMAIL SERVICE NOT CONFIGURED. "
                    "DEMO MODE: Your OTP is shown below."
                )
                st.code(otp)
                st.session_state.otp = otp
                st.session_state.page = "Verify OTP"
                st.rerun()


# ============================================================
# VERIFY OTP
# ============================================================


def render_verify_otp():
    
    st = app_mod.st
    CSV_PATH = app_mod.CSV_PATH
    RAPID_AVAILABLE = app_mod.RAPID_AVAILABLE
    PADDLE_AVAILABLE = app_mod.PADDLE_AVAILABLE
    EMAIL_AVAILABLE = app_mod.EMAIL_AVAILABLE
    is_configured = app_mod.is_configured
    load_ingredients = app_mod.load_ingredients
    create_user = app_mod.create_user
    authenticate_user = app_mod.authenticate_user
    change_password = app_mod.change_password
    save_scan_history = app_mod.save_scan_history
    get_scan_history = app_mod.get_scan_history
    make_scan_pdf = app_mod.make_scan_pdf
    make_health_pdf = app_mod.make_health_pdf
    issue_login_token = app_mod.issue_login_token
    drop_login_token = app_mod.drop_login_token
    get_product_specific_alternatives = app_mod.get_product_specific_alternatives
    match_ingredients = app_mod.match_ingredients
    find_high_concern_keywords = app_mod.find_high_concern_keywords
    analyze_risk = app_mod.analyze_risk
    calculate_grade = app_mod.calculate_grade
    display_analysis = app_mod.display_analysis
    run_ocr = app_mod.run_ocr
    get_ocr = app_mod.get_ocr
    get_rapid_ocr = app_mod.get_rapid_ocr
    _cached_ocr = app_mod._cached_ocr
    _fast_tesseract_ocr = app_mod._fast_tesseract_ocr


    st.title(
        "📩 Verify OTP"
    )

    reset_email = st.session_state.get("reset_email", "")

    # If the browser was fully refreshed, Streamlit session state is gone.
    # Ask for the email again so the server-side OTP can still be verified.
    if not reset_email:
        reset_email = st.text_input(
            "Registered Email",
            key="otp_reset_email"
        ).strip().lower()
    else:
        st.write(
            "OTP for: "
            + reset_email
        )

    otp_input = st.text_input(
        "Enter 6-digit OTP",
        max_chars=6,
        key="otp_code"
    )

    if st.button(
        "Verify OTP",
        width="stretch",
        key="btn_20"
    ):

        if not reset_email:
            st.error(
                "Enter the registered email address first."
            )

        elif _verify_password_reset_otp(reset_email, otp_input):
            st.session_state.reset_email = reset_email
            st.session_state.otp_verified = True
            st.session_state.otp = None
            st.session_state.page = "Reset Password"

            st.success(
                "OTP verified."
            )

            st.rerun()

        else:
            st.error(
                "Invalid or expired OTP. Please request a new code."
            )


# ============================================================
# RESET PASSWORD
# ============================================================


def render_reset_password():
    
    st = app_mod.st
    CSV_PATH = app_mod.CSV_PATH
    RAPID_AVAILABLE = app_mod.RAPID_AVAILABLE
    PADDLE_AVAILABLE = app_mod.PADDLE_AVAILABLE
    EMAIL_AVAILABLE = app_mod.EMAIL_AVAILABLE
    is_configured = app_mod.is_configured
    load_ingredients = app_mod.load_ingredients
    create_user = app_mod.create_user
    authenticate_user = app_mod.authenticate_user
    change_password = app_mod.change_password
    save_scan_history = app_mod.save_scan_history
    get_scan_history = app_mod.get_scan_history
    make_scan_pdf = app_mod.make_scan_pdf
    make_health_pdf = app_mod.make_health_pdf
    issue_login_token = app_mod.issue_login_token
    drop_login_token = app_mod.drop_login_token
    get_product_specific_alternatives = app_mod.get_product_specific_alternatives
    match_ingredients = app_mod.match_ingredients
    find_high_concern_keywords = app_mod.find_high_concern_keywords
    analyze_risk = app_mod.analyze_risk
    calculate_grade = app_mod.calculate_grade
    display_analysis = app_mod.display_analysis
    run_ocr = app_mod.run_ocr
    get_ocr = app_mod.get_ocr
    get_rapid_ocr = app_mod.get_rapid_ocr
    _cached_ocr = app_mod._cached_ocr
    _fast_tesseract_ocr = app_mod._fast_tesseract_ocr


    st.title(
        "🔐 Reset Password"
    )

    reset_email = st.session_state.get("reset_email", "")
    if not reset_email:
        reset_email = st.text_input(
            "Registered Email",
            key="reset_email"
        ).strip().lower()
    else:
        st.caption("Resetting password for: " + reset_email)

    new_password = st.text_input(
        "New Password",
        type="password"
    )

    confirm = st.text_input(
        "Confirm New Password",
        type="password"
    )

    if st.button(
        "Reset Password",
        width="stretch",
        key="btn_21"
    ):

        grant_valid = _has_password_reset_grant(reset_email)

        if not reset_email:

            st.error(
                "Enter the registered email address."
            )

        elif not st.session_state.otp_verified and not grant_valid:

            st.error(
                "OTP verification required. Please verify your OTP again."
            )

        elif len(new_password) < 6:

            st.error(
                "Password must contain at least 6 characters."
            )

        elif new_password != confirm:

            st.error(
                "Passwords do not match."
            )

        else:

            success = change_password(
                reset_email,
                new_password
            )

            if success:

                _consume_password_reset_grant(reset_email)
                st.success(
                    "Password reset successfully."
                )

                st.session_state.otp_verified = False
                st.session_state.reset_email = ""
                st.session_state.page = "Login"

                st.rerun()

            else:

                st.error(
                    "Unable to reset password."
                )


# ============================================================
# SCAN
# ============================================================


def render_scan():
    
    st = app_mod.st
    CSV_PATH = app_mod.CSV_PATH
    RAPID_AVAILABLE = app_mod.RAPID_AVAILABLE
    PADDLE_AVAILABLE = app_mod.PADDLE_AVAILABLE
    EMAIL_AVAILABLE = app_mod.EMAIL_AVAILABLE
    is_configured = app_mod.is_configured
    load_ingredients = app_mod.load_ingredients
    create_user = app_mod.create_user
    authenticate_user = app_mod.authenticate_user
    change_password = app_mod.change_password
    save_scan_history = app_mod.save_scan_history
    get_scan_history = app_mod.get_scan_history
    make_scan_pdf = app_mod.make_scan_pdf
    make_health_pdf = app_mod.make_health_pdf
    issue_login_token = app_mod.issue_login_token
    drop_login_token = app_mod.drop_login_token
    get_product_specific_alternatives = app_mod.get_product_specific_alternatives
    match_ingredients = app_mod.match_ingredients
    find_high_concern_keywords = app_mod.find_high_concern_keywords
    analyze_risk = app_mod.analyze_risk
    calculate_grade = app_mod.calculate_grade
    display_analysis = app_mod.display_analysis
    run_ocr = app_mod.run_ocr
    get_ocr = app_mod.get_ocr
    get_rapid_ocr = app_mod.get_rapid_ocr
    _cached_ocr = app_mod._cached_ocr
    _fast_tesseract_ocr = app_mod._fast_tesseract_ocr


    st.markdown(
        "<div class=\"nutri-hero\"><h1>NutriScan</h1><p>Scan a food label · Saved to your history automatically</p></div>",
        unsafe_allow_html=True,
    )

    if not st.session_state.logged_in:

        st.warning(
            "Please login first."
        )

        st.session_state.page = "Login"

        st.rerun()

    # --------------------------------------------------------
    # DATABASE
    # --------------------------------------------------------

    try:

        df = load_ingredients()

    except Exception as e:

        st.error(
            "Database error: " + str(e)
        )

        st.stop()

    if df is None:

        st.error(
            "ingredients.csv was not found."
        )

        st.info(
            "Create this file:\n\n"
            "NutriScan/database/ingredients.csv"
        )

        st.stop()

    # --------------------------------------------------------
    # OCR CHECK
    # --------------------------------------------------------

    if not OCR_AVAILABLE:

        st.error(
            "OCR engine is not available."
        )

        st.caption("Python: " + str(app_mod.sys.executable))
        st.code(
            "Use NutriScan's virtual environment and run:\n"
            "pip install -r requirements.txt\n"
            "streamlit run app.py"
        )

        st.stop()

    # Preload the OCR model in the background so scanning starts instantly
    if not st.session_state.get("ocr_warmup_started", False):
        st.session_state.ocr_warmup_started = True
        import threading
        threading.Thread(target=_warmup_ocr, daemon=True).start()

    # --------------------------------------------------------
    # Upload or capture once; selecting an image starts OCR and saves the scan automatically.
    upload_version = st.session_state.setdefault("scan_upload_version", 0)
    if st.session_state.get("analysis_result") and st.button("＋ Scan another product", key=f"new_scan_{upload_version}"):
        st.session_state.scan_upload_version = upload_version + 1
        st.session_state.analysis_result = None
        st.session_state.ocr_text = ""
        st.session_state.last_scanned_image_hash = ""
        st.session_state.scan_image_bytes = b""
        st.session_state.scan_image_name = ""
        st.session_state.nutribot_messages = []
        token = st.session_state.get("login_token")
        token_store = getattr(app_mod, "_LOGIN_TOKENS", {})
        if token in token_store:
            token_store[token].setdefault("snapshot", {}).update({
                "scan_image_bytes": b"",
                "scan_image_name": "",
            })
        st.rerun()

    st.markdown("### Add an ingredient photo")
    st.caption("Choose one of the two options below. NutriScan will start the ingredient scan after you select or take a photo.")
    uploaded_file = st.file_uploader(
        "Option 1 · Choose a photo from your device",
        type=["jpg", "jpeg", "png", "webp"],
        help="Select a clear, close photo of the ingredients list from your phone or computer.",
        key=f"scan_image_{upload_version}",
    )
    st.caption("Tap **Browse files** to select an ingredient photo already saved on your device.")
    camera_file = st.camera_input(
        "Option 2 · Take a photo with your camera",
        help="Tap Take Photo, then allow camera access if your browser asks.",
        key=f"scan_camera_{upload_version}",
    )
    st.caption("Tap **Take Photo** to capture a new ingredient photo with your camera.")
    st.caption("Camera unavailable? Allow camera access in your browser settings. Phones may require NutriScan to be opened over HTTPS. You can always use Option 1.")

    active_file = camera_file if camera_file is not None else uploaded_file
    if active_file is not None:
        image_bytes = active_file.getvalue()
        image_name = getattr(active_file, "name", "food_label.jpg")
        st.session_state.scan_image_bytes = image_bytes
        st.session_state.scan_image_name = image_name

        # Save only the current user's latest image in the existing in-memory
        # mobile restore snapshot. This lets a reconnect during OCR resume it.
        token = st.session_state.get("login_token")
        token_store = getattr(app_mod, "_LOGIN_TOKENS", {})
        token_record = token_store.get(token) if token else None
        if token_record is not None:
            token_record.setdefault("snapshot", {}).update({
                "page": "Scan",
                "scan_image_bytes": image_bytes,
                "scan_image_name": image_name,
            })
    else:
        image_bytes = st.session_state.get("scan_image_bytes", b"")
        image_name = st.session_state.get("scan_image_name", "food_label.jpg")
        if image_bytes:
            active_file = _RestoredUpload(image_bytes, image_name)

    if image_bytes:
        # Keep the user's original image visible during processing and on
        # subsequent reruns, including when the scan result is already cached.
        try:
            preview_image = Image.open(io.BytesIO(image_bytes)).copy()
            st.image(preview_image, caption="Uploaded food label", width=480)
        except Exception:
            st.error("The selected file is not a readable image. Please choose a clear JPG, PNG, or WEBP label photo.")
            st.stop()
    image_hash = hashlib.sha256(image_bytes).hexdigest() if image_bytes else ""
    current_result = st.session_state.get("analysis_result") or {}
    result_hash = current_result.get("image_hash")
    if image_hash and current_result and (
        (result_hash is not None and result_hash != image_hash)
        or image_hash != st.session_state.get("last_scanned_image_hash")
    ):
        st.session_state.analysis_result = None
        st.session_state.nutribot_messages = []
    if active_file is not None and image_hash != st.session_state.get("last_scanned_image_hash"):
        # Prevent double-clicks while scanning
        if st.session_state.get("is_scanning", False):
            # Check if scan has been running too long (stuck)
            import time
            scan_start = st.session_state.get("scan_start_time", 0)
            if scan_start and (time.time() - scan_start) > 60:  # 1 minute
                # Reset stuck scan
                st.session_state.is_scanning = False
                st.session_state.scan_start_time = 0
                st.warning("Previous scan was stuck. Starting new scan...")
            else:
                st.warning("⏳ Scan already in progress. Please wait...")
                st.stop()

        if not image_bytes:
            st.error("The selected image is empty.")
            st.stop()

        # Set scanning flag + start time (so stuck scans auto-reset)
        import time
        st.session_state.is_scanning = True
        st.session_state.scan_start_time = time.time()
        scan_status = None
        scan_stage = "validating the uploaded image"

        try:
            scan_status = st.status(
                "Step 1/4: Scanning the uploaded ingredient label...",
                state="running",
                expanded=False,
            )
            try:
                Image.open(io.BytesIO(image_bytes)).verify()
            except Exception:
                scan_status.update(label="Uploaded image could not be opened", state="error")
                st.error("Unable to open image.")
                st.stop()
            st.divider()

            # First use the cached primary OCR pass on the complete image.
            # The slower crop/ensemble path is only needed when this pass
            # cannot isolate a readable Ingredients section.
            crop_bytes = None
            crop_note = ""
            scan_stage = "reading and filtering the uploaded label"
            scan_status.update(
                label="Step 1/4: Reading the label and locating its Ingredients section...",
                state="running",
            )
            texts, ocr_error = run_ocr(active_file)
            ocr_text = extract_ingredient_section("\n".join(texts)) if texts else None

            if not ocr_text and RAPID_AVAILABLE:
                scan_stage = "checking a close-up of the ingredient panel"
                scan_status.update(
                    label="Step 2/4: Checking a close-up of the ingredient panel...",
                    state="running",
                )
                try:
                    _crop_image, crop_bytes, _crop_bounds, crop_error = isolate_ingredient_region(
                        image_bytes, get_rapid_ocr()
                    )
                    crop_note = crop_error or ""
                    if crop_bytes:
                        ocr_text = read_ingredient_section_ocr(
                            crop_bytes, get_rapid_ocr(), _fast_tesseract_ocr
                        )
                except Exception as crop_error:
                    crop_note = f"The close-up OCR retry was unavailable: {crop_error}"

            if not ocr_text and ocr_error and not RAPID_AVAILABLE:
                scan_status.update(label="OCR could not read this image", state="error")
                st.error("OCR Error:")
                st.code(ocr_error)

            if not ocr_text:
                scan_status.update(label="Ingredient section not found", state="error")
                st.warning("NutriScan did not find a readable Ingredients heading, so it did not analyze other text or dates as ingredients.")
                st.info(crop_note or "Upload a closer, sharper photo that includes the Ingredients heading and the full ingredient list. Or enter the ingredient text below to continue.")
                with st.form("scan_manual_ingredient_fallback"):
                    manual_ingredients = st.text_area(
                        "Ingredients only",
                        placeholder="Paste or type only the ingredient list from the package.",
                        height=100,
                    )
                    manual_submit = st.form_submit_button("Analyze entered ingredients", type="primary")
                if not manual_submit:
                    st.stop()
                if not manual_ingredients.strip():
                    st.warning("Enter the ingredient list before starting analysis.")
                    st.stop()
                ocr_text = "Ingredients: " + " ".join(manual_ingredients.split())
                texts = [ocr_text]
                scan_status.update(label="Step 2/4: Using the ingredient text you entered...", state="running")
                st.info("Using the ingredient text you entered; unrelated package text was not included.")

            st.caption("Ingredient text was isolated for analysis; dates and unrelated package text are excluded.")
            st.session_state.ocr_text = ocr_text

            scan_status.update(label="Step 3/4: Matching ingredients and checking screening terms...", state="running")

            # Start a fresh NutriBot conversation for each new scan.
            st.session_state.nutribot_messages = []
            st.session_state.show_food_alternatives = False
            st.session_state.alternative_query = ""
            st.session_state.smart_swap_product_name = ""

            # ----------------------------------------------------
            # MATCH INGREDIENTS
            # ----------------------------------------------------
            scan_stage = "matching ingredient names"
            matched = match_ingredients(
                ocr_text,
                df
            )

            # ----------------------------------------------------
            # SCREENING FLAGS AND GRADE
            # ----------------------------------------------------
            scan_stage = "checking screening terms and grade"
            scan_status.update(label="Step 3/4: Calculating the label grade...", state="running")
            keyword_matches = find_high_concern_keywords(ocr_text)
            grade = calculate_grade(matched, keyword_matches)[0]

        except Exception as scan_error:
            if scan_status is not None:
                scan_status.update(label=f"Scan stopped while {scan_stage}", state="error")
            st.session_state.last_scanned_image_hash = ""
            st.error(f"NutriScan could not finish this scan while {scan_stage}.")
            st.exception(scan_error)
            st.info("Your uploaded image is still available above. You can retry the scan or upload a clearer ingredient-label photo.")
            st.stop()

        finally:
            # Always reset scanning flag
            st.session_state.is_scanning = False
            st.session_state.scan_start_time = 0

        scan_status.update(label="Step 4/4: Preparing analysis and saving scan...", state="running")

        # ----------------------------------------------------
        # Build immediate offline analysis and persist the scan.
        # ----------------------------------------------------
        import concurrent.futures
        from modules.ai import _offline_analysis, get_ai_provider_status

        try:
            immediate_analysis = _offline_analysis(matched, keyword_matches)
        except Exception as analysis_error:
            immediate_analysis = (
                "Ingredient matching completed, but the detailed review could not be prepared. "
                "The grade and recognized ingredients are still available above."
            )
            st.warning(f"Detailed review note: {analysis_error}")
        try:
            provider_status = get_ai_provider_status()
        except Exception:
            provider_status = {"provider": "Offline", "ready": False}

        try:
            save_ok, save_message = save_scan_history(
                st.session_state.user["email"],
                image_name,
                image_bytes,
                ocr_text,
                matched,
                keyword_matches,
                ""  # AI result saved later
            )
        except Exception as history_error:
            save_ok, save_message = False, str(history_error)

        if save_ok:
            st.success("Image and scan saved to your history.")
        else:
            st.error("The analysis finished, but the scan could not be saved: " + str(save_message))

        # ----------------------------------------------------
        # SHOW A COMPLETE LOCAL ANALYSIS IMMEDIATELY. If a cloud
        # provider is configured, let it refine the text in the
        # background without delaying scan results.
        # ----------------------------------------------------
        def _run_ai_background():
            """Optionally refine the already-visible offline analysis."""
            try:
                return ask_ai(matched, keyword_matches)
            except Exception as e:
                return (
                    "The local analysis engine could not build "
                    "this report.\n\n"
                    f"Technical detail: {str(e)}"
                )

        # Store the matched data for AI context
        st.session_state._ai_matched = matched
        st.session_state._ai_ocr_text = ocr_text

        # Only start a background request for a configured online provider.
        # Offline mode already has a complete result and needs no extra wait.
        if provider_status.get("provider") != "Offline" and provider_status.get("ready"):
            if "ai_executor" not in st.session_state:
                st.session_state.ai_executor = concurrent.futures.ThreadPoolExecutor(max_workers=2)
            st.session_state.ai_future = st.session_state.ai_executor.submit(_run_ai_background)
        else:
            st.session_state.ai_future = None

        # ----------------------------------------------------
        # SHOW LOCAL RESULTS IMMEDIATELY WITH PROGRESS
        # ----------------------------------------------------
        st.session_state.analysis_result = {
            "ocr_text": ocr_text,
            "matched": matched,
            "keyword_matches": keyword_matches,
            "ai_result": immediate_analysis,
            "image_hash": image_hash,
        }
        # Mark the image done only after the complete results have been put in
        # session state, so a mobile reconnect during processing safely retries.
        st.session_state.last_scanned_image_hash = image_hash
        scan_status.update(
            label=f"Scan complete — {len(matched)} matched ingredients · Grade {grade}",
            state="complete",
        )

        # AI status is shown by the live "AI Analysis" section below,
        # which updates itself without stored widgets or full reloads.


    # Results live outside image processing: Streamlit reruns the
    # script on chat input and text changes. Session state keeps the scan alive.
    result = st.session_state.get("analysis_result")
    if result and result.get("ocr_text"):
        ocr_text = result.get("ocr_text", "")
        matched = result.get("matched", [])
        keyword_matches = result.get("keyword_matches", [])
        ai_result = result.get("ai_result", "")

        st.divider()
        st.subheader("Your scan")
        grade, grade_desc, grade_color = calculate_grade(matched, keyword_matches)
        st.markdown(
            f"<div style='padding:16px 20px;margin:10px 0;border-radius:16px;"
            f"background:linear-gradient(110deg,#142B6F,#080F25);border:1px solid {grade_color};'>"
            f"<span style='font-size:30px;font-weight:800;color:{grade_color};'>{grade}</span>"
            f"<span style='padding-left:14px;color:#FFFFFF;font-weight:650;'>Label screening priority</span>"
            f"<div style='color:#D7E4FF;margin-top:5px;'>{grade_desc}</div></div>",
            unsafe_allow_html=True,
        )
        st.caption("This A–D grade prioritizes label text for review. It is not a clinical or toxicological health score; an ingredient photo cannot show dose or prove a legal violation.")
        st.caption("Evidence for each matched additive and regulatory finding is shown in its detail panel, with official FSSAI or other jurisdiction links where available. ICMR-NIN diet guidance is used for the separate meal and hydration features, not as a chemical-safety rating.")
        with st.expander("Why did this label get this grade?", expanded=True):
            if grade == "A":
                st.info("No prioritized screening terms matched the text NutriScan recognized. This is not proof that every ingredient was read or that the product is risk-free.")
            elif grade == "B":
                st.info("At least one recognized ingredient is in a nutrition or exposure consideration category. Review the ingredient and its evidence below; this grade does not estimate your exposure.")
            elif grade == "C":
                st.warning("A screening-list term was recognized. Check the matched text and evidence below. OCR can misread text, and a match alone does not prove harm or a rule violation.")
            else:
                st.warning("A higher-priority reference tier matched. Verify the ingredient name, product category, source note, and applicable conditions shown below. A text match is a review signal, not a legal finding.")

        # Put the most decision-relevant additive matches before the complete
        # ingredient list so that common concerns such as palm oil are visible.
        from modules.scan_analysis import scan_additives as _scan_additives, additive_database_size as _additive_database_size
        priority_hits = _scan_additives(ocr_text)
        if priority_hits:
            st.markdown("#### Priority findings")
            st.dataframe([{
                "Matched substance / ingredient": hit.get("name", "Unidentified substance"),
                "Screening category": hit.get("tier_label", "Identified"),
                "Label text matched": hit.get("matched_term", ""),
                "Type": hit.get("functional_class", hit.get("category", "")),
                "Evidence note": hit.get("evidence", ""),
            } for hit in priority_hits], hide_index=True, width="stretch")
            database_count, _term_count = _additive_database_size()
            st.caption(f"All {len(priority_hits)} matched entries from the {database_count}-substance additive/contaminant reference database are listed above. ‘Exposure-dependent’ and ‘identified’ do not mean harmful; check each entry's evidence and country/category rules below.")
        elif matched:
            st.info("No terms matched in the additive/watchlist screening database. Recognized label ingredients are shown below; database gaps and unclear OCR can still miss substances.")
        if matched:
            st.success(f"Recognized {len(matched)} ingredient name(s) in the label text.")
            with st.expander("Matched ingredient names", expanded=False):
                st.dataframe([{
                    "Ingredient": item.get("ingredient", "Unknown"),
                    "Type": item.get("category", "Not classified"),
                    "Text match": item.get("match_score", 0),
                    "Match confidence": item.get("match_confidence", "Review"),
                } for item in matched], hide_index=True, width="stretch")
        else:
            st.info("No ingredient name matched confidently. Check the label text below.")
        if keyword_matches:
            st.warning("Screening flags in the label text: " + ", ".join(keyword_matches) + ". This is not proof of amount, harm, or a regulatory violation.")
        else:
            st.caption("No terms from NutriScan's current screening list were matched. This is not a guarantee that a product is risk-free.")
        from modules.scan_analysis import _render_additive_panel as _render_scan_additives
        _render_scan_additives(ocr_text, keyword_matches)
        with st.expander("View text read from the label", expanded=False):
            st.text(ocr_text)

        st.subheader("Ingredient Analysis & NutriBot")
        # ----------------------------------------------------
        # AI RESULTS - a small section that refreshes BY ITSELF
        # (Streamlit fragment) instead of reloading the whole page.
        # This removes the "page refreshing" feeling on mobile.
        # ----------------------------------------------------
        @st.fragment(run_every=3)
        def _render_ai_analysis():
            fut = st.session_state.get("ai_future")
            if fut is not None and fut.done():
                try:
                    st.session_state.analysis_result["ai_result"] = fut.result()
                except Exception as e:
                    st.session_state.analysis_result["ai_result"] = (
                        f"AI analysis failed: {str(e)}"
                    )
                st.session_state.ai_future = None

            ai = (st.session_state.get("analysis_result") or {}).get(
                "ai_result", ""
            )
            st.divider()
            from modules.ai import get_ai_provider_status
            provider = get_ai_provider_status()
            st.subheader(f"Ingredient Analysis · {provider['provider']}")
            pending_future = st.session_state.get("ai_future")
            if pending_future is not None and not pending_future.done():
                st.caption("The full offline ingredient review is shown now. Optional AI refinement is still running in the background.")
            if provider["provider"] != "Offline":
                st.caption("Provider selection is set in .env. Only recognized ingredient names and classes are sent; the image, profile, and full OCR text are not.")
                if not provider["ready"]:
                    st.caption("Provider not configured (an API key and NUTRISCAN_AI_MODEL are required), so the analysis uses the offline fallback.")
            else:
                st.caption("Offline analysis is active. To use OpenAI, Groq, or OpenRouter, configure NUTRISCAN_AI_PROVIDER, its API key, and NUTRISCAN_AI_MODEL in .env.")
            if ai and not ai.startswith("⏳"):
                st.markdown(ai)
            else:
                st.info(
                    "⏳ AI analysis in progress... the result will appear "
                    "here automatically, without reloading the page."
                )

        _render_ai_analysis()

        # Keep ai_result fresh for the NutriBot context below
        ai_result = (st.session_state.get("analysis_result") or {}).get(
            "ai_result", ai_result
        )

        st.divider()
        st.subheader(" Ask NutriBot — Your Health Assistant")

        st.warning(
            "⚠️ MEDICAL DISCLAIMER: NutriBot provides general health and nutrition information only. "
            "It does NOT provide medical advice, diagnosis, or treatment. "
            "Always consult a qualified doctor or healthcare professional for medical concerns, "
            "before making dietary changes, or if you have existing health conditions. "
            "In case of emergency, call your local emergency services immediately.",
            icon="⚠️",
        )

        # Show collected scan data
        product_name = st.session_state.get("smart_swap_product_name", "")
        with st.expander("📊 Collected Scan Data", expanded=False):
            grade, grade_desc, grade_color = calculate_grade(matched, keyword_matches)
            st.markdown(f"**Grade:** {grade} — {grade_desc}")
            st.markdown(f"**Product:** {product_name or 'Not specified'}")
            st.markdown(f"**Matched Ingredients:** {len(matched)}")
            if matched:
                for item in matched:
                    st.write(f"- {item.get('ingredient', 'Unknown')} ({item.get('category', 'N/A')}) — {item.get('match_score', 0)}% match")
            st.markdown(f"**Concern Keywords:** {', '.join(keyword_matches) if keyword_matches else 'None'}")

        if "nutribot_messages" not in st.session_state:
            st.session_state.nutribot_messages = []

        for msg in st.session_state.nutribot_messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        question = st.chat_input(
            "Type your message...",
            key="nutribot_chat_input",
        )
        if question:
            st.session_state.nutribot_messages.append({"role": "user", "content": question})
            conversation = "\n\n".join(
                f"{m['role'].upper()}: {m['content']}"
                for m in st.session_state.nutribot_messages[-8:]
            )
            product_name = st.session_state.get("smart_swap_product_name", "")

            # Calculate grade for context
            grade, grade_desc, grade_color = calculate_grade(matched, keyword_matches)

            # Format matched ingredients for better AI understanding
            matched_ingredients_text = ""
            if matched:
                matched_ingredients_text = "\n".join([
                    f"- {item.get('ingredient', 'Unknown')} (Category: {item.get('category', 'N/A')}, Match: {item.get('match_score', 0)}%)"
                    for item in matched
                ])
            else:
                matched_ingredients_text = "No ingredients matched."

            # Format concern keywords
            concern_keywords_text = ", ".join(keyword_matches) if keyword_matches else "None"

            context = (
                "You are NutriBot, a comprehensive health and nutrition assistant for NutriScan. "
                "You provide evidence-based information on: nutrition, food ingredients, healthy alternatives, "
                "Indian superfoods (millets, fruits, vegetables, ghee, pulses), vegetarian nutrition, "
                "hydration, immunity, digestion, weight management, and general wellness.\n\n"
                "GUIDELINES:\n"
                "- Provide accurate, science-based health and nutrition information\n"
                "- Reference ICMR, WHO, and established nutritional guidelines where relevant\n"
                "- Promote whole foods, millets, fruits, vegetables, and balanced vegetarian diets\n"
                "- Suggest practical, affordable Indian food alternatives\n"
                "- Be specific and actionable in your recommendations\n"
                "- If information is insufficient or uncertain, clearly state the limitations\n"
                "- Never diagnose diseases, prescribe treatments, or replace professional medical advice\n"
                "- If the user asks about a medical condition, recommend consulting a doctor\n"
                "- Always include a brief health disclaimer for medical topics\n"
                "- Use simple, clear language that anyone can understand\n\n"
                f"Current scan context:\n"
                f"Product: {product_name}\n"
                f"Health Grade: {grade} ({grade_desc})\n"
                "Use the recognized ingredient list below for scan-specific questions; "
                "raw OCR label text is not included in this chat context.\n\n"
                f"Matched ingredients ({len(matched)} found):\n{matched_ingredients_text}\n\n"
                f"High-concern keywords detected: {concern_keywords_text}\n\n"
                f"AI analysis: {str(ai_result)[:3000]}\n\n"
                f"Conversation history:\n{conversation}\n\n"
                "Answer the user's latest question helpfully and safely. "
                "You can analyze the grade, explain why the product received it, "
                "suggest healthier alternatives, and provide general health guidance."
            )
            with st.spinner("NutriBot is preparing a health-focused answer..."):
                    answer = None
                    brain_used = None

                    # Configured AI providers can answer open-ended questions;
                    # Ollama and the offline topic guide remain available as fallbacks.
                    if not answer:
                        try:
                            from modules.ai import answer_nutribot
                            answer = answer_nutribot(
                                question,
                                context=context,
                                conversation=conversation,
                            )
                            if answer:
                                brain_used = "cloud"
                        except Exception:
                            answer = None

                    # --------------------------------------------
                    # LAYER 1: Ollama local AI (no internet needed)
                    # --------------------------------------------
                    if not answer:
                        try:
                            from modules.offline_brain import ask_ollama
                            answer = ask_ollama(question, context[:2500])
                            brain_used = "ollama"
                        except Exception:
                            answer = None

                    # --------------------------------------------
                    # LAYER 2: built-in knowledge base (always works)
                    # --------------------------------------------
                    if not answer:
                        try:
                            from modules.offline_brain import offline_answer
                            answer = offline_answer(
                                question,
                                grade=grade,
                                matched=matched,
                                keywords=keyword_matches,
                            )
                            if answer:
                                brain_used = "offline"
                        except Exception:
                            answer = None

                    if not answer:
                        answer = (
                            "I don't have a reliable offline answer for that one yet. "
                            "I can still explain your scan, ingredient names, the grade, "
                            "nutrition, hydration, recipes, or food alternatives. For "
                            "open-ended questions beyond the built-in guide, configure "
                            "an AI provider in NutriScan's .env settings."
                        )

                    if brain_used == "ollama":
                        answer += "\n\n*💻 Answered by local offline AI*"
                    elif brain_used == "offline":
                        answer += "\n\n*📚 Answered from built-in health guide (offline)*"
                    elif brain_used == "cloud":
                        answer += "\n\n*☁️ Answered by your configured AI provider*"

                    if any(word in question.lower() for word in ["disease", "pain", "symptom", "medicine", "treatment", "diagnosis", "cancer", "diabetes", "blood pressure", "heart"]):
                        answer += "\n\n⚠️ **Reminder:** This is general information only. Please consult a qualified healthcare professional for medical advice."
            st.session_state.nutribot_messages.append({"role": "assistant", "content": answer})
            st.rerun()




# ============================================================
# DIET RECOMMENDATION
# ============================================================


def render_diet():
    
    st = app_mod.st
    CSV_PATH = app_mod.CSV_PATH
    RAPID_AVAILABLE = app_mod.RAPID_AVAILABLE
    PADDLE_AVAILABLE = app_mod.PADDLE_AVAILABLE
    EMAIL_AVAILABLE = app_mod.EMAIL_AVAILABLE
    is_configured = app_mod.is_configured
    load_ingredients = app_mod.load_ingredients
    create_user = app_mod.create_user
    authenticate_user = app_mod.authenticate_user
    change_password = app_mod.change_password
    save_scan_history = app_mod.save_scan_history
    get_scan_history = app_mod.get_scan_history
    make_scan_pdf = app_mod.make_scan_pdf
    make_health_pdf = app_mod.make_health_pdf
    issue_login_token = app_mod.issue_login_token
    drop_login_token = app_mod.drop_login_token
    get_product_specific_alternatives = app_mod.get_product_specific_alternatives
    match_ingredients = app_mod.match_ingredients
    find_high_concern_keywords = app_mod.find_high_concern_keywords
    analyze_risk = app_mod.analyze_risk
    calculate_grade = app_mod.calculate_grade
    display_analysis = app_mod.display_analysis
    run_ocr = app_mod.run_ocr
    get_ocr = app_mod.get_ocr
    get_rapid_ocr = app_mod.get_rapid_ocr
    _cached_ocr = app_mod._cached_ocr
    _fast_tesseract_ocr = app_mod._fast_tesseract_ocr


    st.title("Diet Recommendation")
    st.caption("Simple daily food guidance based on ICMR-NIN references")

    st.divider()

    st.markdown("### Enter Your Details")

    col1, col2, col3 = st.columns(3)

    with col1:
        diet_age = st.number_input("Age (years)", min_value=1, max_value=120, value=25, step=1)

    with col2:
        diet_gender = st.selectbox("Gender", ["Male", "Female"])

    with col3:
        diet_disease = st.selectbox("Health Condition", ["None", "Diabetes", "Hypertension", "Anemia", "Obesity", "Heart Disease", "Kidney Disease", "Thyroid"])

    st.divider()

    if st.button("Get My Diet Plan", width="stretch", key="btn_diet_plan"):

        from modules.diet_recommender import get_nutrient_requirements, get_diet_recommendations, get_foods_to_avoid

        disease = None if diet_disease == "None" else diet_disease

        nutrients = get_nutrient_requirements(diet_age, diet_gender, disease)
        recommendations = get_diet_recommendations(diet_age, diet_gender, disease)
        foods_to_avoid = get_foods_to_avoid(disease)

        # Treat malformed/legacy helper returns as unavailable data. In
        # particular, bool is a subclass of int but is not a nutrient map.
        if not isinstance(nutrients, dict):
            nutrients = {
                "applicable": False,
                "note": "Nutrient data was unavailable. Please try again or update the diet reference data.",
            }
        if not isinstance(recommendations, dict):
            recommendations = {
                "applicable": False,
                "note": "Food recommendations were unavailable. Please try again.",
                "food_groups": {},
            }
        if not isinstance(foods_to_avoid, (list, tuple)):
            foods_to_avoid = []

        st.session_state["diet_result"] = {
            "age": diet_age, "gender": diet_gender, "disease": diet_disease,
            "nutrients": nutrients, "recommendations": recommendations,
            "foods_to_avoid": foods_to_avoid,
        }

        st.divider()
        st.divider()
        st.markdown("### Daily food targets")
        st.caption(recommendations.get("note", ""))
        if recommendations.get("applicable") is True:
            food_groups = recommendations.get("food_groups", {})
            for category, details in food_groups.items():
                with st.container(border=True):
                    st.markdown(f"**{category}**  ·  **{details['amount']} per day**")
                    st.write(details["examples"])
            st.markdown("### Simple meal ideas")
            for idea in recommendations.get("meal_ideas", []):
                st.write(f"• {idea}")
            st.markdown("### Helpful daily habits")
            for habit in recommendations.get("daily_habits", []):
                st.write(f"• {habit}")
            st.markdown("### Nutrient reference")
            st.caption("ICMR-NIN 2020 estimated average requirements (EAR) for healthy adults doing sedentary work. These are reference values, not a test of your diet.")
            nutrient_units = {
                "calories": ("Energy", "kcal/day"), "protein": ("Protein", "g/day"),
                "iron": ("Iron", "mg/day"), "calcium": ("Calcium", "mg/day"),
                "vitamin_c": ("Vitamin C", "mg/day"), "vitamin_a": ("Vitamin A", "µg/day"),
                "folic_acid": ("Folate", "µg DFE/day"), "zinc": ("Zinc", "mg/day"),
                "vitamin_d": ("Vitamin D", "IU/day"),
            }
            for key, (label, unit) in nutrient_units.items():
                raw_value = nutrients.get(key)
                if isinstance(raw_value, (int, float)) and not isinstance(raw_value, bool):
                    value = f"{raw_value:g}"
                else:
                    value = str(raw_value).strip() if raw_value not in (None, "") else "Not available"
                st.write(f"**{label}:** {value} {unit}")
            st.caption("The plate is a 2,000 kcal reference. Your energy needs change with body size and activity. A health condition can require a different plan; ask your doctor or registered dietitian before restricting foods.")
            st.info("**How to read this:** Food-group amounts are daily planning examples, not a strict menu. Nutrient values are reference requirements, not a blood test or a measurement of what you ate. Pick a variety of foods from the groups and ask a qualified professional to adapt the plan for a medical condition.")
            st.markdown("Sources: [ICMR-NIN Dietary Guidelines for Indians 2024](https://www.nin.res.in/dietaryguidelines/pdfjs/locale/DGI24thJune2024fin.pdf) · [ICMR-NIN Nutrient Requirements, RDA and EAR 2020](https://www.nin.res.in/rdabook/brief_note.pdf)")
        else:
            st.info(nutrients.get("note") or recommendations.get("note") or "A tailored plan is needed for your age group.")

        st.divider()
        st.markdown("### General foods to limit")
        for food in foods_to_avoid:
            st.write(f"• {food}")


# ============================================================
# HEALTH REPORT (Hydration + Diet + Chat — PDF download)
# ============================================================


def render_health_report():
    
    st = app_mod.st
    CSV_PATH = app_mod.CSV_PATH
    RAPID_AVAILABLE = app_mod.RAPID_AVAILABLE
    PADDLE_AVAILABLE = app_mod.PADDLE_AVAILABLE
    EMAIL_AVAILABLE = app_mod.EMAIL_AVAILABLE
    is_configured = app_mod.is_configured
    load_ingredients = app_mod.load_ingredients
    create_user = app_mod.create_user
    authenticate_user = app_mod.authenticate_user
    change_password = app_mod.change_password
    save_scan_history = app_mod.save_scan_history
    get_scan_history = app_mod.get_scan_history
    make_scan_pdf = app_mod.make_scan_pdf
    make_health_pdf = app_mod.make_health_pdf
    issue_login_token = app_mod.issue_login_token
    drop_login_token = app_mod.drop_login_token
    get_product_specific_alternatives = app_mod.get_product_specific_alternatives
    match_ingredients = app_mod.match_ingredients
    find_high_concern_keywords = app_mod.find_high_concern_keywords
    analyze_risk = app_mod.analyze_risk
    calculate_grade = app_mod.calculate_grade
    display_analysis = app_mod.display_analysis
    run_ocr = app_mod.run_ocr
    get_ocr = app_mod.get_ocr
    get_rapid_ocr = app_mod.get_rapid_ocr
    _cached_ocr = app_mod._cached_ocr
    _fast_tesseract_ocr = app_mod._fast_tesseract_ocr


    st.title("Health Report")
    st.caption("Your complete health summary — hydration, diet, and NutriBot chat")

    if not st.session_state.logged_in:
        st.warning("Please login first.")
        st.session_state.page = "Login"
        st.rerun()

    user = st.session_state.user
    hydration_result = st.session_state.get("hydration_result")
    diet_result = st.session_state.get("diet_result")
    if not isinstance(diet_result, dict):
        diet_result = None

    col1, col2 = st.columns(2)
    with col1:
        if hydration_result:
            st.markdown("### 💧 Hydration Summary")
            target_liters = hydration_result.get("total_liters")
            st.metric("General daily reference", f"{target_liters:.1f} L" if isinstance(target_liters, (int, float)) else "Clinician guidance")
            if isinstance(target_liters, (int, float)):
                st.metric("Approx. 250 ml glasses", f"{hydration_result.get('glasses', target_liters * 4):.0f}")
            st.write(f"**Guidance:** {hydration_result.get('guidance', 'ICMR-NIN general healthy-adult reference')} | **Age:** {hydration_result.get('age', 'Not recorded')}")
        else:
            st.info("No hydration calculation yet. Go to **Hydration Calculator** and calculate your water needs.")
    with col2:
        if diet_result:
            st.markdown("### 🔷 Diet Summary")
            diet_nutrients = diet_result.get("nutrients")
            diet_nutrients = diet_nutrients if isinstance(diet_nutrients, dict) else {}
            calorie_value = diet_nutrients.get("calories")
            protein_value = diet_nutrients.get("protein")
            st.metric("Daily Calories", f"{calorie_value:g} kcal" if isinstance(calorie_value, (int, float)) and not isinstance(calorie_value, bool) else "Not available")
            st.metric("Protein", f"{protein_value:g} g" if isinstance(protein_value, (int, float)) and not isinstance(protein_value, bool) else "Not available")
            st.write(f"**Age:** {diet_result.get('age', 'Not recorded')} yrs | **Condition:** {diet_result.get('disease', 'Not recorded')}")
        else:
            st.info("No diet plan yet. Go to **Diet Recommendation** and get your personalized plan.")

    st.divider()

    try:
        scans = get_scan_history(user["email"])
        pdf_data = make_health_pdf(
            user["name"], user["email"], hydration_result, diet_result,
            st.session_state.get("nutribot_messages", []), scan_count=len(scans),
        )
        if pdf_data:
            st.download_button(
                "📄 Download Complete Health Report (PDF)",
                data=pdf_data,
                file_name=f"NutriScan_Health_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                mime="application/pdf",
                key="download_health_pdf",
                width="stretch",
                type="primary",
                help="Downloads the PDF using your browser's normal download location.",
            )
        else:
            st.warning("The report could not be generated. Please try again.")
    except Exception as e:
        st.error(f"PDF generation failed: {str(e)}")


# ============================================================
# HISTORY
# ============================================================


def render_history():
    
    st = app_mod.st
    CSV_PATH = app_mod.CSV_PATH
    RAPID_AVAILABLE = app_mod.RAPID_AVAILABLE
    PADDLE_AVAILABLE = app_mod.PADDLE_AVAILABLE
    EMAIL_AVAILABLE = app_mod.EMAIL_AVAILABLE
    is_configured = app_mod.is_configured
    load_ingredients = app_mod.load_ingredients
    create_user = app_mod.create_user
    authenticate_user = app_mod.authenticate_user
    change_password = app_mod.change_password
    save_scan_history = app_mod.save_scan_history
    get_scan_history = app_mod.get_scan_history
    make_scan_pdf = app_mod.make_scan_pdf
    make_health_pdf = app_mod.make_health_pdf
    issue_login_token = app_mod.issue_login_token
    drop_login_token = app_mod.drop_login_token
    get_product_specific_alternatives = app_mod.get_product_specific_alternatives
    match_ingredients = app_mod.match_ingredients
    find_high_concern_keywords = app_mod.find_high_concern_keywords
    analyze_risk = app_mod.analyze_risk
    calculate_grade = app_mod.calculate_grade
    display_analysis = app_mod.display_analysis
    run_ocr = app_mod.run_ocr
    get_ocr = app_mod.get_ocr
    get_rapid_ocr = app_mod.get_rapid_ocr
    _cached_ocr = app_mod._cached_ocr
    _fast_tesseract_ocr = app_mod._fast_tesseract_ocr


    st.title(" Scan History")

    if not st.session_state.logged_in:
        st.warning("Please login first.")
        st.session_state.page = "Login"
        st.rerun()

    user = st.session_state.user
    scans = get_scan_history(user["email"])

    if not scans:
        st.info("No previous scans have been stored yet.")
    else:
        st.write(f"You have {len(scans)} stored scan(s).")
        for scan in scans:
            scan_id, scan_time, image_name, image_data, ocr_text, matched_json, keyword_json, ai_result = scan
            matched = json.loads(matched_json or "[]")

            # PDF download button - always visible outside expander
            try:
                pdf_data = make_scan_pdf(
                    scan,
                    user["name"],
                    user["email"],
                    st.session_state.get("nutribot_messages", []),
                    st.session_state.get("hydration_result"),
                    st.session_state.get("diet_result"),
                )
                if pdf_data:
                    if st.button(
                        "📄 Save PDF Report",
                        key=f"save_scan_{scan_id}_local",
                        width="stretch",
                    ):
                        try:
                            saved_path = _save_pdf_to_downloads(
                                pdf_data, f"NutriScan_Report_{scan_id}.pdf"
                            )
                            st.success(f"Scan report saved: {saved_path}")
                        except Exception as e:
                            st.error(f"Could not save to Downloads: {e}")
                else:
                    st.warning("Could not generate PDF report for this scan.")
            except Exception as e:
                st.error(f"PDF generation failed: {str(e)}")

            with st.expander(f"📷 {image_name or 'Food image'} — {scan_time}"):
                c1, c2 = st.columns([1, 2])
                with c1:
                    if image_data:
                        st.image(image_data, width="stretch")
                with c2:
                    st.write("**Scan date & time:**", scan_time)
                    st.write("**Ingredients detected:**", len(matched))
                if ai_result:
                    st.subheader(" AI Ingredient Analysis")
                    st.markdown(ai_result)
                with st.expander("📄 OCR Text"):
                    st.text(ocr_text or "No OCR text stored.")

# ============================================================
# ACCOUNT
# ============================================================


def render_account():
    
    st = app_mod.st
    CSV_PATH = app_mod.CSV_PATH
    RAPID_AVAILABLE = app_mod.RAPID_AVAILABLE
    PADDLE_AVAILABLE = app_mod.PADDLE_AVAILABLE
    EMAIL_AVAILABLE = app_mod.EMAIL_AVAILABLE
    is_configured = app_mod.is_configured
    load_ingredients = app_mod.load_ingredients
    create_user = app_mod.create_user
    authenticate_user = app_mod.authenticate_user
    change_password = app_mod.change_password
    save_scan_history = app_mod.save_scan_history
    get_scan_history = app_mod.get_scan_history
    make_scan_pdf = app_mod.make_scan_pdf
    make_health_pdf = app_mod.make_health_pdf
    issue_login_token = app_mod.issue_login_token
    drop_login_token = app_mod.drop_login_token
    get_product_specific_alternatives = app_mod.get_product_specific_alternatives
    match_ingredients = app_mod.match_ingredients
    find_high_concern_keywords = app_mod.find_high_concern_keywords
    analyze_risk = app_mod.analyze_risk
    calculate_grade = app_mod.calculate_grade
    display_analysis = app_mod.display_analysis
    run_ocr = app_mod.run_ocr
    get_ocr = app_mod.get_ocr
    get_rapid_ocr = app_mod.get_rapid_ocr
    _cached_ocr = app_mod._cached_ocr
    _fast_tesseract_ocr = app_mod._fast_tesseract_ocr


    st.title(
        "👤 My Account"
    )

    if not st.session_state.logged_in:

        st.warning(
            "Please login first."
        )

        st.session_state.page = "Login"
        st.rerun()

    user = st.session_state.user

    st.write(
        "**Name:**",
        user["name"]
    )

    st.write(
        "**Email:**",
        user["email"]
    )

    st.divider()

    if st.button(
        "🚪 Logout",
        width="stretch",
        key="btn_22"
    ):

        st.session_state.logged_in = False
        st.session_state.user = None
        st.session_state.page = "Home"
        st.session_state.analysis_result = None
        drop_login_token(st.session_state.get("login_token"))
        st.session_state.login_token = None

        st.rerun()


# ============================================================
# HYDRATION CALCULATOR
# ============================================================


def render_hydration():
    
    st = app_mod.st
    CSV_PATH = app_mod.CSV_PATH
    RAPID_AVAILABLE = app_mod.RAPID_AVAILABLE
    PADDLE_AVAILABLE = app_mod.PADDLE_AVAILABLE
    EMAIL_AVAILABLE = app_mod.EMAIL_AVAILABLE
    is_configured = app_mod.is_configured
    load_ingredients = app_mod.load_ingredients
    create_user = app_mod.create_user
    authenticate_user = app_mod.authenticate_user
    change_password = app_mod.change_password
    save_scan_history = app_mod.save_scan_history
    get_scan_history = app_mod.get_scan_history
    make_scan_pdf = app_mod.make_scan_pdf
    make_health_pdf = app_mod.make_health_pdf
    issue_login_token = app_mod.issue_login_token
    drop_login_token = app_mod.drop_login_token
    get_product_specific_alternatives = app_mod.get_product_specific_alternatives
    match_ingredients = app_mod.match_ingredients
    find_high_concern_keywords = app_mod.find_high_concern_keywords
    analyze_risk = app_mod.analyze_risk
    calculate_grade = app_mod.calculate_grade
    display_analysis = app_mod.display_analysis
    run_ocr = app_mod.run_ocr
    get_ocr = app_mod.get_ocr
    get_rapid_ocr = app_mod.get_rapid_ocr
    _cached_ocr = app_mod._cached_ocr
    _fast_tesseract_ocr = app_mod._fast_tesseract_ocr


    st.title("💧 Hydration Planner and Tracker")
    st.caption("A clear general guide for healthy adults, with extra caution when illness or a medical condition changes fluid needs.")
    st.info("For a normal healthy adult, ICMR-NIN gives about 8 glasses (approximately 2 litres) of water and other beverages a day. This is a broad reference, not a personal prescription. The app does not add unsupported fixed amounts for sex, season, activity or fever.")
    st.markdown("**Source:** [ICMR-NIN Dietary Guidelines for Indians 2024, Guideline 14](https://www.nin.res.in/dietaryguidelines/pdfjs/locale/DGI24thJune2024fin.pdf#page=106) · [NHS hydration guidance](https://www.nhs.uk/live-well/eat-well/food-guidelines-and-food-labels/water-drinks-nutrition/)")

    with st.form("hydration_personalization_form"):
        st.markdown("#### Tell us about today")
        c1, c2 = st.columns(2)
        with c1:
            age = st.number_input("Age (years)", min_value=1, max_value=120, value=25, step=1, key="hydration_age")
            sex = st.selectbox("Sex (for context only)", ["Prefer not to say", "Female", "Male"], key="hydration_sex")
            season = st.selectbox("Weather / season", ["Comfortable or cool", "Hot or humid", "Very hot / outdoors"], key="hydration_season")
        with c2:
            activity = st.selectbox("Today's activity", ["Mostly resting", "Usual light activity", "Exercise or physical work with sweating"], key="hydration_activity")
            condition = st.selectbox("Health or illness context", ["None of these", "Fever", "Vomiting or diarrhoea", "Kidney disease or dialysis", "Heart failure / heart disease with fluid advice", "Liver disease with fluid advice", "Pregnant or breastfeeding", "I have been told to limit fluids", "Another health condition"], key="hydration_condition")
        submitted = st.form_submit_button("Show my hydration guidance", type="primary", width="stretch")

    if submitted or not isinstance(st.session_state.get("hydration_result"), dict):
        restricted = condition in {
            "Kidney disease or dialysis", "Heart failure / heart disease with fluid advice",
            "Liver disease with fluid advice", "I have been told to limit fluids",
            "Another health condition",
        }
        adult_reference = age >= 18
        total_ml = 2000 if adult_reference and not restricted else None
        advice = "ICMR-NIN general healthy-adult reference" if total_ml else "Individual fluid plan needed"
        st.session_state["hydration_result"] = {
            "age": age, "weight": None, "gender": sex, "activity": activity,
            "climate": season, "health_conditions": [condition] if condition != "None of these" else [],
            "condition": condition, "base_ml": total_ml, "total_ml": total_ml,
            "total_liters": total_ml / 1000 if total_ml else None,
            "glasses": total_ml / 250 if total_ml else None,
            "guidance": advice,
        }
    result = st.session_state["hydration_result"]
    total_liters = result.get("total_liters")
    if age < 18:
        st.warning("The 2 litre figure is an adult reference and is not a target for children or teens. Ask a parent/guardian and a qualified clinician for age-specific guidance.")
    elif total_liters is None:
        st.warning("A general litre target may be unsafe or unsuitable for the condition selected. Follow your clinician's fluid plan. NutriScan will track what you log without judging it against a target.")
    else:
        st.success(f"**Simple guide:** About {total_liters:.1f} L (around {result['glasses']:.0f} glasses of 250 ml) of water and other beverages across the day. Food also supplies some water. You do not have to drink all of this as plain water.")
        if season == "Hot or humid" or season == "Very hot / outdoors":
            st.info("Hot weather can increase fluid loss through sweat. Take regular drinks and replace sweat losses; there is no single extra litre amount that fits everyone.")
        if activity == "Exercise or physical work with sweating":
            st.info("During prolonged or heavy sweating, needs vary with sweat loss and conditions. Drink regularly and avoid forcing large amounts quickly.")
        if condition == "Fever":
            st.info("With fever, keep fluids nearby and take small, frequent sips if that feels easier. This calculator cannot set a fever-specific amount. Seek medical advice if you cannot keep fluids down, urinate much less, feel faint or become confused.")
        elif condition == "Vomiting or diarrhoea":
            st.warning("Vomiting or diarrhoea can cause loss of salts as well as water. Do not rely on this plain-water target; contact a pharmacist or clinician about oral rehydration solution, especially if symptoms are severe or ongoing.")
        elif condition == "Pregnant or breastfeeding":
            st.info("Pregnancy and breastfeeding can change fluid needs. Treat this as a general reference only and follow your maternity care team's advice.")
    st.caption("Sex is collected only to make the guidance feel personal. This screen uses the cited ICMR-NIN general healthy-person figure and does not invent separate male/female targets.")
    st.caption("Easy check: drink regularly and respond to thirst. Dark urine, dizziness or urinating much less can be signs of dehydration; vitamins and medicines can also change urine colour. [NHS dehydration guidance](https://www.nhs.uk/conditions/dehydration/)")

    # A lightweight daily intake tracker that keeps working without a separate
    # service. Intake resets automatically on the user's next local calendar day.
    import datetime as _dt
    tracker_day = _dt.date.today().isoformat()
    if st.session_state.get("hydration_tracker_day") != tracker_day:
        st.session_state.hydration_tracker_day = tracker_day
        st.session_state.hydration_intake_ml = 0
    raw_goal = (st.session_state.get("hydration_result") or {}).get("total_ml")
    goal_ml = int(raw_goal) if isinstance(raw_goal, (int, float)) else None
    intake_ml = int(st.session_state.get("hydration_intake_ml", 0))
    percentage = min(100, round(intake_ml / max(goal_ml, 1) * 100)) if goal_ml else None

    st.divider()
    st.markdown("### Today's Hydration")
    with st.container(border=True):
        metric_col, progress_col = st.columns([1, 2])
        with metric_col:
            st.metric("Fluids logged", f"{intake_ml / 1000:.2f} L", f"{percentage}% of general reference" if percentage is not None else "No target set")
        with progress_col:
            if goal_ml:
                st.markdown(f"**General reference:** {goal_ml / 1000:.1f} L")
                st.progress(min(intake_ml / max(goal_ml, 1), 1.0), text=f"{percentage}% of general reference")
            else:
                st.markdown("**No numeric goal shown** because your selected health context needs individual advice.")
        st.markdown("**Quick add water**")
        add_columns = st.columns(4)
        for column, amount in zip(add_columns, (250, 500, 750, 1000)):
            with column:
                if st.button(f"＋ {amount} ml", key=f"hydration_add_{amount}", width="stretch"):
                    st.session_state.hydration_intake_ml = intake_ml + amount
                    st.rerun()
        if st.button("Reset today's intake", key="hydration_reset", type="secondary"):
            st.session_state.hydration_intake_ml = 0
            st.rerun()


