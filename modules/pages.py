import streamlit as st
import os
import app as app_mod

# pages.py is imported by app.py, so app_mod is the running app module. Copy its
# module-level names (functions, sb_* aliases, secrets, datetime, ...) into this
# namespace so the page functions can use them directly without rebinding each one.
globals().update({k: v for k, v in vars(app_mod).items() if not k.startswith("__")})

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
    import app as app_mod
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
        '<div class="main-title">NutriScan</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle" id="typewriter"></div>',
        unsafe_allow_html=True
    )
    st.markdown(
        """
        <script>
        (function() {
            if (window._nutriscan_typed) return;
            window._nutriscan_typed = true;
            var el = document.getElementById('typewriter');
            if (!el) return;
            var text = "Understand what is inside your food.";
            var i = 0;
            el.innerHTML = '<span class="typewriter-cursor"></span>';
            function type() {
                if (i <= text.length) {
                    el.innerHTML = text.substring(0, i) + '<span class="typewriter-cursor"></span>';
                    i++;
                    setTimeout(type, 70);
                } else {
                    el.innerHTML = text;
                }
            }
            type();
        })();
        </script>
        """,
        unsafe_allow_html=True
    )

    st.write(
        """
        NutriScan scans packaged-food ingredient lists,
        extracts the text using OCR, and compares the
        detected ingredients with your ingredient database.
        """
    )

    st.divider()

    # Database status
    from modules.supabase_db import _test_supabase_connection
    if _test_supabase_connection():
        st.success("🟢 Database: Supabase (Cloud)")
    else:
        st.info(" Database: Local Storage (Supabase will auto-connect in cloud)")

    st.divider()

    col1, col2 = st.columns(2)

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
                "🟢 Ingredient database connected"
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
            "🟢 Fast OCR engine is available (~1.5 sec per scan)"
        )

    elif PADDLE_AVAILABLE:

        st.success(
            "🟢 PaddleOCR is available"
        )

    else:

        st.error(
            "🔴 No OCR engine could be imported."
        )

    if EMAIL_AVAILABLE and is_configured():
        st.success(
            "🟢 Email service is configured"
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
    import app as app_mod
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
    import app as app_mod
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
    import app as app_mod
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

            otp = str(
                secrets.randbelow(900000)
                + 100000
            )

            st.session_state.otp = otp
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
                st.session_state.page = "Verify OTP"


# ============================================================
# VERIFY OTP
# ============================================================


def render_verify_otp():
    import app as app_mod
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

    st.write(
        "OTP for: "
        + st.session_state.reset_email
    )

    otp_input = st.text_input(
        "Enter 6-digit OTP",
        max_chars=6
    )

    if st.button(
        "Verify OTP",
        width="stretch",
        key="btn_20"
    ):

        if (
            st.session_state.otp
            and otp_input == st.session_state.otp
        ):

            st.session_state.otp_verified = True
            st.session_state.otp = None
            st.session_state.page = "Reset Password"

            st.success(
                "OTP verified."
            )

            st.rerun()

        else:

            st.error(
                "Invalid OTP."
            )


# ============================================================
# RESET PASSWORD
# ============================================================


def render_reset_password():
    import app as app_mod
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

        if not st.session_state.otp_verified:

            st.error(
                "OTP verification required."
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
                st.session_state.reset_email,
                new_password
            )

            if success:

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
    import app as app_mod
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
        "🔍 Scan Food"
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

        st.code(
            "pip install rapidocr-onnxruntime paddleocr"
        )

        st.stop()

    # Preload the OCR model in the background so scanning starts instantly
    if not st.session_state.get("ocr_warmup_started", False):
        st.session_state.ocr_warmup_started = True
        import threading
        threading.Thread(target=_warmup_ocr, daemon=True).start()

    st.write(
        "📷 Take a photo directly, or upload a clear picture of the ingredient list."
    )

    # --------------------------------------------------------
    # MOBILE-FRIENDLY UPLOAD FORM
    # --------------------------------------------------------
    # Streamlit only sends the selected file to Python when the form
    # is submitted. This prevents the page from repeatedly processing
    # or appearing to refresh while a user is selecting an image.
    with st.form("scan_form", clear_on_submit=False):
        uploaded_file = st.file_uploader(
            "Choose food image",
            type=[
                "jpg",
                "jpeg",
                "png",
                "webp"
            ],
            help="For fastest results, use a clear photo focused on the ingredient list."
        )

        # Camera option works best on phones: no switching to the
        # gallery app means the page does not reload/refresh.
        camera_file = st.camera_input(
            "Or take a photo now (best on mobile)",
            help="Point your camera at the ingredient list and capture it."
        )

        analyze_clicked = st.form_submit_button(
            "🔎 Analyze Food",
            width="stretch"
        )

    if analyze_clicked:
        # Camera photo wins if both were provided
        active_file = camera_file if camera_file is not None else uploaded_file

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

        if not active_file:
            st.warning("Please take a photo or choose a food image first.")
            st.stop()

        image_bytes = active_file.getvalue()

        if not image_bytes:
            st.error("The selected image is empty.")
            st.stop()

        # Set scanning flag + start time (so stuck scans auto-reset)
        import time
        st.session_state.is_scanning = True
        st.session_state.scan_start_time = time.time()

        try:
            # ----------------------------------------------------
            # SHOW IMAGE ONLY AFTER SUBMISSION
            # ----------------------------------------------------
            try:
                image = Image.open(io.BytesIO(image_bytes))
                st.image(
                    image,
                    caption="Selected Food Image",
                    width="stretch"
                )
            except Exception:
                st.error("Unable to open image.")
                st.stop()

            st.divider()

            # ----------------------------------------------------
            # FAST OCR with progress indicator
            # ----------------------------------------------------
            scan_status = st.status("Step 1/4: Reading text from image...", state="running")
            texts, ocr_error = run_ocr(active_file)

            if ocr_error:
                scan_status.update(label="OCR failed", state="error")
                st.error("OCR Error:")
                st.code(ocr_error)
                st.info(
                    "Try a clear, close photo of the ingredient list."
                )
                st.stop()

            ocr_text = "\n".join(texts)
            st.session_state.ocr_text = ocr_text

            if not ocr_text.strip():
                scan_status.update(label="No text found", state="error")
                st.warning("OCR did not detect readable text.")
                st.info(
                    "Try a clearer, closer photo of the ingredient list."
                )
                st.stop()

            scan_status.update(label=f"Step 2/4: Found {len(texts)} text fragments", state="running")

            # Start a fresh NutriBot conversation for each new scan.
            st.session_state.nutribot_messages = []
            st.session_state.show_food_alternatives = False
            st.session_state.alternative_query = ""
            st.session_state.smart_swap_product_name = ""

            # ----------------------------------------------------
            # MATCH INGREDIENTS
            # ----------------------------------------------------
            scan_status.update(label="Step 3/4: Matching ingredients...", state="running")
            matched = match_ingredients(
                ocr_text,
                df
            )
            scan_status.update(label=f"Found {len(matched)} matching ingredients", state="running")

            # ----------------------------------------------------
            # HIGH-CONCERN KEYWORDS
            # ----------------------------------------------------
            keyword_matches = find_high_concern_keywords(ocr_text)
            scan_status.update(label="Step 4/4: Scan complete!", state="complete")

        finally:
            # Always reset scanning flag
            st.session_state.is_scanning = False
            st.session_state.scan_start_time = 0

        # ----------------------------------------------------
        # SAVE RESULT (without AI - AI runs in background)
        # ----------------------------------------------------
        save_ok, save_message = save_scan_history(
            st.session_state.user["email"],
            active_file.name,
            image_bytes,
            ocr_text,
            matched,
            keyword_matches,
            ""  # AI result saved later
        )

        if save_ok:
            st.success("✅ Scan saved to your history.")

        # ----------------------------------------------------
        # START AI ANALYSIS IN BACKGROUND WITH FAST PATH
        # ----------------------------------------------------
        import concurrent.futures

        def _run_ai_background():
            """Build the ingredient analysis fully offline (instant)."""
            if not matched:
                return (
                    "No ingredients were confidently matched "
                    "from the scanned image, so no analysis was "
                    "generated."
                )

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

        # Launch AI in background
        if "ai_executor" not in st.session_state:
            st.session_state.ai_executor = concurrent.futures.ThreadPoolExecutor(max_workers=2)
        st.session_state.ai_future = st.session_state.ai_executor.submit(_run_ai_background)

        # ----------------------------------------------------
        # SHOW LOCAL RESULTS IMMEDIATELY WITH PROGRESS
        # ----------------------------------------------------
        st.session_state.analysis_result = {
            "ocr_text": ocr_text,
            "matched": matched,
            "keyword_matches": keyword_matches,
            "ai_result": "⏳ AI analysis in progress..."
        }

        # AI status is shown by the live "AI Analysis" section below,
        # which updates itself without stored widgets or full reloads.


    # Results must live outside the Analyze button block: Streamlit reruns the
    # script on chat input and text changes. Session state keeps the scan alive.
    result = st.session_state.get("analysis_result")
    if result and result.get("ocr_text"):
        ocr_text = result.get("ocr_text", "")
        matched = result.get("matched", [])
        keyword_matches = result.get("keyword_matches", [])
        ai_result = result.get("ai_result", "")

        st.divider()
        st.subheader(" Scan Results")
        display_analysis(ocr_text, matched, keyword_matches)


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
            st.subheader("AI Ingredient Analysis")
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

        st.caption(
            "Ask about: nutrition, ingredients, healthy alternatives, diet tips, "
            "hydration, millets, fruits, vegetables, ghee, vegetarianism, "
            "weight management, immunity, digestion, or general wellness."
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
            "Ask about health, nutrition, ingredients, alternatives...",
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
                f"OCR text: {ocr_text[:6000]}\n\n"
                f"Matched ingredients ({len(matched)} found):\n{matched_ingredients_text}\n\n"
                f"High-concern keywords detected: {concern_keywords_text}\n\n"
                f"AI analysis: {str(ai_result)[:3000]}\n\n"
                f"Conversation history:\n{conversation}\n\n"
                "Answer the user's latest question helpfully and safely. "
                "You can analyze the grade, explain why the product received it, "
                "suggest healthier alternatives, and provide general health guidance."
            )
            with st.chat_message("user"):
                st.markdown(question)
            with st.chat_message("assistant"):
                with st.spinner("NutriBot is preparing a health-focused answer..."):
                    answer = None
                    brain_used = None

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
                            "I couldn't answer that right now. "
                            "Please try rephrasing your question, or ask me "
                            "about nutrition, ingredients, sugar, salt, "
                            "protein, millets, diabetes or heart health."
                        )

                    if brain_used == "ollama":
                        answer += "\n\n*💻 Answered by local offline AI*"
                    elif brain_used == "offline":
                        answer += "\n\n*📚 Answered from built-in health guide (offline)*"

                    if any(word in question.lower() for word in ["disease", "pain", "symptom", "medicine", "treatment", "diagnosis", "cancer", "diabetes", "blood pressure", "heart"]):
                        answer += "\n\n⚠️ **Reminder:** This is general information only. Please consult a qualified healthcare professional for medical advice."
                st.markdown(answer)
            st.session_state.nutribot_messages.append({"role": "assistant", "content": answer})




# ============================================================
# DIET RECOMMENDATION
# ============================================================


def render_diet():
    import app as app_mod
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
    st.caption("Personalized nutrition based on ICMR and WHO guidelines")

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

        st.session_state["diet_result"] = {
            "age": diet_age, "gender": diet_gender, "disease": diet_disease,
            "nutrients": nutrients, "recommendations": recommendations,
            "foods_to_avoid": foods_to_avoid,
        }

        st.divider()
        st.markdown("### Your Daily Nutrient Requirements")

        nut_cols = st.columns(4)
        nut_items = [
            ("Calories", f"{nutrients['calories']} kcal"),
            ("Protein", f"{nutrients['protein']} g"),
            ("Fiber", f"{nutrients['fiber']} g"),
            ("Iron", f"{nutrients['iron']} mg"),
            ("Calcium", f"{nutrients['calcium']} mg"),
            ("Vitamin C", f"{nutrients['vitamin_c']} mg"),
            ("Vitamin A", f"{nutrients['vitamin_a']} mcg"),
            ("Folic Acid", f"{nutrients['folic_acid']} mcg"),
            ("Zinc", f"{nutrients['zinc']} mg"),
            ("Vitamin D", f"{nutrients['vitamin_d']} mcg"),
        ]

        for i, (label, value) in enumerate(nut_items):
            with nut_cols[i % 4]:
                st.metric(label, value)

        st.divider()
        st.markdown("### Your Personalized Diet Plan")

        for category, details in recommendations.items():
            with st.container(border=True):
                st.markdown(f"**{category.replace('_', ' ').title()}** — {details['servings']} servings")
                st.caption(details["note"])
                for ex in details["examples"]:
                    st.write(f"- {ex}")

        st.divider()
        st.markdown("### Foods to Avoid")

        for food in foods_to_avoid:
            st.write(f"- {food}")

        st.divider()
        st.info("These recommendations are based on ICMR and WHO guidelines. Individual needs may vary. Consult a healthcare provider or nutritionist for personalized advice.")


# ============================================================
# HEALTH REPORT (Hydration + Diet + Chat — PDF download)
# ============================================================


def render_health_report():
    import app as app_mod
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

    col1, col2 = st.columns(2)
    with col1:
        if hydration_result:
            st.markdown("### 💧 Hydration Summary")
            st.metric("Daily Water Need", f"{hydration_result['total_liters']:.1f} L")
            st.metric("Glasses (250 ml)", f"{hydration_result['glasses']:.0f}")
            st.write(f"**Weight:** {hydration_result['weight']} kg | **Activity:** {hydration_result['activity'].split(' (')[0]}")
        else:
            st.info("No hydration calculation yet. Go to **Hydration Calculator** and calculate your water needs.")
    with col2:
        if diet_result:
            st.markdown("### 🌿 Diet Summary")
            st.metric("Daily Calories", f"{diet_result['nutrients']['calories']} kcal")
            st.metric("Protein", f"{diet_result['nutrients']['protein']} g")
            st.write(f"**Age:** {diet_result['age']} yrs | **Condition:** {diet_result['disease']}")
        else:
            st.info("No diet plan yet. Go to **Diet Recommendation** and get your personalized plan.")

    st.divider()

    if st.button("📄 Download Complete Health Report (PDF)", width="stretch", key="btn_health_pdf"):
        try:
            scans = get_scan_history(user["email"])
            pdf_data = make_health_pdf(
                user["name"],
                user["email"],
                hydration_result,
                diet_result,
                st.session_state.get("nutribot_messages", []),
                scan_count=len(scans),
            )
            if pdf_data:
                st.download_button(
                    "📥 Click to Download PDF",
                    data=pdf_data,
                    file_name="NutriScan_Health_Report.pdf",
                    mime="application/pdf",
                    key="download_health_pdf",
                    width="stretch"
                )
                st.success("PDF generated! Click the button above to download.")
            else:
                st.warning("Could not generate PDF report.")
        except Exception as e:
            st.error(f"PDF generation failed: {str(e)}")


# ============================================================
# HISTORY
# ============================================================


def render_history():
    import app as app_mod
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
                    st.download_button(
                        "📄 Download PDF Report",
                        data=pdf_data,
                        file_name=f"NutriScan_Report_{scan_id}.pdf",
                        mime="application/pdf",
                        key=f"download_scan_{scan_id}",
                        width="stretch"
                    )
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
    import app as app_mod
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
    import app as app_mod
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


    st.title(" Hydration Calculator")
    st.caption("Based on ICMR and WHO scientific guidelines")

    st.divider()

    st.markdown("### Enter your details")

    col1, col2, col3 = st.columns(3)

    with col1:
        weight = st.number_input("Weight (kg)", min_value=20, max_value=200, value=60, step=1)

    with col2:
        gender = st.selectbox("Gender", ["Male", "Female"])

    with col3:
        age = st.number_input("Age (years)", min_value=1, max_value=120, value=25, step=1)

    col4, col5, col6 = st.columns(3)

    with col4:
        activity = st.selectbox("Activity Level", ["Sedentary (office work, little exercise)", "Moderate (walking, light exercise 3-5 days/week)", "Active (daily exercise or physical job)", "Very Active (intense exercise daily or physical labor)"])

    with col5:
        climate = st.selectbox("Climate", ["Normal (moderate temperature)", "Hot / Humid", "Cold / Dry", "Very Hot (summer in India, 40°C+)"])

    with col6:
        health_conditions = st.multiselect("Health Conditions", ["None", "Pregnant", "Breastfeeding", "Fever", "Diarrhea/Vomiting", "Kidney disease", "Heart disease"])

    st.divider()

    if st.button("Calculate My Water Needs", width="stretch", key="btn_23"):

        # ICMR Formula: 35 ml per kg body weight (baseline)
        base_water_ml = weight * 35

        # Gender adjustment (WHO guidelines)
        if gender == "Male":
            base_water_ml *= 1.1
        else:
            base_water_ml *= 0.95

        # Age adjustment
        if age > 55:
            base_water_ml *= 0.95
        elif age > 30:
            base_water_ml *= 1.0

        # Activity level multiplier
        activity_multiplier = {
            "Sedentary (office work, little exercise)": 1.0,
            "Moderate (walking, light exercise 3-5 days/week)": 1.2,
            "Active (daily exercise or physical job)": 1.4,
            "Very Active (intense exercise daily or physical labor)": 1.6,
        }
        base_water_ml *= activity_multiplier.get(activity, 1.0)

        # Climate adjustment
        climate_addition = {
            "Normal (moderate temperature)": 0,
            "Hot / Humid": 500,
            "Cold / Dry": 200,
            "Very Hot (summer in India, 40°C+)": 1000,
        }
        base_water_ml += climate_addition.get(climate, 0)

        # Health condition adjustments
        condition_addition = 0
        for condition in health_conditions:
            if condition == "Pregnant":
                condition_addition += 300
            elif condition == "Breastfeeding":
                condition_addition += 700
            elif condition == "Fever":
                condition_addition += 500
            elif condition == "Diarrhea/Vomiting":
                condition_addition += 1000
            elif condition == "Kidney disease":
                condition_addition = -500
            elif condition == "Heart disease":
                condition_addition = -300

        base_water_ml += condition_addition
        base_water_ml = max(1000, base_water_ml)

        total_liters = base_water_ml / 1000
        glasses = base_water_ml / 250

        st.session_state["hydration_result"] = {
            "weight": weight, "gender": gender, "age": age,
            "activity": activity, "climate": climate,
            "health_conditions": health_conditions,
            "base_ml": int(weight * 35),
            "total_ml": int(base_water_ml),
            "total_liters": total_liters,
            "glasses": glasses,
        }

        st.divider()
        st.markdown("### Your Daily Water Requirements")

        result_cols = st.columns(3)
        with result_cols[0]:
            st.metric("Total Water (liters)", f"{total_liters:.1f} L")
        with result_cols[1]:
            st.metric("Total Water (ml)", f"{int(base_water_ml)} ml")
        with result_cols[2]:
            st.metric("Glasses (250ml)", f"{glasses:.0f} glasses")

        st.divider()
        st.markdown("### Breakdown")

        st.write(f"- **Base requirement (body weight):** {int(weight * 35)} ml")
        st.write(f"- **Gender adjustment:** {'+10%' if gender == 'Male' else '-5%'}")
        st.write(f"- **Activity adjustment:** {activity_multiplier.get(activity, 1.0)}x multiplier")
        st.write(f"- **Climate adjustment:** +{climate_addition.get(climate, 0)} ml")
        if health_conditions and "None" not in health_conditions:
            st.write(f"- **Health condition adjustment:** {condition_addition:+d} ml")

        st.divider()
        st.markdown("### Tips for Staying Hydrated")
        st.info(" Start your day with 1-2 glasses of water on an empty stomach. Sip water throughout the day rather than drinking large amounts at once. Monitor urine color — pale yellow indicates good hydration. Increase intake during exercise, hot weather, and illness.")

        st.caption("These calculations are based on ICMR (Indian Council of Medical Research) and WHO guidelines. Individual needs may vary. Consult a healthcare provider for personalized advice, especially if you have medical conditions.")


