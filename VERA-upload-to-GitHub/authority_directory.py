"""Country-specific directory of competent authorities (Bangladesh, UK, US).

For each case VERA looks for the institution with legal powers to receive the
complaint, investigate, regulate, enforce, award remedies or discipline.

Honesty rules built into this module:
* Seed records contain ONLY an institution's name, type and official website.
  Mandate, complaint types, procedure, contact details and enforcement powers are
  left EMPTY and every record starts 'unverified'. An administrator fills these in
  from the official source and records the source URL and date (verify_profile).
* High Commissions / Embassies (type 'consular') are never treated as regulators.
  They are suggested only when the case has a cross-border / consular element, and
  always after any competent regulator.
* Independent regulators, commissions and ombudsmen are listed before other bodies.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from database import Database, now_iso

AUTHORITY_TYPES = {
    "medical_regulator": ("Medical and healthcare regulator", "চিকিৎসা ও স্বাস্থ্যসেবা নিয়ন্ত্রক সংস্থা"),
    "financial_regulator": ("Financial and banking regulator", "আর্থিক ও ব্যাংকিং নিয়ন্ত্রক সংস্থা"),
    "human_rights_commission": ("Human rights commission", "মানবাধিকার কমিশন"),
    "equality_commission": ("Women's protection / equality body", "নারী সুরক্ষা / সমতা সংস্থা"),
    "police_oversight": ("Police complaints and oversight body", "পুলিশ অভিযোগ ও তদারকি সংস্থা"),
    "housing_regulator": ("Housing regulatory authority", "আবাসন নিয়ন্ত্রক কর্তৃপক্ষ"),
    "ombudsman": ("Ombudsman", "ন্যায়পাল"),
    "enforcement_body": ("Government enforcement / disciplinary body", "সরকারি প্রয়োগকারী / শৃঙ্খলা কর্তৃপক্ষ"),
    "legal_professional_regulator": ("Legal profession regulator", "আইন পেশার নিয়ন্ত্রক সংস্থা"),
    "legal_aid": ("Legal aid body", "আইনি সহায়তা সংস্থা"),
    "directory": ("Official directory (not itself a regulator)", "সরকারি তালিকা (নিজে নিয়ন্ত্রক নয়)"),
    "consular": ("High Commission / Embassy (consular help only)", "হাই কমিশন / দূতাবাস (শুধু কনস্যুলার সহায়তা)"),
}

# Which authority types are competent for each department, in priority order.
SECTOR_TYPES: Dict[str, List[str]] = {
    "medical": ["medical_regulator", "ombudsman", "enforcement_body", "directory"],
    "banking": ["financial_regulator", "ombudsman", "enforcement_body"],
    "women_protection": ["enforcement_body", "equality_commission", "human_rights_commission"],
    "human_rights": ["police_oversight", "human_rights_commission", "ombudsman", "enforcement_body"],
    "housing": ["housing_regulator", "ombudsman", "enforcement_body"],
    "civil": ["legal_aid", "legal_professional_regulator"],
    "general_legal": ["enforcement_body", "legal_aid", "legal_professional_regulator", "equality_commission"],
}
# Types that are independent regulators/commissions/ombudsmen: listed first.
INDEPENDENT = {"medical_regulator", "financial_regulator", "human_rights_commission", "equality_commission",
               "police_oversight", "housing_regulator", "ombudsman", "legal_professional_regulator"}

CONSULAR_TRIGGERS_EN = [r"\bembassy\b", r"\bhigh commission\b", r"\bconsulate\b", r"\bforeign national\b",
                        r"\babroad\b", r"\bvisa\b", r"\bpassport\b", r"\bmigrant\b", r"\bnot a citizen\b",
                        r"\bwhile (travelling|traveling|visiting)\b", r"\bdeport"]
CONSULAR_TRIGGERS_BN = ["দূতাবাস", "হাই কমিশন", "বিদেশে", "প্রবাসী", "ভিসা", "পাসপোর্ট", "বিদেশি নাগরিক"]


def _a(name: str, country: str, jurisdiction: str, atype: str, sectors: List[str], url: str,
       note: str = "") -> Dict[str, Any]:
    return {"name": name, "country": country, "jurisdiction": jurisdiction, "authority_type": atype,
            "sectors": sectors, "official_url": url, "scope_note": note}


ALL = list(SECTOR_TYPES.keys())

# When the account mentions these words, the matching institution is listed first within its type
# (e.g. complaints about an individual doctor go to the doctors' regulator before the hospital regulator).
PREFER_KEYWORDS: Dict[str, List[str]] = {
    "General Medical Council": ["doctor", "surgeon", "gp", "physician", "consultant"],
    "Bangladesh Medical and Dental Council": ["doctor", "surgeon", "physician", "dentist", "ডাক্তার", "চিকিৎসক"],
    "Care Quality Commission": ["hospital", "clinic", "care home", "ward"],
}


def _prefers(name: str, text: str) -> bool:
    lowered = (text or "").lower()
    return any(re.search(r"(?<![a-z])" + re.escape(k) + r"(?![a-z])", lowered) or k in (text or "")
               for k in PREFER_KEYWORDS.get(name, []))

# Names and official websites only. Everything else must be verified before it is filled in.
SEED_AUTHORITIES: List[Dict[str, Any]] = [
    # ------------------------------------------------------------ United Kingdom
    _a("General Medical Council", "UK", "United Kingdom", "medical_regulator", ["medical"], "https://www.gmc-uk.org"),
    _a("Care Quality Commission", "UK", "England", "medical_regulator", ["medical"], "https://www.cqc.org.uk"),
    _a("Parliamentary and Health Service Ombudsman", "UK", "England", "ombudsman", ["medical"],
       "https://www.ombudsman.org.uk"),
    _a("Financial Conduct Authority", "UK", "United Kingdom", "financial_regulator", ["banking"], "https://www.fca.org.uk"),
    _a("Financial Ombudsman Service", "UK", "United Kingdom", "ombudsman", ["banking"],
       "https://www.financial-ombudsman.org.uk"),
    _a("Independent Office for Police Conduct", "UK", "England and Wales", "police_oversight", ["human_rights"],
       "https://www.policeconduct.gov.uk"),
    _a("Equality and Human Rights Commission", "UK", "Great Britain", "equality_commission",
       ["women_protection", "human_rights", "general_legal", "housing", "banking"], "https://www.equalityhumanrights.com"),
    _a("Housing Ombudsman Service", "UK", "England", "ombudsman", ["housing"], "https://www.housing-ombudsman.org.uk"),
    _a("Regulator of Social Housing", "UK", "England", "housing_regulator", ["housing"],
       "https://www.gov.uk/government/organisations/regulator-of-social-housing"),
    _a("Local Government and Social Care Ombudsman", "UK", "England", "ombudsman", ["housing", "general_legal"],
       "https://www.lgo.org.uk"),
    _a("Police (report a crime)", "UK", "United Kingdom", "enforcement_body", ["women_protection", "human_rights", "banking"],
       "https://www.police.uk"),
    _a("Solicitors Regulation Authority", "UK", "England and Wales", "legal_professional_regulator",
       ["civil", "general_legal"], "https://www.sra.org.uk"),
    _a("Bar Standards Board", "UK", "England and Wales", "legal_professional_regulator", ["civil", "general_legal"],
       "https://www.barstandardsboard.org.uk"),
    _a("Check if you can get legal aid (GOV.UK)", "UK", "England and Wales", "legal_aid", ALL,
       "https://www.gov.uk/check-legal-aid"),
    _a("British embassies and high commissions (FCDO finder)", "UK", "International", "consular", ALL,
       "https://www.gov.uk/world/embassies",
       "For British nationals abroad. Consular help only - not a regulator or complaints body."),
    # ---------------------------------------------------------------- Bangladesh
    _a("Bangladesh Medical and Dental Council", "BD", "Bangladesh", "medical_regulator", ["medical"],
       "https://www.bmdc.org.bd"),
    _a("Bangladesh Bank", "BD", "Bangladesh", "financial_regulator", ["banking"], "https://www.bb.org.bd"),
    _a("National Human Rights Commission, Bangladesh", "BD", "Bangladesh", "human_rights_commission",
       ["human_rights", "women_protection"], "https://www.nhrc.org.bd"),
    _a("Directorate of National Consumer Rights Protection", "BD", "Bangladesh", "enforcement_body",
       ["general_legal", "banking", "medical"], "https://dncrp.gov.bd"),
    _a("Bangladesh Police", "BD", "Bangladesh", "enforcement_body", ["women_protection", "human_rights", "banking"],
       "https://www.police.gov.bd"),
    _a("Ministry of Women and Children Affairs", "BD", "Bangladesh", "equality_commission", ["women_protection"],
       "https://mowca.gov.bd"),
    _a("National Legal Aid Services Organisation", "BD", "Bangladesh", "legal_aid", ALL, "https://nlaso.gov.bd"),
    _a("Ministry of Foreign Affairs (Bangladesh missions abroad)", "BD", "International", "consular", ALL,
       "https://mofa.gov.bd",
       "For Bangladeshi nationals abroad. Consular help only - not a regulator or complaints body."),
    # ------------------------------------------------------------- United States
    _a("Federation of State Medical Boards (directory of state medical boards)", "US", "United States (state level)",
       "directory", ["medical"], "https://www.fsmb.org",
       "Doctors are licensed and disciplined by STATE medical boards; use this directory to find the right one."),
    _a("HHS Office for Civil Rights", "US", "United States (federal)", "enforcement_body", ["medical"],
       "https://www.hhs.gov/ocr"),
    _a("Consumer Financial Protection Bureau", "US", "United States (federal)", "financial_regulator", ["banking"],
       "https://www.consumerfinance.gov"),
    _a("Office of the Comptroller of the Currency (HelpWithMyBank)", "US", "United States (federal)",
       "financial_regulator", ["banking"], "https://www.helpwithmybank.gov"),
    _a("Federal Trade Commission (ReportFraud)", "US", "United States (federal)", "enforcement_body",
       ["banking", "general_legal"], "https://reportfraud.ftc.gov"),
    _a("U.S. Department of Justice, Civil Rights Division", "US", "United States (federal)", "enforcement_body",
       ["human_rights", "women_protection", "housing"], "https://civilrights.justice.gov"),
    _a("U.S. Equal Employment Opportunity Commission", "US", "United States (federal)", "equality_commission",
       ["women_protection", "general_legal"], "https://www.eeoc.gov"),
    _a("U.S. Department of Housing and Urban Development", "US", "United States (federal)", "housing_regulator",
       ["housing"], "https://www.hud.gov"),
    _a("Legal Services Corporation (find legal aid)", "US", "United States", "legal_aid", ALL, "https://www.lsc.gov"),
    _a("U.S. embassies and consulates (State Department)", "US", "International", "consular", ALL,
       "https://www.usembassy.gov", "For U.S. citizens abroad. Consular help only - not a regulator or complaints body."),
]

PROFILE_FIELDS = ("mandate", "complaint_types", "complaint_procedure", "contact", "enforcement_powers")

SCHEMA = """
CREATE TABLE IF NOT EXISTS authorities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    country TEXT NOT NULL,
    jurisdiction TEXT,
    authority_type TEXT NOT NULL,
    sectors TEXT NOT NULL DEFAULT '',
    official_url TEXT NOT NULL,
    scope_note TEXT,
    mandate TEXT,
    complaint_types TEXT,
    complaint_procedure TEXT,
    contact TEXT,
    enforcement_powers TEXT,
    verification_source TEXT,
    verified_on TEXT,
    verified_by TEXT,
    verification_status TEXT NOT NULL DEFAULT 'unverified',
    UNIQUE(name, country)
);
"""


def init(db: Database) -> int:
    """Create the table and seed records. Idempotent; never overwrites verified details."""
    with db.connect() as conn:
        conn.executescript(SCHEMA)
        for a in SEED_AUTHORITIES:
            conn.execute(
                """INSERT INTO authorities (name, country, jurisdiction, authority_type, sectors, official_url, scope_note)
                   VALUES (?,?,?,?,?,?,?)
                   ON CONFLICT(name, country) DO UPDATE SET authority_type=excluded.authority_type,
                   sectors=excluded.sectors, jurisdiction=excluded.jurisdiction, scope_note=excluded.scope_note""",
                (a["name"], a["country"], a["jurisdiction"], a["authority_type"], ",".join(a["sectors"]),
                 a["official_url"], a["scope_note"] or None))
    return len(SEED_AUTHORITIES)


def _row(r: Any) -> Dict[str, Any]:
    d = dict(r)
    d["sectors"] = [s for s in (d.get("sectors") or "").split(",") if s]
    return d


def list_authorities(db: Database, country: Optional[str] = None, sector: Optional[str] = None,
                     authority_type: Optional[str] = None) -> List[Dict[str, Any]]:
    q, p = "SELECT * FROM authorities WHERE 1=1", []  # type: str, List[Any]
    if country:
        q += " AND country = ?"
        p.append(country)
    if authority_type:
        q += " AND authority_type = ?"
        p.append(authority_type)
    with db.connect() as conn:
        rows = [_row(r) for r in conn.execute(q + " ORDER BY name", p).fetchall()]
    if sector:
        rows = [r for r in rows if sector in r["sectors"]]
    return rows


def get_authority(db: Database, authority_id: Optional[int]) -> Optional[Dict[str, Any]]:
    if not authority_id:
        return None
    with db.connect() as conn:
        r = conn.execute("SELECT * FROM authorities WHERE id = ?", (authority_id,)).fetchone()
    return _row(r) if r else None


def consular_relevant(text: str) -> bool:
    lowered = (text or "").lower()
    return any(re.search(p, lowered) for p in CONSULAR_TRIGGERS_EN) or any(s in (text or "") for s in CONSULAR_TRIGGERS_BN)


def competent_authorities(db: Database, country: Optional[str], department: str,
                          text: str = "") -> Dict[str, Any]:
    """Authorities with powers for this sector and country, independent bodies first.
    Consular bodies are only added when the case has a cross-border element."""
    if country not in ("BD", "UK", "US"):
        return {"authorities": [], "consular": [], "message":
                "VERA's authority directory covers Bangladesh, the United Kingdom and the United States only."}
    order = SECTOR_TYPES.get(department, [])
    rows = [r for r in list_authorities(db, country, department) if r["authority_type"] in order]
    rows.sort(key=lambda r: (r["authority_type"] not in INDEPENDENT, order.index(r["authority_type"]),
                             not _prefers(r["name"], text), r["verification_status"] != "verified", r["name"]))
    consular = []
    if consular_relevant(text):
        consular = list_authorities(db, country, department, "consular")
    if not rows:
        msg = "No competent authority for this sector is recorded for this country yet."
    elif not any(r["verification_status"] == "verified" for r in rows):
        msg = ("These institutions appear to be relevant, but their profiles have NOT been verified yet. Check the "
               "official website before relying on them.")
    else:
        msg = "Verified profiles are marked. Always confirm the current procedure on the official website."
    if country == "US":
        msg += " In the United States many regulators (for example medical boards) operate at STATE level."
    return {"authorities": rows, "consular": consular, "message": msg}


def verify_profile(db: Database, authority_id: int, fields: Dict[str, str], source_url: str, reviewer: str) -> None:
    """Admin action: record profile details taken from an official source, and mark verified."""
    if not (source_url or "").lower().startswith(("http://", "https://")):
        raise ValueError("An official source URL is required.")
    if not (reviewer or "").strip():
        raise ValueError("Reviewer name is required.")
    clean = {k: (fields.get(k) or "").strip() or None for k in PROFILE_FIELDS}
    if not clean["mandate"] or not clean["complaint_procedure"]:
        raise ValueError("Mandate and complaint procedure are required to verify a profile.")
    with db.connect() as conn:
        cur = conn.execute(
            """UPDATE authorities SET mandate=?, complaint_types=?, complaint_procedure=?, contact=?,
               enforcement_powers=?, verification_source=?, verified_on=?, verified_by=?,
               verification_status='verified' WHERE id=?""",
            (clean["mandate"], clean["complaint_types"], clean["complaint_procedure"], clean["contact"],
             clean["enforcement_powers"], source_url.strip(), now_iso()[:10], reviewer.strip(), authority_id))
        if cur.rowcount == 0:
            raise ValueError("Authority not found.")


def type_label(authority_type: str, lang: str = "en") -> str:
    en, bn = AUTHORITY_TYPES.get(authority_type, (authority_type, authority_type))
    return bn if lang == "bn" else en
