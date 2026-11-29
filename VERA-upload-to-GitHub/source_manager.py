"""Legal source register for VERA.

Source retrieval is kept separate from any generated explanation: this module
only returns stored records with their verification status. It never scrapes
websites. Seed records are official/public bodies whose content has NOT yet
been verified by a human reviewer, so they are stored as 'unverified'.
A source becomes 'verified' only when an admin reviewer marks it so after
actually checking it.
"""
from __future__ import annotations

import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

from database import Database

ALL = ["medical", "banking", "general_legal", "housing", "civil", "women_protection", "human_rights"]

SOURCE_TYPES = ("legislation", "court", "government", "regulator", "ombudsman", "legal_aid",
                "human_rights", "advice_service", "support_service", "directory")

# Official bodies only. verification_status is deliberately 'unverified' and
# last_verified is None: nobody has checked these records in this MVP.
SEED_SOURCES: List[Dict[str, Any]] = [
    # ---------------- United Kingdom
    {"title": "legislation.gov.uk - UK legislation", "authority": "The National Archives", "country": "UK",
     "jurisdiction": "United Kingdom", "url": "https://www.legislation.gov.uk", "source_type": "legislation",
     "departments": ALL},
    {"title": "Check if you can get legal aid", "authority": "GOV.UK / Legal Aid Agency", "country": "UK",
     "jurisdiction": "England and Wales", "url": "https://www.gov.uk/check-legal-aid", "source_type": "legal_aid",
     "departments": ALL},
    {"title": "Financial Ombudsman Service", "authority": "Financial Ombudsman Service", "country": "UK",
     "jurisdiction": "United Kingdom", "url": "https://www.financial-ombudsman.org.uk", "source_type": "ombudsman",
     "departments": ["banking"]},
    {"title": "Financial Conduct Authority", "authority": "Financial Conduct Authority", "country": "UK",
     "jurisdiction": "United Kingdom", "url": "https://www.fca.org.uk", "source_type": "regulator",
     "departments": ["banking"]},
    {"title": "Housing Ombudsman Service", "authority": "Housing Ombudsman Service", "country": "UK",
     "jurisdiction": "England", "url": "https://www.housing-ombudsman.org.uk", "source_type": "ombudsman",
     "departments": ["housing"]},
    {"title": "Parliamentary and Health Service Ombudsman", "authority": "Parliamentary and Health Service Ombudsman",
     "country": "UK", "jurisdiction": "England", "url": "https://www.ombudsman.org.uk", "source_type": "ombudsman",
     "departments": ["medical"]},
    {"title": "General Medical Council", "authority": "General Medical Council", "country": "UK",
     "jurisdiction": "United Kingdom", "url": "https://www.gmc-uk.org", "source_type": "regulator",
     "departments": ["medical"]},
    {"title": "Independent Office for Police Conduct", "authority": "Independent Office for Police Conduct",
     "country": "UK", "jurisdiction": "England and Wales", "url": "https://www.policeconduct.gov.uk",
     "source_type": "regulator", "departments": ["human_rights"]},
    {"title": "Equality and Human Rights Commission", "authority": "Equality and Human Rights Commission",
     "country": "UK", "jurisdiction": "Great Britain", "url": "https://www.equalityhumanrights.com",
     "source_type": "human_rights", "departments": ["human_rights", "women_protection", "general_legal"]},
    {"title": "Acas - workplace rights", "authority": "Acas", "country": "UK", "jurisdiction": "Great Britain",
     "url": "https://www.acas.org.uk", "source_type": "government", "departments": ["general_legal"]},
    {"title": "HM Courts and Tribunals Service", "authority": "HM Courts and Tribunals Service", "country": "UK",
     "jurisdiction": "England and Wales",
     "url": "https://www.gov.uk/government/organisations/hm-courts-and-tribunals-service",
     "source_type": "court", "departments": ["civil", "general_legal", "housing"]},
    {"title": "Citizens Advice", "authority": "Citizens Advice", "country": "UK", "jurisdiction": "England and Wales",
     "url": "https://www.citizensadvice.org.uk", "source_type": "advice_service",
     "departments": ["general_legal", "housing", "banking", "civil"]},
    {"title": "Solicitors Regulation Authority", "authority": "Solicitors Regulation Authority", "country": "UK",
     "jurisdiction": "England and Wales", "url": "https://www.sra.org.uk", "source_type": "regulator",
     "departments": []},
    {"title": "Find a Solicitor", "authority": "The Law Society", "country": "UK", "jurisdiction": "England and Wales",
     "url": "https://solicitors.lawsociety.org.uk", "source_type": "directory", "departments": []},
    {"title": "Bar Standards Board", "authority": "Bar Standards Board", "country": "UK",
     "jurisdiction": "England and Wales", "url": "https://www.barstandardsboard.org.uk", "source_type": "regulator",
     "departments": []},
    # ---------------- United States
    {"title": "United States Code", "authority": "Office of the Law Revision Counsel, U.S. House of Representatives",
     "country": "US", "jurisdiction": "United States (federal)", "url": "https://uscode.house.gov",
     "source_type": "legislation", "departments": ALL},
    {"title": "Legal Services Corporation - find legal aid", "authority": "Legal Services Corporation", "country": "US",
     "jurisdiction": "United States", "url": "https://www.lsc.gov", "source_type": "legal_aid", "departments": ALL},
    # ---------------- Bangladesh
    {"title": "Laws of Bangladesh", "authority": "Legislative and Parliamentary Affairs Division", "country": "BD",
     "jurisdiction": "Bangladesh", "url": "http://bdlaws.minlaw.gov.bd", "source_type": "legislation",
     "departments": ALL},
    {"title": "National Legal Aid Services Organisation", "authority": "Government of Bangladesh", "country": "BD",
     "jurisdiction": "Bangladesh", "url": "https://nlaso.gov.bd", "source_type": "legal_aid", "departments": ALL},
    {"title": "Bangladesh Bank", "authority": "Bangladesh Bank", "country": "BD", "jurisdiction": "Bangladesh",
     "url": "https://www.bb.org.bd", "source_type": "regulator", "departments": ["banking"]},
    {"title": "National Human Rights Commission, Bangladesh", "authority": "National Human Rights Commission",
     "country": "BD", "jurisdiction": "Bangladesh", "url": "https://www.nhrc.org.bd", "source_type": "human_rights",
     "departments": ["human_rights", "women_protection"]},
    {"title": "Bangladesh Medical and Dental Council", "authority": "Bangladesh Medical and Dental Council",
     "country": "BD", "jurisdiction": "Bangladesh", "url": "https://www.bmdc.org.bd", "source_type": "regulator",
     "departments": ["medical"]},
    {"title": "Supreme Court of Bangladesh", "authority": "Supreme Court of Bangladesh", "country": "BD",
     "jurisdiction": "Bangladesh", "url": "https://www.supremecourt.gov.bd", "source_type": "court",
     "departments": ["civil", "human_rights", "general_legal"]},
    {"title": "Directorate of National Consumer Rights Protection", "authority": "Government of Bangladesh",
     "country": "BD", "jurisdiction": "Bangladesh", "url": "https://dncrp.gov.bd", "source_type": "government",
     "departments": ["general_legal"]},
    {"title": "Ministry of Women and Children Affairs", "authority": "Government of Bangladesh", "country": "BD",
     "jurisdiction": "Bangladesh", "url": "https://mowca.gov.bd", "source_type": "government",
     "departments": ["women_protection"]},
    {"title": "Bangladesh Police", "authority": "Government of Bangladesh", "country": "BD",
     "jurisdiction": "Bangladesh", "url": "https://www.police.gov.bd", "source_type": "government",
     "departments": ["human_rights", "women_protection"]},
]

STATUS_LABELS = {
    "verified": ("Verified by reviewer", "পর্যালোচক কর্তৃক যাচাইকৃত"),
    "unverified": ("Not yet verified", "এখনও যাচাই করা হয়নি"),
    "outdated": ("Marked outdated", "পুরনো হিসেবে চিহ্নিত"),
    "rejected": ("Rejected", "বাতিল"),
}


def seed_sources(db: Database) -> int:
    """Insert seed records (idempotent). Never overwrites a reviewer's verification status."""
    for rec in SEED_SOURCES:
        db.upsert_source(dict(rec, verification_status="unverified", last_verified=None))
    return len(SEED_SOURCES)


def status_label(status: str, lang: str = "en") -> str:
    en, bn = STATUS_LABELS.get(status, STATUS_LABELS["unverified"])
    return bn if lang == "bn" else en


def get_pathways(db: Database, country: Optional[str], department: str,
                 source_types: Optional[List[str]] = None) -> Dict[str, Any]:
    """Return official pathways for a country/department with honest status."""
    if not country or country not in ("BD", "UK", "US"):
        return {"sources": [], "verified_count": 0,
                "message": "VERA has no source records for this country yet. Please consult official "
                           "government or court websites in your jurisdiction, or a qualified lawyer."}
    sources = [s for s in db.list_sources(country=country, department=department, source_types=source_types)
               if s["verification_status"] not in ("rejected", "outdated")]
    verified = [s for s in sources if s["verification_status"] == "verified"]
    if not sources:
        msg = "No source records are available for this department and country."
    elif not verified:
        msg = ("Verified information is not currently available. The official bodies below are listed for "
               "signposting only; their details have not yet been verified by a VERA reviewer.")
    else:
        msg = "{} of {} listed sources have been verified by a reviewer.".format(len(verified), len(sources))
    return {"sources": sources, "verified_count": len(verified), "message": msg}


def verification_rate(db: Database) -> float:
    rows = db.list_sources()
    if not rows:
        return 0.0
    return sum(1 for r in rows if r["verification_status"] == "verified") / len(rows)


def check_reachability(url: str, timeout: float = 6.0) -> str:
    """User-triggered single HEAD request. Records reachability only - this is
    NOT content verification and never changes verification_status."""
    if not url.lower().startswith(("http://", "https://")):
        return "invalid url"
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "VERA-local-mvp-link-check"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # nosec - fixed, user-triggered
            return "reachable (HTTP {})".format(resp.status)
    except urllib.error.HTTPError as e:
        return "responded HTTP {}".format(e.code)
    except Exception as e:  # network errors: report safely
        return "not reachable ({})".format(type(e).__name__)
