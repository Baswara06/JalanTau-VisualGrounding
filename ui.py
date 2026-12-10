"""Visual layer of the JalanTau app: Gradio theme, page header and footer, and status cards.

Everything here is presentation only. The page never shows detections, scores, or
metrics that were not produced by predict(). The landing page is assets/landing.html.
"""

import base64
from html import escape
from io import BytesIO
from pathlib import Path

import gradio as gr
from PIL import Image

from src.predict import Detection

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
    <a href="/" target="_self">Beranda</a>
    <a href="/app/" target="_self" aria-current="page">Analisis</a>
    <a href="{REPO_URL}" target="_blank" rel="noopener">GitHub</a>
  </nav>
</header>
"""

DEMO_HEADER_HTML = """
<div class="rg-section-head">
  <h2>Analisis foto jalan</h2>
  <p>Jelaskan kerusakan yang dicari, lalu lihat letaknya di foto. Hasil tidak disimpan.</p>
</div>
"""

FOOTER_HTML = f"""
<footer class="rg-footer">
  <span>© 2026 Herman Family · Prototipe tugas besar Computer Vision</span>
  <a href="{REPO_URL}" target="_blank" rel="noopener">Kode sumber</a>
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
    "Unggah foto dan tulis deskripsinya, lalu tekan Cari kerusakan.",
)


def detections_table(rows: list[tuple[str, float]]) -> str:
    """List of (label, score) pairs in predict() order; each one focuses its box when clicked."""
    items = "".join(
        f'<li><button type="button" data-find="{index}"><b>{index}</b>'
        f"<span>{escape(label)}</span><em>{score:.2f}</em></button></li>"
        for index, (label, score) in enumerate(rows, start=1)
    )
    return f'<ol class="rg-findings">{items}</ol>'


VIEWER_TOOLBAR = """
<div class="v-bar" role="toolbar" aria-label="Tampilan hasil">
  <div class="v-modes">
    <button type="button" data-mode="kotak" aria-pressed="true" disabled>Kotak</button>
    <button type="button" data-mode="sorot" aria-pressed="false" disabled>Sorot</button>
    <button type="button" data-mode="banding" aria-pressed="false" disabled>Bandingkan</button>
    <button type="button" data-mode="asli" aria-pressed="false" disabled>Foto asli</button>
  </div>
  <button type="button" class="v-btn v-toggle" data-do="label" aria-pressed="true" disabled
    >Label</button>
  <div class="v-zooms">
    <button type="button" class="v-btn" data-do="out" aria-label="Perkecil" disabled>−</button>
    <button type="button" class="v-btn v-zoom" data-do="fit" title="Kembalikan ke ukuran awal"
      disabled>100%</button>
    <button type="button" class="v-btn" data-do="in" aria-label="Perbesar" disabled>+</button>
  </div>
  <button type="button" class="v-btn v-save" data-do="png" disabled>Unduh PNG</button>
</div>
"""

VIEWER_EMPTY = """
<div class="v-stage"><div class="v-empty">
  <svg viewBox="0 0 64 64" aria-hidden="true">
    <path d="M6 18V10a4 4 0 0 1 4-4h8M46 6h8a4 4 0 0 1 4 4v8M58 46v8a4 4 0 0 1-4 4h-8M18 58h-8a4 4
      0 0 1-4-4v-8"/><path d="M22 50 28 16M42 50 36 16M32 20v5M32 31v6M32 43v6"/>
  </svg>
  <p>Foto dan hasil pencarian tampil di sini</p>
  <span>Gulir untuk zoom, seret untuk menggeser</span>
</div></div>
"""


def _image_data_uri(image: Image.Image) -> str:
    buffer = BytesIO()
    image.convert("RGB").save(buffer, "JPEG", quality=90)
    return "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode()


def viewer(image: Image.Image | None, detections: list[Detection] | None = None) -> str:
    """Photo with one overlay box per detection, in image coordinates; see workspace.js."""
    if image is None:
        return VIEWER_EMPTY
    detections = detections or []
    width, height = image.size
    font = max(image.size) / 55
    boxes, holes = [], []
    for index, det in enumerate(detections, start=1):
        x1, y1, x2, y2 = det.box
        rect = f'x="{x1:.1f}" y="{y1:.1f}" width="{x2 - x1:.1f}" height="{y2 - y1:.1f}"'
        caption = f"{index}. {det.label} {det.score:.2f}"
        tag_w, tag_h = len(caption) * font * 0.58 + font, font * 1.7
        tag_x = max(0, min(x1, width - tag_w))
        tag_y = y1 - tag_h if y1 >= tag_h else y1
        holes.append(f'<rect {rect} fill="#000"/>')
        boxes.append(
            f'<g class="v-box" data-i="{index}"><rect class="v-rect" {rect}/>'
            f'<g class="v-label"><rect class="v-tag" x="{tag_x:.1f}" y="{tag_y:.1f}" '
            f'width="{tag_w:.1f}" height="{tag_h:.1f}"/>'
            f'<text x="{tag_x + font / 2:.1f}" y="{tag_y + font * 1.2:.1f}" '
            f'font-size="{font:.1f}">{escape(caption)}</text></g></g>'
        )
    full = f'width="{width}" height="{height}"'
    dim = (
        f'<mask id="v-mask"><rect {full} fill="#fff"/>{"".join(holes)}</mask>'
        f'<rect class="v-dim" {full} mask="url(#v-mask)"/>'
        if detections
        else ""
    )
    middle, knob = width / 2, font * 1.1
    return (
        f'<div class="v-stage"><svg class="v-svg" viewBox="0 0 {width} {height}" tabindex="0" '
        f'role="img" aria-label="Foto jalan dengan {len(detections)} temuan">'
        f'<clipPath id="v-clip"><rect class="v-clip" x="{middle}" {full}/></clipPath>'
        f'<image href="{_image_data_uri(image)}" {full}/>'
        f'<g class="v-over">{dim}{"".join(boxes)}</g>'
        f'<g class="v-divider" transform="translate({middle} 0)">'
        f'<rect x="{-knob}" width="{knob * 2}" height="{height}" fill="transparent"/>'
        f'<path d="M0 0V{height}"/><circle cy="{height / 2}" r="{knob}"/>'
        f'<text y="{height / 2 + font * 0.35}" font-size="{font}" text-anchor="middle">↔</text></g>'
        "</svg></div>"
    )
