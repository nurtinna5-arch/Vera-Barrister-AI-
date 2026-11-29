"""Justice Research Dashboard metrics.

Metrics are computed from the local database only. Simulated demo records
are clearly flagged and can be filtered. Nothing here is a research finding,
and chatbot use is never counted as a successful legal outcome.
"""
from __future__ import annotations

import random
from collections import Counter
from typing import Any, Dict, List, Optional

import case_assessment
import source_manager
from agents import DEPARTMENTS
from database import Database

SIMULATED_NOTE = ("SIMULATED DATA - fictional demo records generated for testing the dashboard. "
                  "They do not represent real people, cases or outcomes.")

DEMO_DESCRIPTIONS = {
    "medical": "SIMULATED: Fictional patient was given the wrong medication at a clinic.",
    "banking": "SIMULATED: Fictional customer saw an unauthorised transaction on a bank account.",
    "general_legal": "SIMULATED: Fictional worker has not been paid salary by an employer for two months.",
    "housing": "SIMULATED: Fictional tenant's landlord will not return the deposit.",
    "civil": "SIMULATED: Fictional neighbours dispute a land boundary.",
    "women_protection": "SIMULATED: Fictional person reports harassment at work.",
    "human_rights": "SIMULATED: Fictional relative was arrested and not told the reason.",
}

DEMO_OWNER = "demo-simulated-owner"


def _rate(n: int, d: int) -> float:
    return round(n / d, 3) if d else 0.0


def compute_metrics(db: Database, include_demo: bool = True, include_real: bool = True) -> Dict[str, Any]:
    rows = [r for r in db.all_cases_for_analytics()
            if (include_demo and r["is_demo"]) or (include_real and not r["is_demo"])]
    total = len(rows)
    rated = [r["feedback_rating"] for r in rows if r["feedback_rating"]]
    cited = [s for r in rows for s in r["sources"]]
    return {
        "total_cases": total,
        "demo_cases": sum(1 for r in rows if r["is_demo"]),
        "department_distribution": dict(Counter(r["department"] for r in rows)),
        "language_distribution": dict(Counter(r["language"] for r in rows)),
        "country_distribution": dict(Counter(r["country"] for r in rows)),
        "urgency_distribution": dict(Counter(r["urgency"] for r in rows)),
        "assessment_completion_rate": _rate(sum(1 for r in rows if r["has_assessment"]), total),
        "referral_rate": _rate(sum(1 for r in rows if r["referral_status"] in ("user_requested", "referred")), total),
        "referral_suggested_rate": _rate(sum(1 for r in rows if r["referral_status"] != "none"), total),
        "human_review_rate": _rate(sum(1 for r in rows if r["review_status"] != "not_requested"), total),
        "correction_request_rate": _rate(sum(1 for r in rows if r["correction_requested"]), total),
        "average_feedback": round(sum(rated) / len(rated), 2) if rated else None,
        "feedback_count": len(rated),
        "progress_distribution": dict(Counter(r["progress"] for r in rows)),
        "user_reported_outcomes": dict(Counter(r["reported_outcome"] for r in rows if r["reported_outcome"])),
        "cited_source_verification_rate": _rate(sum(1 for s in cited if s.get("verification_status") == "verified"), len(cited)),
        "register_verification_rate": round(source_manager.verification_rate(db), 3),
        "research_consent_count": sum(1 for r in rows if r["research_consent"]),
    }


def anonymised_research_dataset(db: Database, include_demo: bool = False) -> List[Dict[str, Any]]:
    """Future-ready export: only records with research consent; no descriptions,
    no case refs, no owner tokens, dates coarsened to month."""
    out = []
    for r in db.all_cases_for_analytics():
        if not r["research_consent"] or (r["is_demo"] and not include_demo):
            continue
        out.append({
            "month": (r["created_at"] or "")[:7],
            "country": r["country"], "department": r["department"], "language": r["language"],
            "urgency": r["urgency"], "has_assessment": r["has_assessment"],
            "referral_status": r["referral_status"], "review_status": r["review_status"],
            "progress": r["progress"], "feedback_rating": r["feedback_rating"],
            "is_simulated": bool(r["is_demo"]),
        })
    return out


def generate_demo_cases(db: Database, n: int = 20, seed: Optional[int] = None) -> int:
    """Create clearly labelled simulated cases for dashboard testing."""
    rng = random.Random(seed)
    keys = list(DEPARTMENTS.keys())
    for _ in range(n):
        dept = rng.choice(keys)
        country = rng.choice(["BD", "UK"])
        lang = rng.choice(["en", "bn"])
        desc = DEMO_DESCRIPTIONS[dept]
        assessment = case_assessment.build_assessment(desc, dept, country, "en") if rng.random() < 0.8 else None
        ref = db.create_case("{}-{}".format(DEMO_OWNER, rng.randint(1, 10 ** 9)), consent=True, country=country, department=dept, description=desc,
                             language=lang, urgency=rng.choice(["standard"] * 4 + ["high"]),
                             assessment=assessment, research_consent=rng.random() < 0.5, is_demo=True,
                             referral_status=rng.choice(["none", "suggested", "user_requested"]))
        updates: Dict[str, Any] = {"progress": rng.choice(["new", "assessment_complete", "gathering_evidence",
                                                           "complaint_prepared"])}
        if rng.random() < 0.5:
            updates["feedback_rating"] = rng.randint(1, 5)
        if rng.random() < 0.15:
            updates["correction_requested"] = True
        if rng.random() < 0.3:
            updates["review_status"] = "requested"
        with db.connect() as conn:  # demo owners are random, so update by reference
            owner = conn.execute("SELECT owner_token FROM cases WHERE case_ref = ?", (ref,)).fetchone()[0]
        db.update_case(owner, ref, **updates)
    return n


# Fictional example cases a visitor can add to their own session to explore VERA.
EXAMPLE_CASES = [
    {"department": "housing", "country": "UK",
     "en": "FICTIONAL EXAMPLE: My landlord changed the locks while I was at work and has kept my deposit.",
     "bn": "কাল্পনিক উদাহরণ: আমি কাজে থাকার সময় বাড়িওয়ালা তালা বদলে দিয়েছেন এবং আমার জামানত রেখে দিয়েছেন।"},
    {"department": "medical", "country": "BD",
     "en": "FICTIONAL EXAMPLE: A clinic gave my relative the wrong medication and refuses to share the records.",
     "bn": "কাল্পনিক উদাহরণ: একটি ক্লিনিক আমার আত্মীয়কে ভুল ওষুধ দিয়েছে এবং রেকর্ড দিতে অস্বীকার করছে।"},
    {"department": "banking", "country": "UK",
     "en": "FICTIONAL EXAMPLE: An unauthorised transaction appeared on my account and the bank rejected my complaint.",
     "bn": "কাল্পনিক উদাহরণ: আমার অ্যাকাউন্টে একটি অননুমোদিত লেনদেন হয়েছে এবং ব্যাংক আমার অভিযোগ নাকচ করেছে।"},
]


def create_example_case(db: Database, owner_token: str, index: int = 0, lang: str = "en") -> str:
    """Add one clearly labelled fictional case to a visitor's own session (is_demo=1)."""
    ex = EXAMPLE_CASES[index % len(EXAMPLE_CASES)]
    desc = ex["bn"] if lang == "bn" else ex["en"]
    pathways = source_manager.get_pathways(db, ex["country"], ex["department"])
    assessment = case_assessment.build_assessment(desc, ex["department"], ex["country"], lang, pathways=pathways)
    sources = [{"title": s["title"], "url": s["url"], "verification_status": s["verification_status"]}
               for s in pathways["sources"]]
    return db.create_case(owner_token, consent=True, country=ex["country"], department=ex["department"],
                          description=desc, language=lang, urgency=assessment["urgency"], assessment=assessment,
                          evidence={"held": [], "missing": assessment["missing_documents"]}, sources=sources,
                          referral_status=assessment["suggested_referral_status"], is_demo=True)


def ensure_public_demo_data(db: Database, n: int = 24) -> int:
    """Seed simulated dashboard data once on a public demo deployment."""
    if db.demo_case_count() > 0:
        return 0
    return generate_demo_cases(db, n, seed=2026)


def systemic_patterns(db: Database, min_reporters: int = 3, include_demo: bool = False) -> List[Dict[str, Any]]:
    """Possible systemic patterns for HUMAN REVIEW: groups of independently reported cases
    (distinct sessions) about the same country, sector and authority.
    Only cases with research consent are counted, groups smaller than `min_reporters`
    are suppressed, and no description, reference or identifier is returned."""
    import complaint_workflow
    with db.connect() as conn:
        rows = conn.execute(
            """SELECT c.owner_token, c.country, c.department, c.urgency, c.description, c.created_at, c.is_demo,
                      COALESCE(a.name, 'Authority not yet selected') AS authority
               FROM cases c LEFT JOIN authorities a ON a.id = c.authority_id
               WHERE c.research_consent = 1""").fetchall()
    groups: Dict[tuple, List[Any]] = {}
    for r in rows:
        if r["is_demo"] and not include_demo:
            continue
        groups.setdefault((r["country"], r["department"], r["authority"]), []).append(r)
    out = []
    for (country, dept, authority), items in groups.items():
        reporters = len({r["owner_token"] for r in items})
        if reporters < max(2, min_reporters):
            continue
        issues: Counter = Counter()
        for r in items:
            issues.update(complaint_workflow.possible_issues(dept, r["description"]))
        months = sorted({(r["created_at"] or "")[:7] for r in items})
        out.append({
            "country": country, "sector": dept, "authority": authority,
            "independent_reporters": reporters, "cases": len(items),
            "period": "{} to {}".format(months[0], months[-1]) if months else "",
            "urgent_cases": sum(1 for r in items if r["urgency"] != "standard"),
            "common_possible_issues": [i for i, _ in issues.most_common(3)],
            "includes_simulated_data": any(r["is_demo"] for r in items),
            "status": "For human review only - not a finding",
        })
    out.sort(key=lambda g: -g["independent_reporters"])
    return out
