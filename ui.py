"""Visual layer of the JalanTau app: Gradio theme, page header and footer, and status cards.

Everything here is presentation only. The page never shows detections, scores, or
metrics that were not produced by predict(). The landing page is assets/landing.html.
"""

from html import escape
from pathlib import Path

import gradio as gr

CSS_PATH = Path(__file__).parent / "assets" / "style.css"
REPO_URL = "https://github.com/Baswara06/RoadDamage-VisualGrounding"

# Brand colours from docs/jalantau_brand_sheet.html.
MARKING_YELLOW = "#f4b400"
MARKING_YELLOW_HOVER = "#e3a300"
ASPHALT = "#0f1a30"


def build_theme() -> gr.themes.Base:
    return gr.themes.Base(
        primary_hue="amber",
        secondary_hue="slate",
        neutral_hue="slate",
        radius_size="lg",
        font=[
            gr.themes.GoogleFont("Plus Jakarta Sans"),
            "ui-sans-serif",
            "system-ui",
            "sans-serif",
        ],
        font_mono=[gr.themes.GoogleFont("JetBrains Mono"), "ui-monospace", "monospace"],
    ).set(
        body_background_fill="#fbfaf7",
        body_background_fill_dark="#0b0d10",
        body_text_color="#1c2b4a",
        block_background_fill="#ffffff",
        block_background_fill_dark="#12151a",
        block_border_color="#e4e7ec",
        block_border_color_dark="#232833",
        block_border_width="1px",
        block_shadow="0 1px 2px rgba(16, 24, 40, 0.04)",
        block_shadow_dark="none",
        block_label_text_weight="600",
        block_title_text_weight="600",
        input_background_fill="#ffffff",
        input_background_fill_dark="#0f1216",
        input_border_color="#d0d5dd",
        input_border_color_dark="#2b313c",
        input_border_color_focus=MARKING_YELLOW_HOVER,
        input_border_color_focus_dark=MARKING_YELLOW,
        input_shadow_focus="0 0 0 4px rgba(244, 180, 0, 0.18)",
        input_shadow_focus_dark="0 0 0 4px rgba(244, 180, 0, 0.18)",
        button_large_text_weight="600",
        button_primary_background_fill=MARKING_YELLOW,
        button_primary_background_fill_dark=MARKING_YELLOW,
        button_primary_background_fill_hover=MARKING_YELLOW_HOVER,
        button_primary_background_fill_hover_dark=MARKING_YELLOW_HOVER,
        button_primary_border_color=MARKING_YELLOW,
        button_primary_border_color_dark=MARKING_YELLOW,
        button_primary_text_color=ASPHALT,
        button_primary_text_color_dark=ASPHALT,
        button_primary_shadow="0 1px 2px rgba(16, 24, 40, 0.08)",
        slider_color=MARKING_YELLOW_HOVER,
        slider_color_dark=MARKING_YELLOW,
    )


def load_css() -> str:
    return CSS_PATH.read_text(encoding="utf-8")


NAV_HTML = f"""
<header class="rg-nav">
  <a class="rg-brand" href="/" target="_self"><img src="/static/logo-dark.svg" alt="JalanTau"/></a>
  <nav class="rg-nav__links" aria-label="Navigasi utama">
    <a href="/" target="_self">← Beranda</a>
    <a href="{REPO_URL}" target="_blank" rel="noopener">GitHub</a>
  </nav>
</header>
"""

DEMO_HEADER_HTML = """
<div class="rg-section-head">
  <h2>Apa yang mau dicari hari ini?</h2>
  <p>Unggah foto jalan, lalu jelaskan kerusakannya dengan kalimat biasa.</p>
</div>
"""

FOOTER_HTML = """
<footer class="rg-footer">
  <span>© 2026 Herman Family</span>
  <span>Prototipe tugas besar Computer Vision</span>
</footer>
"""


_STATUS_ICONS = {
    "idle": (
        '<rect x="4" y="5" width="16" height="14" rx="2" />'
        '<path d="M4 15l4.5-4 4 3.5 3-2.5L20 15" />'
    ),
    "success": '<path d="M5 12.5l4.5 4.5L19 7.5" />',
    "empty": '<circle cx="11" cy="11" r="6.5" /><path d="M16 16l4 4" />',
    "warning": '<path d="M12 4l9 16H3z" /><path d="M12 10v4M12 17.2v.1" />',
    "error": '<circle cx="12" cy="12" r="8.5" /><path d="M9 9l6 6M15 9l-6 6" />',
}


def status_card(kind: str, title: str, body: str = "", meta: str = "", extra_html: str = "") -> str:
    """HTML card for the result panel. title, body, and meta are escaped; extra_html is not."""
    icon = _STATUS_ICONS[kind]
    meta_html = f'<span class="rg-status__meta">{escape(meta)}</span>' if meta else ""
    body_html = f'<p class="rg-status__body">{escape(body)}</p>' if body else ""
    return (
        f'<div class="rg-status rg-status--{kind}" role="status">'
        f'<span class="rg-status__icon"><svg viewBox="0 0 24 24">{icon}</svg></span>'
        f'<div class="rg-status__content"><div class="rg-status__head">'
        f'<p class="rg-status__title">{escape(title)}</p>{meta_html}</div>'
        f"{body_html}{extra_html}</div></div>"
    )


IDLE_STATUS = status_card(
    "idle",
    "Belum ada pencarian",
    "Hasil dan waktu inferensi akan muncul di sini setelah Anda menekan Cari kerusakan.",
)


def panel_title(title: str, hint: str) -> str:
    return f'<div class="rg-panel-title"><h3>{escape(title)}</h3><span>{escape(hint)}</span></div>'


def detections_table(rows: list[tuple[str, float]]) -> str:
    """Compact list of (label, score) pairs, in the order predict() returned them."""
    items = "".join(
        f"<tr><td>{index}</td><td>{escape(label)}</td><td>{score:.2f}</td></tr>"
        for index, (label, score) in enumerate(rows, start=1)
    )
    return (
        '<table class="rg-detections"><thead><tr><th>#</th><th>Label</th><th>Skor</th>'
        f"</tr></thead><tbody>{items}</tbody></table>"
    )
