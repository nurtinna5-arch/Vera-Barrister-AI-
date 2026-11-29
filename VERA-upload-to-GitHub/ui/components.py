"""Reusable UI building blocks: brand, icons, service cards, progress steps and chat bubbles.

Presentation only. All text that comes from users is HTML-escaped before rendering.
"""
from __future__ import annotations

import html
import re
from typing import Dict, List, Sequence

from ui.avatar import vera_img

_STROKE = 'fill="none" stroke="#5F7A97" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"'

ICONS: Dict[str, str] = {
    "medical": '<path d="M9 3h6v6h6v6h-6v6H9v-6H3V9h6z"/>',
    "banking": '<path d="M3 10 12 4l9 6z"/><path d="M5.5 10v8M9.5 10v8M14.5 10v8M18.5 10v8M3 20.5h18"/>',
    "general_legal": '<path d="M12 4v16M7.5 20h9M5 8h14"/><path d="M5 8l-2.6 5.5h5.2zM19 8l-2.6 5.5h5.2z"/>',
    "housing": '<path d="M3 11.5 12 4l9 7.5"/><path d="M5.5 10v10h13V10M10 20v-5.5h4V20"/>',
    "civil": '<path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5M10 13h6M10 17h4"/>',
    "women_protection": '<path d="M12 3l8 3v6c0 4.8-3.4 8-8 9-4.6-1-8-4.2-8-9V6z"/>'
                        '<path d="M12 15.5s-3.2-1.9-3.2-4.1c0-1.1.9-1.9 1.9-1.9.6 0 1 .3 1.3.7.3-.4.7-.7 1.3-.7 1 0 1.9.8 1.9 1.9 0 2.2-3.2 4.1-3.2 4.1z"/>',
    "human_rights": '<path d="M12 3l8 3v6c0 4.8-3.4 8-8 9-4.6-1-8-4.2-8-9V6z"/>'
                    '<circle cx="12" cy="10.5" r="2"/><path d="M12 12.5v3.5"/>',
    "review": '<circle cx="9" cy="8" r="3.2"/><path d="M3.5 19c.6-3.2 2.8-5 5.5-5s4.9 1.8 5.5 5"/>'
              '<path d="M15.5 11.5l1.8 1.8 3.4-3.6"/>',
    "chat": '<path d="M4 5h16v11H9l-5 4z"/><path d="M8 9.5h8M8 12.5h5"/>',
    "evidence": '<path d="M6 3h9l4 4v14H6z"/><path d="M9 12l2 2 4-4"/>',
    "authority": '<path d="M3 21h18M4 9h16M12 3 4 9h16z"/><path d="M6.5 9v9M10 9v9M14 9v9M17.5 9v9"/>',
}


def icon(name: str, size: int = 24) -> str:
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="{s}" height="{s}" {st} aria-hidden="true">{p}</svg>'.format(
        s=size, st=_STROKE, p=ICONS.get(name, ICONS["general_legal"]))


def brand(tagline: str) -> str:
    return ('<div class="va-brand">{img}<div><div class="va-brand-name">VERA</div>'
            '<div class="va-brand-sub">JusticeAccess</div></div></div>'
            '<div class="va-brand-sub" style="margin-bottom:10px">{tag}</div>').format(
        img=vera_img(46, "va-avatar"), tag=html.escape(tagline))


def card_header(icon_name: str, title: str, text: str) -> str:
    return ('<div class="va-card-icon">{i}</div><div class="va-card-title">{t}</div>'
            '<div class="va-card-text">{x}</div>').format(i=icon(icon_name), t=html.escape(title), x=html.escape(text))


def pill(text: str, tone: str = "") -> str:
    return '<span class="va-pill {}">{}</span>'.format(html.escape(tone), html.escape(text))


def steps(labels: Sequence[str], current_index: int) -> str:
    """Horizontal progress steps. current_index = -1 means nothing started."""
    parts = []
    for i, lab in enumerate(labels):
        cls = "done" if i < current_index else ("current" if i == current_index else "")
        parts.append('<div class="va-step {}">{}</div>'.format(cls, html.escape(lab)))
    return '<div class="va-steps">{}</div>'.format("".join(parts))


_BULLET = re.compile(r"^\s*[-•]\s+")


def format_message(text: str) -> str:
    """Escape text, then apply minimal safe formatting: **bold**, bullet lines and line breaks."""
    out: List[str] = []
    in_list = False
    for raw in (text or "").split("\n"):
        line = html.escape(raw)
        line = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", line)
        if _BULLET.match(raw):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append("<li>{}</li>".format(_BULLET.sub("", line, count=1)))
            continue
        if in_list:
            out.append("</ul>")
            in_list = False
        out.append(line + "<br/>")
    if in_list:
        out.append("</ul>")
    html_text = "".join(out)
    while html_text.endswith("<br/>"):
        html_text = html_text[:-5]
    return html_text


def chat_bubble(role: str, text: str, tone: str = "", meta: str = "") -> str:
    """One chat row. role: 'vera' or 'user'. tone: '', 'urgent' or 'high'."""
    body = format_message(text)
    meta_html = '<div class="va-meta">{}</div>'.format(html.escape(meta)) if meta else ""
    if role == "user":
        return '<div class="va-row user"><div class="va-bubble user">{}{}</div></div>'.format(body, meta_html)
    return '<div class="va-row">{img}<div class="va-bubble vera {tone}">{b}{m}</div></div>'.format(
        img=vera_img(40, "va-avatar"), tone=html.escape(tone), b=body, m=meta_html)
