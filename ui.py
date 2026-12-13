"""Visual layer of the JalanTau app: Gradio theme, page header and footer, and status cards.

Everything here is presentation only. The page never shows detections, scores, or
metrics that were not produced by predict(). The landing page is assets/landing.html.
"""

import base64
from html import escape
from io import BytesIO

import gradio as gr
from PIL import Image

from src.predict import Detection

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
            gr.themes.GoogleFont("Plus Jakarta Sans", weights=(300, 400, 500, 600)),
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


NAV_HTML = f"""
<header class="rg-nav">
  <a class="rg-brand" href="/" target="_self"><img src="/static/logo-dark.svg" alt="JalanTau"/></a>
  <h1 class="rg-sr">Analisis foto jalan</h1>
  <nav class="rg-nav__links" aria-label="Navigasi utama">
    <a href="/" target="_self">Beranda</a>
    <a href="/app/" target="_self" aria-current="page">Analisis</a>
    <a href="{REPO_URL}" target="_blank" rel="noopener">GitHub</a>
  </nav>
</header>
"""


def step_html(number: int, title: str, hint: str = "") -> str:
    """Numbered heading that introduces one input group in the side panel."""
    hint_html = f"<em>{escape(hint)}</em>" if hint else ""
    return (
        f'<div class="rg-step"><b aria-hidden="true">{number:02d}</b>'
        f"<span>{escape(title)}</span>{hint_html}</div>"
    )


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
    "busy": '<path d="M12 3.5a8.5 8.5 0 1 0 8.5 8.5" />',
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


def _tool(attrs: str, tip: str, icon: str) -> str:
    """Icon-only tool button; the name is both its accessible label and its tooltip."""
    return (
        f'<button type="button" {attrs} aria-label="{tip}" data-tip="{tip}" disabled>'
        f'<svg viewBox="0 0 24 24" aria-hidden="true">{icon}</svg></button>'
    )


_ICON_BOX = '<rect x="4.5" y="6.5" width="15" height="11" rx="1.5"/>'
_ICON_FOCUS = (
    '<path d="M3 8V5.5A2.5 2.5 0 0 1 5.5 3H8M16 3h2.5A2.5 2.5 0 0 1 21 5.5V8M21 16v2.5'
    'a2.5 2.5 0 0 1-2.5 2.5H16M8 21H5.5A2.5 2.5 0 0 1 3 18.5V16"/>'
    '<rect x="8.5" y="9.5" width="7" height="5" rx="1"/>'
)
_ICON_COMPARE = '<rect x="3.5" y="5" width="17" height="14" rx="2"/><path d="M12 5v14"/>'
_ICON_PHOTO = (
    '<rect x="3.5" y="5" width="17" height="14" rx="2"/><circle cx="9" cy="10" r="1.5"/>'
    '<path d="m4 17 5-4.5 4 3.5 2.5-2 4.5 3.5"/>'
)
_ICON_LABEL = '<path d="M4 5h8.5l7.5 7.5-7.5 7.5L4 12.5z"/><circle cx="8.5" cy="9.5" r="1"/>'
_ICON_SAVE = '<path d="M12 4v10M8 10.5l4 4 4-4M5 19h14"/>'

VIEWER_TOOLBAR = f"""
<div class="v-bar">
  <div class="v-rail" role="toolbar" aria-label="Alat tampilan foto" aria-orientation="vertical">
    <div class="v-modes" role="group" aria-label="Mode tampilan">
      {_tool('data-mode="kotak" aria-pressed="true"', "Kotak temuan", _ICON_BOX)}
      {_tool('data-mode="sorot" aria-pressed="false"', "Sorot area temuan", _ICON_FOCUS)}
      {_tool('data-mode="banding" aria-pressed="false"', "Bandingkan dengan asli", _ICON_COMPARE)}
      {_tool('data-mode="asli" aria-pressed="false"', "Foto asli", _ICON_PHOTO)}
    </div>
    <span class="v-sep" aria-hidden="true"></span>
    {_tool('class="v-toggle" data-do="label" aria-pressed="true"', "Tampilkan label", _ICON_LABEL)}
    {_tool('class="v-save" data-do="png"', "Unduh PNG", _ICON_SAVE)}
  </div>
  <div class="v-zooms" role="group" aria-label="Zoom">
    <button type="button" class="v-step" data-do="out" aria-label="Perkecil" disabled>−</button>
    <button type="button" class="v-zoom" data-do="fit" title="Kembalikan ke ukuran awal" disabled
      >100%</button>
    <button type="button" class="v-step" data-do="in" aria-label="Perbesar" disabled>+</button>
  </div>
</div>
"""

VIEWER_EMPTY = """
<div class="v-stage"><div class="v-empty">
  <p>Belum ada foto yang dianalisis</p>
  <span>Pilih atau unggah foto jalan, tulis kerusakan yang dicari, lalu tekan Cari kerusakan.</span>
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
        caption = f"{index}  {det.label}  {_id_number(det.score, 2)}"
        tag_w, tag_h = len(caption) * font * 0.58 + font, font * 1.7
        tag_x = max(0, min(x1, width - tag_w))
        # The tag sits on the box's top edge, or just inside it when there is no room above;
        # the class tells CSS which corner to keep fixed when the label is counter-scaled.
        outside = y1 >= tag_h
        tag_y = y1 - tag_h if outside else y1
        holes.append(f'<rect {rect} fill="#000"/>')
        boxes.append(
            f'<g class="v-box" data-i="{index}" style="--i:{index - 1}">'
            f'<rect class="v-halo" {rect}/><rect class="v-rect" {rect}/>'
            f'<g class="v-label{"" if outside else " v-label--in"}">'
            f'<rect class="v-tag" x="{tag_x:.1f}" y="{tag_y:.1f}" '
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


# ---------- Analysis card (lower half of the result area) ----------


def _id_number(value: float, decimals: int) -> str:
    """Indonesian number format: decimal comma."""
    return f"{value:.{decimals}f}".replace(".", ",")


def box_coverage(size: tuple[int, int], detections: list[Detection]) -> float:
    """Share of the photo covered by the union of the detection boxes, from 0 to 1."""
    width, height = size
    if not detections or width <= 0 or height <= 0:
        return 0.0
    # A coarse grid is enough for a percentage with one decimal and avoids
    # double-counting overlapping boxes.
    scale = min(1.0, 400 / max(width, height))
    cols, rows = max(1, round(width * scale)), max(1, round(height * scale))
    covered = [[False] * cols for _ in range(rows)]
    for det in detections:
        x1, y1, x2, y2 = det.box
        c1, c2 = max(0, int(x1 * scale)), min(cols, int(round(x2 * scale)))
        r1, r2 = max(0, int(y1 * scale)), min(rows, int(round(y2 * scale)))
        for r in range(r1, r2):
            covered[r][c1:c2] = [True] * max(0, c2 - c1)
    return sum(map(sum, covered)) / (cols * rows)


def _stat(key: str, value: str, wide: bool = False) -> str:
    cls = ' class="an-stat--wide"' if wide else ""
    return f"<div{cls}><dt>{escape(key)}</dt><dd>{escape(value)}</dd></div>"


_ANALYSIS_NOTES = {
    "idle": "",
    "busy": "",
    "error": "Pencarian gagal, belum ada hasil",
}

_DASH = "—"


def _table_head() -> str:
    return (
        '<thead><tr><th class="an-num">#</th><th>Label</th><th>Skor</th>'
        '<th class="an-r">Posisi (x, y)</th><th class="an-r">Ukuran (px)</th>'
        '<th class="an-r">Luas</th></tr></thead>'
    )


def analysis_card(
    state: str = "idle",
    *,
    size: tuple[int, int] | None = None,
    detections: list[Detection] | None = None,
    query: str = "",
    threshold: float | None = None,
    timing: str = "",
    model: str = "",
) -> str:
    """Docked summary under the photo: findings count first, then run details and the table.

    state is idle, busy, error, or done; only done carries numbers, the others are one line.
    """
    if state != "done" or size is None:
        # Same layout as a finished run, with every value empty, so nothing jumps later.
        note = _ANALYSIS_NOTES.get(state, _ANALYSIS_NOTES["idle"])
        blank = "".join(
            f'<tr class="an-blank"><td class="an-num">{_DASH}</td>'
            + f"<td>{_DASH}</td>" * 2
            + f'<td class="an-r">{_DASH}</td>' * 3
            + "</tr>"
            for _ in range(3)
        )
        stats = "".join(
            _stat(key, _DASH, wide=key == "Model")
            for key in ("Skor tertinggi", "Cakupan kotak", "Waktu proses", "Ukuran gambar", "Model")
        )
        return (
            f'<section class="an an--{state}" aria-label="Hasil analisis" aria-live="polite">'
            '<div class="an__head"><h2>Hasil analisis</h2>'
            f'<span class="an__note">{escape(note)}</span></div>'
            '<div class="an__body"><div class="an__summary">'
            f'<div class="an__count"><strong>{_DASH}</strong><span>temuan</span></div>'
            f'<dl class="an__stats">{stats}</dl></div>'
            f'<div class="an__table"><table>{_table_head()}<tbody>{blank}</tbody></table></div>'
            "</div></section>"
        )

    detections = detections or []
    width, height = size
    area = width * height
    count = len(detections)
    if count:
        verdict = '<em class="an-verdict an-verdict--warn">Perlu ditinjau</em>'
    else:
        verdict = '<em class="an-verdict an-verdict--ok">Tidak ada kerusakan terdeteksi</em>'
    top = max((det.score for det in detections), default=None)
    coverage = box_coverage(size, detections)

    stats = "".join(
        [
            _stat("Skor tertinggi", _id_number(top, 2) if top is not None else "—"),
            _stat("Cakupan kotak", f"{_id_number(coverage * 100, 1)}%"),
            _stat("Waktu proses", timing or "—"),
            _stat("Ukuran gambar", f"{width} × {height} px"),
            _stat("Model", model or "—", wide=True),
        ]
    )

    if detections:
        rows = []
        for index, det in enumerate(detections, start=1):
            x1, y1, x2, y2 = det.box
            box_w, box_h = x2 - x1, y2 - y1
            rows.append(
                f'<tr style="--i:{index - 1}"><td class="an-num">{index}</td>'
                f'<td><button type="button" data-find="{index}" '
                f'title="Dekati temuan {index} di foto">{escape(det.label)}</button></td>'
                f'<td class="an-score"><span class="an-bar" aria-hidden="true">'
                f'<span style="width:{det.score * 100:.0f}%"></span></span>'
                f"{_id_number(det.score, 2)}</td>"
                f'<td class="an-r">{x1:.0f}, {y1:.0f}</td>'
                f'<td class="an-r">{box_w:.0f} × {box_h:.0f}</td>'
                f'<td class="an-r">{_id_number(box_w * box_h / area * 100, 1)}%</td></tr>'
            )
        table = (
            f'<div class="an__table"><table>{_table_head()}'
            f"<tbody>{''.join(rows)}</tbody></table></div>"
        )
    else:
        table = (
            '<div class="an__table an__table--none"><p>Tidak ada area yang cocok di atas ambang '
            "skor. Coba turunkan ambang atau ubah deskripsi.</p></div>"
        )

    return (
        '<section class="an an--done" aria-label="Hasil analisis" aria-live="polite">'
        '<div class="an__head"><h2>Hasil analisis</h2></div>'
        '<div class="an__body"><div class="an__summary">'
        f'<div class="an__count"><strong>{count}</strong><span>temuan{verdict}</span></div>'
        f'<dl class="an__stats">{stats}</dl></div>'
        f"{table}</div></section>"
    )


ANALYSIS_EMPTY = analysis_card()
