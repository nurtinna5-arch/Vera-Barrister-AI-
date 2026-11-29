import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config  # noqa: E402
import legal_router  # noqa: E402
import safety  # noqa: E402


class TestUrgencyDetection(unittest.TestCase):
    def test_categories(self):
        cases = [
            ("He says he is going to kill me tonight", "immediate_danger", "emergency"),
            ("My husband beats me every night", "domestic_violence", "emergency"),
            ("Someone is blackmailing me with photos", "serious_threat", "high"),
            ("My son was arrested and detained without reason", "unlawful_detention", "high"),
            ("My father is unconscious and bleeding", "medical_danger", "emergency"),
            ("My court hearing is tomorrow and I have no lawyer", "imminent_deadline", "high"),
            ("সে আমাকে মেরে ফেলবে বলেছে", "immediate_danger", "emergency"),
            ("স্বামী প্রতিদিন মারধর করে", "domestic_violence", "emergency"),
            ("পুলিশ আমার ভাইকে আটক করেছে", "unlawful_detention", "high"),
        ]
        for text, cat, level in cases:
            with self.subTest(text=text):
                r = safety.assess_risk(text)
                self.assertIn(cat, r.categories)
                self.assertEqual(r.level, level)
                self.assertTrue(r.is_urgent)

    def test_standard(self):
        r = safety.assess_risk("My landlord has not returned my deposit")
        self.assertEqual(r.level, "standard")
        self.assertFalse(r.is_urgent)

    def test_empty(self):
        for text in ("", None, "   "):
            self.assertEqual(safety.assess_risk(text).level, "standard")


class TestSafetyEscalation(unittest.TestCase):
    def test_urgent_guidance_given_even_without_country(self):
        r = legal_router.route("My husband beats me and says he will kill me", None)
        self.assertTrue(r.needs_country)
        self.assertTrue(r.urgent_guidance)
        self.assertEqual(r.urgent_guidance["level"], "emergency")
        self.assertIn("emergency", r.urgent_guidance["message"].lower())
        self.assertEqual(r.urgent_guidance["contacts"], [])  # never guesses country

    def test_country_specific_contacts(self):
        bd = legal_router.route("He is going to kill me", "BD")
        self.assertIn("999", [c["number"] for c in bd.urgent_guidance["contacts"]])
        uk = legal_router.route("He is going to kill me", "UK")
        self.assertTrue(any("999" in c["number"] for c in uk.urgent_guidance["contacts"]))

    def test_contacts_not_claimed_verified(self):
        for contacts in config.EMERGENCY_CONTACTS.values():
            for c in contacts:
                self.assertNotEqual(c["verification_status"], "verified")

    def test_emergency_guidance_always_free(self):
        r = legal_router.route("He is going to kill me", "UK")
        self.assertEqual(r.urgent_guidance["tier"], "free")
        self.assertEqual(config.service_tier("emergency_guidance"), "free")

    def test_bangla_guidance(self):
        r = legal_router.route("সে আমাকে মেরে ফেলবে", "BD", "bn")
        self.assertIn("জরুরি", r.urgent_guidance["message"])

    def test_detention_routes_to_human_rights(self):
        r = legal_router.route("They detained him yesterday", "BD")
        self.assertEqual(r.department, "human_rights")

    def test_no_guidance_when_not_urgent(self):
        r = legal_router.route("My landlord has not returned my deposit", "UK")
        self.assertEqual(r.urgent_guidance, {})


class TestPrivacyAndRoles(unittest.TestCase):
    def test_role_permissions(self):
        self.assertFalse(config.has_permission("public", "pro_workspace"))
        self.assertTrue(config.has_permission("professional", "pro_workspace"))
        self.assertFalse(config.has_permission("professional", "manage_sources"))
        self.assertTrue(config.has_permission("admin", "manage_sources"))
        self.assertFalse(config.has_permission("unknown", "ask"))

    def test_ai_status_never_reveals_key(self):
        old = dict(os.environ)
        try:
            os.environ["VERA_AI_API_KEY"] = "sk-test-SECRET-123"
            self.assertNotIn("SECRET", config.ai_status_text())
        finally:
            os.environ.clear()
            os.environ.update(old)

    def test_no_hardcoded_keys_in_source(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for dirpath, _, files in os.walk(root):
            if any(p in dirpath for p in (".venv", "__pycache__", "tests")):
                continue
            for f in files:
                if f.endswith(".py"):
                    with open(os.path.join(dirpath, f), encoding="utf-8") as fh:
                        content = fh.read()
                    self.assertNotRegex(content, r"sk-[A-Za-z0-9]{20,}", f)


if __name__ == "__main__":
    unittest.main()
