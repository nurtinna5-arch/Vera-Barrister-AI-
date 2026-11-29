import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import source_manager  # noqa: E402
import vera_chat as vc  # noqa: E402
from agents import DEPARTMENTS  # noqa: E402
from database import Database  # noqa: E402


class ChatTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.db = Database(os.path.join(self.tmp, "t.db"))
        source_manager.seed_sources(self.db)
        self.calls = []

        def pathways(country, dept, types):
            self.calls.append((country, dept))
            return source_manager.get_pathways(self.db, country, dept, types)
        self.pw = pathways

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def kinds(self, replies):
        return [r["kind"] for r in replies]


class TestConversationFlow(ChatTestCase):
    def test_welcome_message(self):
        s = vc.start("en")
        self.assertEqual(s.messages[0]["text"], vc.TEXT["welcome"][0])
        self.assertTrue(s.messages[0]["text"].startswith("Hello! I'm VERA."))
        self.assertIn("হ্যালো", vc.start("bn").messages[0]["text"])

    def test_asks_country_when_unknown(self):
        s = vc.start()
        r = vc.handle(s, "My landlord kept my deposit", "en", self.pw)
        self.assertEqual(self.kinds(r), ["ask_country"])
        self.assertEqual(s.stage, vc.STAGE_COUNTRY)

    def test_language_never_implies_country(self):
        s = vc.start("bn")
        r = vc.handle(s, "বাড়িওয়ালা অগ্রিম ফেরত দিচ্ছে না", "bn", self.pw)
        self.assertEqual(self.kinds(r), ["ask_country"])
        self.assertIsNone(s.country)

    def test_country_parsing(self):
        for text, code in [("Bangladesh", "BD"), ("বাংলাদেশ", "BD"), ("UK", "UK"), ("england", "UK"),
                           ("যুক্তরাজ্য", "UK"), ("other", "OTHER"), ("Mars", None), ("another one", None)]:
            self.assertEqual(vc.parse_country(text), code, text)

    def test_quick_reply_labels_parse_in_both_languages(self):
        import config
        for code in ("BD", "UK", "OTHER"):
            for lang in ("en", "bn"):
                self.assertEqual(vc.parse_country(config.country_name(code, lang)), code)
        self.assertIn("এড়িয়ে যান", vc.SKIP_WORDS)
        self.assertIn("সব বাদ", vc.SKIP_ALL_WORDS)

    def test_unrecognised_country_asks_again(self):
        s = vc.start()
        vc.handle(s, "My landlord kept my deposit", "en", self.pw)
        r = vc.handle(s, "somewhere", "en", self.pw)
        self.assertEqual(self.kinds(r), ["ask_country"])
        self.assertEqual(s.stage, vc.STAGE_COUNTRY)

    def test_full_flow_uses_backend(self):
        s = vc.start()
        vc.handle(s, "My landlord kept my deposit", "en", self.pw)
        r = vc.handle(s, "United Kingdom", "en", self.pw)
        self.assertEqual(s.department, "housing")
        self.assertIn("question", self.kinds(r))
        questions = DEPARTMENTS["housing"].questions
        self.assertIn(questions[0].en, r[-1]["text"])
        for i in range(len(questions)):
            r = vc.handle(s, "answer {}".format(i), "en", self.pw)
        self.assertEqual(s.stage, vc.STAGE_READY)
        a = s.assessment
        self.assertEqual(a["department"], "housing")
        self.assertEqual(a["country"], "UK")
        self.assertEqual(len(a["summary"]["answers"]), len(questions))
        self.assertEqual(a["general_information"], [p[0] for p in DEPARTMENTS["housing"].guidance["general_information"]])
        self.assertEqual(self.calls, [("UK", "housing")])
        self.assertIn("assessment", self.kinds(r))

    def test_country_hint_skips_question(self):
        s = vc.start()
        r = vc.handle(s, "My bank charged unfair fees", "en", self.pw, country_hint="BD")
        self.assertNotIn("ask_country", self.kinds(r))
        self.assertEqual(s.country, "BD")
        self.assertEqual(s.department, "banking")

    def test_preset_department(self):
        s = vc.start("en", "civil")
        self.assertEqual(len(s.messages), 2)
        vc.handle(s, "I need some help", "en", self.pw, country_hint="UK")
        self.assertEqual(s.department, "civil")

    def test_skip_and_skip_all(self):
        s = vc.start()
        vc.handle(s, "My landlord kept my deposit", "en", self.pw, country_hint="UK")
        vc.handle(s, "skip", "en", self.pw)
        self.assertEqual(s.answers, {})
        self.assertEqual(s.q_index, 1)
        r = vc.handle(s, "skip all", "en", self.pw)
        self.assertEqual(s.stage, vc.STAGE_READY)
        self.assertIn("assessment", self.kinds(r))

    def test_restart(self):
        s = vc.start()
        vc.handle(s, "My landlord kept my deposit", "en", self.pw, country_hint="UK")
        vc.handle(s, "new", "en", self.pw)
        self.assertEqual(s.stage, vc.STAGE_DESCRIBE)
        self.assertIsNone(s.assessment)
        self.assertGreater(len(s.messages), 3)  # history kept

    def test_empty_input(self):
        s = vc.start()
        r = vc.handle(s, "   ", "en", self.pw)
        self.assertEqual(r[0]["text"], vc.TEXT["empty"][0])
        self.assertEqual(s.stage, vc.STAGE_DESCRIBE)

    def test_attachments_noted_not_stored(self):
        s = vc.start()
        r = vc.handle(s, "", "en", self.pw, attachments=["receipt.pdf (12 KB)"])
        self.assertIn("receipt.pdf", r[0]["text"])
        self.assertIn("not stored", r[0]["text"])
        self.assertEqual(s.stage, vc.STAGE_DESCRIBE)
        self.assertEqual(s.attachments, ["receipt.pdf (12 KB)"])

    def test_digest_from_assessment(self):
        s = vc.start()
        vc.handle(s, "Police arrested my brother", "en", self.pw, country_hint="BD")
        vc.handle(s, "skip all", "en", self.pw)
        d = vc.assessment_digest(s.assessment)
        self.assertIn("Human Rights and Illegal Arrest", d)
        self.assertIn("not legal advice", d)


class TestChatSafety(ChatTestCase):
    def test_urgent_first_before_country(self):
        s = vc.start()
        r = vc.handle(s, "My husband beats me and says he will kill me", "en", self.pw)
        self.assertEqual(self.kinds(r)[0], "urgent")
        self.assertEqual(r[0]["data"]["level"], "emergency")
        self.assertEqual(r[0]["data"]["contacts"], [])  # country not guessed

    def test_urgent_detected_at_any_stage(self):
        s = vc.start()
        vc.handle(s, "My landlord kept my deposit", "en", self.pw, country_hint="BD")
        r = vc.handle(s, "He is going to kill me tonight", "en", self.pw)
        self.assertEqual(r[0]["kind"], "urgent")
        self.assertIn("999", r[0]["text"])

    def test_urgent_bangla(self):
        s = vc.start("bn")
        r = vc.handle(s, "সে আমাকে মেরে ফেলবে", "bn", self.pw, country_hint="BD")
        self.assertEqual(r[0]["kind"], "urgent")
        self.assertIn("জরুরি", r[0]["text"])

    def test_no_urgent_for_ordinary_message(self):
        s = vc.start()
        r = vc.handle(s, "My landlord kept my deposit", "en", self.pw, country_hint="UK")
        self.assertNotIn("urgent", self.kinds(r))


if __name__ == "__main__":
    unittest.main()
