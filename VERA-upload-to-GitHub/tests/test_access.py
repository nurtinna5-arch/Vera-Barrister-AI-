import os
import shutil
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import access  # noqa: E402
from database import Database, NotFoundError  # noqa: E402

VERIFIED = {"name": "Test Reviewer (fixture)", "category": "solicitor", "country": "UK", "website": "https://example.org",
            "professional_status": "test status", "last_verified": "2026-01-01", "verification_status": "verified"}


class AccessTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.db = Database(os.path.join(self.tmp, "t.db"))
        self.verified_id = self.db.add_provider(dict(VERIFIED))
        self.unverified_id = self.db.add_provider({"name": "Unverified", "category": "solicitor", "country": "UK"})
        self.demo_id = self.db.add_provider(dict(VERIFIED, name="Demo", is_demo=True))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


class TestAdminAccess(unittest.TestCase):
    def test_disabled_without_env(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertFalse(access.admin_configured())
            self.assertFalse(access.verify_admin_code("anything-at-all"))

    def test_short_code_rejected(self):
        with mock.patch.dict(os.environ, {"VERA_ADMIN_CODE": "short"}):
            self.assertFalse(access.admin_configured())
            self.assertFalse(access.verify_admin_code("short"))

    def test_code_check(self):
        with mock.patch.dict(os.environ, {"VERA_ADMIN_CODE": "a-long-admin-code"}):
            self.assertTrue(access.verify_admin_code("a-long-admin-code"))
            self.assertFalse(access.verify_admin_code("a-long-admin-codX"))
            self.assertFalse(access.verify_admin_code(""))


class TestProfessionalAccess(AccessTestCase):
    def test_only_verified_can_get_code(self):
        with self.assertRaises(ValueError):
            access.issue_professional_code(self.db, self.unverified_id)
        with self.assertRaises(ValueError):
            access.issue_professional_code(self.db, self.demo_id)
        with self.assertRaises(ValueError):
            access.issue_professional_code(self.db, 9999)

    def test_sign_in_and_revoke(self):
        code = access.issue_professional_code(self.db, self.verified_id)
        prov = access.professional_sign_in(self.db, code)
        self.assertEqual(prov["id"], self.verified_id)
        self.assertIsNone(access.professional_sign_in(self.db, code + "x"))
        self.assertIsNone(access.professional_sign_in(self.db, ""))
        access.revoke_professional_code(self.db, self.verified_id)
        self.assertIsNone(access.professional_sign_in(self.db, code))

    def test_reissue_invalidates_old_code(self):
        old = access.issue_professional_code(self.db, self.verified_id)
        new = access.issue_professional_code(self.db, self.verified_id)
        self.assertIsNone(access.professional_sign_in(self.db, old))
        self.assertIsNotNone(access.professional_sign_in(self.db, new))

    def test_unverified_hash_cannot_sign_in(self):
        # Even if a hash were somehow attached to an unverified record, sign-in must fail.
        self.db.set_provider_access_hash(self.unverified_id, access._hash("VERA-PRO-manual-code"))
        self.assertIsNone(access.professional_sign_in(self.db, "VERA-PRO-manual-code"))

    def test_hash_never_exposed(self):
        access.issue_professional_code(self.db, self.verified_id)
        self.assertNotIn("access_code_hash", self.db.get_provider(self.verified_id))
        for p in self.db.list_providers(live_only=False):
            self.assertNotIn("access_code_hash", p)


class TestHumanReview(AccessTestCase):
    def make_case(self, owner="owner-a"):
        return self.db.create_case(owner, consent=True, country="UK", department="housing", description="Fictional")

    def test_owner_can_only_request_or_withdraw(self):
        ref = self.make_case()
        self.db.update_case("owner-a", ref, review_status="requested")
        for bad in ("in_review", "reviewed"):
            with self.assertRaises(ValueError):
                self.db.update_case("owner-a", ref, review_status=bad)
        with self.assertRaises(ValueError):
            self.db.update_case("owner-a", ref, referral_status="referred")

    def test_assign_only_verified_and_requested(self):
        ref = self.make_case()
        with self.assertRaises(NotFoundError):
            self.db.assign_reviewer(ref, self.verified_id)  # not requested yet
        self.db.update_case("owner-a", ref, review_status="requested")
        with self.assertRaises(ValueError):
            self.db.assign_reviewer(ref, self.unverified_id)
        with self.assertRaises(ValueError):
            self.db.assign_reviewer(ref, self.demo_id)
        self.db.assign_reviewer(ref, self.verified_id)
        case = self.db.get_case("owner-a", ref)
        self.assertEqual(case["review_status"], "in_review")
        self.assertEqual(case["reviewer_id"], self.verified_id)

    def test_review_queue_hides_descriptions(self):
        ref = self.make_case()
        self.db.update_case("owner-a", ref, review_status="requested")
        queue = self.db.review_queue()
        self.assertEqual(queue[0]["case_ref"], ref)
        self.assertNotIn("description", queue[0])
        self.assertNotIn("owner_token", queue[0])

    def test_reviewer_sees_only_assigned(self):
        ref1, ref2 = self.make_case(), self.make_case("owner-b")
        for owner, ref in (("owner-a", ref1), ("owner-b", ref2)):
            self.db.update_case(owner, ref, review_status="requested")
        self.db.assign_reviewer(ref1, self.verified_id)
        cases = self.db.reviewer_cases(self.verified_id)
        self.assertEqual([c["case_ref"] for c in cases], [ref1])
        self.assertEqual(self.db.reviewer_cases(self.unverified_id), [])

    def test_reviewer_update_scoped(self):
        ref = self.make_case()
        self.db.update_case("owner-a", ref, review_status="requested")
        self.db.assign_reviewer(ref, self.verified_id)
        self.db.reviewer_update(self.verified_id, ref, "reviewed", "referred", "Call me at 07700 900123")
        case = self.db.get_case("owner-a", ref)
        self.assertEqual((case["review_status"], case["referral_status"]), ("reviewed", "referred"))
        self.assertNotIn("07700", case["review_note"])
        with self.assertRaises(NotFoundError):
            self.db.reviewer_update(self.unverified_id, ref, "reviewed")
        with self.assertRaises(ValueError):
            self.db.reviewer_update(self.verified_id, ref, "requested")

    def test_reviewer_public_info(self):
        info = access.reviewer_public_info(self.db, self.verified_id)
        self.assertEqual(info["name"], VERIFIED["name"])
        self.assertEqual(info["contact"], "")  # contact not verified -> withheld
        self.assertIsNone(access.reviewer_public_info(self.db, self.unverified_id))
        self.assertIsNone(access.reviewer_public_info(self.db, self.demo_id))
        self.assertIsNone(access.reviewer_public_info(self.db, None))

    def test_verified_count(self):
        self.assertEqual(self.db.verified_reviewer_count(), 1)


class TestMigration(unittest.TestCase):
    def test_old_database_upgraded_without_data_loss(self):
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, "old.db")
            conn = sqlite3.connect(path)
            conn.executescript("""
                CREATE TABLE cases (id INTEGER PRIMARY KEY AUTOINCREMENT, case_ref TEXT UNIQUE NOT NULL,
                  owner_token TEXT NOT NULL, country TEXT NOT NULL, jurisdiction TEXT, department TEXT NOT NULL,
                  language TEXT NOT NULL DEFAULT 'en', description TEXT NOT NULL, urgency TEXT NOT NULL DEFAULT 'standard',
                  assessment_json TEXT, evidence_json TEXT, sources_json TEXT,
                  referral_status TEXT NOT NULL DEFAULT 'none', review_status TEXT NOT NULL DEFAULT 'not_requested',
                  progress TEXT NOT NULL DEFAULT 'new', feedback_rating INTEGER, feedback_text TEXT,
                  correction_requested INTEGER NOT NULL DEFAULT 0, reported_outcome TEXT,
                  research_consent INTEGER NOT NULL DEFAULT 0, is_demo INTEGER NOT NULL DEFAULT 0,
                  created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
                INSERT INTO cases (case_ref, owner_token, country, department, description, created_at, updated_at)
                  VALUES ('VERA-OLD00001', 'owner-a', 'UK', 'housing', 'old record', 'x', 'x');
                CREATE TABLE providers (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, category TEXT NOT NULL,
                  country TEXT NOT NULL, jurisdiction TEXT, website TEXT, professional_status TEXT,
                  regulator_reference TEXT, contact TEXT, contact_verified INTEGER NOT NULL DEFAULT 0, fee_info TEXT,
                  fee_confirmed INTEGER NOT NULL DEFAULT 0, scope TEXT, additional_costs TEXT, cancellation_terms TEXT,
                  refund_terms TEXT, last_verified TEXT, verification_status TEXT NOT NULL DEFAULT 'unverified',
                  is_demo INTEGER NOT NULL DEFAULT 0);
            """)
            conn.commit()
            conn.close()
            db = Database(path)
            case = db.get_case("owner-a", "VERA-OLD00001")
            self.assertEqual(case["description"], "old record")
            self.assertIn("reviewer_id", case)
            self.assertIsNone(case["reviewer_id"])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
