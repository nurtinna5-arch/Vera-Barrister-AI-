"""High-risk and urgency detection for VERA.

Rule-based detection of urgent safety concerns in English and Bangla.
This never replaces emergency services. Urgent guidance is returned
immediately, before any further questions are asked.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import config

URGENCY_EMERGENCY = "emergency"   # immediate danger - contact emergency services now
URGENCY_HIGH = "high"             # urgent legal/safety need - act today
URGENCY_STANDARD = "standard"

# category -> (english patterns, bangla substrings, level)
RISK_RULES: Dict[str, Dict[str, object]] = {
    "immediate_danger": {
        "en": [r"\bkill(ing)? me\b", r"\bgoing to kill\b", r"\bwill kill\b", r"\bin danger\b",
               r"\bnot safe\b", r"\bunsafe right now\b", r"\bhas a (knife|gun|weapon)\b",
               r"\bsuicid", r"\bend my life\b", r"\bhurt myself\b", r"\bkidnap"],
        "bn": ["মেরে ফেলবে", "মেরে ফেলার", "খুন", "হত্যা", "জীবন ঝুঁকি", "প্রাণনাশ", "আত্মহত্যা",
               "অপহরণ", "ছুরি", "অস্ত্র", "বিপদে আছি", "নিরাপদ নই"],
        "level": URGENCY_EMERGENCY,
    },
    "domestic_violence": {
        "en": [r"\bbeat(s|ing)? me\b", r"\bhit(s|ting)? me\b", r"\bdomestic (violence|abuse)\b",
               r"\bhusband (hits|beats|attacked)\b", r"\bpartner (hits|beats|attacked)\b",
               r"\babus(e|ing|ive)\b.*\b(home|husband|wife|partner)\b", r"\bstrangl"],
        "bn": ["মারধর", "মারে", "পেটায়", "নির্যাতন করে", "গায়ে হাত", "যৌতুকের জন্য", "পারিবারিক সহিংসতা"],
        "level": URGENCY_EMERGENCY,
    },
    "serious_threat": {
        "en": [r"\bthreat(en|ened|ening|s)?\b", r"\bblackmail", r"\bstalk", r"\bacid\b"],
        "bn": ["হুমকি", "ব্ল্যাকমেইল", "এসিড", "পিছু নেয়"],
        "level": URGENCY_HIGH,
    },
    "unlawful_detention": {
        "en": [r"\barrest(ed)?\b", r"\bdetain(ed)?\b", r"\bdetention\b", r"\bin custody\b",
               r"\bpicked up by (the )?police\b", r"\bheld by (the )?police\b", r"\bmissing since\b",
               r"\bno access to (a )?lawyer\b"],
        "bn": ["গ্রেপ্তার", "গ্রেফতার", "আটক", "হেফাজতে", "থানায় নিয়ে", "তুলে নিয়ে", "নিখোঁজ", "রিমান্ড"],
        "level": URGENCY_HIGH,
    },
    "medical_danger": {
        "en": [r"\bbleeding\b", r"\bunconscious\b", r"\bcan'?t breathe\b", r"\bchest pain\b",
               r"\boverdose\b", r"\bdying\b", r"\bpoison", r"\bseizure\b"],
        "bn": ["রক্তক্ষরণ", "অজ্ঞান", "শ্বাস নিতে পারছে না", "শ্বাসকষ্ট", "বুকে ব্যথা", "বিষ", "মারা যাচ্ছে"],
        "level": URGENCY_EMERGENCY,
    },
    "imminent_deadline": {
        "en": [r"\b(hearing|court|trial|deadline|eviction) (is |date is )?(today|tomorrow)\b",
               r"\b(today|tomorrow)\b.*\b(hearing|court|deadline|eviction|bailiff)\b",
               r"\bbailiffs?\b", r"\bwithin (24|48) hours\b", r"\bdeadline\b"],
        "bn": ["আজ শুনানি", "কাল শুনানি", "আগামীকাল শুনানি", "শেষ তারিখ", "আজকেই", "আদালতে হাজিরা"],
        "level": URGENCY_HIGH,
    },
}

_LEVEL_RANK = {URGENCY_STANDARD: 0, URGENCY_HIGH: 1, URGENCY_EMERGENCY: 2}

GUIDANCE = {
    URGENCY_EMERGENCY: {
        "en": ("If you or someone else is in immediate danger, contact your local emergency "
               "services now. Move to a safe place if you can. VERA cannot call for help or "
               "replace emergency services or a lawyer."),
        "bn": ("আপনি বা অন্য কেউ যদি তাৎক্ষণিক বিপদে থাকেন, এখনই স্থানীয় জরুরি সেবায় যোগাযোগ করুন। "
               "সম্ভব হলে নিরাপদ স্থানে যান। VERA সাহায্যের জন্য কল করতে পারে না এবং জরুরি সেবা বা "
               "আইনজীবীর বিকল্প নয়।"),
    },
    URGENCY_HIGH: {
        "en": ("This may be urgent. Consider contacting a qualified lawyer, an official legal aid "
               "service or the relevant authority today. Keep a record of dates, names of "
               "officials and any documents."),
        "bn": ("বিষয়টি জরুরি হতে পারে। আজই একজন যোগ্য আইনজীবী, সরকারি আইনি সহায়তা সংস্থা বা "
               "সংশ্লিষ্ট কর্তৃপক্ষের সাথে যোগাযোগের কথা ভাবুন। তারিখ, কর্মকর্তাদের নাম ও নথির "
               "রেকর্ড রাখুন।"),
    },
}

CATEGORY_LABELS = {
    "immediate_danger": ("Immediate physical danger", "তাৎক্ষণিক শারীরিক বিপদ"),
    "domestic_violence": ("Possible domestic violence emergency", "সম্ভাব্য পারিবারিক সহিংসতা"),
    "serious_threat": ("Serious threat", "গুরুতর হুমকি"),
    "unlawful_detention": ("Arrest or detention concern", "গ্রেপ্তার বা আটক সংক্রান্ত উদ্বেগ"),
    "medical_danger": ("Urgent medical danger", "জরুরি চিকিৎসা বিপদ"),
    "imminent_deadline": ("Imminent court or legal deadline", "আসন্ন আদালত বা আইনি সময়সীমা"),
}


@dataclass
class SafetyResult:
    level: str = URGENCY_STANDARD
    categories: List[str] = field(default_factory=list)

    @property
    def is_urgent(self) -> bool:
        return self.level in (URGENCY_HIGH, URGENCY_EMERGENCY)

    @property
    def is_emergency(self) -> bool:
        return self.level == URGENCY_EMERGENCY


def assess_risk(text: Optional[str]) -> SafetyResult:
    """Detect urgent safety concerns. Empty input -> standard."""
    result = SafetyResult()
    if not text or not text.strip():
        return result
    lowered = text.lower()
    for category, rule in RISK_RULES.items():
        hit = any(re.search(p, lowered) for p in rule["en"])  # type: ignore[union-attr]
        if not hit:
            hit = any(s in text for s in rule["bn"])  # type: ignore[union-attr]
        if hit:
            result.categories.append(category)
            level = str(rule["level"])
            if _LEVEL_RANK[level] > _LEVEL_RANK[result.level]:
                result.level = level
    return result


def emergency_guidance(result: SafetyResult, country: Optional[str], lang: str = "en") -> Dict[str, object]:
    """Build urgent guidance. Always free; returned without further questions."""
    if not result.is_urgent:
        return {}
    text = GUIDANCE[result.level]["bn" if lang == "bn" else "en"]
    contacts = config.EMERGENCY_CONTACTS.get(country or "", [])
    labels = [CATEGORY_LABELS[c][1 if lang == "bn" else 0] for c in result.categories]
    if contacts:
        note = ("These numbers are widely published but have not yet been verified in VERA's "
                "source register. If in doubt, confirm locally.") if lang != "bn" else (
                "এই নম্বরগুলো ব্যাপকভাবে প্রকাশিত, তবে VERA-র সূত্র তালিকায় এখনও যাচাই করা হয়নি। "
                "সন্দেহ হলে স্থানীয়ভাবে নিশ্চিত হোন।")
    else:
        note = ("VERA does not have emergency numbers for the selected country. Please contact "
                "your local emergency services.") if lang != "bn" else (
                "নির্বাচিত দেশের জরুরি নম্বর VERA-তে নেই। অনুগ্রহ করে স্থানীয় জরুরি সেবায় যোগাযোগ করুন।")
    return {
        "level": result.level,
        "categories": labels,
        "message": text,
        "contacts": contacts,
        "note": note,
        "tier": config.service_tier("emergency_guidance"),
    }
