"""Initial case assessment (rule-based).

Produces a structured, general-information assessment. It never gives a
final legal determination, never predicts outcomes and never invents legal
sources: pathways are passed in from source_manager, unchanged.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional

import config
import safety
from agents import get_department

DISCLAIMER_EN = ("VERA provides general legal information only. This is not legal advice and not a "
                 "final legal determination. A qualified lawyer should review your situation before you "
                 "rely on it.")
DISCLAIMER_BN = ("VERA শুধুমাত্র সাধারণ আইনি তথ্য দেয়। এটি আইনি পরামর্শ বা চূড়ান্ত আইনি সিদ্ধান্ত নয়। "
                 "এর ওপর নির্ভর করার আগে একজন যোগ্য আইনজীবীর পর্যালোচনা নিন।")


def _t(pair, lang: str) -> str:
    return pair[1] if lang == "bn" else pair[0]


def professional_review(department_key: str, text: str, risk: safety.SafetyResult,
                        answers: Dict[str, str]) -> Dict[str, Any]:
    dept = get_department(department_key)
    reasons: List[str] = []
    if risk.is_urgent:
        reasons.append("Urgency indicators were detected.")
    if dept.professional_review_always:
        reasons.append("Matters in {} usually need professional review.".format(dept.name_en))
    blob = (text + " " + " ".join(answers.values())).lower()
    hits = [k for k in dept.complexity_keywords if k.lower() in blob]
    if hits:
        reasons.append("Possible complexity indicators: {}.".format(", ".join(hits)))
    return {"recommended": bool(reasons), "reasons": reasons or ["No specific trigger detected; professional advice is still advisable before acting."]}


def build_assessment(text: str, department_key: str, country: Optional[str], lang: str = "en",
                     answers: Optional[Dict[str, str]] = None, held_evidence: Iterable[str] = (),
                     pathways: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    text = (text or "").strip()
    if not text:
        raise ValueError("Cannot assess an empty description.")
    lang = "bn" if lang == "bn" else "en"
    answers = {k: v.strip() for k, v in (answers or {}).items() if v and v.strip()}
    dept = get_department(department_key)
    risk = safety.assess_risk(text + " " + " ".join(answers.values()))
    held = set(held_evidence)

    evidence_all = [{"id": e.id, "label": e.text(lang), "held": e.id in held} for e in dept.evidence]
    missing = [e["label"] for e in evidence_all if not e["held"]]

    answered = []
    for q in dept.questions:
        if q.id in answers:
            answered.append({"question": q.text(lang), "answer": answers[q.id]})
    unanswered = [q.text(lang) for q in dept.questions if q.id not in answers]

    country_ok = config.is_valid_country(country)
    excerpt = text if len(text) <= 600 else text[:600] + "..."

    review = professional_review(dept.key, text, risk, answers)
    return {
        "generated_by": "VERA rule-based assistant (demo mode)",
        "is_legal_advice": False,
        "department": dept.key,
        "department_name": dept.name(lang),
        "country": country if country_ok else None,
        "country_name": config.country_name(country, lang),
        "jurisdiction_confirmed": country_ok,
        "urgency": risk.level,
        "urgency_categories": risk.categories,
        "urgent_guidance": safety.emergency_guidance(risk, country if country_ok else None, lang),
        "summary": {
            "description": excerpt,
            "answers": answered,
            "unanswered_questions": unanswered,
        },
        "general_information": [_t(p, lang) for p in dept.guidance.get("general_information", [])],
        "practical_steps": [_t(p, lang) for p in dept.guidance.get("practical_steps", [])],
        "limits": [_t(p, lang) for p in dept.guidance.get("limits", [])],
        "evidence": evidence_all,
        "missing_documents": missing,
        "pathways": pathways if pathways is not None else {"sources": [], "verified_count": 0,
                                                          "message": "No pathways retrieved."},
        "professional_review": review,
        "suggested_referral_status": "suggested" if review["recommended"] else "none",
        "disclaimer": DISCLAIMER_BN if lang == "bn" else DISCLAIMER_EN,
    }
