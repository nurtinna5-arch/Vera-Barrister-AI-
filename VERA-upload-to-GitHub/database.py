"""SQLite persistence for VERA (Python built-in sqlite3).

* All queries are parameterised.
* Case records are scoped to an owner token (session separation); one
  session can never read another session's cases.
* Saving requires explicit consent.
* Free-text is minimised: e-mail addresses and phone numbers are redacted
  before storage.
"""
from __future__ import annotations

import json
import re
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

VALID_URGENCY = ("standard", "high", "emergency")
VALID_REFERRAL = ("none", "suggested", "user_requested", "referred")
VALID_REVIEW = ("not_requested", "requested", "in_review", "reviewed")
VALID_PROGRESS = ("new", "assessment_complete", "gathering_evidence", "complaint_prepared",
                  "with_professional", "closed")
VALID_VERIFICATION = ("unverified", "verified", "outdated", "rejected")


class ConsentRequiredError(Exception):
    """Raised when saving case data without explicit consent."""


class NotFoundError(Exception):
    """Raised when a record does not exist or is not owned by the caller."""


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def new_case_ref() -> str:
    return "VERA-" + secrets.token_hex(4).upper()


def new_owner_token() -> str:
    return secrets.token_urlsafe(24)


_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"(?<!\w)(?:\+?\d[\d\s-]{7,}\d)(?!\w)")


def minimise_text(text: Optional[str]) -> str:
    """Redact e-mail addresses and phone-number-like sequences."""
    if not text:
        return ""
    text = _EMAIL_RE.sub("[email redacted]", text)
    # Only redact sequences with 9+ digits, so dates and amounts are kept.
    text = _PHONE_RE.sub(
        lambda m: "[number redacted]" if sum(c.isdigit() for c in m.group(0)) >= 9 else m.group(0), text)
    return text.strip()


SCHEMA = """
CREATE TABLE IF NOT EXISTS cases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_ref TEXT UNIQUE NOT NULL,
    owner_token TEXT NOT NULL,
    country TEXT NOT NULL,
    jurisdiction TEXT,
    department TEXT NOT NULL,
    language TEXT NOT NULL DEFAULT 'en',
    description TEXT NOT NULL,
    urgency TEXT NOT NULL DEFAULT 'standard',
    assessment_json TEXT,
    evidence_json TEXT,
    sources_json TEXT,
    referral_status TEXT NOT NULL DEFAULT 'none',
    review_status TEXT NOT NULL DEFAULT 'not_requested',
    progress TEXT NOT NULL DEFAULT 'new',
    feedback_rating INTEGER,
    feedback_text TEXT,
    correction_requested INTEGER NOT NULL DEFAULT 0,
    reported_outcome TEXT,
    research_consent INTEGER NOT NULL DEFAULT 0,
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_cases_owner ON cases(owner_token);

CREATE TABLE IF NOT EXISTS sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    authority TEXT NOT NULL,
    country TEXT NOT NULL,
    jurisdiction TEXT,
    url TEXT NOT NULL,
    publication_date TEXT,
    last_verified TEXT,
    source_type TEXT NOT NULL,
    verification_status TEXT NOT NULL DEFAULT 'unverified',
    departments TEXT NOT NULL DEFAULT '',
    verified_by TEXT,
    last_reachability_check TEXT,
    reachability_result TEXT,
    notes TEXT,
    UNIQUE(url, country)
);

CREATE TABLE IF NOT EXISTS providers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    country TEXT NOT NULL,
    jurisdiction TEXT,
    website TEXT,
    professional_status TEXT,
    regulator_reference TEXT,
    contact TEXT,
    contact_verified INTEGER NOT NULL DEFAULT 0,
    fee_info TEXT,
    fee_confirmed INTEGER NOT NULL DEFAULT 0,
    scope TEXT,
    additional_costs TEXT,
    cancellation_terms TEXT,
    refund_terms TEXT,
    last_verified TEXT,
    verification_status TEXT NOT NULL DEFAULT 'unverified',
    is_demo INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS pro_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_token TEXT NOT NULL,
    kind TEXT NOT NULL,
    title TEXT NOT NULL,
    item_date TEXT,
    body TEXT,
    status TEXT NOT NULL DEFAULT 'open',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_pro_owner ON pro_items(owner_token);
"""

CASE_UPDATABLE = {
    # Owners may only request/withdraw; "in_review", "reviewed" and "referred" are set by reviewers.
    "referral_status": ("none", "suggested", "user_requested"),
    "review_status": ("not_requested", "requested"),
    "progress": VALID_PROGRESS,
    "feedback_rating": None,
    "feedback_text": None,
    "correction_requested": None,
    "reported_outcome": None,
    "research_consent": None,
}


class Database:
    def __init__(self, path: str):
        self.path = path
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    # Columns added after the first release; applied to existing databases without data loss.
    MIGRATIONS = (
        ("cases", "reviewer_id", "INTEGER"),
        ("cases", "review_note", "TEXT"),
        ("providers", "access_code_hash", "TEXT"),
    )

    def init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(SCHEMA)
            for table, column, ctype in self.MIGRATIONS:
                existing = {r["name"] for r in conn.execute("PRAGMA table_info({})".format(table))}
                if column not in existing:  # table/column names are constants above, never user input
                    conn.execute("ALTER TABLE {} ADD COLUMN {} {}".format(table, column, ctype))
        # Authority directory and complaint-workflow columns (local imports avoid a circular import).
        import authority_directory
        import complaint_workflow
        complaint_workflow.init(self)
        authority_directory.init(self)

    # ------------------------------------------------------------------ cases
    def create_case(self, owner_token: str, *, consent: bool, country: str, department: str,
                    description: str, jurisdiction: str = "", language: str = "en",
                    urgency: str = "standard", assessment: Optional[Dict[str, Any]] = None,
                    evidence: Optional[Dict[str, Any]] = None, sources: Optional[List[Any]] = None,
                    referral_status: str = "none", research_consent: bool = False,
                    is_demo: bool = False) -> str:
        if not consent:
            raise ConsentRequiredError("Explicit consent is required before saving case details.")
        if not owner_token:
            raise ValueError("Missing session owner.")
        description = minimise_text(description)
        if not description:
            raise ValueError("Description cannot be empty.")
        if urgency not in VALID_URGENCY:
            urgency = "standard"
        if referral_status not in VALID_REFERRAL:
            referral_status = "none"
        ref = new_case_ref()
        ts = now_iso()
        progress = "assessment_complete" if assessment else "new"
        with self.connect() as conn:
            conn.execute(
                """INSERT INTO cases (case_ref, owner_token, country, jurisdiction, department, language,
                   description, urgency, assessment_json, evidence_json, sources_json, referral_status,
                   progress, research_consent, is_demo, created_at, updated_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (ref, owner_token, country, jurisdiction, department, language, description, urgency,
                 json.dumps(assessment or {}, ensure_ascii=False),
                 json.dumps(evidence or {}, ensure_ascii=False),
                 json.dumps(sources or [], ensure_ascii=False),
                 referral_status, progress, int(bool(research_consent)), int(bool(is_demo)), ts, ts),
            )
        return ref

    @staticmethod
    def _row_to_case(row: sqlite3.Row) -> Dict[str, Any]:
        d = dict(row)
        for key, default in (("assessment_json", {}), ("evidence_json", {}), ("sources_json", [])):
            try:
                d[key.replace("_json", "")] = json.loads(d.pop(key) or "null") or default
            except (TypeError, ValueError):
                d[key.replace("_json", "")] = default
        d.pop("owner_token", None)  # never expose owner tokens to the UI
        return d

    def get_case(self, owner_token: str, case_ref: str) -> Dict[str, Any]:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM cases WHERE case_ref = ? AND owner_token = ?",
                               (case_ref, owner_token)).fetchone()
        if row is None:
            raise NotFoundError("Case not found.")
        return self._row_to_case(row)

    def list_cases(self, owner_token: str) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute("SELECT * FROM cases WHERE owner_token = ? ORDER BY created_at DESC, id DESC",
                                (owner_token,)).fetchall()
        return [self._row_to_case(r) for r in rows]

    def update_case(self, owner_token: str, case_ref: str, **fields: Any) -> None:
        sets, params = [], []
        for key, value in fields.items():
            if key not in CASE_UPDATABLE:
                raise ValueError("Field cannot be updated: {}".format(key))
            allowed = CASE_UPDATABLE[key]
            if allowed is not None and value not in allowed:
                raise ValueError("Invalid value for {}".format(key))
            if key == "feedback_rating" and value is not None:
                value = max(1, min(5, int(value)))
            if key in ("feedback_text", "reported_outcome"):
                value = minimise_text(value)
            if key in ("correction_requested", "research_consent"):
                value = int(bool(value))
            sets.append("{} = ?".format(key))  # key is whitelisted above
            params.append(value)
        if not sets:
            return
        sets.append("updated_at = ?")
        params += [now_iso(), case_ref, owner_token]
        with self.connect() as conn:
            cur = conn.execute("UPDATE cases SET {} WHERE case_ref = ? AND owner_token = ?".format(", ".join(sets)), params)
            if cur.rowcount == 0:
                raise NotFoundError("Case not found.")

    def delete_case(self, owner_token: str, case_ref: str) -> bool:
        with self.connect() as conn:
            cur = conn.execute("DELETE FROM cases WHERE case_ref = ? AND owner_token = ?", (case_ref, owner_token))
            return cur.rowcount > 0

    def delete_owner_cases(self, owner_token: str) -> int:
        with self.connect() as conn:
            cur = conn.execute("DELETE FROM cases WHERE owner_token = ?", (owner_token,))
            n = cur.rowcount
            conn.execute("DELETE FROM pro_items WHERE owner_token = ?", (owner_token,))
            return n

    def delete_demo_records(self) -> int:
        with self.connect() as conn:
            n = conn.execute("DELETE FROM cases WHERE is_demo = 1").rowcount
            n += conn.execute("DELETE FROM providers WHERE is_demo = 1").rowcount
            return n

    def all_cases_for_analytics(self) -> List[Dict[str, Any]]:
        """Aggregate-only access for the research dashboard (no descriptions, no owners)."""
        with self.connect() as conn:
            rows = conn.execute(
                """SELECT case_ref, country, department, language, urgency, assessment_json,
                          sources_json, referral_status, review_status, progress, feedback_rating,
                          correction_requested, reported_outcome, research_consent, is_demo, created_at
                   FROM cases""").fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["has_assessment"] = bool(json.loads(d.pop("assessment_json") or "{}"))
            try:
                d["sources"] = json.loads(d.pop("sources_json") or "[]")
            except ValueError:
                d["sources"] = []
            out.append(d)
        return out

    # ---------------------------------------------------------------- sources
    def upsert_source(self, rec: Dict[str, Any]) -> None:
        status = rec.get("verification_status", "unverified")
        if status not in VALID_VERIFICATION:
            status = "unverified"
        with self.connect() as conn:
            conn.execute(
                """INSERT INTO sources (title, authority, country, jurisdiction, url, publication_date,
                   last_verified, source_type, verification_status, departments, verified_by, notes)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(url, country) DO UPDATE SET title=excluded.title,
                   authority=excluded.authority, jurisdiction=excluded.jurisdiction,
                   source_type=excluded.source_type, departments=excluded.departments,
                   notes=excluded.notes""",
                (rec["title"], rec["authority"], rec["country"], rec.get("jurisdiction", ""), rec["url"],
                 rec.get("publication_date"), rec.get("last_verified"), rec["source_type"], status,
                 ",".join(rec.get("departments", [])), rec.get("verified_by"), rec.get("notes")),
            )

    def list_sources(self, country: Optional[str] = None, department: Optional[str] = None,
                     source_types: Optional[List[str]] = None, verified_only: bool = False) -> List[Dict[str, Any]]:
        q, p = "SELECT * FROM sources WHERE 1=1", []  # type: str, List[Any]
        if country:
            q += " AND country = ?"
            p.append(country)
        if verified_only:
            q += " AND verification_status = 'verified'"
        if source_types:
            q += " AND source_type IN ({})".format(",".join("?" * len(source_types)))
            p += list(source_types)
        q += " ORDER BY verification_status = 'verified' DESC, title"
        with self.connect() as conn:
            rows = [dict(r) for r in conn.execute(q, p).fetchall()]
        for r in rows:
            r["departments"] = [d for d in (r.get("departments") or "").split(",") if d]
        if department:
            rows = [r for r in rows if not r["departments"] or department in r["departments"]]
        return rows

    def set_source_verification(self, source_id: int, status: str, verified_by: str) -> None:
        if status not in VALID_VERIFICATION:
            raise ValueError("Invalid verification status")
        if status == "verified" and not (verified_by or "").strip():
            raise ValueError("A reviewer name is required to mark a source verified.")
        with self.connect() as conn:
            cur = conn.execute(
                "UPDATE sources SET verification_status = ?, verified_by = ?, last_verified = ? WHERE id = ?",
                (status, verified_by.strip() or None, now_iso() if status == "verified" else None, source_id))
            if cur.rowcount == 0:
                raise NotFoundError("Source not found.")

    def record_reachability(self, source_id: int, result: str) -> None:
        with self.connect() as conn:
            conn.execute("UPDATE sources SET last_reachability_check = ?, reachability_result = ? WHERE id = ?",
                         (now_iso(), result, source_id))

    # -------------------------------------------------------------- providers
    def add_provider(self, rec: Dict[str, Any]) -> int:
        with self.connect() as conn:
            cur = conn.execute(
                """INSERT INTO providers (name, category, country, jurisdiction, website, professional_status,
                   regulator_reference, contact, contact_verified, fee_info, fee_confirmed, scope,
                   additional_costs, cancellation_terms, refund_terms, last_verified,
                   verification_status, is_demo)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (rec["name"], rec["category"], rec["country"], rec.get("jurisdiction"), rec.get("website"),
                 rec.get("professional_status"), rec.get("regulator_reference"), rec.get("contact"),
                 int(bool(rec.get("contact_verified"))), rec.get("fee_info"), int(bool(rec.get("fee_confirmed"))),
                 rec.get("scope"), rec.get("additional_costs"), rec.get("cancellation_terms"),
                 rec.get("refund_terms"), rec.get("last_verified"),
                 rec.get("verification_status", "unverified") if rec.get("verification_status") in VALID_VERIFICATION else "unverified",
                 int(bool(rec.get("is_demo")))),
            )
            return int(cur.lastrowid)

    def list_providers(self, country: Optional[str] = None, category: Optional[str] = None,
                       live_only: bool = True) -> List[Dict[str, Any]]:
        q, p = "SELECT * FROM providers WHERE 1=1", []  # type: str, List[Any]
        if country:
            q += " AND country = ?"
            p.append(country)
        if category:
            q += " AND category = ?"
            p.append(category)
        if live_only:
            q += " AND verification_status = 'verified' AND is_demo = 0"
        with self.connect() as conn:
            return [self._public_provider(r) for r in conn.execute(q + " ORDER BY name", p).fetchall()]  # type: ignore[misc]

    # ------------------------------------------------------- professional items
    def add_pro_item(self, owner_token: str, kind: str, title: str, item_date: str = "", body: str = "") -> int:
        if not title.strip():
            raise ValueError("Title required")
        with self.connect() as conn:
            cur = conn.execute(
                "INSERT INTO pro_items (owner_token, kind, title, item_date, body, created_at) VALUES (?,?,?,?,?,?)",
                (owner_token, kind, title.strip(), item_date, body, now_iso()))
            return int(cur.lastrowid)

    def list_pro_items(self, owner_token: str, kind: str) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT id, kind, title, item_date, body, status, created_at FROM pro_items "
                "WHERE owner_token = ? AND kind = ? ORDER BY item_date, id", (owner_token, kind)).fetchall()
        return [dict(r) for r in rows]

    def delete_pro_item(self, owner_token: str, item_id: int) -> bool:
        with self.connect() as conn:
            return conn.execute("DELETE FROM pro_items WHERE id = ? AND owner_token = ?",
                                (item_id, owner_token)).rowcount > 0

    # --------------------------------------------------------- human review
    # Reviewers are provider records that a reviewer/admin has verified. Their
    # access-code hash is never returned by these methods.
    @staticmethod
    def _public_provider(row: Optional[sqlite3.Row]) -> Optional[Dict[str, Any]]:
        if row is None:
            return None
        d = dict(row)
        d.pop("access_code_hash", None)
        return d

    def get_provider(self, provider_id: int) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            return self._public_provider(conn.execute("SELECT * FROM providers WHERE id = ?", (provider_id,)).fetchone())

    def set_provider_access_hash(self, provider_id: int, code_hash: Optional[str]) -> None:
        with self.connect() as conn:
            if conn.execute("UPDATE providers SET access_code_hash = ? WHERE id = ?",
                            (code_hash, provider_id)).rowcount == 0:
                raise NotFoundError("Provider not found.")

    def find_provider_by_access_hash(self, code_hash: str) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            return self._public_provider(conn.execute(
                "SELECT * FROM providers WHERE access_code_hash = ? AND verification_status = 'verified' AND is_demo = 0",
                (code_hash,)).fetchone())

    def review_queue(self) -> List[Dict[str, Any]]:
        """Admin view of cases awaiting or under review - no descriptions or owner tokens."""
        with self.connect() as conn:
            rows = conn.execute(
                """SELECT case_ref, country, department, urgency, review_status, referral_status, reviewer_id, created_at
                   FROM cases WHERE review_status != 'not_requested' ORDER BY
                   CASE urgency WHEN 'emergency' THEN 0 WHEN 'high' THEN 1 ELSE 2 END, created_at""").fetchall()
        return [dict(r) for r in rows]

    def assign_reviewer(self, case_ref: str, provider_id: int) -> None:
        prov = self.get_provider(provider_id)
        if not prov or prov["verification_status"] != "verified" or prov["is_demo"]:
            raise ValueError("Only verified professionals can be assigned as reviewers.")
        with self.connect() as conn:
            cur = conn.execute(
                "UPDATE cases SET reviewer_id = ?, review_status = 'in_review', updated_at = ? "
                "WHERE case_ref = ? AND review_status != 'not_requested'", (provider_id, now_iso(), case_ref))
            if cur.rowcount == 0:
                raise NotFoundError("No review request for that case.")

    def reviewer_cases(self, provider_id: int) -> List[Dict[str, Any]]:
        """Full case details, but only for cases assigned to this reviewer (authorised access)."""
        with self.connect() as conn:
            rows = conn.execute("SELECT * FROM cases WHERE reviewer_id = ? ORDER BY updated_at DESC",
                                (provider_id,)).fetchall()
        return [self._row_to_case(r) for r in rows]

    def reviewer_update(self, provider_id: int, case_ref: str, review_status: str,
                        referral_status: Optional[str] = None, note: str = "") -> None:
        if review_status not in ("in_review", "reviewed"):
            raise ValueError("Invalid review status")
        if referral_status is not None and referral_status not in VALID_REFERRAL:
            raise ValueError("Invalid referral status")
        with self.connect() as conn:
            cur = conn.execute(
                "UPDATE cases SET review_status = ?, referral_status = COALESCE(?, referral_status), "
                "review_note = ?, updated_at = ? WHERE case_ref = ? AND reviewer_id = ?",
                (review_status, referral_status, minimise_text(note)[:2000] or None, now_iso(), case_ref, provider_id))
            if cur.rowcount == 0:
                raise NotFoundError("Case not assigned to this reviewer.")

    def verified_reviewer_count(self) -> int:
        with self.connect() as conn:
            return int(conn.execute(
                "SELECT COUNT(*) FROM providers WHERE verification_status = 'verified' AND is_demo = 0").fetchone()[0])

    # ------------------------------------------------------------ retention
    def purge_expired(self, hours: int) -> int:
        """Delete visitor (non-demo) cases and workspace items older than `hours`.
        Used on shared public deployments so personal data does not accumulate."""
        from datetime import timedelta
        cutoff = (datetime.now(timezone.utc) - timedelta(hours=hours)).replace(microsecond=0).isoformat()
        with self.connect() as conn:
            n = conn.execute("DELETE FROM cases WHERE is_demo = 0 AND created_at < ?", (cutoff,)).rowcount
            n += conn.execute("DELETE FROM pro_items WHERE created_at < ?", (cutoff,)).rowcount
            return n

    def demo_case_count(self) -> int:
        with self.connect() as conn:
            return int(conn.execute("SELECT COUNT(*) FROM cases WHERE is_demo = 1").fetchone()[0])
