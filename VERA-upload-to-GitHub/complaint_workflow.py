"""Evidence-based action workflow.

problem -> structured complaint -> evidence index -> competent authority ->
human review -> user's explicit approval -> authorised submission -> tracked follow-up.

Safeguards enforced here:
* Issues are described as POSSIBLE / ALLEGED - never as established facts.
* No finding of guilt, and no demand for a particular sanction (e.g. licence
  revocation): the competent authority decides after due process.
* A case cannot be marked submitted until a verified human reviewer has reviewed
  it AND the user has explicitly approved sharing their personal information.
* Acknowledgement, investigation and responses can only be recorded with a
  confirmation source (e.g. the authority's reference number or letter). VERA
  never claims an authority received or acted on a complaint without one.
"""
from __future__ import annotations

import json
import re
from datetime import date
from typing import Any, Dict, List, Optional, Tuple

import config
from database import Database, NotFoundError, minimise_text, now_iso

SUBMISSION_STEPS = [
    ("draft", "Complaint drafted", "অভিযোগের খসড়া"),
    ("under_review", "With human reviewer", "মানব পর্যালোচকের কাছে"),
    ("user_approved", "You approved sharing", "আপনি শেয়ারের অনুমতি দিয়েছেন"),
    ("submitted", "Submitted via authorised channel", "অনুমোদিত মাধ্যমে জমা"),
    ("acknowledged", "Receipt confirmed by authority", "কর্তৃপক্ষ প্রাপ্তি নিশ্চিত করেছে"),
    ("under_investigation", "Investigation confirmed", "তদন্ত নিশ্চিত"),
    ("response_received", "Official response received", "সরকারি উত্তর পাওয়া গেছে"),
    ("closed", "Closed", "বন্ধ"),
]
STEP_KEYS = [k for k, _, _ in SUBMISSION_STEPS]
CONFIRMED_STEPS = {"acknowledged", "under_investigation", "response_received"}

# (department, keyword patterns, issue text en, issue text bn)
ISSUE_RULES: List[Tuple[str, List[str], str, str]] = [
    ("medical", [r"wrong (medication|medicine|drug|dose)", r"misdiagnos", r"ভুল ওষুধ", r"ভুল চিকিৎসা", r"ভুল রোগ"],
     "Possible failure to provide treatment of the expected standard (alleged; not established)",
     "প্রত্যাশিত মানের চিকিৎসা না দেওয়ার সম্ভাব্য অভিযোগ (অভিযোগ মাত্র; প্রমাণিত নয়)"),
    ("medical", [r"records?", r"রেকর্ড"],
     "Possible refusal or delay in providing access to medical records (alleged)",
     "মেডিকেল রেকর্ড দিতে অস্বীকার বা বিলম্বের সম্ভাব্য অভিযোগ (অভিযোগ মাত্র)"),
    ("medical", [r"consent", r"সম্মতি"],
     "Possible treatment without valid consent (alleged)", "বৈধ সম্মতি ছাড়া চিকিৎসার সম্ভাব্য অভিযোগ (অভিযোগ মাত্র)"),
    ("banking", [r"unauthori[sz]ed", r"fraud", r"scam", r"প্রতারণা", r"অননুমোদিত"],
     "Possible unauthorised transaction or fraud not properly handled (alleged)",
     "অননুমোদিত লেনদেন বা প্রতারণা যথাযথভাবে নিষ্পত্তি না করার সম্ভাব্য অভিযোগ (অভিযোগ মাত্র)"),
    ("banking", [r"loan", r"ঋণ"], "Possible unfair or unlawful handling of a loan application (alleged)",
     "ঋণ আবেদনে অন্যায্য বা বেআইনি আচরণের সম্ভাব্য অভিযোগ (অভিযোগ মাত্র)"),
    ("banking", [r"charge", r"fee", r"চার্জ"], "Possible unfair charges or fees (alleged)",
     "অন্যায্য চার্জ বা ফি-এর সম্ভাব্য অভিযোগ (অভিযোগ মাত্র)"),
    ("housing", [r"lock", r"evict", r"উচ্ছেদ", r"তালা"], "Possible eviction without the required legal process (alleged)",
     "প্রয়োজনীয় আইনি প্রক্রিয়া ছাড়া উচ্ছেদের সম্ভাব্য অভিযোগ (অভিযোগ মাত্র)"),
    ("housing", [r"deposit", r"জামানত", r"অগ্রিম"], "Possible failure to return or protect a deposit (alleged)",
     "জামানত ফেরত না দেওয়া বা সুরক্ষিত না রাখার সম্ভাব্য অভিযোগ (অভিযোগ মাত্র)"),
    ("housing", [r"damp", r"mou?ld", r"unsafe", r"repair", r"মেরামত", r"অনিরাপদ"],
     "Possible unsafe accommodation or failure to repair (alleged)",
     "অনিরাপদ বাসস্থান বা মেরামত না করার সম্ভাব্য অভিযোগ (অভিযোগ মাত্র)"),
    ("human_rights", [r"arrest", r"detain", r"গ্রেপ্তার", r"গ্রেফতার", r"আটক"],
     "Possible arrest or detention without lawful basis or due process (alleged)",
     "আইনগত ভিত্তি বা যথাযথ প্রক্রিয়া ছাড়া গ্রেপ্তার/আটকের সম্ভাব্য অভিযোগ (অভিযোগ মাত্র)"),
    ("human_rights", [r"lawyer", r"আইনজীবী", r"উকিল"], "Possible denial of access to a lawyer (alleged)",
     "আইনজীবীর সহায়তা না দেওয়ার সম্ভাব্য অভিযোগ (অভিযোগ মাত্র)"),
    ("human_rights", [r"beat", r"tortur", r"force", r"নির্যাতন", r"মারধর"],
     "Possible excessive force or ill-treatment by officials (alleged)",
     "কর্মকর্তাদের দ্বারা অতিরিক্ত বলপ্রয়োগ বা নির্যাতনের সম্ভাব্য অভিযোগ (অভিযোগ মাত্র)"),
    ("women_protection", [r"beat", r"hit", r"abus", r"violence", r"মারধর", r"নির্যাতন"],
     "Possible domestic abuse or violence (alleged)", "পারিবারিক নির্যাতন বা সহিংসতার সম্ভাব্য অভিযোগ (অভিযোগ মাত্র)"),
    ("women_protection", [r"harass", r"হয়রানি"], "Possible harassment (alleged)", "হয়রানির সম্ভাব্য অভিযোগ (অভিযোগ মাত্র)"),
    ("women_protection", [r"discriminat", r"বৈষম্য"], "Possible discrimination (alleged)",
     "বৈষম্যের সম্ভাব্য অভিযোগ (অভিযোগ মাত্র)"),
    ("general_legal", [r"salary", r"wage", r"paid", r"বেতন", r"মজুরি"], "Possible unpaid wages (alleged)",
     "বেতন না দেওয়ার সম্ভাব্য অভিযোগ (অভিযোগ মাত্র)"),
    ("general_legal", [r"faulty", r"refund", r"defect", r"ত্রুটি", r"ফেরত"],
     "Possible breach of consumer rights (alleged)", "ভোক্তা অধিকার লঙ্ঘনের সম্ভাব্য অভিযোগ (অভিযোগ মাত্র)"),
    ("civil", [r"contract", r"agreement", r"চুক্তি"], "Possible breach of contract (alleged)",
     "চুক্তি ভঙ্গের সম্ভাব্য অভিযোগ (অভিযোগ মাত্র)"),
    ("civil", [r"land", r"property", r"boundary", r"জমি", r"সম্পত্তি", r"দখল"],
     "Possible interference with property rights (alleged)", "সম্পত্তির অধিকারে হস্তক্ষেপের সম্ভাব্য অভিযোগ (অভিযোগ মাত্র)"),
]

DUE_PROCESS_NOTE = {
    "en": ("These are possible issues for the competent authority to consider. They are allegations, not findings. "
           "VERA does not decide whether anyone is at fault or what sanction, if any, should follow - that is for "
           "the competent authority after due process."),
    "bn": ("এগুলো উপযুক্ত কর্তৃপক্ষের বিবেচনার জন্য সম্ভাব্য বিষয়। এগুলো অভিযোগ, সিদ্ধান্ত নয়। কেউ দোষী কিনা বা কী "
           "শাস্তি হবে, VERA তা নির্ধারণ করে না - যথাযথ প্রক্রিয়ার পর উপযুক্ত কর্তৃপক্ষ তা নির্ধারণ করে।"),
}

# Phrases a draft must never contain: they would treat allegations as proven.
FORBIDDEN_PHRASES = ["is guilty", "was negligent", "must lose", "should lose their licen", "revoke the licen",
                     "proven misconduct", "committed a crime"]


def possible_issues(department: str, text: str, lang: str = "en") -> List[str]:
    lowered = (text or "").lower()
    out: List[str] = []
    for dept, patterns, en, bn in ISSUE_RULES:
        if dept == department and any(re.search(p, lowered) or p in (text or "") for p in patterns):
            item = bn if lang == "bn" else en
            if item not in out:
                out.append(item)
    if not out:
        out.append("সম্ভাব্য বিষয় এখনও শনাক্ত হয়নি - একজন মানব পর্যালোচক মূল্যায়ন করবেন।" if lang == "bn"
                   else "No specific possible issue identified yet - a human reviewer will assess the account.")
    return out


def evidence_index(evidence_held: List[str], evidence_missing: List[str],
                   attachments: Optional[List[str]] = None) -> List[Dict[str, str]]:
    """Numbered index. Only lists what the user says they hold; never creates evidence."""
    rows = [{"ref": "E{}".format(i), "item": item, "status": "Held by complainant (not verified by VERA)"}
            for i, item in enumerate(evidence_held, 1)]
    n = len(rows)
    for j, name in enumerate(attachments or [], 1):
        rows.append({"ref": "E{}".format(n + j), "item": name, "status": "Named in chat - file not stored by VERA"})
    for item in evidence_missing:
        rows.append({"ref": "-", "item": item, "status": "Not yet obtained"})
    return rows


def structured_complaint(case: Dict[str, Any], authority: Optional[Dict[str, Any]], events: List[Tuple[str, str]],
                         lang: str = "en") -> str:
    a = case.get("assessment") or {}
    ev = case.get("evidence") or {}
    held_ids = set(ev.get("held") or [])
    held = [e["label"] for e in a.get("evidence", []) if e.get("id") in held_ids]
    missing = ev.get("missing") or a.get("missing_documents", [])
    index = evidence_index(held, missing, ev.get("attachments_noted"))
    issues = possible_issues(case["department"], case["description"], lang)

    if authority:
        status = "VERIFIED profile ({})".format(authority.get("verified_on")) if authority["verification_status"] == "verified" \
            else "NOT YET VERIFIED - confirm the correct complaints route on the official website before sending"
        to = "{}\n   Jurisdiction: {}\n   Official website: {}\n   Directory status: {}".format(
            authority["name"], authority.get("jurisdiction") or "-", authority["official_url"], status)
        if authority.get("complaint_procedure"):
            to += "\n   Official complaint procedure (from verified profile): " + authority["complaint_procedure"]
    else:
        to = "[Competent authority not yet selected]"

    chron = sorted([e for e in events if e[0]], key=lambda x: x[0]) + [e for e in events if not e[0]]
    chron_lines = ["   {}. {} - {}".format(i, d or "[date unknown]", t) for i, (d, t) in enumerate(chron, 1)] \
        or ["   [Add dated events: YYYY-MM-DD | what happened]"]

    lines = [
        config.DRAFT_LABEL_BN if lang == "bn" else config.DRAFT_LABEL,
        "Must be checked by a verified human reviewer, and approved by you, before anything is sent.",
        "",
        "STRUCTURED COMPLAINT - DRAFT FOR HUMAN REVIEW",
        "VERA case reference: {}".format(case["case_ref"]),
        "Prepared: {}".format(date.today().isoformat()),
        "",
        "1. To (competent authority)",
        "   " + to,
        "",
        "2. Complainant",
        "   [Name and contact details are withheld until you explicitly approve sharing them.]",
        "",
        "3. Summary of the concern (in the complainant's own words)",
        "   " + case["description"],
        "",
        "4. Chronology",
    ] + chron_lines + [
        "",
        "5. Possible issues for the authority to consider",
    ] + ["   - " + i for i in issues] + [
        "   " + DUE_PROCESS_NOTE["bn" if lang == "bn" else "en"],
        "",
        "6. Evidence index",
    ] + ["   {:<4} {} - {}".format(r["ref"], r["item"], r["status"]) for r in index] + [
        "",
        "7. Request",
        "   I ask the authority to consider this complaint and to take whatever action it considers appropriate within",
        "   its legal powers, and to tell me how it will handle the complaint and the expected timescale.",
        "",
        "8. Declaration",
        "   [To be confirmed by the complainant: the information above is true to the best of my knowledge.]",
    ]
    return "\n".join(lines)


# ----------------------------------------------------------------- persistence
MIGRATIONS = (
    ("cases", "authority_id", "INTEGER"),
    ("cases", "submission_status", "TEXT NOT NULL DEFAULT 'draft'"),
    ("cases", "share_approved_at", "TEXT"),
    ("cases", "authority_reference", "TEXT"),
    ("cases", "tracking_json", "TEXT"),
)


def init(db: Database) -> None:
    with db.connect() as conn:
        for table, column, ctype in MIGRATIONS:
            cols = {r["name"] for r in conn.execute("PRAGMA table_info({})".format(table))}
            if column not in cols:
                conn.execute("ALTER TABLE {} ADD COLUMN {} {}".format(table, column, ctype))


def _log(conn: Any, case_ref: str, status: str, actor: str, note: str = "") -> None:
    row = conn.execute("SELECT tracking_json FROM cases WHERE case_ref = ?", (case_ref,)).fetchone()
    log = json.loads(row["tracking_json"] or "[]") if row else []
    log.append({"at": now_iso(), "status": status, "by": actor, "note": minimise_text(note)[:500]})
    conn.execute("UPDATE cases SET tracking_json = ?, submission_status = ?, updated_at = ? WHERE case_ref = ?",
                 (json.dumps(log, ensure_ascii=False), status, now_iso(), case_ref))


def tracking(db: Database, owner_token: str, case_ref: str) -> Dict[str, Any]:
    with db.connect() as conn:
        r = conn.execute("""SELECT submission_status, share_approved_at, authority_id, authority_reference, tracking_json
                            FROM cases WHERE case_ref = ? AND owner_token = ?""", (case_ref, owner_token)).fetchone()
    if not r:
        raise NotFoundError("Case not found.")
    d = dict(r)
    d["log"] = json.loads(d.pop("tracking_json") or "[]")
    return d


def owner_select_authority(db: Database, owner_token: str, case_ref: str, authority_id: int) -> None:
    with db.connect() as conn:
        if conn.execute("SELECT 1 FROM authorities WHERE id = ?", (authority_id,)).fetchone() is None:
            raise ValueError("Unknown authority.")
        if conn.execute("UPDATE cases SET authority_id = ? WHERE case_ref = ? AND owner_token = ?",
                        (authority_id, case_ref, owner_token)).rowcount == 0:
            raise NotFoundError("Case not found.")


def owner_approve_sharing(db: Database, owner_token: str, case_ref: str, approved: bool) -> None:
    """Explicit, revocable approval to share personal information with the selected authority."""
    with db.connect() as conn:
        r = conn.execute("SELECT submission_status, authority_id FROM cases WHERE case_ref = ? AND owner_token = ?",
                         (case_ref, owner_token)).fetchone()
        if not r:
            raise NotFoundError("Case not found.")
        if r["submission_status"] in ("submitted",) or r["submission_status"] in CONFIRMED_STEPS:
            raise ValueError("Already submitted; approval can no longer be changed here.")
        if approved and not r["authority_id"]:
            raise ValueError("Select the competent authority first.")
        conn.execute("UPDATE cases SET share_approved_at = ? WHERE case_ref = ?",
                     (now_iso() if approved else None, case_ref))
        _log(conn, case_ref, "user_approved" if approved else r["submission_status"], "case owner",
             "Approved sharing personal information" if approved else "Withdrew approval")


def reviewer_advance(db: Database, provider_id: int, case_ref: str, new_status: str,
                     confirmation_source: str = "", authority_reference: str = "") -> None:
    """Assigned, verified reviewer records progress. Enforces the safeguards in the module docstring."""
    if new_status not in STEP_KEYS or new_status in ("draft", "user_approved"):
        raise ValueError("Invalid status for a reviewer.")
    with db.connect() as conn:
        r = conn.execute("""SELECT c.review_status, c.share_approved_at, c.authority_id, p.verification_status, p.is_demo
                            FROM cases c JOIN providers p ON p.id = c.reviewer_id
                            WHERE c.case_ref = ? AND c.reviewer_id = ?""", (case_ref, provider_id)).fetchone()
        if not r or r["verification_status"] != "verified" or r["is_demo"]:
            raise NotFoundError("Case not assigned to this verified reviewer.")
        if new_status != "under_review":
            if r["review_status"] != "reviewed":
                raise ValueError("The case must be marked reviewed before submission steps.")
            if not r["share_approved_at"]:
                raise ValueError("The user has not approved sharing their personal information.")
            if not r["authority_id"]:
                raise ValueError("No competent authority selected.")
        if new_status in CONFIRMED_STEPS and not confirmation_source.strip():
            raise ValueError("Record the confirmation received from the authority (e.g. reference number or letter).")
        if new_status == "acknowledged" and not authority_reference.strip():
            raise ValueError("The authority's own reference number is required to record acknowledgement.")
        if authority_reference.strip():
            conn.execute("UPDATE cases SET authority_reference = ? WHERE case_ref = ?",
                         (authority_reference.strip()[:100], case_ref))
        _log(conn, case_ref, new_status, "verified reviewer", confirmation_source)


def status_label(status: str, lang: str = "en") -> str:
    for k, en, bn in SUBMISSION_STEPS:
        if k == status:
            return bn if lang == "bn" else en
    return status
