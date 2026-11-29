import os
import re
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import analytics  # noqa: E402
import authority_directory as ad  # noqa: E402
import complaint_workflow as cw  # noqa: E402
import config  # noqa: E402
import legal_router  # noqa: E402
import source_manager  # noqa: E402
import vera_chat as vc  # noqa: E402
from database import Database, NotFoundError  # noqa: E402

VERIFIED = {"name": "Reviewer (test fixture)", "category": "solicitor", "country": "UK", "website": "https://example.org",
            "professional_status": "test", "last_verified": "2026-01-01", "verification_status": "verified"}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.db = Database(os.path.join(self.tmp, "t.db"))
        source_manager.seed_sources(self.db)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


class TestAuthorityDirectory(Base):
    def test_three_countries_seeded(self):
        for c in ("BD", "UK", "US"):
            self.assertTrue(ad.list_authorities(self.db, c), c)

    def test_seeds_are_unverified_and_never_invent_details(self):
        for a in ad.list_authorities(self.db):
            self.assertEqual(a["verification_status"], "unverified", a["name"])
            for f in ad.PROFILE_FIELDS + ("verification_source", "verified_on"):
                self.assertIsNone(a[f], (a["name"], f))
            self.assertRegex(a["official_url"], r"^https?://")
            self.assertIn(a["authority_type"], ad.AUTHORITY_TYPES)

    def test_consular_only_when_cross_border(self):
        for c in ("BD", "UK", "US"):
            for dept in ad.SECTOR_TYPES:
                r = ad.competent_authorities(self.db, c, dept, "My bank charged unfair fees")
                self.assertFalse([a for a in r["authorities"] if a["authority_type"] == "consular"])
                self.assertEqual(r["consular"], [])
        r = ad.competent_authorities(self.db, "UK", "human_rights", "I am a foreign national and was detained")
        self.assertTrue(r["consular"])
        self.assertTrue(r["authorities"])  # the competent body is still listed first
        self.assertTrue(ad.consular_relevant("আমি বিদেশে আটক"))

    def test_independent_bodies_first(self):
        r = ad.competent_authorities(self.db, "UK", "human_rights")
        types = [a["authority_type"] for a in r["authorities"]]
        self.assertEqual(types[0], "police_oversight")
        first_non_indep = next(i for i, t in enumerate(types) if t not in ad.INDEPENDENT)
        self.assertTrue(all(t not in ad.INDEPENDENT for t in types[first_non_indep:]))

    def test_doctor_complaint_goes_to_doctor_regulator_first(self):
        r = ad.competent_authorities(self.db, "UK", "medical", "The doctor misdiagnosed me")
        self.assertEqual(r["authorities"][0]["name"], "General Medical Council")
        r = ad.competent_authorities(self.db, "BD", "medical", "ডাক্তার ভুল চিকিৎসা করেছে")
        self.assertEqual(r["authorities"][0]["name"], "Bangladesh Medical and Dental Council")

    def test_us_state_level_and_unsupported(self):
        self.assertIn("STATE level", ad.competent_authorities(self.db, "US", "medical")["message"])
        self.assertEqual(ad.competent_authorities(self.db, "OTHER", "medical")["authorities"], [])

    def test_no_authority_is_invented_when_missing(self):
        r = ad.competent_authorities(self.db, "BD", "housing")
        self.assertEqual(r["authorities"], [])
        self.assertIn("No competent authority", r["message"])

    def test_verify_profile_rules_and_persistence(self):
        aid = ad.list_authorities(self.db, "UK")[0]["id"]
        with self.assertRaises(ValueError):
            ad.verify_profile(self.db, aid, {"mandate": "m", "complaint_procedure": "p"}, "not-a-url", "R")
        with self.assertRaises(ValueError):
            ad.verify_profile(self.db, aid, {"mandate": "m", "complaint_procedure": "p"}, "https://x", "")
        with self.assertRaises(ValueError):
            ad.verify_profile(self.db, aid, {"mandate": "m"}, "https://x", "R")
        ad.verify_profile(self.db, aid, {"mandate": "m", "complaint_procedure": "p"}, "https://x", "R")
        ad.init(self.db)  # re-seeding must keep verified details
        a = ad.get_authority(self.db, aid)
        self.assertEqual((a["verification_status"], a["mandate"]), ("verified", "m"))


class TestComplaintDrafting(Base):
    def make_case(self, owner="me", dept="medical",
                  desc="The doctor gave the wrong medication and refused my records"):
        return self.db.create_case(owner, consent=True, country="UK", department=dept, description=desc,
                                   evidence={"held": [], "missing": ["Medical records"]})

    def test_possible_issues_are_allegations(self):
        for item in cw.possible_issues("medical", "wrong medication and records withheld"):
            self.assertIn("alleged", item.lower())
        self.assertIn("অভিযোগ", cw.possible_issues("medical", "ভুল ওষুধ", "bn")[0])
        self.assertIn("No specific", cw.possible_issues("medical", "something else")[0])

    def test_structured_complaint_safeguards(self):
        ref = self.make_case()
        auth = ad.competent_authorities(self.db, "UK", "medical", "doctor")["authorities"][0]
        text = cw.structured_complaint(self.db.get_case("me", ref), auth, [("2026-02-01", "B"), ("2026-01-01", "A")])
        self.assertIn("DRAFT", text)
        self.assertIn("withheld until you explicitly approve", text)
        self.assertIn("NOT YET VERIFIED", text)
        self.assertIn("allegations, not findings", text)
        self.assertLess(text.index("2026-01-01"), text.index("2026-02-01"))
        for phrase in cw.FORBIDDEN_PHRASES:
            self.assertNotIn(phrase, text.lower())
        self.assertNotIn("licence", text.lower())  # never asks for a particular sanction

    def test_evidence_index_never_invents(self):
        rows = cw.evidence_index(["Receipts"], ["Medical records"], ["scan.pdf (3 KB)"])
        self.assertEqual([r["ref"] for r in rows], ["E1", "E2", "-"])
        self.assertIn("not verified by VERA", rows[0]["status"])
        self.assertIn("not stored", rows[1]["status"])


class TestSubmissionWorkflow(Base):
    def setUp(self):
        super().setUp()
        self.rid = self.db.add_provider(dict(VERIFIED))
        self.ref = self.db.create_case("me", consent=True, country="UK", department="housing",
                                       description="My landlord changed the locks")
        self.auth = ad.competent_authorities(self.db, "UK", "housing")["authorities"][0]

    def assign(self):
        self.db.update_case("me", self.ref, review_status="requested")
        self.db.assign_reviewer(self.ref, self.rid)

    def test_approval_requires_authority_and_is_owner_scoped(self):
        with self.assertRaises(ValueError):
            cw.owner_approve_sharing(self.db, "me", self.ref, True)
        cw.owner_select_authority(self.db, "me", self.ref, self.auth["id"])
        with self.assertRaises(NotFoundError):
            cw.owner_approve_sharing(self.db, "someone-else", self.ref, True)
        cw.owner_approve_sharing(self.db, "me", self.ref, True)
        self.assertTrue(cw.tracking(self.db, "me", self.ref)["share_approved_at"])
        with self.assertRaises(NotFoundError):
            cw.tracking(self.db, "someone-else", self.ref)

    def test_cannot_submit_without_review_and_approval(self):
        self.assign()
        cw.owner_select_authority(self.db, "me", self.ref, self.auth["id"])
        with self.assertRaises(ValueError):  # not yet reviewed
            cw.reviewer_advance(self.db, self.rid, self.ref, "submitted")
        self.db.reviewer_update(self.rid, self.ref, "reviewed")
        with self.assertRaises(ValueError):  # user has not approved sharing
            cw.reviewer_advance(self.db, self.rid, self.ref, "submitted")
        cw.owner_approve_sharing(self.db, "me", self.ref, True)
        cw.reviewer_advance(self.db, self.rid, self.ref, "submitted", "Sent via official online form")
        self.assertEqual(cw.tracking(self.db, "me", self.ref)["submission_status"], "submitted")
        with self.assertRaises(ValueError):  # approval locked after submission
            cw.owner_approve_sharing(self.db, "me", self.ref, False)

    def test_no_claim_of_receipt_without_confirmation(self):
        self.assign()
        cw.owner_select_authority(self.db, "me", self.ref, self.auth["id"])
        self.db.reviewer_update(self.rid, self.ref, "reviewed")
        cw.owner_approve_sharing(self.db, "me", self.ref, True)
        with self.assertRaises(ValueError):
            cw.reviewer_advance(self.db, self.rid, self.ref, "acknowledged", "", "REF-1")
        with self.assertRaises(ValueError):
            cw.reviewer_advance(self.db, self.rid, self.ref, "acknowledged", "Letter received", "")
        with self.assertRaises(ValueError):
            cw.reviewer_advance(self.db, self.rid, self.ref, "under_investigation", "")
        cw.reviewer_advance(self.db, self.rid, self.ref, "acknowledged", "Acknowledgement letter", "REF-1")
        t = cw.tracking(self.db, "me", self.ref)
        self.assertEqual((t["submission_status"], t["authority_reference"]), ("acknowledged", "REF-1"))
        self.assertEqual(t["log"][-1]["note"], "Acknowledgement letter")

    def test_only_assigned_verified_reviewer(self):
        other = self.db.add_provider(dict(VERIFIED, name="Other"))
        unverified = self.db.add_provider({"name": "U", "category": "solicitor", "country": "UK"})
        self.assign()
        for pid in (other, unverified):
            with self.assertRaises(NotFoundError):
                cw.reviewer_advance(self.db, pid, self.ref, "under_review")
        cw.reviewer_advance(self.db, self.rid, self.ref, "under_review")


class TestPatterns(Base):
    def add(self, owner, consent=True, dept="medical"):
        ref = self.db.create_case(owner, consent=True, country="UK", department=dept,
                                  description="The clinic gave the wrong medication", research_consent=consent)
        return ref

    def test_threshold_distinct_reporters_and_consent(self):
        for _ in range(4):
            self.add("same-person")
        self.assertEqual(analytics.systemic_patterns(self.db, 3), [])  # one reporter only
        self.add("p2")
        self.add("p3", consent=False)  # not counted
        self.assertEqual(analytics.systemic_patterns(self.db, 3), [])
        self.add("p4")
        groups = analytics.systemic_patterns(self.db, 3)
        self.assertEqual(len(groups), 1)
        g = groups[0]
        self.assertEqual(g["independent_reporters"], 3)
        self.assertIn("not a finding", g["status"])
        blob = str(groups)
        self.assertNotIn("wrong medication and", blob.replace("Possible failure", ""))
        self.assertNotIn("VERA-", blob)
        self.assertNotIn("same-person", blob)


class TestPublicDemo(Base):
    def test_purge_removes_old_visitor_data_only(self):
        old = self.db.create_case("v", consent=True, country="UK", department="civil", description="old")
        new = self.db.create_case("v", consent=True, country="UK", department="civil", description="new")
        demo = analytics.create_example_case(self.db, "v")
        self.db.add_pro_item("v", "deadline", "x")
        with self.db.connect() as conn:
            conn.execute("UPDATE cases SET created_at = '2000-01-01T00:00:00+00:00' WHERE case_ref IN (?, ?)", (old, demo))
            conn.execute("UPDATE pro_items SET created_at = '2000-01-01T00:00:00+00:00'")
        self.assertEqual(self.db.purge_expired(24), 2)
        refs = {c["case_ref"] for c in self.db.list_cases("v")}
        self.assertEqual(refs, {new, demo})

    def test_example_cases_fictional_and_labelled(self):
        for i in range(len(analytics.EXAMPLE_CASES)):
            for lang in ("en", "bn"):
                ref = analytics.create_example_case(self.db, "v", i, lang)
                c = self.db.get_case("v", ref)
                self.assertEqual(c["is_demo"], 1)
                self.assertTrue("FICTIONAL" in c["description"] or "কাল্পনিক" in c["description"])

    def test_demo_seed_idempotent(self):
        self.assertGreater(analytics.ensure_public_demo_data(self.db), 0)
        self.assertEqual(analytics.ensure_public_demo_data(self.db), 0)


class TestThreeCountries(Base):
    def test_us_supported(self):
        self.assertTrue(config.is_valid_country("US"))
        self.assertFalse(legal_router.route("My landlord kept my deposit", "US").needs_country)
        self.assertIn("911", [c["number"] for c in config.EMERGENCY_CONTACTS["US"]])
        self.assertTrue(source_manager.get_pathways(self.db, "US", "housing")["sources"])

    def test_chat_lists_competent_authorities(self):
        s = vc.start()
        pw = lambda c, d, t: source_manager.get_pathways(self.db, c, d, t)  # noqa: E731
        af = lambda c, d, t: ad.competent_authorities(self.db, c, d, t)  # noqa: E731
        vc.handle(s, "The bank refused my loan and I am a migrant worker abroad", "en", pw, "US", authorities_fn=af)
        r = vc.handle(s, "skip all", "en", pw, authorities_fn=af)
        msg = next(m for m in r if m["kind"] == "authorities")
        self.assertIn("Consumer Financial Protection Bureau", msg["text"])
        self.assertIn("not regulators", msg["text"])
        self.assertIn("not yet verified", msg["text"])


class TestDeploymentReadiness(unittest.TestCase):
    def read(self, *parts):
        with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
            return f.read()

    def test_requirements_match_imports(self):
        reqs = {re.split(r"[=<>]", line)[0].strip().lower()
                for line in self.read("requirements.txt").splitlines() if line.strip() and not line.startswith("#")}
        self.assertEqual(reqs, {"streamlit", "pandas"})

    def test_gitignore_protects_secrets_and_data(self):
        gi = self.read(".gitignore")
        for pattern in (".env", ".streamlit/secrets.toml", "data/*", "*.db", ".venv/", "!.env.example", "!data/.gitkeep"):
            self.assertIn(pattern, gi)

    def test_public_streamlit_config(self):
        cfg = self.read(".streamlit", "config.toml")
        self.assertIn('showErrorDetails = "none"', cfg)
        self.assertIn("maxUploadSize", cfg)

    def test_secret_templates_are_empty(self):
        for f in (".env.example", os.path.join(".streamlit", "secrets.toml.example")):
            for line in self.read(*f.split(os.sep)).splitlines():
                if re.match(r'^\s*VERA_(AI_API_KEY|ADMIN_CODE)\s*=', line):
                    self.assertRegex(line, r'=\s*("")?\s*$', line)


if __name__ == "__main__":
    unittest.main()
