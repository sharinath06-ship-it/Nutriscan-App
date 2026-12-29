"""Food-based, ICMR-NIN aligned guidance for a general healthy adult.

Amounts in ``get_diet_recommendations`` follow the ICMR-NIN 2024 "My Plate
for the Day" illustration for a reference 2,000 kcal diet. They are food-group
amounts, not a prescription for a specific person's medical condition.
"""


_ADULT_EAR = {
    "Male": {
        "calories": 2110, "protein": 42.9, "iron": 11, "calcium": 800,
        "vitamin_c": 65, "vitamin_a": 460, "folate": 250, "zinc": 14,
        "vitamin_d": 400,
    },
    "Female": {
        "calories": 1660, "protein": 36.3, "iron": 15, "calcium": 800,
        "vitamin_c": 55, "vitamin_a": 390, "folate": 180, "zinc": 11,
        "vitamin_d": 400,
    },
}


def get_nutrient_requirements(age, gender, disease=None):
    """Return an adult sedentary-work reference, or an applicability note.

    ICMR-NIN 2020 uses EAR (not RDA) for individual menu planning. The table
    is a population reference and not an assessment of the user's intake.
    ``disease`` is accepted for backwards compatibility; it never changes the
    reference values because disease-specific needs require clinical advice.
    """
    gender_key = "Female" if str(gender).lower().startswith("f") else "Male"
    if not 19 <= int(age) <= 59:
        return {
            "applicable": False,
            "note": "These reference values are for healthy adults aged 19–59 doing sedentary work. Needs for children, older adults, pregnancy and breastfeeding differ; ask a qualified dietitian or clinician for a suitable plan.",
        }
    values = _ADULT_EAR[gender_key].copy()
    values.update({
        "applicable": True,
        "calories": values["calories"],
        "protein": values["protein"],
        "fiber": None,
        "folic_acid": values["folate"],
        "vitamin_a": values["vitamin_a"],
        "vitamin_d": values["vitamin_d"],
        "basis": "ICMR-NIN 2020 EAR; sedentary adult reference",
        "note": "Reference values vary with body size, activity and life stage. A known health condition may need a clinician-led plan; these values do not adjust for disease.",
    })
    return values


def get_diet_recommendations(age, gender, disease=None):
    """Return simple daily food-group targets for the ICMR-NIN adult plate."""
    if not 19 <= int(age) <= 59:
        return {
            "applicable": False,
            "note": "The quantities below are a reference for a healthy adult 19–59 years, around 2,000 kcal. Age, activity and health needs can change them.",
            "food_groups": {},
        }
    return {
        "applicable": True,
        "note": "Approximate daily raw-food quantities in ICMR-NIN's 2024 My Plate for a reference 2,000 kcal diet. They are a guide, not an individual prescription.",
        "food_groups": {
            "Cereals and millets": {"amount": "250 g", "examples": "Rice, wheat, oats, jowar, ragi or other millets; choose whole grains often."},
            "Pulses, eggs and flesh foods": {"amount": "85 g", "examples": "Dal, beans or peas; eggs, fish or meat are alternatives according to preference."},
            "Milk or curd": {"amount": "300 ml", "examples": "Milk or unsweetened curd; use a suitable fortified alternative if needed."},
            "Vegetables": {"amount": "400 g", "examples": "A variety of leafy greens and other vegetables across meals."},
            "Fruit": {"amount": "100 g", "examples": "A whole seasonal fruit; prefer whole fruit to juice."},
            "Nuts and seeds": {"amount": "35 g", "examples": "A mix such as groundnuts, sesame, or other nuts and seeds."},
            "Fats and oils": {"amount": "27 g", "examples": "Total visible cooking oil/fat for the day; use in moderation."},
        },
        "meal_ideas": [
            "Breakfast: vegetable poha or oats, plus milk/curd and a fruit.",
            "Lunch: rice or roti, dal/beans, two vegetables and curd.",
            "Snack: a small portion of nuts/seeds or fruit.",
            "Dinner: roti or millet, pulses/egg/fish, and plenty of vegetables.",
        ],
        "daily_habits": [
            "Include vegetables and fruit through the day, and vary colours and types.",
            "Choose mostly minimally processed foods; limit excess salt, added sugar and highly processed snacks.",
            "Use iodised salt, and keep total salt moderate.",
        ],
    }


def get_foods_to_avoid(disease=None):
    """General habits only; avoid unsupported disease-specific food bans."""
    return [
        "Avoid trans-fat containing foods where possible.",
        "Limit excess salt, added sugar, and highly processed foods.",
        "Do not exclude whole food groups or specific fruits without personal clinical advice.",
    ]
