"""White and dusty-blue visual identity for JusticeAccess / VERA."""
from __future__ import annotations

PALETTE = {
    "white": "#FFFFFF",
    "dusty": "#829BB5",
    "dusty_soft": "#A9BBCD",
    "pale": "#EEF3F7",
    "navy": "#24364B",
    "grey": "#F5F7F9",
    "border": "#DCE4EC",
}

CSS = """
<style>
:root {
  --va-white: #FFFFFF; --va-dusty: #829BB5; --va-dusty-soft: #A9BBCD; --va-pale: #EEF3F7;
  --va-navy: #24364B; --va-grey: #F5F7F9; --va-border: #DCE4EC; --va-dusty-deep: #5F7A97;
}
.stApp { background: var(--va-white); color: var(--va-navy); }
.stApp, .stApp p, .stApp li, .stApp label, .stApp span { color: var(--va-navy); }
h1, h2, h3, h4 { color: var(--va-navy) !important; font-family: Georgia, "Times New Roman", serif !important;
  letter-spacing: 0.1px; }
h1 { font-weight: 600 !important; }
a { color: var(--va-dusty-deep) !important; }
[data-testid="stHeader"] { background: rgba(255,255,255,0.85); }

/* Sidebar navigation */
[data-testid="stSidebar"] { background: var(--va-pale); border-right: 1px solid var(--va-border); }
[data-testid="stSidebar"] [role="radiogroup"] { gap: 2px; }
[data-testid="stSidebar"] [role="radiogroup"] label { padding: 7px 12px; border-radius: 10px; width: 100%;
  margin: 0; transition: background 120ms ease; }
[data-testid="stSidebar"] [role="radiogroup"] label:hover { background: rgba(130,155,181,0.16); }
[data-testid="stSidebar"] .st-key-va_nav [role="radiogroup"] label > div:first-child { display: none; }
[data-testid="stSidebar"] .st-key-va_nav [role="radiogroup"] label:has(input:checked) { background: var(--va-dusty); }
[data-testid="stSidebar"] .st-key-va_nav [role="radiogroup"] label:has(input:checked) p { color: #FFFFFF !important;
  font-weight: 600; }
.va-brand { display: flex; align-items: center; gap: 10px; margin-bottom: 4px; }
.va-brand-name { font-family: Georgia, serif; font-size: 1.35rem; font-weight: 600; color: var(--va-navy); line-height: 1.1; }
.va-brand-sub { font-size: 0.78rem; color: var(--va-dusty-deep); letter-spacing: 0.4px; }

/* Buttons */
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
  border-radius: 10px; border: 1px solid var(--va-border); background: var(--va-white); color: var(--va-navy);
  box-shadow: none; }
.stButton > button:hover, .stDownloadButton > button:hover, .stFormSubmitButton > button:hover {
  border-color: var(--va-dusty); color: var(--va-dusty-deep); }
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primaryFormSubmit"],
.stButton > button[data-testid="stBaseButton-primary"], .stFormSubmitButton > button[data-testid="stBaseButton-primaryFormSubmit"] {
  background: var(--va-dusty); border-color: var(--va-dusty); color: #FFFFFF; }
.stButton > button[kind="primary"]:hover, .stButton > button[data-testid="stBaseButton-primary"]:hover {
  background: var(--va-dusty-deep); border-color: var(--va-dusty-deep); color: #FFFFFF; }
.stButton > button p, .stFormSubmitButton > button p { color: inherit !important; }

/* Bordered containers become rounded cards */
[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 16px; border-color: var(--va-border) !important;
  background: var(--va-white); }
[data-testid="stExpander"] details { border-radius: 12px; border-color: var(--va-border); }
[data-testid="stMetric"] { background: var(--va-grey); border: 1px solid var(--va-border); border-radius: 14px;
  padding: 12px 14px; }
[data-testid="stAlert"] { border-radius: 12px; }
textarea, input { border-radius: 10px !important; }

/* Hero */
.st-key-va_hero { background: var(--va-pale) !important; border-radius: 24px !important; padding: 30px 30px 24px; }
.st-key-va_hero h1 { font-size: 2.35rem; line-height: 1.15; margin: 8px 0 10px; padding: 0; }
.va-eyebrow { text-transform: uppercase; letter-spacing: 2px; font-size: 0.75rem; color: var(--va-dusty-deep);
  font-weight: 600; }
.va-lead { font-size: 1.15rem; color: var(--va-navy); margin-bottom: 8px; }
.va-muted { color: #51667D !important; }
.va-motto { display: inline-block; margin-top: 14px; padding: 6px 14px; border-radius: 999px; background: var(--va-white);
  border: 1px solid var(--va-border); font-weight: 600; letter-spacing: 0.5px; font-size: 0.9rem; }
.va-portrait { display: flex; justify-content: center; align-items: center; }
.va-portrait img { width: 100%; max-width: 330px; height: auto; border-radius: 50%;
  border: 6px solid var(--va-white); outline: 1px solid var(--va-border); }

/* Cards */
.va-card-icon { width: 46px; height: 46px; border-radius: 12px; background: var(--va-pale); display: flex;
  align-items: center; justify-content: center; border: 1px solid var(--va-border); margin-bottom: 10px; }
.va-card-title { font-family: Georgia, serif; font-size: 1.08rem; font-weight: 600; color: var(--va-navy); margin-bottom: 4px; }
.va-card-text { font-size: 0.92rem; color: #51667D; min-height: 3.6em; }
.va-pill { display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: 0.78rem; font-weight: 600;
  background: var(--va-pale); color: var(--va-dusty-deep); border: 1px solid var(--va-border); }
.va-pill.ok { background: #E8F1EA; color: #2F6B45; border-color: #CFE3D4; }
.va-pill.warn { background: #FBF3E6; color: #80571B; border-color: #F0DFC2; }

/* Steps */
.va-steps { display: flex; gap: 6px; flex-wrap: wrap; margin: 6px 0 4px; }
.va-step { flex: 1 1 110px; text-align: center; padding: 6px 8px; border-radius: 10px; font-size: 0.8rem;
  background: var(--va-grey); border: 1px solid var(--va-border); color: #6A7E93; }
.va-step.done { background: var(--va-pale); color: var(--va-navy); border-color: var(--va-dusty-soft); }
.va-step.current { background: var(--va-dusty); color: #FFFFFF; border-color: var(--va-dusty); font-weight: 600; }

/* Chat */
.va-chat-head { display: flex; align-items: center; gap: 14px; padding: 14px 18px; border: 1px solid var(--va-border);
  border-radius: 18px; background: var(--va-pale); }
.va-chat-head .va-name { font-family: Georgia, serif; font-size: 1.25rem; font-weight: 600; }
.va-chat-head .va-status { font-size: 0.82rem; color: #51667D; }
.va-row { display: flex; gap: 10px; margin: 12px 0; align-items: flex-start; }
.va-row.user { justify-content: flex-end; }
.va-avatar { border-radius: 50%; border: 1px solid var(--va-border); flex: 0 0 auto; background: var(--va-pale); }
.va-bubble { max-width: 78%; padding: 12px 16px; border-radius: 16px; line-height: 1.5; font-size: 0.97rem; }
.va-bubble.vera { background: var(--va-grey); border: 1px solid var(--va-border); border-top-left-radius: 4px; }
.va-bubble.user { background: var(--va-dusty); color: #FFFFFF; border-top-right-radius: 4px; }
.va-bubble.user * { color: #FFFFFF !important; }
.va-bubble.urgent { background: #FBEDEC; border: 1px solid #F0CFCB; }
.va-bubble.high { background: #FBF3E6; border: 1px solid #F0DFC2; }
.va-bubble ul { margin: 6px 0 0 18px; padding: 0; }
.va-meta { font-size: 0.75rem; color: #6A7E93; margin-top: 4px; }
.va-notice { font-size: 0.82rem; color: #51667D; background: var(--va-grey); border: 1px solid var(--va-border);
  border-radius: 12px; padding: 8px 12px; }
[data-testid="stChatInput"] textarea { border-radius: 14px !important; }
[data-testid="stBottomBlockContainer"] { background: var(--va-white); }

@media (max-width: 760px) {
  .st-key-va_hero { padding: 18px 14px; }
  .st-key-va_hero h1 { font-size: 1.8rem; }
  .va-bubble { max-width: 88%; }
}
@media (prefers-reduced-motion: reduce) { * { transition: none !important; animation: none !important; } }
</style>
"""
