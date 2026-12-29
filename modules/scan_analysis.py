import json
import re
import unicodedata

import pandas as pd
import streamlit as st

# The additive reference database is an optional enrichment layer. If it is
# missing, or its import fails (partial deploy, missing CSVs), NutriScan must
# still start - never let this take the whole app down.
try:
    from . import additive_scanner
except Exception:  # pragma: no cover - direct module import / partial deploy
    try:
        import additive_scanner
    except Exception:
        additive_scanner = None


HIGH_CONCERN_KEYWORDS = {
    "trans fat": "Trans fat",
    "partially hydrogenated": "Partially hydrogenated oil",
    "hydrogenated oil": "Hydrogenated oil",
    "sodium nitrite": "Sodium nitrite",
    "sodium nitrate": "Sodium nitrate",
    "potassium bromate": "Potassium bromate",
    "azodicarbonamide": "Azodicarbonamide",
    "bht": "BHT",
    "bha": "BHA",
    "tbhq": "TBHQ",
    "propyl gallate": "Propyl gallate",
    "tartrazine": "Tartrazine",
    "sunset yellow": "Sunset Yellow",
    "yellow 5": "Yellow 5",
    "allura red": "Allura Red",
    "red 40": "Red 40",
    "brilliant blue": "Brilliant Blue",
    "blue 1": "Blue 1",
    "monosodium glutamate": "Monosodium glutamate",
    "msg": "MSG",
    "high fructose corn syrup": "High-fructose corn syrup",
    "acesulfame potassium": "Acesulfame potassium",
    "acesulfame k": "Acesulfame potassium",
    "saccharin": "Saccharin",
    "sucralose": "Sucralose",
    "aspartame": "Aspartame",
    "sodium benzoate": "Sodium benzoate",
    "potassium sorbate": "Potassium sorbate",
    "sulfur dioxide": "Sulfur dioxide",
    "sulphur dioxide": "Sulfur dioxide",
    "sodium metabisulfite": "Sodium metabisulfite",
    "carrageenan": "Carrageenan",
    "sodium acid pyrophosphate": "Sodium acid pyrophosphate",
    "disodium inosinate": "Disodium inosinate",
    "disodium guanylate": "Disodium guanylate",
}


PRODUCT_SPECIFIC_ALTERNATIVES = {
    "chips": [
        ("Ragi (finger millet) chips", "Millets", "Homemade ragi chips are rich in fiber, calcium, and iron. Baked ragi chips with minimal salt are a great alternative to potato chips."),
        ("Roasted makhana (fox nuts)", "Whole foods", "Makhana is low in fat and high in protein. Roasted with a pinch of rock salt, it's a perfect crunchy snack."),
        ("Roasted chana (chickpeas)", "Pulses", "Roasted chickpeas are high in plant protein and fiber. They keep you full longer than chips."),
        ("Vegetable chips (beetroot, carrot, sweet potato)", "Vegetables", "Homemade vegetable chips retain nutrients and fiber that potato chips lack. Bake instead of fry."),
    ],
    "biscuit": [
        ("Ragi biscuits", "Millets", "Ragi biscuits are calcium-rich and fiber-dense. Look for low-sugar versions or make at home."),
        ("Oats biscuits", "Whole grains", "Oats biscuits provide soluble fiber which helps with satiety and digestion."),
        ("Whole wheat (atta) biscuits", "Whole grains", "Whole wheat biscuits retain the bran and germ, providing more fiber than refined flour biscuits."),
    ],
    "noodles": [
        ("Millet noodles (ragi/jowar)", "Millets", "Ragi or jowar noodles are rich in fiber, calcium, and iron. Cook with vegetables for a complete meal."),
        ("Whole wheat noodles", "Whole grains", "Whole wheat noodles have more fiber and nutrients than refined flour noodles."),
        ("Vegetable-based noodles (zucchini, carrot)", "Vegetables", "Zucchini or carrot noodles are low-carb, nutrient-dense alternatives."),
    ],
    "soft drink": [
        ("Fresh coconut water", "Natural hydration", "Coconut water is nature's electrolyte drink — hydrating, low in sugar, and rich in potassium."),
        ("Homemade lemonade (nimbu pani)", "Fruits", "Fresh lemon water with a pinch of salt and jaggery is refreshing and provides vitamin C."),
        ("Buttermilk (chaas)", "Dairy", "Spiced buttermilk aids digestion, provides probiotics, and is naturally low in sugar."),
    ],
    "chocolate": [
        ("Dark chocolate (70%+ cocoa)", "Better sweets", "Dark chocolate with high cocoa content has less sugar and more antioxidants."),
        ("Dates and nuts roll", "Fruits & Nuts", "Homemade dates rolls with nuts and seeds provide natural sweetness with fiber, protein, and healthy fats."),
    ],
    "cake": [
        ("Ragi cake", "Millets", "Cakes made with ragi flour are calcium-rich and have a lower glycemic index than maida cakes."),
        ("Whole wheat cake", "Whole grains", "Whole wheat cakes retain fiber and B vitamins lost in refined flour."),
    ],
    "juice": [
        ("Fresh whole fruit", "Fruits", "Whole fruit retains more intact fiber than juice or fruit drinks."),
        ("Coconut water", "Natural hydration", "Coconut water is nature's electrolyte drink — hydrating and low in sugar."),
        ("Vegetable juice (carrot, beetroot)", "Vegetables", "Fresh vegetable juice without added sugar provides vitamins and minerals."),
    ],
}


def normalize_text(text):
    text = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode("ascii").lower()
    text = text.replace("\n", " ")
    text = text.replace("|", " ")
    text = text.replace("_", " ")
    text = text.replace("/", " ")
    text = text.replace("\\", " ")
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def get_aliases(value):
    if not value:
        return []
    parts = re.split(r"[,;|/]", str(value))
    cleaned = []
    for part in parts:
        item = normalize_text(part)
        if item:
            cleaned.append(item)
    return cleaned


def category_level(category):
    value = normalize_text(category)
    high_words = ["trans", "hydrogenated", "nitrite", "nitrate", "bromate", "preservative"]
    caution_words = ["sweetener", "artificial", "colour", "color", "flavour", "flavor", "additive", "oil", "fat", "sugar", "salt", "preservative"]
    for word in high_words:
        if word in value:
            return "high"
    for word in caution_words:
        if word in value:
            return "caution"
    return "info"


@st.cache_data(show_spinner=False)
def _prepare_ingredient_index(dataframe):
    index = []
    for _, row in dataframe.iterrows():
        ingredient = str(row["ingredient"]).strip()
        if not ingredient:
            continue
        category = str(row["category"]).strip()
        aliases = get_aliases(row["aliases"])
        candidates = [normalize_text(ingredient)] + aliases
        candidates = list(dict.fromkeys(x for x in candidates if x))
        index.append({
            "ingredient": ingredient,
            "aliases": row["aliases"],
            "category": category,
            "candidates": candidates,
        })
    return index


def _fuzzy_similarity(a, b):
    from rapidfuzz import fuzz
    return fuzz.ratio(a, b)


def match_ingredients(ocr_text, dataframe):
    """Match OCR text with boundary-aware exact and confidence-gated fuzzy checks.

    Exact names and aliases are preferred. Fuzzy matching is limited to word
    windows of the same length, which avoids matching a short ingredient as a
    substring of an unrelated word and keeps the scan fast on larger datasets.
    """
    normalized_ocr = normalize_text(ocr_text)
    if not normalized_ocr:
        return []

    words = normalized_ocr.split()
    index = _prepare_ingredient_index(dataframe)
    candidate_lengths = {
        len(candidate.split())
        for item in index
        for candidate in item["candidates"]
        if len(candidate) > 3 and len(candidate.split()) <= 6
    }
    windows_by_length = {}
    for window_size in candidate_lengths:
        if len(words) >= window_size:
            windows_by_length[window_size] = [
                " ".join(words[i:i + window_size])
                for i in range(len(words) - window_size + 1)
            ]
    padded_ocr = f" {normalized_ocr} "
    results = []

    for item in index:
        best_score = 0
        best_threshold = 101
        matched_text = ""

        for candidate in item["candidates"]:
            if f" {candidate} " in padded_ocr:
                best_score = 100
                best_threshold = 100
                matched_text = candidate
                break

        if best_score < 100:
            for candidate in item["candidates"]:
                if len(candidate) <= 3:
                    continue
                candidate_words = candidate.split()
                pieces = windows_by_length.get(len(candidate_words), [])
                if not pieces:
                    continue
                # Short names are ambiguous; long ingredient phrases tolerate
                # a little more OCR noise while still requiring most characters.
                if len(candidate_words) == 1:
                    threshold = 92 if len(candidate) <= 4 else (88 if len(candidate) <= 7 else 85)
                else:
                    threshold = 88 if len(candidate_words) <= 2 else 85
                for piece in pieces:
                    # Do not turn a longer unrelated word ("sugary") into a
                    # match for a shorter ingredient ("sugar").
                    if len(candidate_words) == 1 and (piece.startswith(candidate) or candidate.startswith(piece)):
                        continue
                    length_ratio = min(len(candidate), len(piece)) / max(len(candidate), len(piece))
                    if length_ratio < 0.70:
                        continue
                    score = _fuzzy_similarity(candidate, piece)
                    if score > best_score or (score == best_score and threshold < best_threshold):
                        best_score = score
                        best_threshold = threshold
                        matched_text = piece

        is_exact = best_score == 100
        if is_exact or best_score >= best_threshold:
            results.append({
                "ingredient": item["ingredient"],
                "aliases": item["aliases"],
                "category": item["category"],
                "match_score": round(best_score, 1),
                "matched_text": matched_text,
                "match_confidence": "Exact" if is_exact else ("High" if best_score >= 94 else "Review"),
            })

    unique = {}
    for item in results:
        key = normalize_text(item["ingredient"])
        if key not in unique or item["match_score"] > unique[key]["match_score"]:
            unique[key] = item
    return list(unique.values())


def find_high_concern_keywords(ocr_text):
    normalized = normalize_text(ocr_text)
    padded = f" {normalized} "
    found = []
    for keyword, display_name in HIGH_CONCERN_KEYWORDS.items():
        if f" {normalize_text(keyword)} " in padded:
            found.append(display_name)

    # Layer 2: the 236-substance additive / contaminant reference database.
    # Only restricted additives and contaminant watchlist entries are pushed
    # into the high-concern list, so exposure-dependent additives (nitrites,
    # sulphites, sweeteners ...) stay visible in the UI without inflating
    # the grade on their own.
    for name in additive_flagged_names(ocr_text):
        if name not in found:
            found.append(name)
    return found


# ---------------------------------------------------------------
# ADDITIVE INTELLIGENCE (236-substance reference database)
# ---------------------------------------------------------------

@st.cache_data(show_spinner=False, max_entries=64)
def scan_additives(ocr_text):
    """Identify additives, contaminants and watchlist substances in OCR text.

    Returns a list of hit dicts, each carrying tier, evidence and the
    regulatory note from the reference database.
    """
    if not ocr_text or additive_scanner is None:
        return []
    return additive_scanner.scan_additives(ocr_text)


def additive_flagged_names(ocr_text):
    """Names that must count as high-concern for risk status and grading."""
    if additive_scanner is None:
        return []
    return additive_scanner.flagged_names(scan_additives(ocr_text))


def additive_summary(ocr_text):
    """One-line summary, e.g. '1 restricted, 3 exposure-dependent'."""
    if additive_scanner is None:
        return "additive database unavailable"
    return additive_scanner.scan_summary(scan_additives(ocr_text))


def additive_database_size():
    """(substances, detection terms) for the coverage caption."""
    if additive_scanner is None:
        return (0, 0)
    return additive_scanner.database_size()


def _render_additive_panel(ocr_text, keyword_matches=None):
    """Render ingredient screening findings without country-comparison claims."""
    if additive_scanner is None:
        return
    hits = scan_additives(ocr_text)
    if not hits:
        return

    keyword_matches = keyword_matches or []
    grouped = additive_scanner.group_by_tier(hits)
    st.subheader("🧪 Additive Intelligence")
    st.caption(
        f"Found {len(hits)} label-text matches in NutriScan's screening list. "
        "This identifies text only; it does not confirm substance quantity, exposure, or harm."
    )

    for tier in ("hazard", "watchlist", "caution", "info"):
        tier_hits = grouped.get(tier)
        if not tier_hits:
            continue
        meta = additive_scanner.TIER_META[tier]
        color = meta["color"]
        st.markdown(
            f"""
            <div style="margin-top:14px;padding:12px 16px;border-radius:12px;
                        background:{color}14;border-left:4px solid {color};">
                <div style="font-weight:700;color:{color};font-size:15px;">
                    {meta['icon']} {meta['label']} &nbsp;·&nbsp; {len(tier_hits)}
                </div>
                <div style="color:#9aa0aa;font-size:12.5px;margin-top:3px;">
                    {meta['blurb']}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        for hit in tier_hits:
            code = " · ".join(
                value for value in (
                    f"INS {hit['ins']}" if hit["ins"] else "",
                    hit["e_number"] if hit["e_number"] else "",
                ) if value
            )
            title = hit["name"] + (f"  ({code})" if code else "")
            confidence = "OCR variant" if hit["match_confidence"] == "low" else "exact text match"
            with st.expander(f"{title} — {hit['category']}"):
                st.write("**Label text found:**", hit["evidence"])
                st.caption(f"Match confidence: {confidence}. Verify the package text if the OCR reading looks incorrect.")
                if hit["regulatory"]:
                    st.caption("General reference note only; this is not a country-specific legal status.")
                    st.write(hit["regulatory"])
                if tier in ("caution", "info") and hit["name"] in keyword_matches:
                    st.info(
                        "This term is flagged by NutriScan's screening list. Its significance depends on the ingredient, amount, and overall diet; the scan cannot determine exposure.",
                        icon="ℹ️",
                    )
                cols = st.columns(3)
                cols[0].metric("Functional class", hit["functional_class"])
                cols[1].metric("Matched term", f"{hit['matched_term']} ({confidence})")
                cols[2].metric(
                    "Lab confirmation",
                    "Required" if hit["lab_required"] == "Yes" else "Not indicated",
                )
                if tier in ("hazard", "watchlist"):
                    st.warning(
                        "This is a screening signal from label text, not proof of measured presence or a health effect. Confirm an unclear or suspected contaminant through an appropriate laboratory or qualified authority.",
                        icon="⚠️",
                    )


def analyze_risk(matched, keyword_matches):
    high = []
    caution = []
    for item in matched:
        level = category_level(item["category"])
        if level == "high":
            high.append(item["ingredient"])
        elif level == "caution":
            caution.append(item["ingredient"])
    for item in keyword_matches:
        if item not in high:
            high.append(item)
    if high:
        return "HIGH CONCERN", high, caution
    if caution:
        return "CAUTION", high, caution
    return "NO FLAG FOUND", high, caution


def calculate_grade(matched, keyword_matches):
    """Return a transparent A-D *label screening* grade, never a safety score.

    Ingredient photos do not contain the exposure data needed for a scientific
    health rating. The grade therefore reflects the highest screening tier
    found in label text and should be read together with the evidence panel.
    """
    keywords = {normalize_text(value) for value in (keyword_matches or [])}
    urgent_names = set()
    if additive_scanner is not None:
        substances, _terms = additive_scanner._load()
        urgent_names = {
            normalize_text(item.get("name", ""))
            for item in substances.values()
            if item.get("tier") in {"hazard", "watchlist"}
        }
    if keywords & urgent_names:
        return "D", "Priority review signal detected · verify source and food category", "#F87171"

    # A high-concern keyword match is a prompt to check evidence, not proof of
    # harm. Keep it visible as C unless the source-backed restricted tier above applies.
    if keywords:
        return "C", "Screening flag detected · check ingredient evidence", "#FBBF24"

    matched = matched or []
    for item in matched:
        if category_level(item.get("category", "")) in {"high", "caution"}:
            return "B", "Nutrition or exposure consideration found", "#60A5FA"
    return "A", "No prioritized screening terms matched", "#34D399"


def get_product_specific_alternatives(product_name):
    if not product_name:
        return []
    key = product_name.strip().lower()
    if key in PRODUCT_SPECIFIC_ALTERNATIVES:
        return PRODUCT_SPECIFIC_ALTERNATIVES[key]
    for name, alternatives in PRODUCT_SPECIFIC_ALTERNATIVES.items():
        if name in key or key in name:
            return alternatives
    return []


def display_analysis(ocr_text, matched, keyword_matches):
    status, high, caution = analyze_risk(matched, keyword_matches)
    grade, grade_desc, grade_color = calculate_grade(matched, keyword_matches)

    st.divider()
    st.markdown(
        f"""
        <div class="grade-box" style="padding: 20px; border-radius: 15px; text-align: center; background-color: {grade_color}22; border: 3px solid {grade_color};">
            <div class="grade-num" style="font-size: 48px; font-weight: bold; color: {grade_color};">{grade}</div>
            <div style="font-size: 16px; color: {grade_color};">{grade_desc}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.subheader("📊 NutriScan Result")
    st.caption("A–D is a label-screening priority based on recognized text, not a scientific health score. OCR cannot measure dose, confirm presence, or establish legal compliance.")

    if status == "HIGH CONCERN":
        st.error("🔴 HIGH CONCERN INGREDIENTS DETECTED")
        st.write("Potentially concerning ingredients were identified in the scanned text.")
        for item in high:
            st.write("🔴 **" + item + "**")
    elif status == "CAUTION":
        st.warning("🟠 INGREDIENTS REQUIRING CAUTION")
        for item in caution:
            st.write("🟠 **" + item + "**")
    else:
        st.success("🔹 NO FLAGGED INGREDIENTS FOUND")
        st.write("No ingredients in the current screening database were confidently identified.")

    if matched:
        st.subheader("🧾 Matched Ingredients")
        for item in matched:
            with st.expander(item.get("ingredient", "Unknown")):
                st.write("**Category:**", item.get("category", "N/A"))
                st.write("**Aliases:**", item.get("aliases") or "None")
                st.write("**Match score:**", str(item.get("match_score", 0)) + "%")
                st.write("**Match confidence:**", item.get("match_confidence", "Review"))
                st.write("**OCR match:**", item.get("matched_text", ""))

    if keyword_matches:
        st.subheader("⚠️ High-concern screening matches")
        for item in keyword_matches:
            st.write("🔴 " + item)

    # ------------------------------------------------------------
    # LAYER 2: additive intelligence from the reference database
    # ------------------------------------------------------------
    _render_additive_panel(ocr_text, keyword_matches)

    with st.expander("📄 View complete OCR text"):
        st.text(ocr_text)

    st.divider()
    st.subheader("Product-Specific Healthy Alternatives")
    st.caption("Enter a product name to see targeted healthy alternatives")

    product_input = st.text_input(
        "Enter product name (e.g., chips, biscuit, noodles, soft drink)",
        key="product_alt_input",
        placeholder="e.g., chips, biscuit, noodles, soft drink",
    )

    if product_input.strip():
        product_name = product_input.strip().lower()
        alternatives = get_product_specific_alternatives(product_name)
        if alternatives:
            st.markdown(f"**Alternatives for: {product_name.title()}**")
            for name, group, reason in alternatives:
                with st.container(border=True):
                    st.markdown(f"**{name}**")
                    st.caption(f"Category: {group}")
                    st.write(reason)
        else:
            st.info(f"No specific alternatives found for '{product_name}'. Try: chips, biscuit, noodles, soft drink, chocolate, cake, juice, etc.")
    else:
        st.info("Enter a product name above to see specific healthy alternatives.")
