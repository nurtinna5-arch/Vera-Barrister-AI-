"""Central configuration for VERA by JusticeAccess.

All configuration is environment-based. No credentials are hardcoded.
An optional AI backend can be enabled later via environment variables;
the application works fully without one (rule-based demo mode).
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List, Optional

BASE_DIR = Path(__file__).resolve().parent

ORG_NAME = "JusticeAccess"
AGENT_NAME = "VERA"
AGENT_MEANING = "Truth, Justice and Fairness"
TAGLINE = "Truth. Justice. Fairness."
TAGLINE_BN = "সত্য। ন্যায়বিচার। ন্যায্যতা।"
MISSION = (
    "To make access to legal information, affordable legal assistance and "
    "professional legal services easier, more transparent and more accessible."
)
MISSION_BN = (
    "আইনি তথ্য, সাশ্রয়ী আইনি সহায়তা এবং পেশাদার আইনি সেবা পাওয়াকে আরও সহজ, "
    "স্বচ্ছ এবং সবার জন্য সুলভ করা।"
)


def _load_dotenv(path: Path) -> None:
    """Minimal .env loader (stdlib only). Existing env vars take precedence."""
    if not path.exists():
        return
    try:
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value
    except OSError:
        pass


def _load_streamlit_secrets() -> None:
    """Copy VERA_* values from Streamlit secrets (Streamlit Community Cloud) into the
    environment. Existing env vars win. Values are never printed or logged."""
    try:
        import streamlit as st  # optional: absent when tests run without Streamlit
        items = dict(st.secrets)
    except Exception:  # no secrets file, or Streamlit not installed
        return
    for key, value in items.items():
        if key.startswith("VERA_") and isinstance(value, (str, int, float, bool)) and key not in os.environ:
            os.environ[key] = str(value)


_load_dotenv(BASE_DIR / ".env")
_load_streamlit_secrets()


def _flag(name: str, default: str) -> bool:
    return os.environ.get(name, default).strip().lower() in ("1", "true", "yes")


DB_PATH = os.environ.get("VERA_DB_PATH", str(BASE_DIR / "data" / "vera.db"))
DEMO_MODE = _flag("VERA_DEMO_MODE", "true")
# Public demo (e.g. Streamlit Community Cloud): shared server, so fictional example
# cases are seeded and visitors' cases are automatically deleted after RETENTION_HOURS.
PUBLIC_DEMO = _flag("VERA_PUBLIC_DEMO", "false")
try:
    RETENTION_HOURS = max(1, int(os.environ.get("VERA_RETENTION_HOURS", "24")))
except ValueError:
    RETENTION_HOURS = 24
# Show the attachment button in the chat (file names are noted; contents are never stored).
CHAT_ATTACHMENTS = os.environ.get("VERA_CHAT_ATTACHMENTS", "true").lower() in ("1", "true", "yes")

# --------------------------------------------------------------------------
# Optional AI integration (not required). Keys are read from the environment
# only and are never displayed or logged.
# --------------------------------------------------------------------------
AI_PROVIDER = os.environ.get("VERA_AI_PROVIDER", "").strip().lower()  # e.g. "anthropic"
AI_MODEL = os.environ.get("VERA_AI_MODEL", "").strip()


def ai_enabled() -> bool:
    """True only if a provider and a key are configured in the environment."""
    return bool(AI_PROVIDER) and bool(os.environ.get("VERA_AI_API_KEY"))


def ai_status_text() -> str:
    """Safe description of AI status. Never includes the key."""
    if ai_enabled():
        return "AI provider configured: {} (key present, hidden). Integration hook only - not active in this MVP.".format(AI_PROVIDER)
    return "Rule-based demo mode (no AI provider configured)."


# --------------------------------------------------------------------------
# Countries / jurisdictions. Language never implies country.
# --------------------------------------------------------------------------
COUNTRY_UNSELECTED = "unselected"
COUNTRIES: Dict[str, Dict[str, object]] = {
    "BD": {
        "name_en": "Bangladesh",
        "name_bn": "বাংলাদেশ",
        "jurisdictions": ["Bangladesh"],
    },
    "UK": {
        "name_en": "United Kingdom",
        "name_bn": "যুক্তরাজ্য",
        "jurisdictions": ["England and Wales", "Scotland", "Northern Ireland"],
    },
    "US": {
        "name_en": "United States",
        "name_bn": "মার্কিন যুক্তরাষ্ট্র",
        "jurisdictions": ["Federal", "State (please name it in your description)"],
    },
    "OTHER": {
        "name_en": "Other / not listed",
        "name_bn": "অন্যান্য / তালিকায় নেই",
        "jurisdictions": ["Not specified"],
    },
}


def country_name(code: Optional[str], lang: str = "en") -> str:
    info = COUNTRIES.get(code or "")
    if not info:
        return "Not selected" if lang == "en" else "নির্বাচিত নয়"
    return str(info["name_bn"] if lang == "bn" else info["name_en"])


def is_valid_country(code: Optional[str]) -> bool:
    return bool(code) and code in COUNTRIES


# --------------------------------------------------------------------------
# Emergency signposting. These numbers are widely published, but they have
# NOT been verified through VERA's source register in this MVP. They are
# shown with that status so users can confirm locally. Emergency guidance is
# always free and never behind a paywall.
# --------------------------------------------------------------------------
EMERGENCY_CONTACTS: Dict[str, List[Dict[str, str]]] = {
    "BD": [
        {"label_en": "National Emergency Service (police, fire, ambulance)",
         "label_bn": "জাতীয় জরুরি সেবা (পুলিশ, ফায়ার সার্ভিস, অ্যাম্বুলেন্স)",
         "number": "999", "verification_status": "unverified"},
        {"label_en": "National helpline for violence against women and children",
         "label_bn": "নারী ও শিশু নির্যাতন প্রতিরোধে জাতীয় হেল্পলাইন",
         "number": "109", "verification_status": "unverified"},
    ],
    "UK": [
        {"label_en": "Emergency services (police, ambulance, fire)",
         "label_bn": "জরুরি সেবা (পুলিশ, অ্যাম্বুলেন্স, ফায়ার)",
         "number": "999 or 112", "verification_status": "unverified"},
        {"label_en": "NHS non-emergency medical help (England)",
         "label_bn": "এনএইচএস অ-জরুরি চিকিৎসা সহায়তা (ইংল্যান্ড)",
         "number": "111", "verification_status": "unverified"},
    ],
    "US": [
        {"label_en": "Emergency services (police, ambulance, fire)",
         "label_bn": "জরুরি সেবা (পুলিশ, অ্যাম্বুলেন্স, ফায়ার)",
         "number": "911", "verification_status": "unverified"},
    ],
}

# --------------------------------------------------------------------------
# Roles (role-based access architecture). In this local MVP the role is
# self-selected for demonstration and is NOT authenticated.
# --------------------------------------------------------------------------
ROLES = ("public", "professional", "admin")
PERMISSIONS: Dict[str, set] = {
    "public": {"ask", "own_cases", "view_sources", "view_services"},
    "professional": {"ask", "own_cases", "view_sources", "view_services", "pro_workspace"},
    "admin": {"ask", "own_cases", "view_sources", "view_services", "pro_workspace",
              "manage_sources", "manage_providers", "delete_demo", "view_dashboard_admin"},
}


def has_permission(role: str, permission: str) -> bool:
    return permission in PERMISSIONS.get(role, set())


# --------------------------------------------------------------------------
# Free and paid service model.
# --------------------------------------------------------------------------
SERVICES: List[Dict[str, str]] = [
    {"key": "general_info", "tier": "free", "name_en": "General legal information", "name_bn": "সাধারণ আইনি তথ্য"},
    {"key": "initial_assessment", "tier": "free", "name_en": "Initial case assessment", "name_bn": "প্রাথমিক কেস মূল্যায়ন"},
    {"key": "classification", "tier": "free", "name_en": "Legal issue classification", "name_bn": "আইনি সমস্যার শ্রেণিবিন্যাস"},
    {"key": "evidence_checklist", "tier": "free", "name_en": "Evidence checklists", "name_bn": "প্রমাণের চেকলিস্ট"},
    {"key": "complaint_guidance", "tier": "free", "name_en": "Complaint preparation guidance", "name_bn": "অভিযোগ প্রস্তুতির নির্দেশনা"},
    {"key": "official_links", "tier": "free", "name_en": "Official authority links", "name_bn": "সরকারি কর্তৃপক্ষের লিংক"},
    {"key": "legal_aid_signposting", "tier": "free", "name_en": "Legal aid signposting", "name_bn": "আইনি সহায়তার তথ্য"},
    {"key": "emergency_guidance", "tier": "free", "name_en": "Emergency safety guidance", "name_bn": "জরুরি নিরাপত্তা নির্দেশনা"},
    {"key": "solicitor_consultation", "tier": "paid", "name_en": "Solicitor consultation", "name_bn": "সলিসিটর / আইনজীবী পরামর্শ"},
    {"key": "barrister_consultation", "tier": "paid", "name_en": "Barrister consultation (where professionally permitted)", "name_bn": "ব্যারিস্টার পরামর্শ (পেশাগতভাবে অনুমোদিত হলে)"},
    {"key": "document_review", "tier": "paid", "name_en": "Professional document review", "name_bn": "পেশাদার নথি পর্যালোচনা"},
    {"key": "complex_assessment", "tier": "paid", "name_en": "Complex case assessment", "name_bn": "জটিল কেস মূল্যায়ন"},
    {"key": "lawyer_drafting", "tier": "paid", "name_en": "Lawyer-reviewed document drafting", "name_bn": "আইনজীবী-পর্যালোচিত নথি খসড়া"},
    {"key": "professional_referral", "tier": "paid", "name_en": "Professional referral", "name_bn": "পেশাদার রেফারেল"},
]

# Services that must never be paid, regardless of configuration.
ALWAYS_FREE = {"emergency_guidance", "general_info", "legal_aid_signposting"}


def service_tier(key: str) -> Optional[str]:
    if key in ALWAYS_FREE:
        return "free"
    for s in SERVICES:
        if s["key"] == key:
            return s["tier"]
    return None


def free_services() -> List[Dict[str, str]]:
    return [s for s in SERVICES if service_tier(s["key"]) == "free"]


def paid_services() -> List[Dict[str, str]]:
    return [s for s in SERVICES if service_tier(s["key"]) == "paid"]


# Fields that must be displayed for any paid professional service.
PAID_SERVICE_DISCLOSURE_FIELDS = (
    "verified_identity", "regulatory_status", "scope", "confirmed_fee",
    "additional_costs", "cancellation_terms", "refund_terms",
)

DRAFT_LABEL = (
    "DRAFT - generated by VERA (rule-based assistant). This is NOT legal advice, "
    "has NOT been reviewed or approved by a qualified lawyer, and must be checked "
    "by a qualified professional before any use."
)
DRAFT_LABEL_BN = (
    "খসড়া - VERA (নিয়মভিত্তিক সহকারী) দ্বারা তৈরি। এটি আইনি পরামর্শ নয়, কোনো "
    "যোগ্য আইনজীবী এটি পর্যালোচনা বা অনুমোদন করেননি; ব্যবহারের আগে অবশ্যই একজন "
    "যোগ্য পেশাদার দিয়ে যাচাই করুন।"
)
PRO_DRAFT_LABEL = (
    "AI-GENERATED DRAFT - REQUIRES PROFESSIONAL REVIEW. Generated by VERA's rule-based "
    "assistant. Contains no verified authorities. All citations must be inserted and "
    "checked by the responsible professional against official sources."
)
