"""JalanTau web app: landing page at / and the Gradio workspace at /app.

The workspace lets users find road damage in a photo from a text description.
"""

import os
import time
from pathlib import Path

import gradio as gr
import uvicorn
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import UnidentifiedImageError

from src.backend import (
    BACKEND,
    DEFAULT_SCORE_THRESHOLD,
    MODEL_NAME,
    InferenceNotAvailableError,
    predict,
)
from src.prompts import damage_class, mentions_road_damage, prepare_query
from src.utils import NOT_AN_IMAGE_MESSAGE, downscale, load_image
from ui import (
    ANALYSIS_EMPTY,
    FOOTER_HTML,
    IDLE_STATUS,
    NAV_HTML,
    VIEWER_EMPTY,
    VIEWER_TOOLBAR,
    analysis_card,
    build_theme,
    status_card,
    step_html,
    viewer,
)

MAX_UPLOAD_SIZE = "10mb"

ASSETS_DIR = Path(__file__).parent / "assets"
EXAMPLES_DIR = Path(__file__).parent / "examples"
EXAMPLE_IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}

EXAMPLE_QUERIES = [
    "lubang",
    "retak memanjang",
    "retak melintang",
    "retak buaya",
]

# Photo + sentence pairs that the active backend answers correctly, checked by eye. Position and
# size sentences are only reliable on some photos, so they are offered as pairs instead of
# free-standing sentence chips. The YOLO photos are from Wikimedia Commons (see data/README.md);
# the Grounding DINO pairs come from the gallery test in docs/model-notes.md.
DEMO_PAIRS_BY_BACKEND = {
    "yolo-hybrid": [
        ("kebumen_rambu.jpg", "lubang terbesar"),
        ("surabaya_retak.jpg", "retak memanjang yang paling kanan"),
    ],
    "dino": [
        ("rddc_2956.jpg", "lubang terbesar"),
        ("rddc_2956.jpg", "lubang yang paling dekat"),
        ("rddc_4709.jpg", "lubang yang paling kanan"),
        ("rddc_4709.jpg", "lubang terbesar"),
    ],
}
DEMO_PAIRS = DEMO_PAIRS_BY_BACKEND[BACKEND]

# Pairs the YOLO backend gets wrong, shown on purpose to explain the limits. Paths are relative to
# the project root; photos under samples_local/ are not versioned, so the row is skipped when the
# file is absent.
LIMIT_PAIRS = (
    [
        ("samples_local/genangan.png", "lubang terbesar"),  # water-filled potholes are missed
        ("examples/surabaya_retak.jpg", "lubang terbesar"),  # no pothole, a box is still drawn
    ]
    if BACKEND == "yolo-hybrid"
    else []
)


def find_demo_pairs(directory: Path = EXAMPLES_DIR) -> list[list[str]]:
    """[photo path, sentence] rows of DEMO_PAIRS whose photo is present in the folder."""
    return [
        [str(directory / name), sentence]
        for name, sentence in DEMO_PAIRS
        if (directory / name).is_file()
    ]


def find_limit_pairs(root: Path = EXAMPLES_DIR.parent) -> list[list[str]]:
    """[photo path, sentence] rows of LIMIT_PAIRS whose photo is present."""
    return [
        [str(root / name), sentence] for name, sentence in LIMIT_PAIRS if (root / name).is_file()
    ]


def find_example_images(directory: Path = EXAMPLES_DIR) -> list[str]:
    """Paths of the demo photos in examples/, sorted by name; empty until photos are added."""
    if not directory.is_dir():
        return []
    return [
        str(path)
        for path in sorted(directory.iterdir())
        if path.is_file() and path.suffix.lower() in EXAMPLE_IMAGE_SUFFIXES
    ]


def report_undecodable_uploads(image_input: gr.Image) -> None:
    """Show a readable error when an upload cannot be opened as an image.

    gr.Image opens every upload with Pillow before the event handler runs, so a
    non-image file never reaches search() and the user would only see "Error".
    The instance is wrapped rather than subclassed because Gradio writes a .pyi
    stub next to any module that subclasses one of its components.
    """
    preprocess = image_input.preprocess

    def preprocess_with_message(payload):
        try:
            return preprocess(payload)
        except UnidentifiedImageError as error:
            raise gr.Error(NOT_AN_IMAGE_MESSAGE) from error

    image_input.preprocess = preprocess_with_message


def show_photo(image_path: str | None) -> tuple[str, str, str]:
    """Show a newly chosen photo in the viewer, clearing the previous result."""
    if image_path is None:
        return VIEWER_EMPTY, IDLE_STATUS, ANALYSIS_EMPTY
    try:
        return viewer(downscale(load_image(image_path))), IDLE_STATUS, ANALYSIS_EMPTY
    except ValueError as error:
        return (
            VIEWER_EMPTY,
            status_card("error", "Foto tidak bisa dibuka", str(error)),
            analysis_card("error"),
        )


def format_duration(elapsed_ms: float) -> str:
    """Milliseconds below one second, otherwise seconds with a decimal comma."""
    if elapsed_ms < 1000:
        return f"{elapsed_ms:.0f} ms"
    return f"{elapsed_ms / 1000:.1f}".replace(".", ",") + " dtk"


def search(
    image_path: str | None,
    query: str,
    score_threshold: float,
) -> tuple[str, str, str]:
    """Run grounding and return (viewer HTML, status card HTML, analysis card HTML)."""
    image = None
    try:
        # Gradio only opens the file lazily; decoding it fully here catches
        # truncated or corrupt images with a readable message.
        image = downscale(load_image(image_path))
        started = time.perf_counter()
        detections = predict(image, query, score_threshold)
        elapsed_ms = (time.perf_counter() - started) * 1000
    except ValueError as error:
        # Covers InvalidImageError and InvalidQueryError, which subclass ValueError,
        # as required by the predict() contract in CONTRIBUTING.md.
        return (
            viewer(image),
            status_card("error", "Input tidak valid", str(error)),
            analysis_card("error"),
        )
    except InferenceNotAvailableError as error:
        return (
            viewer(image),
            status_card("warning", "Deteksi belum tersedia", str(error)),
            analysis_card("error"),
        )

    timing = format_duration(elapsed_ms)
    analysis = analysis_card(
        "done",
        size=image.size,
        detections=detections,
        query=" ".join(query.split()),
        threshold=score_threshold,
        timing=timing,
        model=MODEL_NAME,
    )
    if not detections and BACKEND == "yolo-hybrid" and damage_class(prepare_query(query)) is None:
        # The fine-tuned detector only knows the four classes; lowering the threshold cannot help.
        return (
            viewer(image),
            status_card(
                "warning",
                "Sebutkan jenis kerusakannya",
                "Model ini mengenali lubang, retak memanjang, retak melintang, dan retak buaya. "
                "Contoh: lubang paling kiri.",
            ),
            analysis_card("error"),
        )
    if not detections:
        return (
            viewer(image),
            status_card(
                "empty",
                "Tidak ada temuan",
                f"Tidak ada area yang cocok dengan deskripsi di atas ambang {score_threshold:.2f}. "
                "Coba turunkan ambang atau ubah deskripsi.",
                meta=timing,
            ),
            analysis,
        )

    if not mentions_road_damage(query):
        return (
            viewer(image, detections),
            status_card(
                "warning",
                "Deskripsi tidak menyebut kerusakan jalan",
                "Kotak di bawah kemungkinan bukan kerusakan. Coba sebutkan jenisnya, "
                "misalnya lubang atau retak.",
                meta=timing,
            ),
            analysis,
        )

    return (
        viewer(image, detections),
        status_card(
            "success",
            f"{len(detections)} temuan",
            "Rincian ada di Hasil analisis di bawah foto.",
            meta=timing,
        ),
        analysis,
    )


def show_busy() -> tuple[str, str]:
    """Status and analysis cards shown while search() runs; the first search loads the model."""
    return status_card(
        "busy",
        "Menganalisis foto…",
        "Pencarian pertama memuat model, bisa sampai satu menit.",
    ), analysis_card("busy")


def query_from_url(request: gr.Request) -> str:
    """Prefill the description from /app/?q=..., used by the landing page links."""
    return request.query_params.get("q", "")[:200]


# Phones stack the panels, so bring the result into view when it is ready.
SHOW_RESULT_JS = """() => {
    if (window.innerWidth < 900) document.querySelector("#hasil").scrollIntoView();
}"""


def build_app() -> gr.Blocks:
    with gr.Blocks(
        title="JalanTau — Cari kerusakan jalan dengan kalimat", analytics_enabled=False
    ) as app:
        gr.HTML(NAV_HTML, elem_id="rg-nav-wrap", elem_classes="rg-html")

        with gr.Row(equal_height=False, elem_id="demo", elem_classes="rg-workspace"):
            with gr.Column(scale=0, min_width=320, elem_classes="rg-panel"):
                gr.HTML(step_html(1, "Foto jalan"), elem_classes="rg-html")
                image_input = gr.Image(
                    type="filepath",
                    label="Foto jalan",
                    show_label=False,
                    sources=["upload", "clipboard"],
                    height=150,
                )
                report_undecodable_uploads(image_input)
                example_images = find_example_images()
                if example_images:
                    gr.Examples(
                        examples=[[path] for path in example_images],
                        inputs=image_input,
                        label="Contoh foto",
                    )
                gr.HTML(step_html(2, "Apa yang dicari?"), elem_classes="rg-html")
                query_input = gr.Textbox(
                    label="Deskripsi kerusakan",
                    show_label=False,
                    placeholder="contoh: lubang besar di tengah jalan",
                    lines=2,
                    max_lines=3,
                )
                gr.Examples(examples=EXAMPLE_QUERIES, inputs=query_input, label="Contoh deskripsi")
                demo_pairs = find_demo_pairs()
                if demo_pairs:
                    gr.Examples(
                        examples=demo_pairs,
                        inputs=[image_input, query_input],
                        label="Contoh berhasil",
                    )
                limit_pairs = find_limit_pairs()
                if limit_pairs:
                    gr.Examples(
                        examples=limit_pairs,
                        inputs=[image_input, query_input],
                        label="Contoh batasan (hasilnya salah)",
                    )
                threshold_input = gr.Slider(
                    minimum=0.0,
                    maximum=1.0,
                    value=DEFAULT_SCORE_THRESHOLD,
                    step=0.01,
                    label="Ambang skor",
                    info="Temuan dengan skor di bawah nilai ini disembunyikan.",
                )
                search_button = gr.Button(
                    "Cari kerusakan", variant="primary", size="lg", elem_classes="rg-search-btn"
                )
            # Result area: the photo card on top, the analysis card below it.
            with gr.Column(scale=1, min_width=320, elem_id="ruang"):
                # Photo, floating status, and floating tools share one surface.
                with gr.Column(elem_id="hasil"):
                    status = gr.HTML(IDLE_STATUS, elem_classes="rg-html")
                    gr.HTML(VIEWER_TOOLBAR, elem_classes="rg-html")
                    result_view = gr.HTML(VIEWER_EMPTY, elem_classes="rg-html")
                analysis_view = gr.HTML(ANALYSIS_EMPTY, elem_id="analisis", elem_classes="rg-html")

        gr.HTML(FOOTER_HTML, elem_classes="rg-html")

        app.load(query_from_url, outputs=query_input, show_progress="hidden")
        image_input.change(
            show_photo, image_input, [result_view, status, analysis_view], show_progress="hidden"
        )
        # Two steps: the busy card appears at once, then the (slow) search replaces it.
        # trigger_mode="once" ignores repeated clicks while a search is running.
        gr.on(
            triggers=[search_button.click, query_input.submit],
            fn=show_busy,
            outputs=[status, analysis_view],
            queue=False,
            show_progress="hidden",
            trigger_mode="once",
        ).then(
            fn=search,
            inputs=[image_input, query_input, threshold_input],
            outputs=[result_view, status, analysis_view],
            show_progress="hidden",
            trigger_mode="once",
        ).then(fn=None, js=SHOW_RESULT_JS)
    return app


# The brand palette is designed for light backgrounds, so undo Gradio's dark mode
# instead of following the operating system.
HEAD_HTML = """
<link rel="icon" href="/static/favicon.svg">
<link rel="stylesheet" href="/static/workspace.css?v=29">
<script src="/static/workspace.js?v=11" defer></script>
<script>document.documentElement.lang = "id";</script>
<style>
html, body {
  overflow-x: clip; background: #fbfaf7 !important; color: #1c2b4a; color-scheme: light;
}
</style>
<script>
  const keepLight = () => {
    if (document.body && document.body.classList.contains("dark")) {
      document.body.classList.remove("dark");
    }
  };
  new MutationObserver(keepLight).observe(document.documentElement, {
    subtree: true, attributes: true, attributeFilter: ["class"],
  });
</script>
"""


def build_server() -> FastAPI:
    """Landing page at /, brand assets at /static, and the Gradio workspace at /app."""
    server = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    server.mount("/static", StaticFiles(directory=ASSETS_DIR), name="static")

    @server.get("/", include_in_schema=False)
    def landing() -> FileResponse:
        # Revalidate on every visit so an updated page is never hidden by an old copy.
        return FileResponse(ASSETS_DIR / "landing.html", headers={"Cache-Control": "no-cache"})

    return gr.mount_gradio_app(
        server,
        build_app(),
        path="/app",
        root_path="/app",
        max_file_size=MAX_UPLOAD_SIZE,
        theme=build_theme(),
        head=HEAD_HTML,
        footer_links=[],
        ssr_mode=False,
    )


if __name__ == "__main__":
    # Hugging Face Spaces sets GRADIO_SERVER_NAME=0.0.0.0.
    uvicorn.run(
        build_server(),
        host=os.getenv("GRADIO_SERVER_NAME", "127.0.0.1"),
        port=int(os.getenv("GRADIO_SERVER_PORT", "7860")),
    )
