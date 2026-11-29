"""Role access for VERA. Nobody can pick a professional role for themselves.

* public       - default for everyone.
* professional - only by signing in with a one-time-issued access code that is
                 linked to a provider record a reviewer has VERIFIED. Unverified
                 or demo records can never get a code or sign in.
* admin        - only if VERA_ADMIN_CODE is set in the environment (min. 12
                 characters) and the matching code is entered.

Codes are compared in constant time and only a SHA-256 hash is stored.
This is a local-MVP mechanism, not production authentication.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from typing import Any, Dict, Optional

from database import Database

MIN_ADMIN_CODE_LEN = 12


def _hash(code: str) -> str:
    return hashlib.sha256(("vera-access:" + code.strip()).encode("utf-8")).hexdigest()


def admin_configured() -> bool:
    return len(os.environ.get("VERA_ADMIN_CODE", "")) >= MIN_ADMIN_CODE_LEN


def verify_admin_code(code: str) -> bool:
    expected = os.environ.get("VERA_ADMIN_CODE", "")
    if len(expected) < MIN_ADMIN_CODE_LEN or not code:
        return False
    return hmac.compare_digest(code.strip().encode("utf-8"), expected.encode("utf-8"))


def issue_professional_code(db: Database, provider_id: int) -> str:
    """Admin action. Returns a new code ONCE; only its hash is stored. Replaces any previous code."""
    prov = db.get_provider(provider_id)
    if not prov:
        raise ValueError("Provider not found.")
    if prov["verification_status"] != "verified" or prov["is_demo"]:
        raise ValueError("Access codes can only be issued to verified, real professionals.")
    code = "VERA-PRO-" + secrets.token_urlsafe(12)
    db.set_provider_access_hash(provider_id, _hash(code))
    return code


def revoke_professional_code(db: Database, provider_id: int) -> None:
    db.set_provider_access_hash(provider_id, None)


def professional_sign_in(db: Database, code: str) -> Optional[Dict[str, Any]]:
    """Return the verified provider for this code, or None. The DB query itself
    requires verification_status='verified' and is_demo=0."""
    if not code or len(code.strip()) < 12:
        return None
    return db.find_provider_by_access_hash(_hash(code))


def reviewer_public_info(db: Database, provider_id: Optional[int]) -> Optional[Dict[str, str]]:
    """Reviewer details a case owner is authorised to see - only for verified reviewers,
    and only fields intended for publication (contact shown only if verified)."""
    if not provider_id:
        return None
    prov = db.get_provider(provider_id)
    if not prov or prov["verification_status"] != "verified" or prov["is_demo"]:
        return None
    return {
        "name": prov["name"],
        "category": prov["category"],
        "jurisdiction": prov.get("jurisdiction") or "",
        "professional_status": prov.get("professional_status") or "",
        "regulator_reference": prov.get("regulator_reference") or "",
        "verification_status": prov["verification_status"],
        "last_verified": prov.get("last_verified") or "",
        "contact": prov.get("contact") if prov.get("contact_verified") else "",
    }
