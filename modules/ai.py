"""
NutriScan ingredient analysis with a private offline default and optional providers.

OpenAI-compatible cloud providers are called only when explicitly configured in
environment variables. The application sends recognized ingredient names and
screening flags only, never the uploaded image or full OCR text.

Offline sources:

1. Pre-computed notes for common ingredients (COMMON_INGREDIENTS)
2. Ingredient facts from the built-in offline brain (INGREDIENT_FACTS)
3. A category-based fallback for everything else
"""

import json
import os
from urllib.request import Request, urlopen

try:
    from modules.offline_brain import INGREDIENT_FACTS
except Exception:
    try:
        from offline_brain import INGREDIENT_FACTS
    except Exception:
        INGREDIENT_FACTS = {}


# ============================================================
# PRE-COMPUTED COMMON INGREDIENTS
# ============================================================

COMMON_INGREDIENTS = {
    "sugar": {
        "purpose": "Sweetener and preservative",
        "risk": "Low to Moderate",
        "concerns": "Excess consumption linked to obesity, diabetes, and tooth decay",
        "fssai": "Not determined here; check the category-specific regulatory comparison",
        "interpretation": "Consume in moderation as part of a balanced diet"
    },
    "salt": {
        "purpose": "Flavor enhancer and preservative",
        "risk": "Moderate",
        "concerns": "High intake linked to hypertension and cardiovascular disease",
        "fssai": "Not determined here; check the category-specific regulatory comparison",
        "interpretation": "Limit daily intake to less than 5g per day"
    },
    "wheat flour": {
        "purpose": "Main structural ingredient in baked goods",
        "risk": "Low",
        "concerns": "Gluten content may affect individuals with celiac disease",
        "fssai": "Not determined here; check the category-specific regulatory comparison",
        "interpretation": "Safe for general population; gluten-sensitive individuals should avoid"
    },
    "palm oil": {
        "purpose": "Cooking oil and texture enhancer",
        "risk": "Moderate",
        "concerns": "High in saturated fat; excessive consumption may affect heart health",
        "fssai": "Not determined here; check the category-specific regulatory comparison",
        "interpretation": "Use in moderation; prefer oils with better fatty acid profile"
    },
    "milk powder": {
        "purpose": "Adds creaminess and nutritional value",
        "risk": "Low",
        "concerns": "Lactose intolerance in some individuals",
        "fssai": "Not determined here; check the category-specific regulatory comparison",
        "interpretation": "Good source of calcium and protein"
    },
    "cocoa": {
        "purpose": "Flavor and color in chocolate products",
        "risk": "Low",
        "concerns": "Generally safe; may contain small amounts of caffeine",
        "fssai": "Not determined here; check the category-specific regulatory comparison",
        "interpretation": "Rich in antioxidants; consume in moderation"
    },
    "vanilla": {
        "purpose": "Flavoring agent",
        "risk": "Low",
        "concerns": "Generally recognized as safe",
        "fssai": "Not determined here; check the category-specific regulatory comparison",
        "interpretation": "Safe for consumption"
    },
    "baking soda": {
        "purpose": "Leavening agent",
        "risk": "Low",
        "concerns": "Safe when used in appropriate amounts",
        "fssai": "Not determined here; check the category-specific regulatory comparison",
        "interpretation": "Safe for consumption in normal amounts"
    },
    "citric acid": {
        "purpose": "Preservative and acidity regulator",
        "risk": "Low",
        "concerns": "Generally safe; may erode tooth enamel in excess",
        "fssai": "Not determined here; check the category-specific regulatory comparison",
        "interpretation": "Safe in normal food amounts"
    },
    "water": {
        "purpose": "Solvent and hydration",
        "risk": "Low",
        "concerns": "None when clean",
        "fssai": "Not determined here; check the category-specific regulatory comparison",
        "interpretation": "Essential for life"
    },
    "rice": {
        "purpose": "Primary carbohydrate source",
        "risk": "Low",
        "concerns": "High glycemic index; portion control important",
        "fssai": "Not determined here; check the category-specific regulatory comparison",
        "interpretation": "Staple food; consume in balanced portions"
    },
    "vegetable oil": {
        "purpose": "Cooking medium and texture",
        "risk": "Low to Moderate",
        "concerns": "Type of oil matters; some are high in saturated fats",
        "fssai": "Not determined here; check the category-specific regulatory comparison",
        "interpretation": "Choose oils with healthier fat profiles"
    },
    "maltodextrin": {
        "purpose": "Thickener and filler",
        "risk": "Low to Moderate",
        "concerns": "High glycemic index; may affect blood sugar",
        "fssai": "Not determined here; check the category-specific regulatory comparison",
        "interpretation": "Common in processed foods; moderate consumption advised"
    },
    "soy lecithin": {
        "purpose": "Emulsifier",
        "risk": "Low",
        "concerns": "Generally safe; soy allergy in sensitive individuals",
        "fssai": "Not determined here; check the category-specific regulatory comparison",
        "interpretation": "Safe for most people"
    },
    "ascorbic acid": {
        "purpose": "Antioxidant and preservative",
        "risk": "Low",
        "concerns": "Vitamin C; generally beneficial",
        "fssai": "Not determined here; check the category-specific regulatory comparison",
        "interpretation": "Beneficial nutrient"
    },
    "sodium benzoate": {
        "purpose": "Preservative",
        "risk": "Moderate",
        "concerns": "May form benzene when combined with vitamin C",
        "fssai": "Not determined here; check the category-specific regulatory comparison",
        "interpretation": "Safe within regulatory limits"
    },
    "monosodium glutamate": {
        "purpose": "Flavor enhancer",
        "risk": "Low to Moderate",
        "concerns": "May cause sensitivity in some individuals",
        "fssai": "Not determined here; check the category-specific regulatory comparison",
        "interpretation": "Generally recognized as safe by FDA"
    },
    "caramel color": {
        "purpose": "Coloring agent",
        "risk": "Moderate",
        "concerns": "Some types may contain 4-MEI",
        "fssai": "Not determined here; check the category-specific regulatory comparison",
        "interpretation": "Consume colored foods in moderation"
    },
    "xanthan gum": {
        "purpose": "Thickener and stabilizer",
        "risk": "Low",
        "concerns": "Generally safe",
        "fssai": "Not determined here; check the category-specific regulatory comparison",
        "interpretation": "Safe for consumption"
    },
    "guar gum": {
        "purpose": "Thickener and stabilizer",
        "risk": "Low",
        "concerns": "Generally safe; may cause digestive issues in large amounts",
        "fssai": "Not determined here; check the category-specific regulatory comparison",
        "interpretation": "Safe in normal food amounts"
    }
}


def _get_precomputed_analysis(ingredient_name):
    """Get pre-computed analysis for common ingredients."""
    name = str(ingredient_name).lower().strip()
    return COMMON_INGREDIENTS.get(name)


def _describe_ingredient(item):
    """Build the markdown block for one matched ingredient."""
    name = (
        item.get("ingredient_name")
        or item.get("ingredient")
        or "Unknown"
    )
    category = str(item.get("category") or "").strip()
    data = _get_precomputed_analysis(name)
    fact = str(
        INGREDIENT_FACTS.get(str(name).lower().strip()) or ""
    ).strip()

    if data:
        purpose = data["purpose"]
        concerns = data["concerns"]
        risk = data["risk"]
        fssai = "Not assessed by this scan. Check current official guidance if you need a legal determination."
        interpretation = data["interpretation"]
    else:
        purpose = (
            f"Used in food products as a {category.lower()}."
            if category
            else "Standard ingredient used in packaged foods."
        )
        concerns = (
            fact
            if fact
            else (
                "No specific concern at normal food levels; "
                "the amount and how often you eat it matter most."
            )
        )
        risk = "Low to Moderate"
        fssai = "Not assessed by this scan. Check current official guidance if you need a legal determination."
        interpretation = (
            "Safe for most people in normal amounts as part "
            "of a balanced diet."
        )

    lines = [
        f"### {str(name).title()}",
        "",
        f"**Purpose:** {purpose}",
        "",
        f"**Health concerns:** {concerns}",
        "",
        f"**Risk level:** {risk}",
        "",
        f"**Regulatory status:** {fssai}",
        "",
        f"**Consumer interpretation:** {interpretation}",
        "",
    ]
    return "\n".join(lines)


def _flag_names(keyword_matches):
    """Normalize flagged-keyword items to plain display strings."""
    names = []
    for item in keyword_matches or []:
        if isinstance(item, dict):
            label = (
                item.get("matched_text")
                or item.get("keyword")
                or item.get("text")
                or ""
            )
        else:
            label = str(item)
        label = label.strip()
        if label:
            names.append(label)
    return names


def _offline_analysis(detected_ingredients, keyword_matches=None):
    """Build an instant analysis without sending any information online."""
    if not detected_ingredients:
        return (
            "No ingredients were detected, so NutriScan cannot "
            "generate an ingredient analysis."
        )

    lines = [
        "# NutriScan Ingredient Review · Offline",
        "",
        "## 1. Ingredient-by-Ingredient Analysis",
        "",
    ]

    for item in detected_ingredients:
        lines.append(_describe_ingredient(item))

    lines.append("## 2. Overall Food Assessment")
    lines.append("")

    flagged = _flag_names(keyword_matches)
    if flagged:
        lines.append(
            "Ingredients that deserve attention in this scan: "
            + ", ".join(flagged)
            + "."
        )
        lines.append("")
        lines.append(
            "Try to keep such ingredients occasional rather than "
            "daily, and prefer products with shorter, simpler "
            "ingredient lists."
        )
    else:
        lines.append("No screening-list terms were matched. This is not a guarantee that the product is risk-free.")

    lines.append("")
    lines.append("## Important")
    lines.append("")
    lines.append("This offline review is general information. OCR cannot determine an additive's quantity, exposure, or legal compliance.")
    return "\n".join(lines)


def get_ai_provider_status():
    """Return safe-to-display provider status without exposing a secret."""
    provider = os.getenv("NUTRISCAN_AI_PROVIDER", "offline").strip().lower()
    if provider == "offline":
        return {"provider": "Offline", "ready": True}
    key_name = {"openai": "OPENAI_API_KEY", "groq": "GROQ_API_KEY", "openrouter": "OPENROUTER_API_KEY"}.get(provider)
    return {"provider": provider.title(), "ready": bool(key_name and os.getenv(key_name) and os.getenv("NUTRISCAN_AI_MODEL"))}


def answer_nutribot(question, context="", conversation=""):
    """Answer an open-ended NutriBot question with an explicitly configured provider.

    Returns None when cloud AI is not configured so callers can fall back to
    local Ollama or the built-in offline guide.
    """
    provider = os.getenv("NUTRISCAN_AI_PROVIDER", "offline").strip().lower()
    if provider not in {"openai", "groq", "openrouter"}:
        return None
    key_name, endpoint = {
        "openai": ("OPENAI_API_KEY", "https://api.openai.com/v1/chat/completions"),
        "groq": ("GROQ_API_KEY", "https://api.groq.com/openai/v1/chat/completions"),
        "openrouter": ("OPENROUTER_API_KEY", "https://openrouter.ai/api/v1/chat/completions"),
    }[provider]
    api_key = os.getenv(key_name, "").strip()
    model = os.getenv("NUTRISCAN_AI_MODEL", "").strip()
    if not api_key or not model:
        return None

    prompt = (
        f"Conversation so far:\n{conversation[-5000:]}\n\n"
        f"Relevant NutriScan context:\n{context[-4000:]}\n\n"
        f"User's latest question:\n{str(question or '').strip()[:3000]}"
    )
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": (
                "You are NutriBot, a helpful general-purpose assistant. Answer "
                "the user's actual question, including questions outside nutrition, "
                "food, ingredients, cooking, healthy habits, and hydration. Do not "
                "force unrelated questions back to food. Use simple language, give "
                "practical steps, and explain uncertainty. "
                "Do not invent citations, current facts, ingredient quantities, "
                "or regulatory bans/approvals. The scan grade is a text-screening "
                "signal, not a scientific health score. Do not diagnose, prescribe, "
                "or replace a clinician; advise professional care for personal "
                "medical concerns. If asked something outside your knowledge, say so."
            )},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.35,
        "max_tokens": 900,
    }
    request = Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=45) as response:
        result = json.loads(response.read().decode("utf-8"))
    content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
    return content.strip() if isinstance(content, str) and content.strip() else None


def _cloud_analysis(detected_ingredients, keyword_matches=None):
    """Optional OpenAI-compatible provider; caller must opt in through .env."""
    provider = os.getenv("NUTRISCAN_AI_PROVIDER", "offline").strip().lower()
    if provider not in {"openai", "groq", "openrouter"}:
        return None
    key_name, endpoint = {
        "openai": ("OPENAI_API_KEY", "https://api.openai.com/v1/chat/completions"),
        "groq": ("GROQ_API_KEY", "https://api.groq.com/openai/v1/chat/completions"),
        "openrouter": ("OPENROUTER_API_KEY", "https://openrouter.ai/api/v1/chat/completions"),
    }[provider]
    api_key = os.getenv(key_name, "").strip()
    model = os.getenv("NUTRISCAN_AI_MODEL", "").strip()
    if not api_key or not model:
        return None
    # Deliberately send recognized names/classes only. Never send an image,
    # email, user profile, raw OCR text, or scan history to the provider.
    substances = [{k: str(item.get(k, ""))[:100] for k in ("ingredient", "name", "category", "functional_class")} for item in detected_ingredients]
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You are NutriScan, a cautious food-label explainer. Explain ingredient purpose and general nutrition considerations in clear, concise language. Do not label substances harmful without evidence. Do not claim current legal permission, prohibition, or compliance without verified official evidence. Do not diagnose or prescribe. State uncertainty and explain that an ingredient image cannot reveal quantity."},
            {"role": "user", "content": json.dumps({"recognized_ingredients": substances, "screening_terms": _flag_names(keyword_matches)}, ensure_ascii=False)},
        ],
        "temperature": 0.2,
        "max_tokens": 1000,
    }
    request = Request(endpoint, data=json.dumps(payload).encode("utf-8"), headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}, method="POST")
    with urlopen(request, timeout=35) as response:
        result = json.loads(response.read().decode("utf-8"))
    content = result["choices"][0]["message"]["content"]
    if not isinstance(content, str) or not content.strip():
        raise ValueError("The configured AI provider returned an empty response")
    return "# NutriScan Ingredient Review\n\n" + content.strip() + "\n\n*General information only. NutriScan does not determine legal compliance or ingredient exposure from a label image.*"


def ask_ai(detected_ingredients, keyword_matches=None):
    """Use explicitly configured cloud AI, or fall back to local review."""
    if not detected_ingredients:
        return "No ingredients were detected, so NutriScan cannot generate an ingredient analysis."
    status = get_ai_provider_status()
    if status["provider"] == "Offline":
        return _offline_analysis(detected_ingredients, keyword_matches)
    if not status["ready"]:
        return _offline_analysis(detected_ingredients, keyword_matches) + "\n\n*Offline mode is active because the selected provider is not configured (provider key and model are required).*"
    try:
        return _cloud_analysis(detected_ingredients, keyword_matches)
    except Exception:
        # Avoid surfacing request details that might include provider metadata.
        return _offline_analysis(detected_ingredients, keyword_matches) + "\n\n*The selected AI provider was unavailable; this report was generated locally instead.*"
