"""Human referral directory and paid-service disclosure.

Only real providers that a reviewer has verified are shown in live listings.
No providers are seeded: VERA does not invent lawyers, barristers, fees or
credentials. Demo records (if ever created) are excluded from live listings.
No payment is processed and no provider is contacted automatically.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

import config
from database import Database

PROVIDER_CATEGORIES = ("solicitor", "barrister", "advocate", "legal_aid_body", "advice_service", "support_service")

REQUIRED_FOR_VERIFIED = ("name", "category", "country", "website", "professional_status", "last_verified")

NO_LISTING_EN = "No verified listing is currently available."
NO_LISTING_BN = "এই মুহূর্তে কোনো যাচাইকৃত তালিকা নেই।"


def validate_provider(rec: Dict[str, Any]) -> List[str]:
    """Return a list of problems. A provider may only be 'verified' when all
    required fields are present; fees/contacts only shown if confirmed."""
    problems = []
    for f in ("name", "category", "country"):
        if not str(rec.get(f) or "").strip():
            problems.append("Missing {}".format(f))
    if rec.get("category") and rec["category"] not in PROVIDER_CATEGORIES:
        problems.append("Unknown category")
    if rec.get("verification_status") == "verified":
        for f in REQUIRED_FOR_VERIFIED:
            if not str(rec.get(f) or "").strip():
                problems.append("Verified providers require {}".format(f))
        if rec.get("is_demo"):
            problems.append("Demo records cannot be verified")
    return problems


def add_provider(db: Database, rec: Dict[str, Any]) -> int:
    problems = validate_provider(rec)
    if problems:
        raise ValueError("; ".join(problems))
    return db.add_provider(rec)


def live_providers(db: Database, country: Optional[str], category: Optional[str] = None) -> List[Dict[str, Any]]:
    if not config.is_valid_country(country):
        return []
    return db.list_providers(country=country, category=category, live_only=True)


def public_view(provider: Dict[str, Any]) -> Dict[str, str]:
    """What the UI may show. Unconfirmed contact/fee data is withheld."""
    return {
        "Provider name": provider["name"],
        "Service category": provider["category"],
        "Jurisdiction": provider.get("jurisdiction") or "Not stated",
        "Official website": provider.get("website") or "Not stated",
        "Professional status": provider.get("professional_status") or "Not stated",
        "Contact": provider.get("contact") if provider.get("contact_verified") else "Not verified - not shown",
        "Fee": provider.get("fee_info") if provider.get("fee_confirmed") else "Fee not confirmed",
        "Last verification date": provider.get("last_verified") or "Never",
    }


def service_disclosure(service_key: str, provider: Optional[Dict[str, Any]] = None) -> Dict[str, str]:
    """Disclosure panel for a paid professional service. Without a verified
    provider every field states that the information is not available."""
    tier = config.service_tier(service_key)
    if tier != "paid":
        raise ValueError("Disclosure applies to paid services only")
    na = "Not available - no verified provider listed"
    if not provider or provider.get("verification_status") != "verified" or provider.get("is_demo"):
        return {
            "verified_identity": na,
            "regulatory_status": na,
            "scope": "To be agreed in writing with a verified professional",
            "confirmed_fee": "No fee confirmed",
            "additional_costs": na,
            "cancellation_terms": na,
            "refund_terms": na,
            "delivered_by": "A qualified professional (not VERA's AI). No booking or payment is possible in this MVP.",
        }
    return {
        "verified_identity": "{} (verified {})".format(provider["name"], provider.get("last_verified") or "-"),
        "regulatory_status": provider.get("professional_status") or na,
        "scope": provider.get("scope") or "Not stated",
        "confirmed_fee": provider.get("fee_info") if provider.get("fee_confirmed") else "No fee confirmed",
        "additional_costs": provider.get("additional_costs") or "Not stated",
        "cancellation_terms": provider.get("cancellation_terms") or "Not stated",
        "refund_terms": provider.get("refund_terms") or "Not stated",
        "delivered_by": "A qualified professional (not VERA's AI). No booking or payment is possible in this MVP.",
    }
