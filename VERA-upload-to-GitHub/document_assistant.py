"""Document assistant: drafts built only from what the user provided.

Every document is labelled as a DRAFT. Nothing claims legal approval.
No evidence, facts or statements are invented - missing details are left as
clearly marked [placeholders] for the user to complete.
"""
from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Tuple

import config
from agents import get_department


def label(lang: str = "en") -> str:
    return config.DRAFT_LABEL_BN if lang == "bn" else config.DRAFT_LABEL


def _wrap(title: str, body: str, lang: str) -> str:
    bar = "=" * 70
    return "{bar}\n{lab}\n{bar}\n\n{title}\n\n{body}\n\n{bar}\n{lab}\n{bar}\n".format(
        bar=bar, lab=label(lang), title=title, body=body.strip())


def case_summary(assessment: Dict[str, Any], case_ref: str = "", lang: str = "en") -> str:
    s = assessment.get("summary", {})
    lines = [
        "Case reference: {}".format(case_ref or "[not saved]"),
        "Country / jurisdiction: {}".format(assessment.get("country_name", "Not selected")),
        "Legal area: {}".format(assessment.get("department_name", "")),
        "Urgency (automated indicator only): {}".format(assessment.get("urgency", "standard")),
        "",
        "Description (as provided by the user):",
        s.get("description", ""),
    ]
    if s.get("answers"):
        lines += ["", "Follow-up answers (as provided):"]
        lines += ["- {} {}".format(a["question"], a["answer"]) for a in s["answers"]]
    if assessment.get("missing_documents"):
        lines += ["", "Documents not yet gathered:"]
        lines += ["- " + m for m in assessment["missing_documents"]]
    return _wrap("CASE SUMMARY", "\n".join(lines), lang)


def parse_events(raw: str) -> List[Tuple[str, str]]:
    """Parse lines of 'YYYY-MM-DD | what happened'. Lines without '|' keep an unknown date."""
    events = []
    for line in (raw or "").splitlines():
        line = line.strip()
        if not line:
            continue
        if "|" in line:
            d, e = line.split("|", 1)
            events.append((d.strip(), e.strip()))
        else:
            events.append(("", line))
    return events


def chronology(events: List[Tuple[str, str]], lang: str = "en") -> str:
    dated = sorted([e for e in events if e[0]], key=lambda x: x[0])
    undated = [e for e in events if not e[0]]
    lines = []
    n = 0
    for d, e in dated + undated:
        n += 1
        lines.append("{}. {} - {}".format(n, d or "[date unknown]", e))
    if not lines:
        lines.append("[No events entered. Add one per line: YYYY-MM-DD | what happened]")
    return _wrap("CHRONOLOGY OF EVENTS (as provided by the user)", "\n".join(lines), lang)


def evidence_checklist(assessment: Dict[str, Any], lang: str = "en") -> str:
    lines = []
    for e in assessment.get("evidence", []):
        lines.append("[{}] {}".format("x" if e.get("held") else " ", e["label"]))
    lines += ["", "Keep originals safe and share copies only. Do not create or alter documents."]
    return _wrap("EVIDENCE CHECKLIST", "\n".join(lines), lang)


def complaint_letter(assessment: Dict[str, Any], recipient: str = "", lang: str = "en") -> str:
    s = assessment.get("summary", {})
    body = """[Your name]
[Your address - optional]
Date: {today}

To: {recipient}

Subject: Formal complaint - {area}

Dear Sir or Madam,

I am writing to make a formal complaint about the following matter.

What happened (in my own words):
{desc}

[Add any dates, reference numbers and the names of departments involved.]

What I would like you to do:
[State the outcome you are asking for, e.g. an explanation, correction, refund or apology.]

I enclose copies of the following documents:
[List only documents you actually have.]

Please acknowledge this complaint and tell me how long you expect to take to respond.

Yours faithfully,
[Your name]
""".format(today=date.today().isoformat(), recipient=recipient.strip() or "[Name of organisation / complaints department]",
           area=assessment.get("department_name", "[subject]"), desc=s.get("description", "[Describe what happened]"))
    return _wrap("COMPLAINT LETTER - DRAFT TEMPLATE", body, lang)


GENERIC_QUESTIONS = [
    ("What are my options, and what are the risks and costs of each?", "আমার কী কী বিকল্প আছে, এবং প্রতিটির ঝুঁকি ও খরচ কী?"),
    ("Are there any time limits I must be aware of?", "কোনো সময়সীমা আছে কি যা আমার জানা দরকার?"),
    ("What evidence is most important in my situation?", "আমার ক্ষেত্রে কোন প্রমাণ সবচেয়ে গুরুত্বপূর্ণ?"),
    ("Am I eligible for legal aid or reduced fees?", "আমি কি আইনি সহায়তা বা কম ফি পাওয়ার যোগ্য?"),
    ("What will your fee be, and what does it cover?", "আপনার ফি কত হবে এবং এতে কী কী অন্তর্ভুক্ত?"),
]


def questions_for_lawyer(assessment: Dict[str, Any], lang: str = "en") -> str:
    dept = get_department(assessment.get("department", "general_legal"))
    qs = [q[1] if lang == "bn" else q[0] for q in GENERIC_QUESTIONS]
    qs += [("Regarding: " if lang != "bn" else "বিষয়: ") + t[1 if lang == "bn" else 0] + "?" for t in dept.topics[:3]]
    for u in assessment.get("summary", {}).get("unanswered_questions", [])[:3]:
        qs.append(u)
    return _wrap("QUESTIONS TO ASK A LAWYER", "\n".join("{}. {}".format(i, q) for i, q in enumerate(qs, 1)), lang)


ALL_GENERATORS = ("case_summary", "chronology", "evidence_checklist", "complaint_letter", "questions_for_lawyer")
