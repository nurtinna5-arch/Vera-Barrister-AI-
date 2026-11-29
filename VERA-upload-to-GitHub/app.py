"""VERA by JusticeAccess - Streamlit application (local MVP).

Launch:  python3 -m streamlit run app.py
"""
from __future__ import annotations

import json
import logging
from datetime import date
from typing import Any, Dict, List, Optional

import pandas as pd
import streamlit as st

import access
import analytics
import authority_directory
import complaint_workflow
import case_assessment
import config
import document_assistant as docs
import legal_router
import referral_manager
import source_manager
import vera_chat
from agents import DEPARTMENTS, barristers, get_department
from database import ConsentRequiredError, Database, NotFoundError, new_owner_token
import i18n
from ui import components as ui
from ui.avatar import vera_data_uri, vera_img
from ui.theme import CSS

logger = logging.getLogger("vera")

st.set_page_config(page_title="VERA · JusticeAccess", page_icon=vera_data_uri(), layout="wide")

PAGES = ["home", "chat", "services", "authorities", "ask", "cases", "review", "help", "free", "pro", "barristers",
         "dashboard", "privacy"]
PAGE_LABEL_KEYS = {
    "home": "nav_home", "chat": "nav_chat", "services": "nav_services", "authorities": "nav_authorities", "ask": "nav_ask", "cases": "nav_cases",
    "review": "nav_review", "help": "nav_help", "free": "nav_free", "pro": "nav_pro",
    "barristers": "nav_barristers", "dashboard": "nav_dashboard", "privacy": "nav_privacy",
}
PROGRESS_LABELS = {
    "new": "New", "assessment_complete": "Assessment complete", "gathering_evidence": "Gathering evidence",
    "complaint_prepared": "Complaint prepared", "with_professional": "With a professional", "closed": "Closed",
}
OUTCOMES = ["", "Not yet known", "Resolved", "Partly resolved", "Not resolved", "Withdrawn", "Other"]
SERVICE_PROVIDER_CATEGORY = {
    "solicitor_consultation": "solicitor", "barrister_consultation": "barrister",
    "document_review": "solicitor", "complex_assessment": "solicitor",
    "lawyer_drafting": "solicitor", "professional_referral": "solicitor",
}


# --------------------------------------------------------------------------- setup
@st.cache_resource
def get_db(path: str) -> Database:
    db = Database(path)
    source_manager.seed_sources(db)
    if config.PUBLIC_DEMO:
        analytics.ensure_public_demo_data(db)
    return db


def init_state() -> None:
    ss = st.session_state
    ss.setdefault("owner_token", new_owner_token())
    ss.setdefault("lang", "en")
    ss.setdefault("role", "public")
    ss.setdefault("country", None)
    ss.setdefault("page", "home")
    ss.setdefault("ask_text", "")
    ss.setdefault("ask_dept", None)
    ss.setdefault("assessment", None)
    ss.setdefault("last_ref", None)
    ss.setdefault("provider_id", None)   # set only by a verified professional sign-in
    ss.setdefault("chat", None)
    ss.setdefault("chat_ref", None)


def L() -> str:
    return st.session_state.get("lang", "en")


def t(key: str) -> str:
    """Translate a UI string into the current session language."""
    return i18n.t(key, L())


def bi(en: str, bn: str) -> str:
    return bn if L() == "bn" else en


def owner() -> str:
    return st.session_state["owner_token"]


def _sync_nav(nav_key: str) -> None:
    st.session_state["page"] = st.session_state[nav_key]


def go_to(page: str) -> None:
    """Button callback: runs before the next script run, so the bound nav widget updates safely."""
    st.session_state["page"] = page


# ------------------------------------------------------------------ shared widgets
def render_sidebar() -> None:
    ss = st.session_state
    with st.sidebar:
        st.markdown(ui.brand(config.TAGLINE_BN if L() == "bn" else config.TAGLINE), unsafe_allow_html=True)
        # Widgets are bound to stable session-state keys with language-neutral
        # option values, so switching language never resets page or country.
        st.radio("Language / ভাষা", ["en", "bn"], key="lang", horizontal=True,
                 format_func=lambda x: "English" if x == "en" else "বাংলা")
        codes = [None] + list(config.COUNTRIES.keys())
        if ss["country"] not in codes:
            ss["country"] = None
        st.selectbox("Country / দেশ", codes, key="country",
                     format_func=lambda c: "-- Select / নির্বাচন করুন --" if c is None
                     else "{} / {}".format(config.country_name(c, "en"), config.country_name(c, "bn")))
        st.caption(t("country"))
        if ss["page"] not in PAGES:
            ss["page"] = "home"
        # One nav widget per language (labels differ); "page" is the source of truth.
        nav_key = "nav_" + L()
        ss[nav_key] = ss["page"]
        with st.container(key="va_nav"):
            st.radio("Navigation", PAGES, key=nav_key, label_visibility="collapsed",
                     format_func=lambda p, _lang=L(): i18n.t(PAGE_LABEL_KEYS[p], _lang),
                     on_change=_sync_nav, args=(nav_key,))

        st.divider()
        role_label = {"public": bi("Public user", "সাধারণ ব্যবহারকারী"),
                      "professional": bi("Verified professional", "যাচাইকৃত পেশাদার"),
                      "admin": bi("Administrator", "প্রশাসক")}[ss["role"]]
        st.caption(bi("Signed in as: ", "প্রবেশ: ") + role_label)
        st.caption(config.ai_status_text())
        if config.PUBLIC_DEMO:
            st.caption(bi("PUBLIC DEMO · fictional data only · cases are deleted after {} hours".format(config.RETENTION_HOURS),
                          "পাবলিক ডেমো · শুধু কাল্পনিক তথ্য · {} ঘণ্টা পরে কেস মুছে যায়".format(config.RETENTION_HOURS)))
        elif config.DEMO_MODE:
            st.caption("DEMO MODE")


def urgent_box(guidance: Dict[str, Any]) -> None:
    if not guidance:
        return
    box = st.error if guidance.get("level") == "emergency" else st.warning
    lines = ["**🚨 {}** ({})".format(t("urgent_title"), t("free_label")), "", str(guidance["message"])]
    if guidance.get("categories"):
        lines.append("\n" + bi("Detected: ", "শনাক্ত: ") + ", ".join(guidance["categories"]))
    for c in guidance.get("contacts", []):
        lines.append("- **{}** - {}".format(c["number"], c["label_bn"] if L() == "bn" else c["label_en"]))
    lines.append("\n_" + str(guidance.get("note", "")) + "_")
    box("\n".join(lines))


def render_sources(sources: List[Dict[str, Any]]) -> None:
    for s in sources:
        status = source_manager.status_label(s["verification_status"], L())
        icon = "✅" if s["verification_status"] == "verified" else "⚪"
        st.markdown("{} **{}** - {} ({})  \n[{}]({})  \n_{}: {} · {}: {}_".format(
            icon, s["title"], s["authority"], s.get("jurisdiction") or "", s["url"], s["url"],
            bi("Status", "অবস্থা"), status, bi("Last verified", "সর্বশেষ যাচাই"),
            s.get("last_verified") or bi("never", "কখনও না")))


def dept_selectbox(label: str, key: str, default: Optional[str] = None) -> str:
    """Department picker showing names in the current language; returns the department key."""
    keys = list(DEPARTMENTS.keys())
    names = [DEPARTMENTS[k].name(L()) for k in keys]
    idx = keys.index(default) if default in keys else 0
    chosen = st.selectbox(label, names, index=idx, key="{}_{}_{}".format(key, L(), default or ""))
    return keys[names.index(chosen)]


def require_country() -> Optional[str]:
    c = st.session_state.get("country")
    if not config.is_valid_country(c):
        st.info(legal_router.country_prompt(L()))
        return None
    return c


# ---------------------------------------------------------------------- pages
def start_chat_with(department: Optional[str] = None) -> None:
    """Callback: open a fresh conversation with VERA, optionally about one justice service."""
    ss = st.session_state
    ss["chat"] = vera_chat.start(L(), department)
    ss["chat_ref"] = None
    ss["page"] = "chat"


def render_service_cards(per_row: int = 4, key_prefix: str = "svc") -> None:
    depts = list(DEPARTMENTS.values())
    for start in range(0, len(depts), per_row):
        cols = st.columns(per_row)
        for col, d in zip(cols, depts[start:start + per_row]):
            with col, st.container(border=True):
                st.markdown(ui.card_header(d.key, d.name(L()), d.summary(L())), unsafe_allow_html=True)
                st.button(bi("Talk to VERA", "VERA-র সাথে কথা বলুন"), key="{}_{}".format(key_prefix, d.key),
                          use_container_width=True, on_click=start_chat_with, args=(d.key,))


def page_home() -> None:
    with st.container(border=True, key="va_hero"):
        left, right = st.columns([1.45, 1], gap="large")
        with left:
            st.markdown(
                '<div class="va-eyebrow">JusticeAccess · VERA - Barrister AI</div>'
                '<h1>{h}</h1><div class="va-lead">{s}</div><p class="va-muted">{x}</p>'.format(
                    h=bi("Justice should be accessible to everyone.", "ন্যায়বিচার সবার জন্য সহজলভ্য হওয়া উচিত।"),
                    s=bi("Meet VERA, your AI-assisted international justice and accountability assistant.",
                         "VERA-র সাথে পরিচিত হোন - আপনার এআই-সহায়িত আন্তর্জাতিক ন্যায়বিচার ও জবাবদিহিতা সহকারী।"),
                    x=bi("Understand your rights. Organise your evidence. Find the right authority. Access human support.",
                         "আপনার অধিকার বুঝুন। প্রমাণ গুছিয়ে রাখুন। সঠিক কর্তৃপক্ষ খুঁজুন। মানব সহায়তা নিন।")),
                unsafe_allow_html=True)
            b1, b2, b3 = st.columns(3)
            b1.button(bi("Talk to VERA", "VERA-র সাথে কথা বলুন"), type="primary", use_container_width=True,
                      key="hero_chat", on_click=start_chat_with)
            b2.button(t("nav_ask"), use_container_width=True, key="hero_submit", on_click=go_to, args=("ask",))
            b3.button(bi("Explore Justice Services", "ন্যায়বিচার সেবা দেখুন"), use_container_width=True,
                      key="hero_services", on_click=go_to, args=("services",))
            st.markdown('<span class="va-motto">{}</span>'.format(
                bi("Human-led. AI-assisted. Global.", "মানুষের নেতৃত্বে। এআই-সহায়িত। বৈশ্বিক।")), unsafe_allow_html=True)
        with right:
            st.markdown('<div class="va-portrait">{}</div>'.format(vera_img(330, "", "VERA, the JusticeAccess AI assistant")),
                        unsafe_allow_html=True)

    st.write("")
    feats = [
        ("chat", bi("Understand your rights", "আপনার অধিকার বুঝুন"),
         bi("Plain-language legal information for your situation.", "আপনার পরিস্থিতির জন্য সহজ ভাষায় আইনি তথ্য।")),
        ("evidence", bi("Organise your evidence", "প্রমাণ গুছিয়ে রাখুন"),
         bi("Checklists, chronologies and draft letters you control.", "চেকলিস্ট, সময়রেখা ও খসড়া চিঠি - আপনার নিয়ন্ত্রণে।")),
        ("authority", bi("Find the right authority", "সঠিক কর্তৃপক্ষ খুঁজুন"),
         bi("Official bodies, ombudsmen and legal aid, with verification status shown.", "সরকারি সংস্থা, ন্যায়পাল ও আইনি সহায়তা - যাচাই-অবস্থাসহ।")),
        ("review", bi("Access human support", "মানব সহায়তা নিন"),
         bi("Request review by verified reviewers and legal professionals.", "যাচাইকৃত পর্যালোচক ও আইন পেশাজীবীর পর্যালোচনা চান।")),
    ]
    for col, (ic, title, text) in zip(st.columns(4), feats):
        with col, st.container(border=True):
            st.markdown(ui.card_header(ic, title, text), unsafe_allow_html=True)

    st.markdown("## " + bi("From a problem to accountability", "সমস্যা থেকে জবাবদিহিতা"))
    journey = [bi("A problem", "একটি সমস্যা"), bi("Structured complaint", "কাঠামোবদ্ধ অভিযোগ"),
               bi("Verified evidence", "যাচাইকৃত প্রমাণ"), bi("The correct authority", "সঠিক কর্তৃপক্ষ"),
               bi("Human review", "মানব পর্যালোচনা"), bi("Appropriate action", "যথাযথ পদক্ষেপ"),
               bi("Follow-up and accountability", "ফলো-আপ ও জবাবদিহিতা")]
    st.markdown(ui.steps(journey, len(journey)), unsafe_allow_html=True)
    st.caption(bi("VERA supports justice. It does not replace independent investigation, professional legal advice, "
                  "regulators, courts or due process. Working across Bangladesh, the United Kingdom and the United States.",
                  "VERA ন্যায়বিচারে সহায়তা করে। এটি স্বাধীন তদন্ত, পেশাদার আইনি পরামর্শ, নিয়ন্ত্রক সংস্থা, আদালত বা "
                  "যথাযথ প্রক্রিয়ার বিকল্প নয়। বাংলাদেশ, যুক্তরাজ্য ও মার্কিন যুক্তরাষ্ট্রে কাজ করে।"))

    st.markdown("## " + bi("Justice services", "ন্যায়বিচার সেবা"))
    render_service_cards(4, "home_svc")

    c1, c2 = st.columns([1.3, 1], gap="large")
    with c1, st.container(border=True):
        st.markdown("### " + t("nav_review"))
        st.write(bi("VERA assists; people decide. Any case can be sent for review by verified human reviewers and "
                    "qualified legal professionals. Nobody is contacted automatically.",
                    "VERA সহায়তা করে; সিদ্ধান্ত নেয় মানুষ। যেকোনো কেস যাচাইকৃত মানব পর্যালোচক ও যোগ্য আইন পেশাজীবীর "
                    "পর্যালোচনায় পাঠানো যায়। কাউকে স্বয়ংক্রিয়ভাবে যোগাযোগ করা হয় না।"))
        st.button(bi("Learn about human review", "মানব পর্যালোচনা সম্পর্কে জানুন"), key="home_review",
                  on_click=go_to, args=("review",))
    with c2:
        st.error(bi("**If you are in immediate danger**, contact your local emergency services now. "
                    "Emergency guidance from VERA is always free.",
                    "**আপনি তাৎক্ষণিক বিপদে থাকলে** এখনই স্থানীয় জরুরি সেবায় যোগাযোগ করুন। VERA-র জরুরি নির্দেশনা সবসময় বিনামূল্যে।"))
        st.markdown('<div class="va-notice">{}<br/>{}</div>'.format(t("not_advice"), bi(
            "Currently configured for Bangladesh, the United Kingdom and the United States; other countries receive general information only. "
            "Local MVP in demo mode: do not enter real personal information.",
            "বর্তমানে বাংলাদেশ, যুক্তরাজ্য ও মার্কিন যুক্তরাষ্ট্রের জন্য প্রস্তুত; অন্য দেশে শুধু সাধারণ তথ্য। ডেমো মোড: প্রকৃত ব্যক্তিগত তথ্য দেবেন না।")),
            unsafe_allow_html=True)


# ------------------------------------------------------------------------ chat
def _pathways_fn(db: Database):
    return lambda country, dept, types: source_manager.get_pathways(db, country, dept, types)


def _chat_send(db: Database, text: str) -> None:
    """Callback for quick-reply buttons."""
    vera_chat.handle(st.session_state["chat"], text, L(), _pathways_fn(db), st.session_state.get("country"),
                     authorities_fn=_authorities_fn(db))


def _chat_lang_changed() -> None:
    st.session_state["lang"] = st.session_state["chat_lang_widget"]


def _save_chat_case(db: Database, consent: bool, research: bool) -> None:
    ss = st.session_state
    state: vera_chat.ChatState = ss["chat"]
    a = state.assessment
    if not a:
        return
    sources = [{"title": s["title"], "url": s["url"], "verification_status": s["verification_status"]}
               for s in a["pathways"]["sources"]]
    ref = db.create_case(owner(), consent=consent, country=state.country or "OTHER", department=a["department"],
                         language=L(), description=state.description, urgency=a["urgency"], assessment=a,
                         evidence={"held": [], "missing": a["missing_documents"],
                                   "attachments_noted": state.attachments},
                         sources=sources, referral_status=a["suggested_referral_status"], research_consent=research)
    ss["chat_ref"] = ref
    state.messages.append({"role": "vera", "kind": "text", "data": {}, "text": bi(
        "Your case is saved with reference **{}**. You can view it in My Cases.",
        "আপনার কেস **{}** রেফারেন্সে সংরক্ষিত হয়েছে। আমার কেস-এ দেখতে পারবেন।").format(ref)})


def _request_review_from_chat(db: Database) -> None:
    ss = st.session_state
    db.update_case(owner(), ss["chat_ref"], review_status="requested")
    ss["chat"].messages.append({"role": "vera", "kind": "text", "data": {}, "text": bi(
        "Your request for human review is recorded. An administrator assigns verified reviewers; nobody is contacted "
        "automatically. You can follow progress in the Human Review Network.",
        "মানব পর্যালোচনার অনুরোধ রেকর্ড হয়েছে। একজন প্রশাসক যাচাইকৃত পর্যালোচক নিযুক্ত করেন; কাউকে স্বয়ংক্রিয়ভাবে "
        "যোগাযোগ করা হয় না। মানব পর্যালোচনা নেটওয়ার্কে অগ্রগতি দেখুন।")})


def page_chat(db: Database) -> None:
    ss = st.session_state
    if ss.get("chat") is None:
        ss["chat"] = vera_chat.start(L())
    state: vera_chat.ChatState = ss["chat"]

    # Input is read first so the reply is rendered in this same run (the box stays pinned at the bottom).
    placeholder = bi("Message VERA...", "VERA-কে লিখুন...")
    if config.CHAT_ATTACHMENTS:
        value = st.chat_input(placeholder, accept_file="multiple", max_chars=legal_router.MAX_INPUT_CHARS,
                              file_type=["pdf", "png", "jpg", "jpeg", "txt", "docx"])
    else:
        value = st.chat_input(placeholder, max_chars=legal_router.MAX_INPUT_CHARS)
    if value:
        text = value if isinstance(value, str) else (value.text or "")
        files = [] if isinstance(value, str) else [
            "{} ({} KB)".format(f.name, max(1, f.size // 1024)) for f in (value.files or [])]
        vera_chat.handle(state, text, L(), _pathways_fn(db), ss.get("country"), files, _authorities_fn(db))

    ref = ss.get("chat_ref")
    ref_html = ui.pill(bi("Case ref: ", "কেস রেফ: ") + ref, "ok") if ref else ui.pill(bi("Case not saved", "কেস সংরক্ষিত নয়"))
    head, lang_col = st.columns([4, 1.2], vertical_alignment="center")
    with head:
        st.markdown(
            '<div class="va-chat-head">{img}<div><div class="va-name">VERA</div><div class="va-status">{status}</div></div>'
            '<div style="margin-left:auto">{ref}</div></div>'.format(
                img=vera_img(58, "va-avatar"), ref=ref_html,
                status=bi("AI-assisted legal information · runs on VERA's rule-based engine (no external AI service)",
                          "এআই-সহায়িত আইনি তথ্য · VERA-র নিয়মভিত্তিক ইঞ্জিনে চলে (কোনো বাহ্যিক এআই সেবা নয়)")),
            unsafe_allow_html=True)
    with lang_col:
        ss["chat_lang_widget"] = L()
        st.radio(bi("Language", "ভাষা"), ["en", "bn"], key="chat_lang_widget", horizontal=True,
                 format_func=lambda x: "English" if x == "en" else "বাংলা", on_change=_chat_lang_changed)
    st.markdown('<div class="va-notice" style="margin-top:10px">🔒 {}</div>'.format(bi(
        "Privacy: your conversation stays in this browser session. Nothing is saved unless you choose to save the case, "
        "and attachments are never stored. Don't include names, phone numbers or ID numbers. VERA gives general "
        "information, not legal advice.",
        "গোপনীয়তা: আপনার কথোপকথন এই ব্রাউজার সেশনেই থাকে। আপনি কেস সংরক্ষণ না করলে কিছুই সংরক্ষিত হয় না, এবং "
        "সংযুক্তি কখনও সংরক্ষণ করা হয় না। নাম, ফোন নম্বর বা পরিচয়পত্র নম্বর দেবেন না। VERA সাধারণ তথ্য দেয়, আইনি পরামর্শ নয়।")),
        unsafe_allow_html=True)

    for m in state.messages:
        if m["kind"] == "assessment":
            st.markdown(ui.chat_bubble("vera", vera_chat.assessment_digest(m["data"], L())), unsafe_allow_html=True)
            with st.expander(bi("Official pathways and sources", "সরকারি পথ ও সূত্র")):
                st.caption(m["data"]["pathways"]["message"])
                render_sources(m["data"]["pathways"]["sources"])
            continue
        tone = ""
        if m["kind"] == "urgent":
            tone = "urgent" if m["data"].get("level") == "emergency" else "high"
        meta = ""
        if m["role"] == "user" and m["data"].get("attachments"):
            meta = "📎 " + ", ".join(m["data"]["attachments"])
        st.markdown(ui.chat_bubble(m["role"], m["text"], tone, meta), unsafe_allow_html=True)

    # Quick replies (they send exactly what the user could type).
    if state.stage == vera_chat.STAGE_COUNTRY:
        cols = st.columns(4)
        for col, code in zip(cols, ["BD", "UK", "US", "OTHER"]):
            col.button(config.country_name(code, L()), key="qr_" + code, use_container_width=True,
                       on_click=_chat_send, args=(db, config.country_name(code, L())))
    elif state.stage == vera_chat.STAGE_FOLLOWUP:
        c1, c2, _ = st.columns([1, 1.4, 3])
        c1.button(bi("Skip", "এড়িয়ে যান"), key="qr_skip", on_click=_chat_send, args=(db, bi("skip", "এড়িয়ে যান")))
        c2.button(bi("Skip remaining questions", "বাকি প্রশ্ন বাদ দিন"), key="qr_skip_all",
                  on_click=_chat_send, args=(db, bi("skip all", "সব বাদ")))

    if state.stage == vera_chat.STAGE_READY and state.assessment:
        with st.container(border=True):
            if not ss.get("chat_ref"):
                consent = st.checkbox(t("consent"), key="chat_consent")
                research = st.checkbox(t("research_consent"), key="chat_research")
                st.button(t("save_case"), type="primary", disabled=not consent, key="chat_save",
                          on_click=_save_chat_case, args=(db, consent, research))
            else:
                case = db.get_case(owner(), ss["chat_ref"])
                if case["review_status"] == "not_requested":
                    st.button(bi("Request human review", "মানব পর্যালোচনার অনুরোধ"), type="primary", key="chat_review",
                              on_click=_request_review_from_chat, args=(db,))
                else:
                    st.markdown(ui.pill(bi("Human review: ", "মানব পর্যালোচনা: ") + case["review_status"], "ok"),
                                unsafe_allow_html=True)
            st.button(bi("Start a new conversation", "নতুন কথোপকথন শুরু করুন"), key="chat_new", on_click=start_chat_with)


# -------------------------------------------------------------------- services
def page_services() -> None:
    st.title(t("nav_services"))
    st.write(bi("Seven specialist services. Choose one to start a conversation with VERA about it.",
                "সাতটি বিশেষায়িত সেবা। যেকোনো একটি বেছে নিয়ে সে বিষয়ে VERA-র সাথে কথা শুরু করুন।"))
    render_service_cards(4, "svc")
    st.markdown("### " + bi("About each service", "প্রতিটি সেবা সম্পর্কে"))
    for d in DEPARTMENTS.values():
        with st.expander(d.name(L())):
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("**" + bi("Topics", "বিষয়সমূহ") + "**")
                for tp in d.topics:
                    st.write("- " + (tp[1] if L() == "bn" else tp[0]))
                st.markdown("**" + bi("Questions VERA asks", "VERA যে প্রশ্ন করে") + "**")
                for q in d.questions:
                    st.write("- " + q.text(L()))
            with c2:
                st.markdown("**" + t("general_info") + "**")
                for p in d.guidance["general_information"]:
                    st.write("- " + (p[1] if L() == "bn" else p[0]))
                st.markdown("**" + bi("Evidence checklist", "প্রমাণের চেকলিস্ট") + "**")
                for e in d.evidence:
                    st.write("- ☐ " + e.text(L()))
            if d.professional_review_always:
                st.caption(bi("Professional review is usually recommended for this service.",
                              "এই সেবায় সাধারণত পেশাদার পর্যালোচনা সুপারিশ করা হয়।"))


# ---------------------------------------------------------------- human review
REVIEW_STEPS = {
    "en": ["Review requested", "Reviewer assigned", "In review", "Reviewed"],
    "bn": ["অনুরোধ করা হয়েছে", "পর্যালোচক নিযুক্ত", "পর্যালোচনা চলছে", "পর্যালোচিত"],
}
REFERRAL_STEPS = {
    "en": ["Referral suggested", "Requested by you", "Referred"],
    "bn": ["রেফারেল সুপারিশকৃত", "আপনার অনুরোধ", "রেফার করা হয়েছে"],
}


def review_step_index(review_status: str, reviewer_id: Optional[int]) -> int:
    if review_status == "requested":
        return 1 if reviewer_id else 0
    if review_status == "in_review":
        return 2
    if review_status == "reviewed":
        return 4  # all done
    return -1


def page_review(db: Database) -> None:
    st.title(t("nav_review"))
    with st.container(border=True):
        c1, c2 = st.columns([1, 6], vertical_alignment="center")
        c1.markdown(vera_img(84, "va-avatar"), unsafe_allow_html=True)
        c2.markdown(bi(
            "**VERA works alongside people.** VERA organises information and signposts official routes; verified human "
            "reviewers and qualified legal professionals review cases and make professional judgements. Requests are "
            "recorded only - nobody is contacted automatically, and no fee is charged in this MVP.",
            "**VERA মানুষের পাশাপাশি কাজ করে।** VERA তথ্য গুছিয়ে দেয় ও সরকারি পথ দেখায়; যাচাইকৃত মানব পর্যালোচক ও "
            "যোগ্য আইন পেশাজীবীরা কেস পর্যালোচনা করে পেশাগত সিদ্ধান্ত দেন। অনুরোধ শুধু রেকর্ড হয় - কাউকে স্বয়ংক্রিয়ভাবে "
            "যোগাযোগ করা হয় না, এবং এই MVP-তে কোনো ফি নেওয়া হয় না।"))

    n = db.verified_reviewer_count()
    a, b = st.columns(2, gap="large")
    with a, st.container(border=True):
        st.markdown("#### " + bi("Network status", "নেটওয়ার্কের অবস্থা"))
        st.metric(bi("Verified professionals in the network", "নেটওয়ার্কে যাচাইকৃত পেশাজীবী"), n)
        if n == 0:
            st.caption(bi("No verified reviewers have been added yet. Review requests are recorded and can be assigned "
                          "once a verified professional joins.",
                          "এখনও কোনো যাচাইকৃত পর্যালোচক যুক্ত হননি। অনুরোধ রেকর্ড থাকবে এবং যাচাইকৃত পেশাজীবী যুক্ত হলে নিযুক্ত করা যাবে।"))
    with b, st.container(border=True):
        st.markdown("#### " + bi("Professional qualification verification", "পেশাগত যোগ্যতা যাচাই"))
        st.write(bi(
            "A professional appears in the network only after a reviewer has checked their identity and regulatory "
            "status with the relevant regulator. **Professional roles cannot be self-selected**: access is granted by a "
            "code issued after verification.",
            "নিয়ন্ত্রক সংস্থার মাধ্যমে পরিচয় ও নিবন্ধন যাচাইয়ের পরেই একজন পেশাজীবী নেটওয়ার্কে যুক্ত হন। "
            "**পেশাদার ভূমিকা নিজে বেছে নেওয়া যায় না**: যাচাইয়ের পর দেওয়া কোড দিয়েই প্রবেশ করা যায়।"))

    st.markdown("### " + bi("Your cases", "আপনার কেস"))
    cases = db.list_cases(owner())
    if not cases:
        st.info(bi("You have no saved cases yet. Talk to VERA or submit a case, then save it to request a review.",
                   "এখনও কোনো সংরক্ষিত কেস নেই। VERA-র সাথে কথা বলুন বা কেস জমা দিন, তারপর সংরক্ষণ করে পর্যালোচনার অনুরোধ করুন।"))
        st.button(bi("Talk to VERA", "VERA-র সাথে কথা বলুন"), type="primary", on_click=start_chat_with, key="rv_chat")
        return
    lang = "bn" if L() == "bn" else "en"
    for c in cases:
        with st.container(border=True):
            top, btn = st.columns([4, 1.3], vertical_alignment="center")
            top.markdown("**{}** · {} · {}".format(c["case_ref"], get_department(c["department"]).name(L()),
                                                 config.country_name(c["country"], L())))
            if c["review_status"] == "not_requested":
                if btn.button(bi("Request human review", "মানব পর্যালোচনার অনুরোধ"), key="rq_" + c["case_ref"], type="primary"):
                    db.update_case(owner(), c["case_ref"], review_status="requested")
                    st.rerun()
                st.caption(bi("Human review not requested.", "মানব পর্যালোচনার অনুরোধ করা হয়নি।"))
            else:
                st.markdown("**" + bi("Case review status", "কেস পর্যালোচনার অবস্থা") + "**")
                st.markdown(ui.steps(REVIEW_STEPS[lang], review_step_index(c["review_status"], c.get("reviewer_id"))),
                            unsafe_allow_html=True)
            ref_idx = {"none": -1, "suggested": 0, "user_requested": 1, "referred": 3}.get(c["referral_status"], -1)
            st.markdown("**" + bi("Referral progress", "রেফারেলের অগ্রগতি") + "**")
            st.markdown(ui.steps(REFERRAL_STEPS[lang], ref_idx), unsafe_allow_html=True)
            info = access.reviewer_public_info(db, c.get("reviewer_id"))
            if info:
                st.markdown("**{}**: {} · {} {}".format(
                    bi("Reviewer", "পর্যালোচক"), info["name"], info["professional_status"],
                    ui.pill(bi("Verified ", "যাচাইকৃত ") + info["last_verified"], "ok")), unsafe_allow_html=True)
                if info["regulator_reference"]:
                    st.caption(bi("Regulator reference: ", "নিয়ন্ত্রক রেফারেন্স: ") + info["regulator_reference"])
            elif c["review_status"] != "not_requested":
                st.caption(bi("No reviewer assigned yet.", "এখনও কোনো পর্যালোচক নিযুক্ত হয়নি।"))
            if c.get("review_note") and info:
                st.info(bi("Note from your reviewer: ", "পর্যালোচকের মন্তব্য: ") + c["review_note"])


def render_reviewer_queue(db: Database, provider_id: int) -> None:
    st.markdown("### " + bi("Your review queue", "আপনার পর্যালোচনা তালিকা"))
    st.caption("Only cases an administrator has assigned to you are shown. Treat all details as confidential.")
    cases = db.reviewer_cases(provider_id)
    if not cases:
        st.info("No cases are assigned to you.")
    for c in cases:
        with st.expander("{} · {} · urgency {} · {}".format(c["case_ref"], get_department(c["department"]).name_en,
                                                          c["urgency"], c["review_status"])):
            st.write(c["description"])
            with st.form("rv_" + c["case_ref"]):
                status = st.selectbox("Review status", ["in_review", "reviewed"],
                                      index=1 if c["review_status"] == "reviewed" else 0)
                referral = st.selectbox("Referral status", ["(unchanged)", "suggested", "referred"])
                note = st.text_area("Note to the case owner (general, no advice they could mistake for a final determination)",
                                    value=c.get("review_note") or "")
                if st.form_submit_button("Save review update"):
                    db.reviewer_update(provider_id, c["case_ref"], status,
                                       None if referral == "(unchanged)" else referral, note)
                    st.success("Updated.")
            render_submission_tracking_form(db, provider_id, c)
    st.divider()


def render_sign_in(db: Database) -> None:
    ss = st.session_state
    st.markdown("### " + bi("Access", "প্রবেশাধিকার"))
    if ss["role"] != "public":
        st.success(bi("Signed in as: ", "প্রবেশ: ") + ss["role"])
        if st.button(bi("Sign out", "প্রস্থান")):
            ss["role"], ss["provider_id"] = "public", None
            st.rerun()
        return
    st.caption(bi("Professional roles cannot be self-selected. Access codes are issued only after a professional's "
                  "identity and regulatory status have been verified.",
                  "পেশাদার ভূমিকা নিজে বেছে নেওয়া যায় না। পরিচয় ও নিবন্ধন যাচাইয়ের পরেই অ্যাক্সেস কোড দেওয়া হয়।"))
    with st.expander(bi("Verified professional sign-in", "যাচাইকৃত পেশাজীবীর প্রবেশ")):
        code = st.text_input(bi("Access code", "অ্যাক্সেস কোড"), type="password", key="pro_code")
        if st.button(bi("Sign in", "প্রবেশ"), key="pro_sign_in"):
            prov = access.professional_sign_in(db, code)
            if prov:
                ss["role"], ss["provider_id"] = "professional", prov["id"]
                st.rerun()
            st.error(bi("Code not recognised, or the professional record is not verified.",
                        "কোড চেনা যায়নি, অথবা পেশাজীবীর রেকর্ড যাচাইকৃত নয়।"))
    with st.expander(bi("Administrator sign-in", "প্রশাসকের প্রবেশ")):
        if not access.admin_configured():
            st.caption("Administrator access is disabled. Set VERA_ADMIN_CODE (12+ characters) in the environment "
                       "or .env file and restart to enable it.")
        else:
            acode = st.text_input("Administrator code", type="password", key="admin_code")
            if st.button("Sign in as administrator", key="admin_sign_in"):
                if access.verify_admin_code(acode):
                    ss["role"], ss["provider_id"] = "admin", None
                    st.rerun()
                st.error("Code not recognised.")


def admin_access_and_review(db: Database) -> None:
    st.markdown("### Professional access codes")
    verified = db.list_providers(live_only=True)
    if not verified:
        st.caption("No verified professionals yet. Add and verify a provider record first.")
    else:
        pid = st.selectbox("Verified professional", [p["id"] for p in verified],
                           format_func=lambda i: next(p["name"] for p in verified if p["id"] == i), key="code_pid")
        c1, c2 = st.columns(2)
        if c1.button("Issue new access code"):
            code = access.issue_professional_code(db, pid)
            st.warning("Copy this code now and give it to the professional securely. It will not be shown again.")
            st.code(code, language=None)
        if c2.button("Revoke access code"):
            access.revoke_professional_code(db, pid)
            st.success("Access revoked.")
    st.markdown("### Review queue")
    queue = db.review_queue()
    if not queue:
        st.caption("No review requests.")
        return
    st.dataframe(pd.DataFrame(queue), hide_index=True)
    if verified:
        with st.form("assign_form"):
            ref = st.selectbox("Case", [q["case_ref"] for q in queue])
            rid = st.selectbox("Assign to verified reviewer", [p["id"] for p in verified],
                               format_func=lambda i: next(p["name"] for p in verified if p["id"] == i))
            if st.form_submit_button("Assign reviewer"):
                try:
                    db.assign_reviewer(ref, rid)
                    st.success("Reviewer assigned.")
                except (ValueError, NotFoundError) as e:
                    st.warning(str(e))


def page_ask(db: Database) -> None:
    ss = st.session_state
    st.title(t("nav_ask"))
    st.caption(t("not_advice"))
    country = ss.get("country")
    if not config.is_valid_country(country):
        st.info(legal_router.country_prompt(L()))
    else:
        juris = config.COUNTRIES[country]["jurisdictions"]
        ss["jurisdiction"] = st.selectbox(t("jurisdiction"), juris, key="ask_juris")  # type: ignore[arg-type]

    with st.form("ask_form"):
        text = st.text_area(t("describe"), value=ss["ask_text"], height=150, help=t("describe_help"),
                            max_chars=legal_router.MAX_INPUT_CHARS)
        submitted = st.form_submit_button(t("analyse"), type="primary")
    if submitted:
        if not text.strip():
            st.warning(bi("Please describe your situation.", "অনুগ্রহ করে আপনার পরিস্থিতি লিখুন।"))
            return
        ss["ask_text"] = text.strip()
        ss["ask_dept"] = None
        ss["assessment"] = None
        ss["last_ref"] = None

    if not ss["ask_text"]:
        return

    result = legal_router.route(ss["ask_text"], country, L(), ss["ask_dept"])
    # 1. Urgent safety guidance first - never delayed.
    urgent_box(result.urgent_guidance)

    # 2. Department
    st.markdown("### " + t("detected_dept"))
    dept_key = dept_selectbox(t("change_dept"), "dept_select", result.department)
    if dept_key != result.department:
        ss["ask_dept"] = dept_key
        ss["assessment"] = None
        st.rerun()
    dept = get_department(dept_key)
    st.write(dept.summary(L()))
    if result.matched.get(dept_key):
        st.caption(bi("Matched terms: ", "মিলে যাওয়া শব্দ: ") + ", ".join(result.matched[dept_key]))
    elif not result.confident:
        st.caption(bi("VERA could not identify the area clearly. Please check the department.",
                      "VERA বিষয়টি স্পষ্টভাবে শনাক্ত করতে পারেনি। অনুগ্রহ করে বিভাগটি যাচাই করুন।"))

    if not config.is_valid_country(country):
        st.warning(bi("Select the country in the sidebar to continue with the assessment.",
                      "মূল্যায়ন চালিয়ে যেতে সাইডবারে দেশ নির্বাচন করুন।"))
        return

    # 3. Follow-up questions + evidence
    with st.form("followup_form"):
        st.markdown("### " + t("followup"))
        answers = {q.id: st.text_input(q.text(L()), key="q_{}_{}".format(dept.key, q.id)) for q in dept.questions}
        st.markdown("**" + t("have_docs") + "**")
        held = [e.id for e in dept.evidence if st.checkbox(e.text(L()), key="ev_{}_{}".format(dept.key, e.id))]
        gen = st.form_submit_button(t("generate"), type="primary")
    if gen:
        types = dept.referral_source_types + ["directory", "advice_service", "support_service"]
        pathways = source_manager.get_pathways(db, country, dept.key, types)
        ss["assessment"] = case_assessment.build_assessment(ss["ask_text"], dept.key, country, L(),
                                                            answers, held, pathways)
        ss["last_ref"] = None

    a = ss.get("assessment")
    if a and a["department"] == dept.key:
        render_assessment(a)
        render_save(db, a)
        render_documents(a, ss.get("last_ref") or "")


def render_assessment(a: Dict[str, Any]) -> None:
    st.divider()
    st.markdown("## " + t("assessment"))
    st.caption(a["disclaimer"])
    urgent_box(a.get("urgent_guidance") or {})
    with st.expander(t("summary"), expanded=True):
        st.write("**{}**: {} · **{}**: {} · **Urgency**: {}".format(
            bi("Department", "বিভাগ"), a["department_name"], bi("Country", "দেশ"), a["country_name"], a["urgency"]))
        st.write(a["summary"]["description"])
        for qa in a["summary"]["answers"]:
            st.write("- *{}* {}".format(qa["question"], qa["answer"]))
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### " + t("general_info"))
        for p in a["general_information"]:
            st.write("- " + p)
        st.markdown("#### " + t("steps"))
        for p in a["practical_steps"]:
            st.write("- " + p)
    with c2:
        st.markdown("#### " + t("missing_docs"))
        if a["missing_documents"]:
            for m in a["missing_documents"]:
                st.write("- ☐ " + m)
        else:
            st.write(bi("You indicated you have all listed documents.", "আপনি জানিয়েছেন তালিকার সব নথি আপনার কাছে আছে।"))
        st.markdown("#### " + t("pro_review"))
        pr = a["professional_review"]
        (st.warning if pr["recommended"] else st.info)(
            (bi("Professional review recommended. ", "পেশাদার পর্যালোচনা সুপারিশ করা হচ্ছে। ") if pr["recommended"] else "")
            + " ".join(pr["reasons"]))
    st.markdown("#### " + t("pathways"))
    st.caption(a["pathways"]["message"])
    render_sources(a["pathways"]["sources"])
    st.markdown("#### " + t("limits"))
    for p in a["limits"]:
        st.caption("- " + p)


def render_save(db: Database, a: Dict[str, Any]) -> None:
    ss = st.session_state
    st.divider()
    st.markdown("### " + t("save_case"))
    if ss.get("last_ref"):
        st.success("{} **{}**".format(t("saved"), ss["last_ref"]))
        return
    with st.form("save_form"):
        consent = st.checkbox(t("consent"))
        research = st.checkbox(t("research_consent"))
        save = st.form_submit_button(t("save_case"))
    if save:
        try:
            sources = [{"title": s["title"], "url": s["url"], "verification_status": s["verification_status"]}
                       for s in a["pathways"]["sources"]]
            evidence = {"held": [e["id"] for e in a["evidence"] if e["held"]], "missing": a["missing_documents"]}
            ref = db.create_case(owner(), consent=consent, country=a["country"],
                                 jurisdiction=ss.get("jurisdiction", ""), department=a["department"],
                                 language=L(), description=ss["ask_text"], urgency=a["urgency"],
                                 assessment=a, evidence=evidence, sources=sources,
                                 referral_status=a["suggested_referral_status"], research_consent=research)
            ss["last_ref"] = ref
            st.rerun()
        except ConsentRequiredError:
            st.warning(t("consent_needed"))
        except ValueError as e:
            st.warning(str(e))


def render_documents(a: Dict[str, Any], ref: str) -> None:
    st.markdown("### " + t("documents"))
    st.caption(docs.label(L()))
    tabs = st.tabs([bi("Case summary", "কেস সারসংক্ষেপ"), bi("Chronology", "সময়রেখা"),
                    bi("Evidence checklist", "প্রমাণের চেকলিস্ট"), bi("Complaint letter", "অভিযোগপত্র"),
                    bi("Questions for a lawyer", "আইনজীবীর জন্য প্রশ্ন")])
    with tabs[0]:
        _doc_out(docs.case_summary(a, ref, L()), "case_summary")
    with tabs[1]:
        raw = st.text_area(bi("One event per line: YYYY-MM-DD | what happened", "প্রতি লাইনে একটি ঘটনা: YYYY-MM-DD | কী ঘটেছিল"),
                           key="chrono_raw")
        _doc_out(docs.chronology(docs.parse_events(raw), L()), "chronology")
    with tabs[2]:
        _doc_out(docs.evidence_checklist(a, L()), "evidence_checklist")
    with tabs[3]:
        rec = st.text_input(bi("Recipient organisation (optional)", "প্রাপক প্রতিষ্ঠান (ঐচ্ছিক)"), key="letter_rec")
        _doc_out(docs.complaint_letter(a, rec, L()), "complaint_letter")
    with tabs[4]:
        _doc_out(docs.questions_for_lawyer(a, L()), "questions_for_lawyer")


def _doc_out(text: str, name: str) -> None:
    st.code(text, language=None)
    st.download_button(bi("Download draft (.txt)", "খসড়া ডাউনলোড (.txt)"), text.encode("utf-8"),
                       file_name="VERA_DRAFT_{}.txt".format(name), mime="text/plain; charset=utf-8", key="dl_" + name)


def _authorities_fn(db: Database):
    return lambda country, dept, text: authority_directory.competent_authorities(db, country, dept, text)


def render_authority_profile(a: Dict[str, Any]) -> None:
    verified = a["verification_status"] == "verified"
    with st.container(border=True):
        st.markdown("**{}** {}".format(a["name"], ui.pill(
            bi("Verified ", "যাচাইকৃত ") + (a.get("verified_on") or "") if verified else bi("Not yet verified", "যাচাই হয়নি"),
            "ok" if verified else "warn")), unsafe_allow_html=True)
        st.caption("{} · {} · {}".format(authority_directory.type_label(a["authority_type"], L()),
                                         config.country_name(a["country"], L()), a.get("jurisdiction") or ""))
        if a.get("scope_note"):
            st.caption(a["scope_note"])
        missing = bi("Not yet recorded from a verified source", "যাচাইকৃত সূত্র থেকে এখনও রেকর্ড হয়নি")
        rows = [
            (bi("Official institution name", "প্রতিষ্ঠানের সরকারি নাম"), a["name"]),
            (bi("Country and jurisdiction", "দেশ ও এখতিয়ার"), "{} - {}".format(config.country_name(a["country"], L()),
                                                                              a.get("jurisdiction") or "")),
            (bi("Sector", "খাত"), ", ".join(get_department(s).name(L()) for s in a["sectors"])),
            (bi("Legal powers and mandate", "আইনি ক্ষমতা ও ম্যান্ডেট"), a.get("mandate") or missing),
            (bi("Complaints accepted", "গৃহীত অভিযোগের ধরন"), a.get("complaint_types") or missing),
            (bi("Official complaint procedure", "সরকারি অভিযোগ প্রক্রিয়া"), a.get("complaint_procedure") or missing),
            (bi("Official contact", "সরকারি যোগাযোগ"), a.get("contact") or missing),
            (bi("Enforcement / disciplinary powers", "প্রয়োগ / শৃঙ্খলামূলক ক্ষমতা"), a.get("enforcement_powers") or missing),
            (bi("Source and date of verification", "যাচাইয়ের সূত্র ও তারিখ"),
             "{} ({}, {})".format(a["verification_source"], a.get("verified_on"), a.get("verified_by"))
             if verified else missing),
        ]
        st.markdown("\n".join("- **{}:** {}".format(k, v) for k, v in rows))
        st.markdown("[{}]({})".format(bi("Official website", "সরকারি ওয়েবসাইট"), a["official_url"]))


def page_authorities(db: Database) -> None:
    st.title(t("nav_authorities"))
    st.write(bi(
        "VERA looks for the institution that actually has legal powers to receive a complaint, investigate, regulate, "
        "enforce standards, award remedies or impose disciplinary sanctions. Independent regulators, commissions and "
        "ombudsmen are listed first.",
        "অভিযোগ গ্রহণ, তদন্ত, নিয়ন্ত্রণ, মান প্রয়োগ, প্রতিকার বা শৃঙ্খলামূলক ব্যবস্থা নেওয়ার আইনি ক্ষমতা যে প্রতিষ্ঠানের "
        "আছে, VERA সেটিই খোঁজে। স্বাধীন নিয়ন্ত্রক সংস্থা, কমিশন ও ন্যায়পাল আগে দেখানো হয়।"))
    st.info(bi(
        "High Commissions and Embassies are not regulators or enforcement authorities. VERA suggests them only for "
        "consular assistance, information or protection where their mandate allows - never just because a case "
        "concerns medicine, banking or human rights in another country.",
        "হাই কমিশন ও দূতাবাস নিয়ন্ত্রক বা প্রয়োগকারী কর্তৃপক্ষ নয়। VERA এগুলো শুধু কনস্যুলার সহায়তা, তথ্য বা সুরক্ষার "
        "জন্য প্রস্তাব করে, যেখানে তাদের ম্যান্ডেট অনুমতি দেয় - অন্য দেশের চিকিৎসা, ব্যাংকিং বা মানবাধিকার বিষয় বলেই নয়।"))
    st.warning(bi(
        "Profiles start unverified. Powers, procedures and contacts are only shown once a reviewer has recorded them "
        "from the official source, with the source and date. VERA never invents them.",
        "প্রোফাইলগুলো শুরুতে যাচাইহীন। একজন পর্যালোচক সরকারি সূত্র থেকে সূত্র ও তারিখসহ রেকর্ড করার পরেই ক্ষমতা, "
        "প্রক্রিয়া ও যোগাযোগ দেখানো হয়। VERA কখনও এগুলো বানায় না।"))
    c1, c2, c3 = st.columns(3)
    countries = ["BD", "UK", "US"]
    default_c = st.session_state.get("country") if st.session_state.get("country") in countries else "UK"
    country = c1.selectbox(bi("Country", "দেশ"), countries, index=countries.index(default_c),
                           format_func=lambda c: config.country_name(c, "en") + " / " + config.country_name(c, "bn"),
                           key="dir_country")
    with c2:
        sector = dept_selectbox(bi("Sector", "খাত"), "dir_sector")
    show_consular = c3.checkbox(bi("Include consular (embassy / high commission)", "কনস্যুলার অন্তর্ভুক্ত করুন"),
                                key="dir_consular")
    result = authority_directory.competent_authorities(db, country, sector, "embassy" if show_consular else "")
    st.caption(result["message"])
    for a in result["authorities"]:
        render_authority_profile(a)
    for a in result["consular"]:
        render_authority_profile(a)
    if config.has_permission(st.session_state["role"], "manage_sources"):
        admin_verify_authority(db, country)


def admin_verify_authority(db: Database, country: str) -> None:
    st.markdown("### Admin: record a verified authority profile")
    st.caption("Only enter details you have read on the institution's official website today. Mandate and "
               "complaint procedure are required; the source URL and your name are recorded.")
    rows = authority_directory.list_authorities(db, country)
    with st.form("auth_verify"):
        aid = st.selectbox("Institution", [r["id"] for r in rows],
                           format_func=lambda i: next(r["name"] for r in rows if r["id"] == i))
        fields = {k: st.text_area(k.replace("_", " ").capitalize()) for k in authority_directory.PROFILE_FIELDS}
        src = st.text_input("Official source URL")
        who = st.text_input("Reviewer name / initials")
        checked = st.checkbox("I have checked these details on the official website today")
        if st.form_submit_button("Save verified profile"):
            if not checked:
                st.warning("Profiles can only be verified after the details have actually been checked.")
            else:
                try:
                    authority_directory.verify_profile(db, aid, fields, src, who)
                    st.success("Profile verified.")
                except ValueError as e:
                    st.warning(str(e))


def render_complaint_section(db: Database, c: Dict[str, Any]) -> None:
    """Structured complaint, evidence index, competent authority, sharing approval and tracking."""
    ref = c["case_ref"]
    st.markdown("#### " + bi("Complaint and referral", "অভিযোগ ও রেফারেল"))
    result = authority_directory.competent_authorities(db, c["country"], c["department"], c["description"])
    options = result["authorities"] + result["consular"]
    track = complaint_workflow.tracking(db, owner(), ref)
    if not options:
        st.caption(result["message"])
        authority = None
    else:
        ids = [a["id"] for a in options]
        current = track["authority_id"] if track["authority_id"] in ids else ids[0]
        chosen = st.selectbox(bi("Competent authority", "উপযুক্ত কর্তৃপক্ষ"), ids, index=ids.index(current),
                              key="auth_" + ref,
                              format_func=lambda i: next("{} ({})".format(
                                  a["name"], authority_directory.type_label(a["authority_type"], "en"))
                                  for a in options if a["id"] == i))
        authority = next(a for a in options if a["id"] == chosen)
        if authority["authority_type"] == "consular":
            st.warning(bi("A High Commission / Embassy gives consular help only. It is not a regulator.",
                          "হাই কমিশন / দূতাবাস শুধু কনস্যুলার সহায়তা দেয়। এটি নিয়ন্ত্রক সংস্থা নয়।"))
        if chosen != track["authority_id"] and st.button(bi("Use this authority", "এই কর্তৃপক্ষ নির্বাচন করুন"),
                                                         key="useauth_" + ref):
            complaint_workflow.owner_select_authority(db, owner(), ref, chosen)
            st.rerun()
    st.markdown("**" + bi("Possible issues (allegations, not findings)", "সম্ভাব্য বিষয় (অভিযোগ, সিদ্ধান্ত নয়)") + "**")
    for i in complaint_workflow.possible_issues(c["department"], c["description"], L()):
        st.write("- " + i)
    st.caption(complaint_workflow.DUE_PROCESS_NOTE["bn" if L() == "bn" else "en"])
    raw = st.text_area(bi("Chronology (one per line: YYYY-MM-DD | what happened)",
                          "সময়রেখা (প্রতি লাইনে: YYYY-MM-DD | কী ঘটেছিল)"), key="chron_" + ref)
    complaint = complaint_workflow.structured_complaint(c, authority, docs.parse_events(raw), L())
    with st.expander(bi("Structured complaint and evidence index (draft)", "কাঠামোবদ্ধ অভিযোগ ও প্রমাণ সূচি (খসড়া)")):
        st.code(complaint, language=None)
    st.download_button(bi("Download complaint draft", "অভিযোগের খসড়া ডাউনলোড"), complaint.encode("utf-8"),
                       file_name="VERA_DRAFT_complaint_{}.txt".format(ref), key="dlcomp_" + ref)

    st.markdown("**" + bi("Sharing approval", "শেয়ারের অনুমতি") + "**")
    approved = bool(track["share_approved_at"])
    locked = track["submission_status"] == "submitted" or track["submission_status"] in complaint_workflow.CONFIRMED_STEPS
    want = st.checkbox(bi("I explicitly approve sharing my personal information and this complaint with the selected "
                          "authority, through an authorised channel, after human review.",
                          "মানব পর্যালোচনার পর অনুমোদিত মাধ্যমে নির্বাচিত কর্তৃপক্ষের সাথে আমার ব্যক্তিগত তথ্য ও এই "
                          "অভিযোগ শেয়ার করার স্পষ্ট অনুমতি দিচ্ছি।"),
                       value=approved, key="share_" + ref, disabled=locked)
    if want != approved and not locked:
        try:
            complaint_workflow.owner_approve_sharing(db, owner(), ref, want)
            st.rerun()
        except ValueError as e:
            st.warning(str(e))

    st.markdown("**" + bi("Submission tracking", "জমা ও অগ্রগতি") + "**")
    lang = "bn" if L() == "bn" else "en"
    labels = [bn if lang == "bn" else en for _, en, bn in complaint_workflow.SUBMISSION_STEPS]
    idx = complaint_workflow.STEP_KEYS.index(track["submission_status"]) if track["submission_status"] in complaint_workflow.STEP_KEYS else 0
    st.markdown(ui.steps(labels, idx), unsafe_allow_html=True)
    st.caption(bi("Nothing is sent automatically. Receipt, investigation and responses are only shown once the "
                  "authority has confirmed them (for example with its own reference number).",
                  "কিছুই স্বয়ংক্রিয়ভাবে পাঠানো হয় না। কর্তৃপক্ষ নিশ্চিত করলেই (যেমন নিজস্ব রেফারেন্স নম্বর দিয়ে) প্রাপ্তি, "
                  "তদন্ত ও উত্তর দেখানো হয়।"))
    if track.get("authority_reference"):
        st.write(bi("Authority's reference: ", "কর্তৃপক্ষের রেফারেন্স: ") + track["authority_reference"])
    for ev in track["log"]:
        st.caption("{} · {} · {}{}".format(ev["at"][:16].replace("T", " "),
                                          complaint_workflow.status_label(ev["status"], L()), ev["by"],
                                          (" · " + ev["note"]) if ev.get("note") else ""))


def render_submission_tracking_form(db: Database, provider_id: int, c: Dict[str, Any]) -> None:
    st.markdown("**Submission tracking**")
    st.caption("Only record steps that have actually happened. Acknowledgement, investigation and responses need "
               "the authority's confirmation; acknowledgement needs its reference number.")
    with st.form("track_" + c["case_ref"]):
        status = st.selectbox("New status", [k for k in complaint_workflow.STEP_KEYS if k not in ("draft", "user_approved")],
                              format_func=complaint_workflow.status_label)
        conf = st.text_input("Confirmation received (e.g. acknowledgement letter dated ...)")
        aref = st.text_input("Authority's reference number")
        if st.form_submit_button("Record step"):
            try:
                complaint_workflow.reviewer_advance(db, provider_id, c["case_ref"], status, conf, aref)
                st.success("Recorded.")
            except (ValueError, NotFoundError) as e:
                st.warning(str(e))


def admin_pattern_reports(db: Database) -> None:
    st.markdown("### Possible systemic patterns (anonymised, for human review)")
    st.caption("Groups of independently reported, research-consented cases about the same country, sector and "
               "authority. Groups below the minimum size are suppressed; no descriptions or identifiers are shown. "
               "These are prompts for human review, not findings, and nothing is sent to any institution.")
    c1, c2 = st.columns(2)
    k = c1.number_input("Minimum independent reporters", min_value=2, max_value=50, value=3)
    demo = c2.checkbox("Include simulated demo data", value=config.PUBLIC_DEMO)
    groups = analytics.systemic_patterns(db, int(k), demo)
    if not groups:
        st.info("No group currently meets the threshold.")
    else:
        st.dataframe(pd.DataFrame(groups), hide_index=True)


def page_cases(db: Database) -> None:
    st.title(t("nav_cases"))
    st.caption(bi("Only cases saved in this private session are shown. Nothing is sent to lawyers or authorities automatically.",
                  "শুধু এই ব্যক্তিগত সেশনে সংরক্ষিত কেসগুলো দেখানো হয়। কোনো কিছু স্বয়ংক্রিয়ভাবে আইনজীবী বা কর্তৃপক্ষের কাছে পাঠানো হয় না।"))
    if st.button(bi("Add a fictional example case", "একটি কাল্পনিক উদাহরণ কেস যোগ করুন"), key="add_example"):
        analytics.create_example_case(db, owner(), len(db.list_cases(owner())), L())
        st.rerun()
    cases = db.list_cases(owner())
    if not cases:
        st.info(t("no_cases"))
        return
    for c in cases:
        dept = get_department(c["department"])
        title = "{} · {} · {} · {}".format(c["case_ref"], dept.name(L()), config.country_name(c["country"], L()),
                                          PROGRESS_LABELS.get(c["progress"], c["progress"]))
        with st.expander(title):
            if c["is_demo"]:
                st.caption("SIMULATED DEMO RECORD")
            st.write("**{}**: {} · **{}**: {} · **{}**: {}".format(
                bi("Urgency", "জরুরিতা"), c["urgency"], bi("Referral", "রেফারেল"), c["referral_status"],
                bi("Review", "পর্যালোচনা"), c["review_status"]))
            st.write(c["description"])
            st.caption(bi("Created ", "তৈরি ") + c["created_at"])
            if c["sources"]:
                st.markdown("**" + bi("Source references", "সূত্র") + "**")
                for s in c["sources"]:
                    st.write("- [{}]({}) - {}".format(s["title"], s["url"], source_manager.status_label(s["verification_status"], L())))
            if c["evidence"].get("missing"):
                st.markdown("**" + t("missing_docs") + "**")
                for m in c["evidence"]["missing"]:
                    st.write("- ☐ " + m)
            if c["assessment"]:
                st.download_button(bi("Download case summary draft", "কেস সারসংক্ষেপের খসড়া ডাউনলোড"),
                                   docs.case_summary(c["assessment"], c["case_ref"], L()).encode("utf-8"),
                                   file_name="VERA_DRAFT_{}.txt".format(c["case_ref"]), key="dlc_" + c["case_ref"])
            render_complaint_section(db, c)
            st.divider()
            with st.form("upd_" + c["case_ref"]):
                progress = st.selectbox(bi("Case progress", "কেসের অগ্রগতি"), list(PROGRESS_LABELS.keys()),
                                        index=list(PROGRESS_LABELS.keys()).index(c["progress"]),
                                        format_func=lambda k: PROGRESS_LABELS[k])
                want_review = st.checkbox(bi("Request human review (recorded only - no one is contacted automatically)",
                                             "মানব পর্যালোচনার অনুরোধ (শুধু রেকর্ড হবে - কাউকে স্বয়ংক্রিয়ভাবে জানানো হবে না)"),
                                          value=c["review_status"] != "not_requested")
                want_referral = st.checkbox(bi("I would like a professional referral (recorded only)",
                                               "আমি পেশাদার রেফারেল চাই (শুধু রেকর্ড হবে)"),
                                            value=c["referral_status"] in ("user_requested", "referred"))
                rating = st.slider(bi("How helpful was VERA? (1-5)", "VERA কতটা সহায়ক ছিল? (১-৫)"), 1, 5,
                                   int(c["feedback_rating"] or 3))
                fb = st.text_area(bi("Feedback (optional)", "মতামত (ঐচ্ছিক)"), value=c["feedback_text"] or "")
                corr = st.checkbox(bi("Something in the assessment is wrong - request a correction",
                                      "মূল্যায়নে ভুল আছে - সংশোধনের অনুরোধ"), value=bool(c["correction_requested"]))
                outcome = st.selectbox(bi("Outcome you have experienced (self-reported)", "আপনার অভিজ্ঞ ফলাফল (স্ব-প্রতিবেদিত)"),
                                       OUTCOMES, index=OUTCOMES.index(c["reported_outcome"]) if c["reported_outcome"] in OUTCOMES else 0)
                rc = st.checkbox(t("research_consent"), value=bool(c["research_consent"]))
                if st.form_submit_button(bi("Save updates", "আপডেট সংরক্ষণ")):
                    fields: Dict[str, Any] = dict(progress=progress, feedback_rating=rating, feedback_text=fb,
                                                  correction_requested=corr, reported_outcome=outcome or None,
                                                  research_consent=rc)
                    # Owners can only request or withdraw; reviewer-set statuses are left untouched.
                    if want_review and c["review_status"] == "not_requested":
                        fields["review_status"] = "requested"
                    elif not want_review and c["review_status"] == "requested":
                        fields["review_status"] = "not_requested"
                    if want_referral and c["referral_status"] in ("none", "suggested"):
                        fields["referral_status"] = "user_requested"
                    elif not want_referral and c["referral_status"] == "user_requested":
                        fields["referral_status"] = "suggested"
                    db.update_case(owner(), c["case_ref"], **fields)
                    st.success(bi("Updated.", "আপডেট হয়েছে।"))
                    st.rerun()
            confirm = st.checkbox(bi("Confirm permanent deletion of this case", "এই কেস স্থায়ীভাবে মুছে ফেলা নিশ্চিত করুন"),
                                  key="delc_" + c["case_ref"])
            if st.button(t("delete"), key="del_" + c["case_ref"], disabled=not confirm):
                db.delete_case(owner(), c["case_ref"])
                st.rerun()


def page_help(db: Database) -> None:
    st.title(t("nav_help"))
    country = require_country()
    if not country:
        return
    dept = dept_selectbox(bi("Legal area", "আইনি ক্ষেত্র"), "help_dept")
    st.markdown("### " + bi("Verified professional listings", "যাচাইকৃত পেশাদার তালিকা"))
    providers = referral_manager.live_providers(db, country)
    if not providers:
        st.info(t("no_verified_listing"))
    for p in providers:
        st.table(pd.DataFrame(referral_manager.public_view(p).items(), columns=["Field", "Value"]))
    st.markdown("### " + bi("Official bodies and legal aid (signposting)", "সরকারি সংস্থা ও আইনি সহায়তা (তথ্য)"))
    pw = source_manager.get_pathways(db, country, dept)
    st.caption(pw["message"])
    render_sources(pw["sources"])


def page_free(db: Database) -> None:
    st.title(t("nav_free"))
    st.success(bi("These services are free. Emergency safety guidance is always free and never behind a paywall.",
                  "এই সেবাগুলো বিনামূল্যে। জরুরি নিরাপত্তা নির্দেশনা সবসময় বিনামূল্যে।"))
    for s in config.free_services():
        st.write("- **{}** - {}".format(s["name_bn"] if L() == "bn" else s["name_en"], t("free_label")))
    st.markdown("### " + bi("Emergency signposting", "জরুরি তথ্য"))
    country = st.session_state.get("country")
    contacts = config.EMERGENCY_CONTACTS.get(country or "", [])
    if not contacts:
        st.info(bi("Select Bangladesh or United Kingdom for listed numbers; otherwise contact your local emergency services.",
                   "তালিকাভুক্ত নম্বরের জন্য বাংলাদেশ বা যুক্তরাজ্য নির্বাচন করুন; অন্যথায় স্থানীয় জরুরি সেবায় যোগাযোগ করুন।"))
    for c in contacts:
        st.write("- **{}** - {} _({})_".format(c["number"], c["label_bn"] if L() == "bn" else c["label_en"],
                                               bi("not yet verified in VERA's register", "VERA-র তালিকায় এখনও যাচাই হয়নি")))
    st.markdown("### " + bi("Start a free assessment", "বিনামূল্যে মূল্যায়ন শুরু করুন"))
    st.button(t("nav_ask"), type="primary", on_click=go_to, args=("ask",))


def page_pro(db: Database) -> None:
    st.title(t("nav_pro"))
    st.info(bi("VERA's AI assistance is free general information. Paid professional services are delivered by qualified, "
               "regulated professionals - not by VERA. No bookings or payments are processed in this MVP.",
               "VERA-র এআই সহায়তা বিনামূল্যের সাধারণ তথ্য। পেইড পেশাদার সেবা যোগ্য ও নিবন্ধিত পেশাদাররা প্রদান করেন - VERA নয়। "
               "এই MVP-তে কোনো বুকিং বা পেমেন্ট হয় না।"))
    country = st.session_state.get("country")
    labels = {"verified_identity": bi("Professional's verified identity", "পেশাদারের যাচাইকৃত পরিচয়"),
              "regulatory_status": bi("Regulatory status", "নিয়ন্ত্রক অবস্থা"), "scope": bi("Scope of work", "কাজের পরিধি"),
              "confirmed_fee": bi("Confirmed fee", "নিশ্চিত ফি"), "additional_costs": bi("Additional costs", "অতিরিক্ত খরচ"),
              "cancellation_terms": bi("Cancellation terms", "বাতিলের শর্ত"), "refund_terms": bi("Refund terms", "ফেরতের শর্ত"),
              "delivered_by": bi("Delivered by", "প্রদানকারী")}
    for s in config.paid_services():
        with st.expander("{} - {}".format(s["name_bn"] if L() == "bn" else s["name_en"], t("paid_label"))):
            provs = referral_manager.live_providers(db, country, SERVICE_PROVIDER_CATEGORY.get(s["key"])) if country else []
            if not provs:
                st.caption(t("no_verified_listing"))
            disc = referral_manager.service_disclosure(s["key"], provs[0] if provs else None)
            st.table(pd.DataFrame([(labels[k], v) for k, v in disc.items()], columns=[bi("Item", "বিষয়"), bi("Details", "বিস্তারিত")]))


def page_barristers(db: Database) -> None:
    st.title(t("nav_barristers"))
    if not config.has_permission(st.session_state["role"], "pro_workspace"):
        st.warning(bi("This workspace is only for verified legal professionals. Professional access cannot be "
                      "self-selected: sign in under Privacy and Settings with the access code issued after your "
                      "qualification has been verified.",
                      "এই ওয়ার্কস্পেস শুধু যাচাইকৃত আইন পেশাজীবীদের জন্য। পেশাদার ভূমিকা নিজে বেছে নেওয়া যায় না: "
                      "যোগ্যতা যাচাইয়ের পর দেওয়া অ্যাক্সেস কোড দিয়ে গোপনীয়তা ও সেটিংসে প্রবেশ করুন।"))
        return
    if st.session_state.get("provider_id"):
        render_reviewer_queue(db, int(st.session_state["provider_id"]))
    st.error(config.PRO_DRAFT_LABEL)
    st.caption("VERA has no case-law database and never generates case names, citations or judgments. "
               "Protect client confidentiality: avoid entering client identifiers.")
    tabs = st.tabs(["Research", "Chronology", "Document summary", "Evidence", "Skeleton argument",
                    "Legal opinion", "Ethics", "Deadlines", "Client intake", "Referrals"])
    with tabs[0]:
        q = st.text_input("Search the source register (titles/authorities)")
        country = st.session_state.get("country")
        rows = db.list_sources(country=country if config.is_valid_country(country) else None)
        if q:
            rows = [r for r in rows if q.lower() in (r["title"] + " " + r["authority"]).lower()]
        render_sources(rows)
        st.markdown("**Citation status checker**")
        cites = st.text_area("Paste text containing citations")
        if cites:
            verified = [r["title"] for r in db.list_sources(verified_only=True)]
            res = barristers.check_citations(cites, verified)
            if res:
                st.table(pd.DataFrame(res))
            else:
                st.caption("No citation-like text detected.")
        note = st.text_area("Research note (saved to your private workspace)", key="rnote")
        if st.button("Save note") and note.strip():
            db.add_pro_item(owner(), "research_note", note.strip()[:80], date.today().isoformat(), note)
            st.rerun()
        for it in db.list_pro_items(owner(), "research_note"):
            st.caption("{} - {}".format(it["item_date"], it["body"]))
    with tabs[1]:
        raw = st.text_area("Events (YYYY-MM-DD | event)", key="pro_chrono")
        st.code(barristers.build_chronology(docs.parse_events(raw)), language=None)
    with tabs[2]:
        txt = st.text_area("Paste document text", height=200, key="pro_doc")
        st.code(barristers.summarise_document(txt), language=None)
    with tabs[3]:
        items = st.text_area("Evidence items (one per line)", key="pro_ev").splitlines()
        held = st.multiselect("Items held", [i for i in items if i.strip()])
        st.code(barristers.evidence_checklist([i for i in items if i.strip()], held), language=None)
    with tabs[4]:
        ct = st.text_input("Matter title", key="sk_title")
        court = st.text_input("Court / tribunal", key="sk_court")
        issues = st.text_area("Issues (one per line)", key="sk_issues").splitlines()
        st.code(barristers.skeleton_argument(ct, issues, court), language=None)
    with tabs[5]:
        oq = st.text_area("Question for opinion", key="op_q")
        of = st.text_area("Facts as instructed", key="op_f")
        st.code(barristers.legal_opinion(oq, of), language=None)
    with tabs[6]:
        st.caption(barristers.ETHICS_NOTE)
        for cc, links in barristers.ETHICS_RESOURCES.items():
            st.markdown("**{}**".format(config.country_name(cc)))
            if not links:
                st.write("No verified link recorded yet.")
            for name, url in links:
                st.write("- [{}]({}) (unverified)".format(name, url))
    with tabs[7]:
        with st.form("deadline_form", clear_on_submit=True):
            dt = st.text_input("Deadline title")
            dd = st.date_input("Date", value=date.today())
            dn = st.text_input("Notes (no client identifiers)")
            if st.form_submit_button("Add deadline") and dt.strip():
                db.add_pro_item(owner(), "deadline", dt, dd.isoformat(), dn)
        for it in db.list_pro_items(owner(), "deadline"):
            days = (date.fromisoformat(it["item_date"]) - date.today()).days
            c1, c2 = st.columns([5, 1])
            c1.write("**{}** - {} ({} days) {}".format(it["title"], it["item_date"], days, it["body"] or ""))
            if c2.button("Remove", key="dl_rm_{}".format(it["id"])):
                db.delete_pro_item(owner(), it["id"])
                st.rerun()
    with tabs[8]:
        fields = {k: st.text_input(k.replace("_", " ").capitalize(), key="in_" + k)
                  for k in ["matter_type", "jurisdiction", "key_dates", "urgency", "conflict_check", "next_steps"]}
        fields["summary"] = st.text_area("Summary", key="in_summary")
        st.code(barristers.client_intake_summary(fields), language=None)
    with tabs[9]:
        with st.form("ref_form", clear_on_submit=True):
            rt = st.text_input("Referral (matter type - no client names)")
            rs = st.selectbox("Status", ["received", "accepted", "declined", "referred_on", "closed"])
            if st.form_submit_button("Record referral") and rt.strip():
                db.add_pro_item(owner(), "referral", rt, date.today().isoformat(), rs)
        for it in db.list_pro_items(owner(), "referral"):
            st.write("- {} · {} · status: {}".format(it["item_date"], it["title"], it["body"]))


def _bar(title: str, data: Dict[str, Any]) -> None:
    st.markdown("**{}**".format(title))
    if data:
        st.bar_chart(pd.Series(data, name="count"))
    else:
        st.caption("No data.")


def page_dashboard(db: Database) -> None:
    st.title(t("nav_dashboard"))
    st.warning(analytics.SIMULATED_NOTE + " Metrics describe use of this local MVP only - they are not research findings, "
               "and using VERA is not a legal outcome.")
    c1, c2 = st.columns(2)
    inc_demo = c1.toggle("Include simulated demo records", value=True)
    inc_real = c2.toggle("Include locally entered records", value=True)
    m = analytics.compute_metrics(db, inc_demo, inc_real)
    k = st.columns(4)
    k[0].metric("Cases (total)", m["total_cases"])
    k[1].metric("Simulated cases", m["demo_cases"])
    k[2].metric("Assessment completion", "{:.0%}".format(m["assessment_completion_rate"]))
    k[3].metric("User-requested referral rate", "{:.0%}".format(m["referral_rate"]))
    k = st.columns(4)
    k[0].metric("Human review requested", "{:.0%}".format(m["human_review_rate"]))
    k[1].metric("Correction requests", "{:.0%}".format(m["correction_request_rate"]))
    k[2].metric("Avg feedback (1-5)", m["average_feedback"] if m["average_feedback"] is not None else "-")
    k[3].metric("Source register verified", "{:.0%}".format(m["register_verification_rate"]))
    a, b = st.columns(2)
    with a:
        _bar("Department distribution", m["department_distribution"])
        _bar("Case progress", m["progress_distribution"])
        _bar("Urgency", m["urgency_distribution"])
    with b:
        _bar("Language distribution", m["language_distribution"])
        _bar("User-reported outcomes (self-reported, unverified)", m["user_reported_outcomes"])
        _bar("Country", m["country_distribution"])
    st.caption("Cited-source verification rate: {:.0%} · Research consents: {}".format(
        m["cited_source_verification_rate"], m["research_consent_count"]))
    st.markdown("### Consent-based anonymised dataset (preview)")
    ds = analytics.anonymised_research_dataset(db, include_demo=inc_demo)
    st.caption("Only records with research consent; descriptions, references and session identifiers are excluded.")
    if ds:
        st.dataframe(pd.DataFrame(ds), hide_index=True)
        st.download_button("Download anonymised JSON", json.dumps(ds, ensure_ascii=False, indent=2).encode("utf-8"),
                           file_name="vera_anonymised_dataset.json")
    if config.has_permission(st.session_state["role"], "delete_demo"):
        st.markdown("### Admin: simulated data")
        if st.button("Generate 20 simulated demo cases"):
            analytics.generate_demo_cases(db, 20)
            st.rerun()
    else:
        st.caption("Administrators can generate simulated demo records (sign in under Privacy and Settings).")


def page_privacy(db: Database) -> None:
    ss = st.session_state
    st.title(t("nav_privacy"))
    st.markdown(bi("""
**How VERA handles your data in this local MVP**
- Case details are saved **only** after you tick the consent box.
- E-mail addresses and phone numbers in your description are automatically redacted before saving.
- Cases are linked to a random private session key, so other sessions cannot see them.
- Nothing is sent to lawyers, authorities or third parties automatically.
- You can delete your cases at any time.
- This MVP is **not** production-secure and is **not** certified as compliant with data-protection laws.
""", """
**এই লোকাল MVP-তে VERA আপনার তথ্য কীভাবে ব্যবহার করে**
- আপনি সম্মতির বক্সে টিক দিলেই **শুধু** কেসের তথ্য সংরক্ষিত হয়।
- সংরক্ষণের আগে বিবরণের ইমেইল ও ফোন নম্বর স্বয়ংক্রিয়ভাবে মুছে ফেলা হয়।
- কেসগুলো একটি গোপন সেশন কী-এর সাথে যুক্ত, তাই অন্য সেশন সেগুলো দেখতে পারে না।
- কোনো কিছু স্বয়ংক্রিয়ভাবে আইনজীবী, কর্তৃপক্ষ বা তৃতীয় পক্ষের কাছে পাঠানো হয় না।
- আপনি যেকোনো সময় আপনার কেস মুছে ফেলতে পারেন।
- এই MVP প্রোডাকশন-নিরাপদ নয় এবং তথ্য সুরক্ষা আইনের সাথে সামঞ্জস্যপূর্ণ বলে প্রত্যয়িত নয়।
"""))

    st.markdown("### " + bi("Your private session key", "আপনার গোপন সেশন কী"))
    st.caption(bi("Keep this key private. Enter it later to reopen your cases after closing the browser.",
                  "এই কী গোপন রাখুন। ব্রাউজার বন্ধ করার পরে কেস আবার খুলতে এটি ব্যবহার করুন।"))
    with st.expander(bi("Show key", "কী দেখুন")):
        st.code(ss["owner_token"], language=None)
    restore = st.text_input(bi("Restore a session key", "সেশন কী পুনরুদ্ধার"), type="password")
    if st.button(bi("Restore", "পুনরুদ্ধার")) and len(restore.strip()) >= 20:
        ss["owner_token"] = restore.strip()
        st.rerun()

    render_sign_in(db)

    st.markdown("### " + bi("Delete my data", "আমার তথ্য মুছুন"))
    conf = st.checkbox(bi("I understand this permanently deletes all my saved cases and workspace items",
                          "আমি বুঝি এতে আমার সব সংরক্ষিত কেস ও ওয়ার্কস্পেস স্থায়ীভাবে মুছে যাবে"))
    if st.button(bi("Delete all my data", "আমার সব তথ্য মুছুন"), disabled=not conf):
        n = db.delete_owner_cases(owner())
        st.success(bi("Deleted {} case(s).", "{}টি কেস মুছে ফেলা হয়েছে।").format(n))
    if st.button(bi("Clear this session (start fresh)", "এই সেশন মুছে নতুন করে শুরু")):
        for key in list(ss.keys()):
            del ss[key]
        st.rerun()

    st.markdown("### AI configuration")
    st.write(config.ai_status_text())

    if config.has_permission(ss["role"], "manage_sources"):
        admin_panel(db)


def admin_panel(db: Database) -> None:
    st.divider()
    st.markdown("## Admin")
    st.markdown("### Source register")
    rows = db.list_sources()
    st.dataframe(pd.DataFrame(rows)[["id", "title", "country", "source_type", "verification_status", "last_verified",
                                      "verified_by", "reachability_result", "url"]], hide_index=True)
    with st.form("verify_form"):
        sid = st.selectbox("Source", [r["id"] for r in rows],
                           format_func=lambda i: next(r["title"] + " (" + r["country"] + ")" for r in rows if r["id"] == i))
        status = st.selectbox("New status", ["verified", "unverified", "outdated", "rejected"])
        reviewer = st.text_input("Reviewer name / initials")
        checked = st.checkbox("I have personally checked this source on its official website today")
        if st.form_submit_button("Update verification"):
            if status == "verified" and not checked:
                st.warning("A source can only be marked verified after it has actually been checked.")
            else:
                try:
                    db.set_source_verification(sid, status, reviewer)
                    st.success("Updated.")
                except (ValueError, NotFoundError) as e:
                    st.warning(str(e))
    sid2 = st.selectbox("Check link reachability (single request; does not verify content)", [r["id"] for r in rows],
                        format_func=lambda i: next(r["url"] for r in rows if r["id"] == i), key="reach_sel")
    if st.button("Check link"):
        url = next(r["url"] for r in rows if r["id"] == sid2)
        res = source_manager.check_reachability(url)
        db.record_reachability(sid2, res)
        st.info(res)

    st.markdown("### Add provider record")
    st.caption("Only add real providers whose identity and regulatory status you have checked. "
               "Unverified records never appear in live listings.")
    with st.form("prov_form", clear_on_submit=True):
        rec = {
            "name": st.text_input("Provider name"),
            "category": st.selectbox("Category", referral_manager.PROVIDER_CATEGORIES),
            "country": st.selectbox("Country", ["BD", "UK"]),
            "jurisdiction": st.text_input("Jurisdiction"),
            "website": st.text_input("Official website"),
            "professional_status": st.text_input("Professional / regulatory status"),
            "regulator_reference": st.text_input("Regulator reference"),
            "contact": st.text_input("Contact"),
            "contact_verified": st.checkbox("Contact verified"),
            "fee_info": st.text_input("Fee information"),
            "fee_confirmed": st.checkbox("Fee confirmed in writing by the provider"),
            "scope": st.text_input("Scope of work"),
            "additional_costs": st.text_input("Additional costs"),
            "cancellation_terms": st.text_input("Cancellation terms"),
            "refund_terms": st.text_input("Refund terms"),
        }
        verified = st.checkbox("I have verified this provider's identity and regulatory status")
        if st.form_submit_button("Add provider"):
            rec["verification_status"] = "verified" if verified else "unverified"
            rec["last_verified"] = date.today().isoformat() if verified else None
            try:
                referral_manager.add_provider(db, rec)
                st.success("Provider record added.")
            except ValueError as e:
                st.warning(str(e))

    admin_access_and_review(db)
    admin_pattern_reports(db)

    st.markdown("### Demo records")
    if st.button("Delete all simulated demo records"):
        st.success("Deleted {} demo record(s).".format(db.delete_demo_records()))


# ----------------------------------------------------------------------- main
def main() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    init_state()
    render_sidebar()
    db = get_db(config.DB_PATH)
    if config.PUBLIC_DEMO and not st.session_state.get("_retention_checked"):
        db.purge_expired(config.RETENTION_HOURS)  # shared server: old visitor data is removed
        st.session_state["_retention_checked"] = True
    page = st.session_state["page"]
    try:
        {
            "home": lambda: page_home(),
            "ask": lambda: page_ask(db),
            "chat": lambda: page_chat(db),
            "services": lambda: page_services(),
            "authorities": lambda: page_authorities(db),
            "review": lambda: page_review(db),
            "cases": lambda: page_cases(db),
            "help": lambda: page_help(db),
            "free": lambda: page_free(db),
            "pro": lambda: page_pro(db),
            "barristers": lambda: page_barristers(db),
            "dashboard": lambda: page_dashboard(db),
            "privacy": lambda: page_privacy(db),
        }[page]()
    except NotFoundError:
        st.warning(bi("That record was not found.", "রেকর্ডটি পাওয়া যায়নি।"))
    except Exception as exc:  # safe error message; details only in server log
        # Let Streamlit's own control-flow exceptions (st.rerun / st.stop) through.
        if any(c.__name__ in ("ScriptControlException", "RerunException", "StopException")
               for c in type(exc).__mro__):
            raise
        logger.exception("Unhandled error on page %s", page)
        st.error(bi("Something went wrong. Please try again. No details have been shared.",
                    "কিছু একটা ভুল হয়েছে। আবার চেষ্টা করুন।"))
    st.caption("VERA by JusticeAccess · " + t("not_advice"))


main()
