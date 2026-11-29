"""VERA for Barristers and Lawyers - professional workspace tools.

Every output is labelled as an AI-generated draft requiring professional
review. VERA has no verified case-law database: it never generates case
names, citations or judgments. Citation-like text supplied by the user is
flagged as UNVERIFIED unless a matching source is marked verified in the
source register.
"""
from __future__ import annotations

import re
from typing import Dict, Iterable, List, Optional, Tuple

import config

AUTHORITY_PLACEHOLDER = "[INSERT VERIFIED AUTHORITY - checked by counsel against an official source]"

# Patterns that look like case citations (neutral citations / law reports / BD reports).
_CITATION_PATTERNS = [
    r"\[\d{4}\]\s+[A-Z]{2,}[A-Za-z]*\s+\d+",          # [2020] UKSC 5
    r"\(\d{4}\)\s+\d+\s+[A-Z]{2,}[A-Za-z]*\s+\(?[A-Z]*\)?\s*\d+",  # (2015) 67 DLR (AD) 1
    r"\b\d+\s+(DLR|BLD|BLC|MLR|WLR|AC|QB|KB|Ch)\b\s*\(?[A-Z]*\)?\s*\d*",
    r"\b[A-Z][a-zA-Z]+\s+v\.?\s+[A-Z][a-zA-Z]+\b",     # Smith v Jones
]


def _label(text: str) -> str:
    return "{}\n\n{}\n".format(config.PRO_DRAFT_LABEL, text.strip())


def find_citations(text: str) -> List[str]:
    found: List[str] = []
    for p in _CITATION_PATTERNS:
        for m in re.finditer(p, text or ""):
            s = m.group(0).strip()
            if s not in found:
                found.append(s)
    return found


def check_citations(text: str, verified_titles: Iterable[str] = ()) -> List[Dict[str, str]]:
    """Flag citations. A citation is only 'verified' if it matches a source
    title that a human has marked verified in the source register."""
    verified = [t.lower() for t in verified_titles]
    results = []
    for c in find_citations(text):
        status = "verified_in_register" if any(c.lower() in t for t in verified) else "unverified"
        results.append({
            "citation": c,
            "status": status,
            "note": ("Matches a source marked verified in VERA's register - still confirm the text."
                     if status == "verified_in_register" else
                     "NOT verified. VERA has not checked this authority. Confirm against an official law report or court website."),
        })
    return results


def build_chronology(events: List[Tuple[str, str]]) -> str:
    """events: list of (date_string, description) supplied by the professional."""
    clean = [(d.strip(), e.strip()) for d, e in events if (d or "").strip() or (e or "").strip()]
    clean.sort(key=lambda x: x[0])
    lines = ["CHRONOLOGY", ""]
    if not clean:
        lines.append("(No events entered.)")
    for i, (d, e) in enumerate(clean, 1):
        lines.append("{}. {} - {}".format(i, d or "[date unknown]", e or "[description missing]"))
    return _label("\n".join(lines))


def summarise_document(text: str, max_sentences: int = 5) -> str:
    """Extractive summary only (no invented content): leading sentences plus detected dates."""
    text = (text or "").strip()
    if not text:
        return _label("DOCUMENT SUMMARY\n\n(No text provided.)")
    sentences = re.split(r"(?<=[.!?।])\s+", text)
    lead = [s.strip() for s in sentences if s.strip()][:max_sentences]
    dates = sorted(set(re.findall(r"\b\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}\b|\b\d{4}-\d{2}-\d{2}\b", text)))
    cites = find_citations(text)
    out = ["DOCUMENT SUMMARY (extractive - sentences taken directly from the document)", ""]
    out += ["- " + s for s in lead]
    out += ["", "Dates mentioned: " + (", ".join(dates) if dates else "none detected")]
    out += ["Citation-like references (UNVERIFIED): " + (", ".join(cites) if cites else "none detected")]
    out += ["", "Word count: {}".format(len(text.split()))]
    return _label("\n".join(out))


def skeleton_argument(case_title: str, issues: List[str], court: str = "") -> str:
    issues = [i.strip() for i in issues if i and i.strip()] or ["[Issue to be identified by counsel]"]
    lines = [
        "SKELETON ARGUMENT - WORKING DRAFT",
        "Matter: {}".format(case_title.strip() or "[Matter]"),
        "Court/Tribunal: {}".format(court.strip() or "[Court/Tribunal]"),
        "",
        "1. Introduction",
        "   [Counsel to set out parties, nature of the application and relief sought.]",
        "2. Background facts",
        "   [Summarise facts by reference to the hearing bundle page numbers.]",
        "3. Issues",
    ]
    for n, issue in enumerate(issues, 1):
        lines.append("   3.{} {}".format(n, issue))
    lines += ["4. Legal framework", "   " + AUTHORITY_PLACEHOLDER, "5. Submissions"]
    for n, issue in enumerate(issues, 1):
        lines += ["   5.{} On issue {}: [Submission]".format(n, n), "        Authority: " + AUTHORITY_PLACEHOLDER]
    lines += ["6. Relief sought", "   [Counsel to specify.]", "", "No authorities have been supplied or verified by VERA."]
    return _label("\n".join(lines))


def legal_opinion(question: str, facts: str) -> str:
    lines = [
        "LEGAL OPINION - WORKING DRAFT STRUCTURE",
        "",
        "1. Question(s) on which opinion is sought",
        "   " + (question.strip() or "[Question]"),
        "2. Summary of advice",
        "   [To be written by the responsible professional.]",
        "3. Facts relied upon (as instructed)",
        "   " + (facts.strip() or "[Facts as instructed]"),
        "4. Law",
        "   " + AUTHORITY_PLACEHOLDER,
        "5. Analysis",
        "   [Analysis by counsel.]",
        "6. Conclusion and next steps",
        "   [Conclusion.]",
        "7. Assumptions and limitations",
        "   [Assumptions.]",
    ]
    return _label("\n".join(lines))


def evidence_checklist(items: List[str], held: Optional[Iterable[str]] = None) -> str:
    held_set = set(held or [])
    lines = ["EVIDENCE CHECKLIST", ""]
    for it in items:
        lines.append("[{}] {}".format("x" if it in held_set else " ", it))
    return _label("\n".join(lines))


def client_intake_summary(fields: Dict[str, str]) -> str:
    order = ["matter_type", "jurisdiction", "key_dates", "summary", "urgency", "conflict_check", "next_steps"]
    labels = {
        "matter_type": "Matter type", "jurisdiction": "Jurisdiction", "key_dates": "Key dates",
        "summary": "Summary (as provided)", "urgency": "Urgency", "conflict_check": "Conflict check status",
        "next_steps": "Next steps",
    }
    lines = ["CLIENT INTAKE SUMMARY - CONFIDENTIAL", ""]
    for k in order:
        lines.append("{}: {}".format(labels[k], (fields.get(k) or "").strip() or "[not provided]"))
    lines += ["", "Do not enter unnecessary client identifiers. Confidentiality and data protection remain the professional's responsibility."]
    return _label("\n".join(lines))


ETHICS_RESOURCES = {
    "UK": [
        ("Bar Standards Board - BSB Handbook", "https://www.barstandardsboard.org.uk"),
        ("Solicitors Regulation Authority - Standards and Regulations", "https://www.sra.org.uk"),
    ],
    "BD": [],  # No link recorded yet - add once confirmed by a human reviewer.
}
ETHICS_NOTE = ("Links point to regulator home pages and are listed as UNVERIFIED in this MVP. "
               "Always use the current official text of the professional code.")
