import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import analytics  # noqa: E402
import case_assessment  # noqa: E402
import config  # noqa: E402
import document_assistant as docs  # noqa: E402
import referral_manager  # noqa: E402
import source_manager  # noqa: E402
from agents import barristers  # noqa: E402
from database import Database  # noqa: E402


class TestAssessment(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.db = Database(os.path.join(self.tmp, "t.db"))
        source_manager.seed_sources(self.db)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def build(self, text="My landlord will not return my deposit", dept="housing", country="UK", lang="en", **kw):
        pw = source_manager.get_pathways(self.db, country, dept)
        return case_assessment.build_assessment(text, dept, country, lang, pathways=pw, **kw)

    def test_structure(self):
        a = self.build(answers={"tenancy": "Yes"}, held_evidence=["tenancy"])
        for key in ("summary", "general_information", "practical_steps", "missing_documents",
                    "pathways", "professional_review", "disclaimer"):
            self.assertIn(key, a)
        self.assertFalse(a["is_legal_advice"])
        self.assertNotIn("Tenancy agreement", a["missing_documents"])
        self.assertIn("Notices", " ".join(a["missing_documents"]).title())
        self.assertEqual(a["summary"]["answers"][0]["answer"], "Yes")

    def test_empty_rejected(self):
        with self.assertRaises(ValueError):
            case_assessment.build_assessment("  ", "housing", "UK")

    def test_bangla_output(self):
        a = self.build("বাড়িওয়ালা অগ্রিম ফেরত দিচ্ছে না", lang="bn", country="BD")
        self.assertEqual(a["department_name"], "আবাসন ন্যায়বিচার")
        self.assertIn("আইনি পরামর্শ", a["disclaimer"])

    def test_no_country(self):
        a = case_assessment.build_assessment("deposit problem", "housing", None)
        self.assertFalse(a["jurisdiction_confirmed"])
        self.assertIsNone(a["country"])

    def test_pathways_passed_through_unchanged(self):
        a = self.build()
        for s in a["pathways"]["sources"]:
            self.assertEqual(s["verification_status"], "unverified")

    def test_professional_review(self):
        a = self.build("Police arrested my son", dept="human_rights")
        self.assertTrue(a["professional_review"]["recommended"])
        self.assertEqual(a["suggested_referral_status"], "suggested")


class TestFreePaid(unittest.TestCase):
    def test_classification(self):
        self.assertEqual(config.service_tier("emergency_guidance"), "free")
        self.assertEqual(config.service_tier("initial_assessment"), "free")
        self.assertEqual(config.service_tier("solicitor_consultation"), "paid")
        self.assertIsNone(config.service_tier("unknown"))
        self.assertEqual(len(config.free_services()) + len(config.paid_services()), len(config.SERVICES))

    def test_required_free_services(self):
        free = {s["key"] for s in config.free_services()}
        for k in ("general_info", "initial_assessment", "classification", "evidence_checklist",
                  "complaint_guidance", "official_links", "legal_aid_signposting", "emergency_guidance"):
            self.assertIn(k, free)

    def test_paid_disclosure_without_provider(self):
        d = referral_manager.service_disclosure("solicitor_consultation")
        for field in config.PAID_SERVICE_DISCLOSURE_FIELDS:
            self.assertIn(field, d)
        self.assertEqual(d["confirmed_fee"], "No fee confirmed")
        self.assertIn("not VERA", d["delivered_by"])

    def test_disclosure_rejects_free_service(self):
        with self.assertRaises(ValueError):
            referral_manager.service_disclosure("emergency_guidance")


class TestDraftLabelling(unittest.TestCase):
    def setUp(self):
        self.a = case_assessment.build_assessment("The bank charged me unfair fees", "banking", "BD")

    def test_all_user_documents_labelled(self):
        outputs = [
            docs.case_summary(self.a, "VERA-TEST"),
            docs.chronology(docs.parse_events("2024-01-02 | Paid fee\n2023-12-01 | Opened account")),
            docs.evidence_checklist(self.a),
            docs.complaint_letter(self.a),
            docs.questions_for_lawyer(self.a),
        ]
        for out in outputs:
            self.assertIn("DRAFT", out)
            self.assertIn("NOT legal advice", out)
            self.assertNotIn("approved by", out.replace("NOT been reviewed or approved by", ""))

    def test_bangla_label(self):
        self.assertIn("খসড়া", docs.case_summary(self.a, lang="bn"))

    def test_chronology_sorted(self):
        out = docs.chronology(docs.parse_events("2024-01-02 | B\n2023-12-01 | A\nundated thing"))
        self.assertLess(out.index("2023-12-01"), out.index("2024-01-02"))
        self.assertIn("[date unknown]", out)

    def test_complaint_letter_uses_placeholders_not_invented_facts(self):
        out = docs.complaint_letter(self.a)
        self.assertIn("[Your name]", out)
        self.assertIn("The bank charged me unfair fees", out)

    def test_professional_drafts_labelled_and_no_authorities(self):
        outs = [
            barristers.skeleton_argument("Test v Test", ["Issue one"]),
            barristers.legal_opinion("Q", "F"),
            barristers.build_chronology([("2024-01-01", "x")]),
            barristers.summarise_document("A sentence. Another one on 01/02/2024."),
            barristers.client_intake_summary({"summary": "x"}),
            barristers.evidence_checklist(["a"], ["a"]),
        ]
        for out in outs:
            self.assertIn("AI-GENERATED DRAFT - REQUIRES PROFESSIONAL REVIEW", out)
        sk = barristers.skeleton_argument("Matter", ["Issue"])
        self.assertIn(barristers.AUTHORITY_PLACEHOLDER, sk)
        self.assertEqual(barristers.find_citations(sk.replace("Matter", "")), [])

    def test_citations_flagged_unverified(self):
        res = barristers.check_citations("See [2020] UKSC 5 and Smith v Jones.")
        self.assertTrue(res)
        self.assertTrue(all(r["status"] == "unverified" for r in res))


class TestAnalytics(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.db = Database(os.path.join(self.tmp, "t.db"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_metrics_and_filters(self):
        analytics.generate_demo_cases(self.db, 10, seed=3)
        self.db.create_case("u", consent=True, country="UK", department="civil", description="x")
        m = analytics.compute_metrics(self.db)
        self.assertEqual(m["total_cases"], 11)
        self.assertEqual(m["demo_cases"], 10)
        self.assertEqual(analytics.compute_metrics(self.db, include_demo=False)["total_cases"], 1)
        self.assertEqual(analytics.compute_metrics(self.db, include_real=False)["total_cases"], 10)
        with self.db.connect() as conn:
            for (desc,) in conn.execute("SELECT description FROM cases WHERE is_demo = 1"):
                self.assertIn("SIMULATED", desc)

    def test_empty_metrics(self):
        m = analytics.compute_metrics(self.db)
        self.assertEqual(m["total_cases"], 0)
        self.assertIsNone(m["average_feedback"])

    def test_anonymised_dataset_requires_consent(self):
        self.db.create_case("u", consent=True, country="UK", department="civil", description="secret text")
        self.db.create_case("u", consent=True, country="UK", department="civil", description="secret text",
                            research_consent=True)
        ds = analytics.anonymised_research_dataset(self.db)
        self.assertEqual(len(ds), 1)
        self.assertNotIn("secret", str(ds))
        self.assertNotIn("case_ref", ds[0])


if __name__ == "__main__":
    unittest.main()
