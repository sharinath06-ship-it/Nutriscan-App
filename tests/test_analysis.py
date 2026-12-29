import unittest
from pathlib import Path

import pandas as pd

from modules.ai import ask_ai
from modules.scan_analysis import (
    analyze_risk,
    calculate_grade,
    find_high_concern_keywords,
    match_ingredients,
)

ROOT = Path(__file__).resolve().parent.parent


class IngredientAnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dataframe = pd.read_csv(
            ROOT / "database" / "ingredients.csv",
            encoding="utf-8-sig",
        ).fillna("")
        cls.dataframe.columns = [
            str(column).strip().lower() for column in cls.dataframe.columns
        ]

    def test_ingredient_risk_grade_and_offline_analysis(self):
        text = (
            "INGREDIENTS: Sugar, Salt, Refined Wheat Flour, "
            "Monosodium Glutamate, Citric Acid."
        )
        matched = match_ingredients(text, self.dataframe)
        keywords = find_high_concern_keywords(text)
        status, high_concern, _caution = analyze_risk(matched, keywords)
        grade, description, _color = calculate_grade(matched, keywords)
        analysis = ask_ai(matched, keywords)

        ingredient_names = {item["ingredient"].lower() for item in matched}
        self.assertIn("sugar", ingredient_names)
        self.assertIn("salt", ingredient_names)
        self.assertIn("monosodium glutamate", ingredient_names)
        self.assertIn("Monosodium glutamate", keywords)
        self.assertEqual(status, "HIGH CONCERN")
        self.assertEqual(grade, "C")
        self.assertTrue(description)
        self.assertIn("Ingredient-by-Ingredient Analysis", analysis)

    def test_fuzzy_ocr_match_and_substring_false_positive(self):
        text = "Ingredients: sugr, wheat flour, and sugary flavor."
        matched = match_ingredients(text, self.dataframe)
        names = {item["ingredient"].lower(): item for item in matched}
        self.assertIn("sugar", names)
        self.assertEqual(names["sugar"]["match_confidence"], "Review")
        self.assertIn("wheat flour", names)
        self.assertNotIn("sugary", names)

    def test_short_ingredient_requires_word_boundary(self):
        dataframe = pd.DataFrame([
            {"ingredient": "Salt", "aliases": "Sodium chloride", "category": "Seasoning"},
            {"ingredient": "Oil", "aliases": "", "category": "Fat"},
        ])
        names = {item["ingredient"].lower() for item in match_ingredients("salted chips made with spoil flavour", dataframe)}
        self.assertNotIn("salt", names)
        self.assertNotIn("oil", names)


if __name__ == "__main__":
    unittest.main()
