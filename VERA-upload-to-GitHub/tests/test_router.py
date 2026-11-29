import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config  # noqa: E402
import legal_router  # noqa: E402
from agents import DEPARTMENTS  # noqa: E402


class TestRouting(unittest.TestCase):
    CASES = [
        ("The hospital gave my mother the wrong medication after surgery", "medical"),
        ("My bank charged unfair fees and there is an unauthorised transaction", "banking"),
        ("My employer has not paid my salary for two months", "general_legal"),
        ("My landlord refuses to return my deposit", "housing"),
        ("My neighbour is claiming part of my land and property", "civil"),
        ("I face harassment and dowry demands from my in-laws", "women_protection"),
        ("Police arrested my brother and he is in custody", "human_rights"),
        ("হাসপাতালে ডাক্তার ভুল চিকিৎসা করেছে", "medical"),
        ("ব্যাংক আমার অ্যাকাউন্ট থেকে টাকা কেটে নিয়েছে", "banking"),
        ("বাড়িওয়ালা অগ্রিম ফেরত দিচ্ছে না", "housing"),
        ("জমির দলিল নিয়ে প্রতিবেশীর সাথে বিরোধ", "civil"),
        ("পুলিশ আমার ভাইকে গ্রেপ্তার করে থানায় নিয়ে গেছে", "human_rights"),
        ("স্বামী যৌতুকের জন্য নির্যাতন করে", "women_protection"),
    ]

    def test_seven_departments_exist(self):
        self.assertEqual(len(DEPARTMENTS), 7)
        for d in DEPARTMENTS.values():
            self.assertTrue(d.questions, d.key)
            self.assertTrue(d.evidence, d.key)
            self.assertTrue(d.referral_source_types, d.key)
            for section in ("general_information", "practical_steps", "limits"):
                self.assertTrue(d.guidance.get(section), (d.key, section))

    def test_department_routing(self):
        for text, expected in self.CASES:
            with self.subTest(text=text):
                r = legal_router.route(text, "UK")
                self.assertTrue(r.ok)
                self.assertEqual(r.department, expected)

    def test_unclear_falls_back_to_general(self):
        r = legal_router.route("I need some help please", "BD")
        self.assertTrue(r.ok)
        self.assertEqual(r.department, "general_legal")
        self.assertFalse(r.confident)

    def test_override(self):
        r = legal_router.route("My landlord is evicting me", "UK", department_override="civil")
        self.assertEqual(r.department, "civil")

    def test_followup_questions_returned(self):
        r = legal_router.route("My landlord is evicting me", "UK")
        self.assertEqual([q.id for q in r.followup_questions], [q.id for q in DEPARTMENTS["housing"].questions])


class TestCountrySelection(unittest.TestCase):
    def test_no_country_requires_selection(self):
        r = legal_router.route("My landlord is evicting me", None)
        self.assertTrue(r.needs_country)
        self.assertIsNone(r.country)
        self.assertTrue(r.country_prompt)

    def test_invalid_country_rejected(self):
        r = legal_router.route("My landlord is evicting me", "XX")
        self.assertTrue(r.needs_country)

    def test_valid_country(self):
        for code in ("BD", "UK", "OTHER"):
            r = legal_router.route("My landlord is evicting me", code)
            self.assertFalse(r.needs_country)
            self.assertEqual(r.country, code)

    def test_language_does_not_imply_country(self):
        r = legal_router.route("বাড়িওয়ালা আমাকে উচ্ছেদ করছে", None)
        self.assertEqual(r.language, "bn")
        self.assertTrue(r.needs_country)
        self.assertIsNone(r.country)

    def test_country_names_bilingual(self):
        self.assertEqual(config.country_name("BD", "en"), "Bangladesh")
        self.assertEqual(config.country_name("BD", "bn"), "বাংলাদেশ")


class TestEmptyInput(unittest.TestCase):
    def test_empty_and_whitespace(self):
        for text in ("", "   ", None):
            r = legal_router.route(text, "UK")
            self.assertFalse(r.ok)
            self.assertTrue(r.error)

    def test_long_input_truncated_safely(self):
        r = legal_router.route("landlord " * 2000, "UK")
        self.assertTrue(r.ok)
        self.assertEqual(r.department, "housing")


if __name__ == "__main__":
    unittest.main()
