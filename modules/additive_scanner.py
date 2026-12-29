# -*- coding: utf-8 -*-
"""
NutriScan Additive Intelligence Scanner
=======================================

Scans OCR text for food additives, contaminants and watchlist substances
using a 236-substance / 2,613-term reference database built from Codex GSFA,
FAO JECFA and the FSSAI Additives Compendium.

Tiers
-----
hazard    : restricted / prohibited additive  (e.g. potassium bromate, BVO)
watchlist : contaminant / mycotoxin that should NOT appear on a label
caution   : exposure-dependent - quantity and food context matter
info      : identified, but presence alone is not evidence of harm

Matching strategy (precision first)
-----------------------------------
* Word-boundary matching on normalized text - no bare substring matches.
* Bare numeric codes ("210", "951") only match behind an E/INS prefix so
  nutrition-panel numbers can never trigger a false positive.
* Chemical symbols of 1-2 characters ("As", "Pb", "Hg", "Cd") are skipped.
* OCR-variant terms from the dataset are used, so common scan mistakes
  such as "E1O2" for "E102" are still recognised.
"""

import csv
import os
import re
import functools

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUBSTANCE_CSV = os.path.join(BASE_DIR, "database", "additive_substances.csv")
TERM_CSV = os.path.join(BASE_DIR, "database", "additive_terms.csv")

TIER_META = {
    "hazard": {
        "rank": 0,
        "icon": "\U0001f6a9",
        "label": "Restricted / Prohibited",
        "color": "#ff2d2d",
        "blurb": "Not permitted, or heavily restricted, as a food additive in "
                 "many jurisdictions. Verify against current FSSAI rules "
                 "before making any compliance claim.",
    },
    "watchlist": {
        "rank": 1,
        "icon": "\u2620\ufe0f",
        "label": "Contaminant Watchlist",
        "color": "#ff5c5c",
        "blurb": "Should NOT appear on an ingredient label. Detection here is "
                 "a signal worth investigating - laboratory confirmation is "
                 "required, since label text alone cannot prove presence.",
    },
    "caution": {
        "rank": 2,
        "icon": "\U0001f7e0",
        "label": "Exposure-Dependent",
        "color": "#ffb020",
        "blurb": "Permitted in defined limits, but total exposure and the food "
                 "context matter. Not a blanket harm label.",
    },
    "info": {
        "rank": 3,
        "icon": "\u26aa",
        "label": "Identified - No Harm Conclusion",
        "color": "#9aa0aa",
        "blurb": "Presence alone is not evidence of harm. Permission and "
                 "maximum level depend on jurisdiction and food category.",
    },
}

BOUNDARY_BEFORE = r"(?<![a-z0-9])"
BOUNDARY_AFTER = r"(?![a-z0-9])"

# "lead-free", "free from arsenic", "mercury free", "no added formaldehyde"
# must not be reported as a detection.
_NEGATION_PATTERNS = [
    re.compile(r"\bfree\s+from\s+[a-z0-9\s\-]{0,40}$"),
    re.compile(r"\b(?:no|without|absent|tested\s+for)\s+(?:added\s+)?[a-z0-9\s\-]{0,30}$"),
    re.compile(r"\b(?:not\s+present|non|non-)\s*[a-z0-9\s\-]{0,25}$"),
]


def _is_negated(normalized, start, end):
    """True when the matched term is part of a 'lead-free' style claim."""
    # "lead-free" -> hyphenated claim directly after the term
    after = normalized[end:end + 12]
    if after.startswith("-free") or after.startswith(" free") or after.startswith("+free"):
        return True
    before = normalized[max(0, start - 50):start]
    return any(p.search(before) for p in _NEGATION_PATTERNS)


def normalize_text(text):
    """Same normalization used by the main ingredient matcher."""
    text = str(text).lower()
    text = text.replace("\n", " ").replace("|", " ").replace("_", " ")
    text = text.replace("/", " ").replace("\\", " ")
    text = re.sub(r"[^a-z0-9\s\-]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _body(norm_term):
    """Escape a normalized term and let hyphens absorb spacing differences.

    Labels and OCR disagree about hyphens: the dataset carries
    ``riboflavin-5-phosphate sodium`` while a scan of
    ``Riboflavin 5'-phosphate sodium`` normalizes to
    ``riboflavin 5 -phosphate sodium``. Treating every hyphen as
    "one or more spaces or hyphens" bridges both spellings.
    """
    parts = re.escape(norm_term).split(r"\-")
    return r"[\s\-]+".join(parts)


def _build_pattern(norm_term):
    """Return a compiled regex for one normalized detection term, or None."""
    term = norm_term
    if not term:
        return None

    # E-number form: "e100", "e965 ii"
    if re.match(r"^e\d", term):
        return re.compile(BOUNDARY_BEFORE + _body(term) + BOUNDARY_AFTER)

    # INS form: "ins 100 i"
    if term.startswith("ins "):
        return re.compile(BOUNDARY_BEFORE + _body(term) + BOUNDARY_AFTER)

    # Bare numeric code: require an E/INS prefix in the text so that
    # nutrition-panel numbers (210 mg, 951 ...) never match.
    if term[0].isdigit():
        return re.compile(
            BOUNDARY_BEFORE + r"(?:e|ins)\s*" + _body(term) + BOUNDARY_AFTER
        )

    # Too short to be safe ("As", "Pb", "Cd", "Hg", "DON" is 3 -> allowed)
    if len(term) < 3:
        return None

    return re.compile(BOUNDARY_BEFORE + _body(term) + BOUNDARY_AFTER)


@functools.lru_cache(maxsize=1)
def _load():
    """Load and compile the additive reference database once."""
    if not (os.path.exists(SUBSTANCE_CSV) and os.path.exists(TERM_CSV)):
        return {}, []

    substances = {}
    with open(SUBSTANCE_CSV, encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            substances[row["substance_id"]] = {
                "substance_id": row["substance_id"],
                "name": row["name"],
                "aliases": row["aliases"],
                "ins": row["ins"],
                "e_number": row["e_number"],
                "cas": row["cas"],
                "category": row["category"],
                "functional_class": row["functional_class"],
                "tier": row["tier"],
                "tier_label": row["tier_label"],
                "evidence": row["evidence"],
                "regulatory": row["regulatory"],
                "jurisdiction": row["jurisdiction"],
                "lab_required": row["lab_required"],
                "sources": row["sources"],
            }

    terms = []
    with open(TERM_CSV, encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            sid = row["substance_id"]
            if sid not in substances:
                continue
            pattern = _build_pattern(row["norm_term"])
            if pattern is None:
                continue
            terms.append((
                pattern,
                sid,
                row["term"],
                row["match_type"],
                row["confidence"],
            ))

    # Longest patterns first so full names win over fragments.
    terms.sort(key=lambda t: -len(t[2]))
    return substances, terms


def database_size():
    """(substance_count, term_count) - used by the UI to show coverage."""
    subs, terms = _load()
    return len(subs), len(terms)


def scan_additives(text):
    """
    Scan normalized OCR text for additives.

    Returns a list of hit dicts sorted by tier severity, then by name.
    Each hit:
        name, tier, tier_label, tier_meta, category, functional_class,
        ins, e_number, evidence, regulatory, lab_required,
        matched_term, match_type, match_confidence
    """
    normalized = normalize_text(text)
    if not normalized:
        return []

    substances, terms = _load()
    if not terms:
        return []

    hits = {}
    for pattern, sid, term, match_type, confidence in terms:
        if sid in hits:
            continue
        m = pattern.search(normalized)
        if not m:
            continue
        # Skip "lead-free", "free from arsenic" style claims.
        if _is_negated(normalized, m.start(), m.end()):
            continue

        sub = substances[sid]
        hits[sid] = {
            "name": sub["name"],
            "tier": sub["tier"],
            "tier_label": sub["tier_label"],
            "tier_meta": TIER_META.get(sub["tier"], TIER_META["info"]),
            "category": sub["category"],
            "functional_class": sub["functional_class"],
            "ins": sub["ins"],
            "e_number": sub["e_number"],
            "evidence": sub["evidence"],
            "regulatory": sub["regulatory"],
            "lab_required": sub["lab_required"],
            "matched_term": term,
            "match_type": match_type,
            "match_confidence": confidence,
        }

    # Bare INS codes are accepted only after a functional class, e.g.
    # "thickeners (508 & 412)". Bare nutrition numbers remain ignored.
    contextual = re.compile(
        r"\b(?:thickeners?|stabilizers?|stabilisers?|gelling agents?|"
        r"flavou?r enhancers?|preservatives?|emulsifiers?|acidity regulators?|"
        r"colou?rs?|sweeteners?)\s+"
        r"((?:(?:ins|e)\s*)?\d{3,4}(?:\s+(?:(?:ins|e)\s*)?\d{3,4})*)"
    )
    for group in contextual.finditer(normalized):
        for code in re.findall(r"\d{3,4}", group.group(1)):
            for sid, substance in substances.items():
                if re.sub(r"[^0-9]", "", substance.get("ins", "")) != code or sid in hits:
                    continue
                hits[sid] = {
                    "name": substance["name"], "tier": substance["tier"],
                    "tier_label": substance["tier_label"],
                    "tier_meta": TIER_META.get(substance["tier"], TIER_META["info"]),
                    "category": substance["category"],
                    "functional_class": substance["functional_class"],
                    "ins": substance["ins"], "e_number": substance["e_number"],
                    "evidence": substance["evidence"],
                    "regulatory": substance["regulatory"],
                    "lab_required": substance["lab_required"],
                    "matched_term": code + " (listed after additive function class)",
                    "match_type": "contextual_ins_code", "match_confidence": "medium",
                }
                break

    return sorted(
        hits.values(),
        key=lambda h: (h["tier_meta"]["rank"], h["name"].lower()),
    )


def group_by_tier(hits):
    """Split hits into {tier: [hit, ...]} preserving severity order."""
    grouped = {tier: [] for tier in TIER_META}
    for hit in hits:
        grouped.setdefault(hit["tier"], []).append(hit)
    return {k: v for k, v in grouped.items() if v}


def flagged_names(hits):
    """Names that must count as high-concern for risk status and grading."""
    return [
        h["name"]
        for h in hits
        if h["tier"] in ("hazard", "watchlist")
    ]


def scan_summary(hits):
    """One-line human summary, e.g. '1 restricted, 3 exposure-dependent'."""
    grouped = group_by_tier(hits)
    parts = []
    for tier in ("hazard", "watchlist", "caution", "info"):
        n = len(grouped.get(tier, []))
        if n:
            parts.append(f"{n} {TIER_META[tier]['label'].lower()}")
    return ", ".join(parts) if parts else "no additives detected"
