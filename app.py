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
from PIL import Image, UnidentifiedImageError

from src.predict import DEFAULT_SCORE_THRESHOLD, InferenceNotAvailableError, predict
from src.utils import NOT_AN_IMAGE_MESSAGE, downscale, draw_boxes, load_image
from ui import (
    DEMO_HEADER_HTML,
    FOOTER_HTML,
    IDLE_STATUS,
    NAV_HTML,
    build_theme,
    detections_table,
    load_css,
    panel_title,
    status_card,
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


def search(
    image_path: str | None,
    query: str,
    score_threshold: float,
) -> tuple[Image.Image | None, str]:
    """Run grounding and return (annotated image, status card HTML)."""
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
        return None, status_card("error", "Input tidak valid", str(error))
    except InferenceNotAvailableError as error:
        return image, status_card("warning", "Deteksi belum tersedia", str(error))

    timing = f"{elapsed_ms:.0f} ms"
    if not detections:
        return image, status_card(
            "empty",
            "Tidak ada temuan",
            f"Tidak ada area yang cocok dengan deskripsi di atas ambang {score_threshold:.2f}. "
            "Coba turunkan ambang atau ubah deskripsi.",
            meta=timing,
        )

    annotated = draw_boxes(image, [(det.box, f"{det.label} {det.score:.2f}") for det in detections])
    return annotated, status_card(
        "success",
        f"{len(detections)} temuan",
        meta=timing,
        extra_html=detections_table([(det.label, det.score) for det in detections]),
    )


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

        with gr.Column(elem_id="demo"):
            gr.HTML(DEMO_HEADER_HTML, elem_classes="rg-html")
            with gr.Row(equal_height=False, elem_classes="rg-workspace"):
                with gr.Column(scale=1, elem_classes="rg-panel"):
                    gr.HTML(
                        panel_title("Masukan", "JPG, PNG, WEBP · maks. 10 MB"),
                        elem_classes="rg-html",
                    )
                    image_input = gr.Image(
                        type="filepath",
                        label="Foto jalan",
                        sources=["upload", "clipboard"],
                        height=320,
                    )
                    report_undecodable_uploads(image_input)
                    example_images = find_example_images()
                    if example_images:
                        gr.Examples(
                            examples=[[path] for path in example_images],
                            inputs=image_input,
                            label="Contoh foto",
                        )
                    query_input = gr.Textbox(
                        label="Deskripsi kerusakan",
                        placeholder="contoh: lubang besar di tengah jalan",
                        max_lines=2,
                    )
                    gr.Examples(
                        examples=EXAMPLE_QUERIES, inputs=query_input, label="Contoh deskripsi"
                    )
                    with gr.Accordion("Pengaturan lanjutan", open=False):
                        threshold_input = gr.Slider(
                            minimum=0.0,
                            maximum=1.0,
                            value=DEFAULT_SCORE_THRESHOLD,
                            step=0.05,
                            label="Ambang skor",
                            info="Temuan dengan skor di bawah ambang ini tidak ditampilkan.",
                        )
                    search_button = gr.Button(
                        "Cari kerusakan", variant="primary", size="lg", elem_classes="rg-search-btn"
                    )
                with gr.Column(scale=1, elem_classes="rg-panel", elem_id="hasil"):
                    gr.HTML(
                        panel_title("Hasil", "Muncul setelah pencarian"),
                        elem_classes="rg-html",
                    )
                    result_image = gr.Image(label="Hasil", interactive=False, height=420)
                    status = gr.HTML(IDLE_STATUS, elem_classes="rg-html")

        gr.HTML(FOOTER_HTML, elem_classes="rg-html")

        app.load(query_from_url, outputs=query_input, show_progress="hidden")
        gr.on(
            triggers=[search_button.click, query_input.submit],
            fn=search,
            inputs=[image_input, query_input, threshold_input],
            outputs=[result_image, status],
        ).then(fn=None, js=SHOW_RESULT_JS)
    return app


# The brand palette is designed for light backgrounds, so undo Gradio's dark mode
# instead of following the operating system.
HEAD_HTML = """
<link rel="icon" href="/static/favicon.svg">
<style>html, body { background: #fbfaf7 !important; color: #1c2b4a; color-scheme: light; }</style>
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
        return FileResponse(ASSETS_DIR / "landing.html")

    return gr.mount_gradio_app(
        server,
        build_app(),
        path="/app",
        max_file_size=MAX_UPLOAD_SIZE,
        theme=build_theme(),
        css=load_css(),
        head=HEAD_HTML,
        footer_links=["api"],
        ssr_mode=False,
    )


if __name__ == "__main__":
    # Hugging Face Spaces sets GRADIO_SERVER_NAME=0.0.0.0.
    uvicorn.run(
        build_server(),
        host=os.getenv("GRADIO_SERVER_NAME", "127.0.0.1"),
        port=int(os.getenv("GRADIO_SERVER_PORT", "7860")),
    )
