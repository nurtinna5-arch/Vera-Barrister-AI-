"""VERA's character illustration - an original, hand-built SVG.

VERA: young adult legal-technology assistant wearing a British barrister's
white horsehair wig, black gown, white wing collar and bands, elegant
glasses and a warm smile. One source of truth, so the character is
identical on every screen.
"""
from __future__ import annotations

import base64

SKIN = "#F3D5C0"
SKIN_SHADE = "#E6BFA6"
HAIR = "#4A3427"
WIG = "#F6F3EC"
WIG_LINE = "#CFC7B8"
GOWN = "#1E2835"
GOWN_EDGE = "#344457"
NAVY = "#24364B"
DUSTY = "#829BB5"
PALE = "#EEF3F7"

_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200" role="img" aria-labelledby="veraTitle veraDesc">
<title id="veraTitle">VERA, the JusticeAccess AI assistant</title>
<desc id="veraDesc">Illustration of VERA wearing a barrister's white wig, black gown, white collar and bands, and glasses, smiling warmly.</desc>
<defs><clipPath id="veraClip"><circle cx="100" cy="100" r="100"/></clipPath></defs>
<g clip-path="url(#veraClip)">
  <circle cx="100" cy="100" r="100" fill="{bg}"/>
  <circle cx="100" cy="100" r="78" fill="#FFFFFF" opacity="0.55"/>
  <g transform="translate(100 112) scale(1.12) translate(-100 -112)">
  <!-- hair behind -->
  <path d="M62 88 C58 112 60 134 70 146 L130 146 C140 134 142 112 138 88 Z" fill="{hair}"/>
  <!-- neck -->
  <path d="M89 118 L89 140 Q100 147 111 140 L111 118 Z" fill="{skin_shade}"/>
  <!-- gown -->
  <path d="M22 200 C26 162 56 142 86 137 L100 152 L114 137 C144 142 174 162 178 200 Z" fill="{gown}"/>
  <path d="M86 137 C79 160 77 182 79 200" stroke="{gown_edge}" stroke-width="4" fill="none"/>
  <path d="M114 137 C121 160 123 182 121 200" stroke="{gown_edge}" stroke-width="4" fill="none"/>
  <path d="M50 176 C54 186 56 194 56 200 M150 176 C146 186 144 194 144 200" stroke="{gown_edge}" stroke-width="2" fill="none" opacity="0.8"/>
  <!-- wing collar -->
  <path d="M86 137 L100 152 L114 137 L110 131 L100 141 L90 131 Z" fill="#FFFFFF" stroke="#DCE4EC" stroke-width="1"/>
  <!-- bands -->
  <path d="M95.5 147 L94 174 L99.4 174 L99.6 148 Z" fill="#FFFFFF" stroke="#DCE4EC" stroke-width="0.8"/>
  <path d="M100.4 148 L100.6 174 L106 174 L104.5 147 Z" fill="#FFFFFF" stroke="#DCE4EC" stroke-width="0.8"/>
  <!-- scales pin -->
  <circle cx="134" cy="170" r="7" fill="{dusty}"/>
  <path d="M134 165.5 L134 174 M130 167.5 L138 167.5 M130 167.5 L128.4 171 L131.6 171 Z M138 167.5 L136.4 171 L139.6 171 Z" stroke="#FFFFFF" stroke-width="1" fill="#FFFFFF" stroke-linejoin="round"/>
  <!-- face -->
  <path d="M72.5 92 C72.5 70 85 62 100 62 C115 62 127.5 70 127.5 92 C127.5 112 116 127.5 100 129 C84 127.5 72.5 112 72.5 92 Z" fill="{skin}"/>
  <path d="M73 82 C68 98 70 116 79 125 L80.5 112 C76.5 104 75.5 94 76.5 84 Z M127 82 C132 98 130 116 121 125 L119.5 112 C123.5 104 124.5 94 123.5 84 Z" fill="{hair}"/>
  <ellipse cx="82" cy="109" rx="5.5" ry="3.2" fill="#EFA49B" opacity="0.35"/>
  <ellipse cx="118" cy="109" rx="5.5" ry="3.2" fill="#EFA49B" opacity="0.35"/>
  <!-- brows -->
  <path d="M81 83 Q87 79.5 93 81.5 M107 81.5 Q113 79.5 119 83" stroke="{hair}" stroke-width="2.2" stroke-linecap="round" fill="none"/>
  <!-- eyes -->
  <ellipse cx="87.5" cy="94.5" rx="3.1" ry="3.7" fill="{navy}"/>
  <ellipse cx="112.5" cy="94.5" rx="3.1" ry="3.7" fill="{navy}"/>
  <circle cx="88.6" cy="93.2" r="1.1" fill="#FFFFFF"/>
  <circle cx="113.6" cy="93.2" r="1.1" fill="#FFFFFF"/>
  <path d="M83 90.5 Q87.5 88.6 92 90.5 M108 90.5 Q112.5 88.6 117 90.5 M83.6 91 L82 89.4 M116.4 91 L118 89.4" stroke="{navy}" stroke-width="1.1" fill="none" stroke-linecap="round" opacity="0.75"/>
  <!-- glasses -->
  <rect x="78" y="86.5" width="19" height="15.5" rx="6" fill="#FFFFFF" fill-opacity="0.12" stroke="#3A5673" stroke-width="1.35"/>
  <rect x="103" y="86.5" width="19" height="15.5" rx="6" fill="#FFFFFF" fill-opacity="0.12" stroke="#3A5673" stroke-width="1.35"/>
  <path d="M97 92 Q100 89.5 103 92" stroke="#3A5673" stroke-width="1.3" fill="none"/>
  <path d="M78 91 L72 89 M122 91 L128 89" stroke="#3A5673" stroke-width="1.3"/>
  <!-- nose -->
  <path d="M100.5 99 Q98 106 101.5 107.5" stroke="#D4A086" stroke-width="1.5" fill="none" stroke-linecap="round"/>
  <!-- smile -->
  <path d="M89.5 113 Q100 123.5 110.5 113 Q100 117.5 89.5 113 Z" fill="#C2675F"/>
  <path d="M92.5 114.6 Q100 118 107.5 114.6 L107 115.8 Q100 118.8 93 115.8 Z" fill="#FFFFFF" opacity="0.9"/>
  <!-- barrister wig: cap -->
  <path d="M65 90 C62 57 81 42 100 42 C119 42 138 57 135 90 L129 81 C123 67 112 63 100 63 C88 63 77 67 71 81 Z" fill="{wig}" stroke="{wig_line}" stroke-width="1.2"/>
  <path d="M80 52 Q100 46 120 52 M76 60 Q100 52 124 60" stroke="{wig_line}" stroke-width="1.1" fill="none"/>
  <!-- wig: front curls -->
  <g fill="{wig}" stroke="{wig_line}" stroke-width="1.1">
    <circle cx="75" cy="72" r="5.3"/><circle cx="83" cy="65.5" r="5.3"/><circle cx="91.5" cy="62" r="5.3"/>
    <circle cx="100" cy="61" r="5.3"/><circle cx="108.5" cy="62" r="5.3"/><circle cx="117" cy="65.5" r="5.3"/>
    <circle cx="125" cy="72" r="5.3"/>
  </g>
  <!-- wig: side rolls (horizontal curls) -->
  <g fill="{wig}" stroke="{wig_line}" stroke-width="1.1">
    <rect x="58" y="80" width="17" height="9.5" rx="4.75"/><rect x="57" y="90" width="17" height="9.5" rx="4.75"/>
    <rect x="58" y="100" width="17" height="9.5" rx="4.75"/>
    <rect x="125" y="80" width="17" height="9.5" rx="4.75"/><rect x="126" y="90" width="17" height="9.5" rx="4.75"/>
    <rect x="125" y="100" width="17" height="9.5" rx="4.75"/>
  </g>
  <g stroke="{wig_line}" stroke-width="1" fill="none">
    <path d="M62 84.7 a2.6 2.6 0 1 1 2.6 2.6 M61 94.7 a2.6 2.6 0 1 1 2.6 2.6 M62 104.7 a2.6 2.6 0 1 1 2.6 2.6"/>
    <path d="M138 84.7 a2.6 2.6 0 1 0 -2.6 2.6 M139 94.7 a2.6 2.6 0 1 0 -2.6 2.6 M138 104.7 a2.6 2.6 0 1 0 -2.6 2.6"/>
  </g>
  </g>
</g>
</svg>"""


def vera_svg(background: str = PALE) -> str:
    """Return VERA's SVG markup."""
    return (_SVG.replace("{bg}", background).replace("{hair}", HAIR).replace("{skin_shade}", SKIN_SHADE)
            .replace("{skin}", SKIN).replace("{gown_edge}", GOWN_EDGE).replace("{gown}", GOWN)
            .replace("{dusty}", DUSTY).replace("{navy}", NAVY).replace("{wig_line}", WIG_LINE)
            .replace("{wig}", WIG))


def vera_data_uri(background: str = PALE) -> str:
    encoded = base64.b64encode(vera_svg(background).encode("utf-8")).decode("ascii")
    return "data:image/svg+xml;base64," + encoded


def vera_img(size: int = 48, css_class: str = "vera-avatar", alt: str = "VERA") -> str:
    """An <img> tag for VERA at the given pixel size (alt text included for accessibility)."""
    return '<img class="{}" src="{}" width="{}" height="{}" alt="{}"/>'.format(
        css_class, vera_data_uri(), size, size, alt)
