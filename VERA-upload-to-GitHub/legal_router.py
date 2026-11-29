"""Central VERA orchestrator: routing, country handling and safety-first flow.

Pipeline:
  1. receive question  2. check country  3. classify department
  4. detect urgency    5. pick follow-up questions
(summary, guidance, missing documents, pathways and professional-review
recommendation are produced by case_assessment.build_assessment).

The router never infers the country from the language of the question.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import config
import safety
from agents import DEFAULT_DEPARTMENT, DEPARTMENTS, get_department
from agents.base import Question

MAX_INPUT_CHARS = 5000


@dataclass
class RoutingResult:
    ok: bool
    error: str = ""
    department: str = DEFAULT_DEPARTMENT
    scores: Dict[str, int] = field(default_factory=dict)
    matched: Dict[str, List[str]] = field(default_factory=dict)
    confident: bool = False
    country: Optional[str] = None
    needs_country: bool = False
    country_prompt: str = ""
    safety: safety.SafetyResult = field(default_factory=safety.SafetyResult)
    urgent_guidance: Dict[str, object] = field(default_factory=dict)
    followup_questions: List[Question] = field(default_factory=list)
    language: str = "en"


def detect_script(text: str) -> str:
    """Return 'bn' if the text is mainly Bangla script. Used only for display
    language - NEVER for choosing a country or jurisdiction."""
    bn = len(re.findall(r"[ঀ-৿]", text or ""))
    latin = len(re.findall(r"[A-Za-z]", text or ""))
    return "bn" if bn > latin else "en"


def _keyword_hits(text: str) -> Dict[str, List[str]]:
    lowered = text.lower()
    hits: Dict[str, List[str]] = {}
    for key, dept in DEPARTMENTS.items():
        found = []
        for kw in dept.keywords_en:
            if re.search(r"(?<![a-z])" + re.escape(kw) + r"(?![a-z])", lowered):
                found.append(kw)
        for kw in dept.keywords_bn:
            if kw in text:
                found.append(kw)
        if found:
            hits[key] = found
    return hits


def classify_department(text: str) -> Dict[str, object]:
    hits = _keyword_hits(text or "")
    # Multi-word phrases are more specific -> weight 2.
    scores = {k: sum(2 if (" " in kw) else 1 for kw in v) for k, v in hits.items()}
    if not scores:
        return {"department": DEFAULT_DEPARTMENT, "scores": {}, "matched": {}, "confident": False}
    ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0] != DEFAULT_DEPARTMENT))
    best, best_score = ranked[0]
    confident = len(ranked) == 1 or best_score > ranked[1][1]
    return {"department": best, "scores": scores, "matched": hits, "confident": confident}


def country_prompt(lang: str) -> str:
    if lang == "bn":
        return ("আপনার সমস্যাটি কোন দেশের আইনের অধীনে? ভাষা দেখে VERA দেশ ধরে নেয় না। "
                "অনুগ্রহ করে দেশ নির্বাচন করুন।")
    return ("Which country's law applies to your situation? VERA does not assume your country from "
            "the language you write in. Please select a country.")


def route(text: Optional[str], country: Optional[str], lang: Optional[str] = None,
          department_override: Optional[str] = None) -> RoutingResult:
    text = (text or "").strip()
    lang = lang if lang in ("en", "bn") else detect_script(text)
    if not text:
        return RoutingResult(ok=False, language=lang,
                             error="Please describe your situation." if lang == "en" else "অনুগ্রহ করে আপনার পরিস্থিতি লিখুন।")
    if len(text) > MAX_INPUT_CHARS:
        text = text[:MAX_INPUT_CHARS]

    # Safety first - computed before anything else and returned even if the
    # country is unknown, so urgent guidance is never delayed.
    risk = safety.assess_risk(text)
    valid_country = country if config.is_valid_country(country) else None
    urgent = safety.emergency_guidance(risk, valid_country, lang)

    cls = classify_department(text)
    dept_key = department_override if department_override in DEPARTMENTS else str(cls["department"])
    # Arrest/detention concerns route to human rights; domestic violence to women protection,
    # when keyword scores are tied or unclear.
    if not department_override and not cls["confident"]:
        if "unlawful_detention" in risk.categories:
            dept_key = "human_rights"
        elif "domestic_violence" in risk.categories:
            dept_key = "women_protection"
    dept = get_department(dept_key)

    return RoutingResult(
        ok=True,
        department=dept.key,
        scores=dict(cls["scores"]),  # type: ignore[arg-type]
        matched=dict(cls["matched"]),  # type: ignore[arg-type]
        confident=bool(cls["confident"]) or bool(department_override),
        country=valid_country,
        needs_country=valid_country is None,
        country_prompt=country_prompt(lang) if valid_country is None else "",
        safety=risk,
        urgent_guidance=urgent,
        followup_questions=list(dept.questions),
        language=lang,
    )
