"""Base structure shared by VERA's specialist legal departments.

Each department supplies its own topics, routing keywords, assessment
questions, guidance structure, evidence checklist and referral configuration.
Departments provide general information only - never a final legal determination.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Tuple

Bilingual = Tuple[str, str]  # (english, bangla)


@dataclass(frozen=True)
class Question:
    id: str
    en: str
    bn: str

    def text(self, lang: str) -> str:
        return self.bn if lang == "bn" else self.en


@dataclass(frozen=True)
class EvidenceItem:
    id: str
    en: str
    bn: str

    def text(self, lang: str) -> str:
        return self.bn if lang == "bn" else self.en


@dataclass
class Department:
    key: str
    name_en: str
    name_bn: str
    summary_en: str
    summary_bn: str
    topics: List[Bilingual]
    keywords_en: List[str]          # lowercase words/phrases (word-boundary matched)
    keywords_bn: List[str]          # Bangla substrings
    questions: List[Question]
    guidance: Dict[str, List[Bilingual]]   # section -> points
    evidence: List[EvidenceItem]
    # Referral configuration: which source types to signpost and when to
    # recommend professional review.
    referral_source_types: List[str] = field(default_factory=list)
    professional_review_always: bool = False
    complexity_keywords: List[str] = field(default_factory=list)

    def name(self, lang: str) -> str:
        return self.name_bn if lang == "bn" else self.name_en

    def summary(self, lang: str) -> str:
        return self.summary_bn if lang == "bn" else self.summary_en


GUIDANCE_SECTIONS = ("general_information", "practical_steps", "limits")

COMMON_LIMITS: List[Bilingual] = [
    ("This is general information, not legal advice or a final legal determination.",
     "এটি সাধারণ তথ্য, আইনি পরামর্শ বা চূড়ান্ত আইনি সিদ্ধান্ত নয়।"),
    ("Laws, time limits and procedures differ between countries and change over time. "
     "Confirm with an official source or a qualified lawyer.",
     "দেশভেদে আইন, সময়সীমা ও পদ্ধতি ভিন্ন এবং সময়ের সাথে বদলায়। সরকারি সূত্র বা যোগ্য "
     "আইনজীবীর কাছ থেকে নিশ্চিত হোন।"),
]
