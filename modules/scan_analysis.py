import json
import re
from difflib import SequenceMatcher

import pandas as pd
import streamlit as st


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
    text = str(text).lower()
    text = text.replace("\n", " ")
    text = text.replace("|", " ")
    text = text.replace("_", " ")
    text = text.replace("/", " ")
    text = text.replace("\\", " ")
    text = re.sub(r"[^a-z0-9\s\-]", " ", text)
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
    normalized_ocr = normalize_text(ocr_text)
    if not normalized_ocr:
        return []

    words = normalized_ocr.split()
    comparison_pieces = list(dict.fromkeys(words))
    max_window = 4
    for window_size in range(2, max_window + 1):
        if len(words) >= window_size:
            comparison_pieces.extend(
                " ".join(words[i:i + window_size])
                for i in range(len(words) - window_size + 1)
            )
    comparison_pieces = list(dict.fromkeys(comparison_pieces))
    fuzzy_pieces = [p for p in comparison_pieces if len(p) > 3]

    index = _prepare_ingredient_index(dataframe)
    results = []

    for item in index:
        best_score = 0
        matched_text = ""

        for candidate in item["candidates"]:
            if candidate in normalized_ocr:
                best_score = 100
                matched_text = candidate
                break

        if best_score < 100:
            for candidate in item["candidates"]:
                if len(candidate) <= 3:
                    continue
                candidate_words = candidate.split()
                if len(candidate_words) > 1:
                    pieces = [piece for piece in fuzzy_pieces if len(piece.split()) == len(candidate_words)]
                else:
                    pieces = [piece for piece in fuzzy_pieces if len(piece.split()) == 1]
                for piece in pieces:
                    length_ratio = min(len(candidate), len(piece)) / max(len(candidate), len(piece))
                    if length_ratio < 0.55:
                        continue
                    score = _fuzzy_similarity(candidate, piece)
                    if score > best_score:
                        best_score = score
                        matched_text = piece

        if best_score >= 82:
            results.append({
                "ingredient": item["ingredient"],
                "aliases": item["aliases"],
                "category": item["category"],
                "match_score": round(best_score, 1),
                "matched_text": matched_text,
            })

    unique = {}
    for item in results:
        key = normalize_text(item["ingredient"])
        if key not in unique or item["match_score"] > unique[key]["match_score"]:
            unique[key] = item
    return list(unique.values())


def find_high_concern_keywords(ocr_text):
    normalized = normalize_text(ocr_text)
    found = []
    for keyword, display_name in HIGH_CONCERN_KEYWORDS.items():
        if keyword in normalized:
            found.append(display_name)
    return found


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
    high_count = 0
    caution_count = 0
    for item in matched:
        level = category_level(item["category"])
        if level == "high":
            high_count += 1
        elif level == "caution":
            caution_count += 1
    high_count += len(keyword_matches)
    total_flagged = high_count + caution_count
    if high_count >= 3:
        return "E", "Critical - Multiple high-concern ingredients detected", "#ff0000"
    elif high_count >= 2:
        return "D", "Poor - Two high-concern ingredients detected", "#ff6600"
    elif high_count >= 1:
        return "C", "Fair - One high-concern ingredient detected", "#ffcc00"
    elif caution_count >= 3:
        return "B", "Good - Some caution ingredients detected", "#99cc00"
    elif caution_count >= 1:
        return "A-", "Very Good - Minor concerns only", "#66cc00"
    else:
        return "A", "Excellent - No concerning ingredients found", "#00cc00"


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
        st.success("🟢 NO FLAGGED INGREDIENTS FOUND")
        st.write("No ingredients in the current screening database were confidently identified.")

    if matched:
        st.subheader("🧾 Matched Ingredients")
        for item in matched:
            with st.expander(item.get("ingredient", "Unknown")):
                st.write("**Category:**", item.get("category", "N/A"))
                st.write("**Aliases:**", item.get("aliases") or "None")
                st.write("**Match score:**", str(item.get("match_score", 0)) + "%")
                st.write("**OCR match:**", item.get("matched_text", ""))

    if keyword_matches:
        st.subheader("⚠️ High-concern screening matches")
        for item in keyword_matches:
            st.write("🔴 " + item)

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
