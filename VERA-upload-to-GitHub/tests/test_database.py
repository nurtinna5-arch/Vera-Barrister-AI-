import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import analytics  # noqa: E402
import referral_manager  # noqa: E402
import source_manager  # noqa: E402
from database import ConsentRequiredError, Database, NotFoundError, minimise_text  # noqa: E402


class DBTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.db = Database(os.path.join(self.tmp, "test.db"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def make_case(self, owner="owner-a", **kw):
        args = dict(consent=True, country="UK", department="housing", description="Fictional landlord dispute")
        args.update(kw)
        return self.db.create_case(owner, **args)


class TestCases(DBTestCase):
    def test_create_and_retrieve(self):
        ref = self.make_case(assessment={"x": 1})
        self.assertTrue(ref.startswith("VERA-"))
        case = self.db.get_case("owner-a", ref)
        self.assertEqual(case["department"], "housing")
        self.assertEqual(case["assessment"], {"x": 1})
        self.assertEqual(case["progress"], "assessment_complete")
        self.assertNotIn("owner_token", case)

    def test_random_unique_refs(self):
        refs = {self.make_case() for _ in range(20)}
        self.assertEqual(len(refs), 20)

    def test_list_only_own_cases(self):
        self.make_case("owner-a")
        self.make_case("owner-b")
        self.assertEqual(len(self.db.list_cases("owner-a")), 1)
        self.assertEqual(len(self.db.list_cases("owner-c")), 0)

    def test_cannot_access_other_users_case(self):
        ref = self.make_case("owner-a")
        with self.assertRaises(NotFoundError):
            self.db.get_case("owner-b", ref)
        with self.assertRaises(NotFoundError):
            self.db.update_case("owner-b", ref, progress="closed")
        self.assertFalse(self.db.delete_case("owner-b", ref))
        self.assertEqual(self.db.get_case("owner-a", ref)["progress"], "new")

    def test_delete(self):
        ref = self.make_case()
        self.assertTrue(self.db.delete_case("owner-a", ref))
        with self.assertRaises(NotFoundError):
            self.db.get_case("owner-a", ref)

    def test_delete_all_owner(self):
        self.make_case()
        self.make_case()
        self.make_case("owner-b")
        self.assertEqual(self.db.delete_owner_cases("owner-a"), 2)
        self.assertEqual(len(self.db.list_cases("owner-b")), 1)

    def test_update_fields_and_validation(self):
        ref = self.make_case()
        self.db.update_case("owner-a", ref, progress="closed", feedback_rating=9, review_status="requested",
                            correction_requested=True, reported_outcome="Resolved")
        c = self.db.get_case("owner-a", ref)
        self.assertEqual(c["progress"], "closed")
        self.assertEqual(c["feedback_rating"], 5)
        self.assertEqual(c["correction_requested"], 1)
        with self.assertRaises(ValueError):
            self.db.update_case("owner-a", ref, progress="hacked")
        with self.assertRaises(ValueError):
            self.db.update_case("owner-a", ref, department="civil")  # non-whitelisted field

    def test_sql_injection_is_inert(self):
        ref = self.make_case(description="'); DROP TABLE cases; --")
        self.assertEqual(self.db.get_case("owner-a", ref)["description"], "'); DROP TABLE cases; --")
        self.assertEqual(self.db.list_cases("' OR '1'='1"), [])

    def test_empty_description_rejected(self):
        with self.assertRaises(ValueError):
            self.make_case(description="   ")

    def test_delete_demo_records(self):
        self.make_case()
        analytics.generate_demo_cases(self.db, 5, seed=1)
        self.assertEqual(self.db.delete_demo_records(), 5)
        self.assertEqual(len(self.db.all_cases_for_analytics()), 1)

    def test_utf8_bangla_roundtrip(self):
        ref = self.make_case(description="বাড়িওয়ালা অগ্রিম ফেরত দিচ্ছে না", language="bn")
        self.assertEqual(self.db.get_case("owner-a", ref)["description"], "বাড়িওয়ালা অগ্রিম ফেরত দিচ্ছে না")

    def test_schema_init_idempotent(self):
        self.db.init_schema()
        Database(self.db.path)


class TestConsent(DBTestCase):
    def test_consent_required(self):
        with self.assertRaises(ConsentRequiredError):
            self.make_case(consent=False)
        self.assertEqual(self.db.list_cases("owner-a"), [])


class TestDataMinimisation(unittest.TestCase):
    def test_redacts_email_and_phone(self):
        out = minimise_text("Email me at test.person@example.com or call +44 7700 900123 or 01712345678")
        self.assertNotIn("example.com", out)
        self.assertNotIn("7700", out)
        self.assertNotIn("01712345678", out)

    def test_keeps_dates_and_amounts(self):
        out = minimise_text("On 2024-01-15 I paid 50000 taka")
        self.assertIn("2024-01-15", out)
        self.assertIn("50000", out)


class TestSources(DBTestCase):
    def setUp(self):
        super().setUp()
        source_manager.seed_sources(self.db)

    def test_seeds_are_unverified(self):
        rows = self.db.list_sources()
        self.assertTrue(rows)
        for r in rows:
            self.assertEqual(r["verification_status"], "unverified")
            self.assertIsNone(r["last_verified"])
            for field in ("title", "authority", "country", "url", "source_type"):
                self.assertTrue(r[field])

    def test_no_verified_message(self):
        pw = source_manager.get_pathways(self.db, "UK", "housing")
        self.assertEqual(pw["verified_count"], 0)
        self.assertIn("not currently available", pw["message"])

    def test_unknown_country_has_no_sources(self):
        pw = source_manager.get_pathways(self.db, "OTHER", "housing")
        self.assertEqual(pw["sources"], [])

    def test_verification_requires_reviewer(self):
        sid = self.db.list_sources()[0]["id"]
        with self.assertRaises(ValueError):
            self.db.set_source_verification(sid, "verified", "")
        self.db.set_source_verification(sid, "verified", "Reviewer A")
        row = [r for r in self.db.list_sources() if r["id"] == sid][0]
        self.assertEqual(row["verification_status"], "verified")
        self.assertIsNotNone(row["last_verified"])

    def test_reseed_preserves_verification(self):
        sid = self.db.list_sources()[0]["id"]
        self.db.set_source_verification(sid, "verified", "Reviewer A")
        source_manager.seed_sources(self.db)
        row = [r for r in self.db.list_sources() if r["id"] == sid][0]
        self.assertEqual(row["verification_status"], "verified")

    def test_reachability_does_not_verify(self):
        sid = self.db.list_sources()[0]["id"]
        self.db.record_reachability(sid, "reachable (HTTP 200)")
        row = [r for r in self.db.list_sources() if r["id"] == sid][0]
        self.assertEqual(row["verification_status"], "unverified")

    def test_invalid_url_not_requested(self):
        self.assertEqual(source_manager.check_reachability("file:///etc/passwd"), "invalid url")


class TestReferrals(DBTestCase):
    def test_no_seeded_providers(self):
        self.assertEqual(referral_manager.live_providers(self.db, "UK"), [])
        self.assertEqual(referral_manager.live_providers(self.db, "BD"), [])

    def test_unverified_and_demo_hidden(self):
        referral_manager.add_provider(self.db, {"name": "Unverified Firm", "category": "solicitor", "country": "UK"})
        self.db.add_provider({"name": "Demo", "category": "solicitor", "country": "UK", "verification_status": "verified",
                              "is_demo": True})
        self.assertEqual(referral_manager.live_providers(self.db, "UK"), [])

    def test_verified_requires_fields(self):
        with self.assertRaises(ValueError):
            referral_manager.add_provider(self.db, {"name": "X", "category": "solicitor", "country": "UK",
                                                    "verification_status": "verified"})

    def test_verified_listed_and_unconfirmed_fee_hidden(self):
        referral_manager.add_provider(self.db, {
            "name": "Test Provider (test fixture)", "category": "solicitor", "country": "UK",
            "website": "https://example.org", "professional_status": "test", "last_verified": "2026-01-01",
            "verification_status": "verified", "fee_info": "100", "fee_confirmed": False,
            "contact": "x", "contact_verified": False})
        live = referral_manager.live_providers(self.db, "UK")
        self.assertEqual(len(live), 1)
        view = referral_manager.public_view(live[0])
        self.assertEqual(view["Fee"], "Fee not confirmed")
        self.assertIn("Not verified", view["Contact"])

    def test_invalid_country(self):
        self.assertEqual(referral_manager.live_providers(self.db, None), [])


if __name__ == "__main__":
    unittest.main()
