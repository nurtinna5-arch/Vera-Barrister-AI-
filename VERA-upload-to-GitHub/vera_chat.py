"""VERA conversation engine (AI logic, no UI code).

Every reply is produced by VERA's backend: the safety screen (safety.py),
the orchestrator (legal_router.py), the department modules (agents/), the
assessment builder (case_assessment.py) and the source register (passed in
as `pathways_fn`). The engine only manages the conversation flow.

It is the rule-based demo engine. An optional language model can be added
later behind config.ai_enabled(); none is called here.

Flow: describe -> (country, if not known) -> follow-up questions -> assessment -> ready.
Safety screening runs on EVERY user message, at every stage, before anything else.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

import case_assessment
import config
import legal_router
import safety
from agents import DEPARTMENTS, get_department

PathwaysFn = Callable[[Optional[str], str, Optional[List[str]]], Dict[str, Any]]
# (country, department, text) -> authority_directory.competent_authorities(...) result
AuthoritiesFn = Callable[[Optional[str], str, str], Dict[str, Any]]

STAGE_DESCRIBE = "describe"
STAGE_COUNTRY = "country"
STAGE_FOLLOWUP = "followup"
STAGE_READY = "ready"

TEXT = {
    "welcome": (
        "Hello! I'm VERA. I can help you understand your legal concerns, organise your evidence and identify "
        "the appropriate authority. How can I help you today?",
        "হ্যালো! আমি VERA। আমি আপনাকে আইনি উদ্বেগ বুঝতে, প্রমাণ গুছিয়ে রাখতে এবং উপযুক্ত কর্তৃপক্ষ খুঁজে পেতে "
        "সাহায্য করতে পারি। আজ আমি কীভাবে সাহায্য করতে পারি?"),
    "welcome_dept": (
        "You chose **{dept}**. Please describe what happened in your own words. Leave out names, phone numbers "
        "and ID numbers.",
        "আপনি **{dept}** বেছে নিয়েছেন। নিজের ভাষায় কী ঘটেছে লিখুন। নাম, ফোন নম্বর বা পরিচয়পত্র নম্বর দেবেন না।"),
    "empty": ("Please type a message so I can help.", "সাহায্য করতে অনুগ্রহ করে একটি বার্তা লিখুন।"),
    "ask_country": (
        "Which country's law applies to your situation? I don't assume the country from the language you write "
        "in. You can reply **Bangladesh**, **United Kingdom**, **United States** or **Other**.",
        "আপনার ক্ষেত্রে কোন দেশের আইন প্রযোজ্য? আপনি কোন ভাষায় লিখছেন তা দেখে আমি দেশ ধরে নিই না। "
        "উত্তর দিন **বাংলাদেশ**, **যুক্তরাজ্য**, **মার্কিন যুক্তরাষ্ট্র** অথবা **অন্যান্য**।"),
    "country_unclear": (
        "I didn't recognise that country. Please reply **Bangladesh**, **United Kingdom**, **United States** or **Other**.",
        "দেশটি বুঝতে পারিনি। অনুগ্রহ করে **বাংলাদেশ**, **যুক্তরাজ্য**, **মার্কিন যুক্তরাষ্ট্র** অথবা **অন্যান্য** লিখুন।"),
    "country_set": ("Thank you. I'll use **{country}**.", "ধন্যবাদ। আমি **{country}** ধরে এগোব।"),
    "other_country": (
        "VERA currently covers Bangladesh, the United Kingdom and the United States, so I can only give general "
        "information.",
        "VERA বর্তমানে বাংলাদেশ, যুক্তরাজ্য ও মার্কিন যুক্তরাষ্ট্রে কাজ করে, তাই আমি শুধু সাধারণ তথ্য দিতে পারব।"),
    "routed": (
        "This sounds like it may relate to **{dept}**: {summary}",
        "বিষয়টি সম্ভবত **{dept}**-এর সাথে সম্পর্কিত: {summary}"),
    "routed_unclear": (
        "I couldn't identify the legal area clearly, so I'll start with **{dept}**. You can choose a different "
        "service from Justice Services at any time.",
        "আইনি ক্ষেত্রটি স্পষ্টভাবে শনাক্ত করতে পারিনি, তাই **{dept}** দিয়ে শুরু করছি। যেকোনো সময় ন্যায়বিচার সেবা থেকে "
        "অন্য সেবা বেছে নিতে পারেন।"),
    "followup_intro": (
        "I have a few short questions. Answer only what you're comfortable with, or reply **skip**.",
        "কয়েকটি ছোট প্রশ্ন আছে। যতটুকু স্বাচ্ছন্দ্য বোধ করেন উত্তর দিন, অথবা **এড়িয়ে যান** লিখুন।"),
    "question": ("Question {n} of {total}: {q}", "প্রশ্ন {n}/{total}: {q}"),
    "assessment_intro": (
        "Thank you. Here is your initial assessment. It is general information, not legal advice.",
        "ধন্যবাদ। এটি আপনার প্রাথমিক মূল্যায়ন। এটি সাধারণ তথ্য, আইনি পরামর্শ নয়।"),
    "authorities_intro": (
        "These institutions may have legal powers to deal with this kind of complaint:",
        "এই ধরনের অভিযোগে আইনি ক্ষমতা থাকতে পারে এমন প্রতিষ্ঠান:"),
    "consular_note": (
        "Because your account mentions a cross-border situation, consular help may also be relevant. Embassies and "
        "High Commissions give consular assistance; they are not regulators and do not investigate complaints.",
        "আপনার বিবরণে আন্তর্জাতিক বিষয় থাকায় কনস্যুলার সহায়তাও প্রাসঙ্গিক হতে পারে। দূতাবাস ও হাই কমিশন কনস্যুলার "
        "সহায়তা দেয়; এরা নিয়ন্ত্রক সংস্থা নয় এবং অভিযোগ তদন্ত করে না।"),
    "ready_hint": (
        "You can save this case, request a human review, or type **new** to start a different concern.",
        "আপনি এই কেস সংরক্ষণ করতে, মানব পর্যালোচনার অনুরোধ করতে, অথবা নতুন বিষয়ের জন্য **নতুন** লিখতে পারেন।"),
    "restart": ("Of course. Let's start again. Please describe your new concern.",
                "অবশ্যই। আবার শুরু করি। আপনার নতুন বিষয়টি লিখুন।"),
    "attachment": (
        "I've noted {n} attachment(s): {names}. Attachments are not stored or analysed in this local version. "
        "Keep the originals safe; a qualified professional can review them.",
        "{n}টি সংযুক্তি লক্ষ্য করেছি: {names}। এই লোকাল সংস্করণে সংযুক্তি সংরক্ষণ বা বিশ্লেষণ করা হয় না। "
        "মূল কপি নিরাপদে রাখুন; একজন যোগ্য পেশাদার এগুলো পর্যালোচনা করতে পারেন।"),
}

SKIP_WORDS = {"skip", "pass", "no answer", "n/a", "এড়িয়ে যান", "বাদ", "জানি না", "don't know", "dont know"}
SKIP_ALL_WORDS = {"skip all", "skip remaining", "assessment now", "সব বাদ", "এখনই মূল্যায়ন"}
RESTART_WORDS = {"new", "start over", "restart", "reset", "নতুন", "আবার শুরু"}

COUNTRY_PATTERNS = {
    "BD": [r"\bbangladesh\b", r"\bbd\b", "বাংলাদেশ"],
    "UK": [r"\bunited kingdom\b", r"\buk\b", r"\bengland\b", r"\bwales\b", r"\bscotland\b",
           r"\bnorthern ireland\b", r"\bbritain\b", "যুক্তরাজ্য", "ইংল্যান্ড"],
    "US": [r"\bunited states\b", r"\busa\b", r"^\s*u\.?s\.?\s*$", r"\bamerica\b", "যুক্তরাষ্ট্র", "আমেরিকা"],
    "OTHER": [r"\bother\b", "অন্যান্য", "অন্য দেশ"],
}


def _t(key: str, lang: str, **kw: Any) -> str:
    en, bn = TEXT[key]
    return (bn if lang == "bn" else en).format(**kw)


def parse_country(text: str) -> Optional[str]:
    lowered = (text or "").strip().lower()
    for code, patterns in COUNTRY_PATTERNS.items():
        for p in patterns:
            is_regex = p.startswith(("\\b", "^"))
            if (is_regex and re.search(p, lowered)) or (not is_regex and p in text):
                return code
    return None


def _msg(text: str, kind: str = "text", data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    return {"role": "vera", "kind": kind, "text": text, "data": data or {}}


@dataclass
class ChatState:
    stage: str = STAGE_DESCRIBE
    description: str = ""
    department: Optional[str] = None
    preset_department: Optional[str] = None
    country: Optional[str] = None
    q_index: int = 0
    answers: Dict[str, str] = field(default_factory=dict)
    attachments: List[str] = field(default_factory=list)
    assessment: Optional[Dict[str, Any]] = None
    messages: List[Dict[str, Any]] = field(default_factory=list)


def start(lang: str = "en", department: Optional[str] = None) -> ChatState:
    state = ChatState(preset_department=department if department in DEPARTMENTS else None)
    state.messages.append(_msg(_t("welcome", lang), "welcome"))
    if state.preset_department:
        state.messages.append(_msg(_t("welcome_dept", lang, dept=get_department(state.preset_department).name(lang))))
    return state


def _urgent_message(text: str, country: Optional[str], lang: str) -> Optional[Dict[str, Any]]:
    risk = safety.assess_risk(text)
    guidance = safety.emergency_guidance(risk, country if config.is_valid_country(country) else None, lang)
    if not guidance:
        return None
    lines = [str(guidance["message"])]
    if guidance["categories"]:
        lines.append(("শনাক্ত: " if lang == "bn" else "Detected: ") + ", ".join(guidance["categories"]))
    for c in guidance["contacts"]:
        lines.append("- **{}**: {}".format(c["number"], c["label_bn"] if lang == "bn" else c["label_en"]))
    lines.append(str(guidance["note"]))
    return _msg("\n".join(lines), "urgent", guidance)


def _ask_question(state: ChatState, lang: str) -> Dict[str, Any]:
    dept = get_department(state.department or "general_legal")
    q = dept.questions[state.q_index]
    return _msg(_t("question", lang, n=state.q_index + 1, total=len(dept.questions), q=q.text(lang)),
                "question", {"question_id": q.id})


def _authorities_message(result: Dict[str, Any], lang: str) -> Dict[str, Any]:
    from authority_directory import type_label  # local import keeps the engine light for tests
    lines = [_t("authorities_intro", lang)]
    for a in result["authorities"][:5]:
        status = ("যাচাইকৃত" if lang == "bn" else "verified") if a["verification_status"] == "verified" else \
            ("যাচাই হয়নি" if lang == "bn" else "not yet verified")
        lines.append("- **{}** ({}) - {} · {}".format(a["name"], type_label(a["authority_type"], lang),
                                                      a["official_url"], status))
    if not result["authorities"]:
        lines.append("- " + result["message"])
    else:
        lines.append(result["message"])
    if result.get("consular"):
        lines.append(_t("consular_note", lang))
        lines += ["- {} - {}".format(a["name"], a["official_url"]) for a in result["consular"]]
    return _msg("\n".join(lines), "authorities", result)


def _finish(state: ChatState, lang: str, pathways_fn: PathwaysFn,
            authorities_fn: Optional[AuthoritiesFn] = None) -> List[Dict[str, Any]]:
    dept = get_department(state.department or "general_legal")
    types = dept.referral_source_types + ["directory", "advice_service", "support_service"]
    pathways = pathways_fn(state.country, dept.key, types)
    full_text = state.description
    state.assessment = case_assessment.build_assessment(full_text, dept.key, state.country, lang,
                                                        state.answers, (), pathways)
    state.stage = STAGE_READY
    out = [_msg(_t("assessment_intro", lang)), _msg("", "assessment", state.assessment)]
    if authorities_fn is not None:
        out.append(_authorities_message(authorities_fn(state.country, dept.key, full_text), lang))
    out.append(_msg(_t("ready_hint", lang)))
    return out


def _after_country(state: ChatState, lang: str) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    if state.country == "OTHER":
        out.append(_msg(_t("other_country", lang)))
    result = legal_router.route(state.description, state.country, lang, state.preset_department)
    state.department = result.department
    dept = get_department(state.department)
    key = "routed" if (result.confident or state.preset_department) else "routed_unclear"
    out.append(_msg(_t(key, lang, dept=dept.name(lang), summary=dept.summary(lang)), "routing",
                    {"department": dept.key, "matched": result.matched.get(dept.key, [])}))
    state.stage = STAGE_FOLLOWUP
    state.q_index = 0
    out.append(_msg(_t("followup_intro", lang)))
    out.append(_ask_question(state, lang))
    return out


def handle(state: ChatState, user_text: str, lang: str, pathways_fn: PathwaysFn,
           country_hint: Optional[str] = None, attachments: Optional[List[str]] = None,
           authorities_fn: Optional[AuthoritiesFn] = None) -> List[Dict[str, Any]]:
    """Process one user turn. Appends the user's message and VERA's replies to state.messages
    and returns the replies."""
    lang = "bn" if lang == "bn" else "en"
    text = (user_text or "").strip()[:legal_router.MAX_INPUT_CHARS]
    attachments = [a for a in (attachments or []) if a]
    if not text and not attachments:
        replies = [_msg(_t("empty", lang))]
        state.messages.extend(replies)
        return replies

    state.messages.append({"role": "user", "kind": "text", "text": text or "📎",
                           "data": {"attachments": attachments}})
    replies: List[Dict[str, Any]] = []

    # 1. Safety first, on every message.
    known_country = state.country or (country_hint if config.is_valid_country(country_hint) else None)
    if text:
        urgent = _urgent_message(text, known_country, lang)
        if urgent:
            replies.append(urgent)
    if attachments:
        state.attachments.extend(attachments)
        replies.append(_msg(_t("attachment", lang, n=len(attachments), names=", ".join(attachments))))
    if not text:
        state.messages.extend(replies)
        return replies

    lowered = text.lower()
    if lowered in RESTART_WORDS and state.stage != STAGE_DESCRIBE:
        preset = state.preset_department
        fresh = ChatState(preset_department=preset, messages=state.messages)
        state.__dict__.update(fresh.__dict__)
        replies.append(_msg(_t("restart", lang)))
        state.messages.extend(replies)
        return replies

    if state.stage == STAGE_DESCRIBE:
        state.description = text
        if config.is_valid_country(country_hint):
            state.country = country_hint
            replies.extend(_after_country(state, lang))
        else:
            state.stage = STAGE_COUNTRY
            replies.append(_msg(_t("ask_country", lang), "ask_country"))

    elif state.stage == STAGE_COUNTRY:
        code = parse_country(text)
        if not code:
            replies.append(_msg(_t("country_unclear", lang), "ask_country"))
        else:
            state.country = code
            replies.append(_msg(_t("country_set", lang, country=config.country_name(code, lang))))
            replies.extend(_after_country(state, lang))

    elif state.stage == STAGE_FOLLOWUP:
        dept = get_department(state.department or "general_legal")
        if lowered in SKIP_ALL_WORDS:
            replies.extend(_finish(state, lang, pathways_fn, authorities_fn))
        else:
            if lowered not in SKIP_WORDS:
                state.answers[dept.questions[state.q_index].id] = text
            state.q_index += 1
            if state.q_index < len(dept.questions):
                replies.append(_ask_question(state, lang))
            else:
                replies.extend(_finish(state, lang, pathways_fn, authorities_fn))

    else:  # STAGE_READY
        replies.append(_msg(_t("ready_hint", lang)))

    state.messages.extend(replies)
    return replies


def assessment_digest(a: Dict[str, Any], lang: str = "en") -> str:
    """Short text rendering of an assessment for a chat bubble (all content from the backend)."""
    bn = lang == "bn"
    lines = ["**{}**: {} · **{}**: {}".format("বিভাগ" if bn else "Area", a["department_name"],
                                               "দেশ" if bn else "Country", a["country_name"])]
    lines.append("**{}**".format("সাধারণ তথ্য" if bn else "General information"))
    lines += ["- " + p for p in a["general_information"]]
    lines.append("**{}**".format("করণীয়" if bn else "Practical steps"))
    lines += ["- " + p for p in a["practical_steps"]]
    if a["missing_documents"]:
        lines.append("**{}**".format("যে নথি গুছিয়ে রাখবেন" if bn else "Documents to gather"))
        lines += ["- " + m for m in a["missing_documents"]]
    pr = a["professional_review"]
    if pr["recommended"]:
        lines.append("**{}** {}".format("পেশাদার পর্যালোচনা সুপারিশকৃত।" if bn else "Professional review recommended.",
                                        " ".join(pr["reasons"])))
    lines.append(a["disclaimer"])
    return "\n".join(lines)
