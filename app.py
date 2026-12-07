"""RoadGround Gradio app: find road damage in a photo from a text description."""

import time
from pathlib import Path

import gradio as gr
from PIL import Image, UnidentifiedImageError

from src.predict import DEFAULT_SCORE_THRESHOLD, InferenceNotAvailableError, predict
from src.utils import NOT_AN_IMAGE_MESSAGE, downscale, draw_boxes, load_image

MAX_UPLOAD_SIZE = "10mb"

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
    """Run grounding and return (annotated image, status message in Markdown)."""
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
        return None, f"**Input tidak valid:** {error}"
    except InferenceNotAvailableError as error:
        return image, f"**Deteksi belum tersedia.** {error}"

    if not detections:
        return image, (
            f"Tidak ada area yang cocok dengan deskripsi di atas ambang "
            f"{score_threshold:.2f}. ({elapsed_ms:.0f} ms)"
        )

    annotated = draw_boxes(image, [(det.box, f"{det.label} {det.score:.2f}") for det in detections])
    return annotated, f"{len(detections)} temuan. ({elapsed_ms:.0f} ms)"


def build_app() -> gr.Blocks:
    with gr.Blocks(title="RoadGround", analytics_enabled=False) as app:
        gr.Markdown(
            "# RoadGround\n"
            "Unggah foto jalan dan tulis kerusakan yang ingin dicari, "
            "misalnya *lubang di lajur kiri* atau *retak memanjang*."
        )
        with gr.Row():
            with gr.Column():
                image_input = gr.Image(
                    type="filepath", label="Foto jalan", sources=["upload", "clipboard"]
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
                    label="Deskripsi kerusakan", placeholder="contoh: lubang besar di tengah jalan"
                )
                gr.Examples(examples=EXAMPLE_QUERIES, inputs=query_input, label="Contoh deskripsi")
                threshold_input = gr.Slider(
                    minimum=0.0,
                    maximum=1.0,
                    value=DEFAULT_SCORE_THRESHOLD,
                    step=0.05,
                    label="Ambang skor",
                    info="Temuan dengan skor di bawah ambang ini tidak ditampilkan.",
                )
                search_button = gr.Button("Cari kerusakan", variant="primary")
            with gr.Column():
                result_image = gr.Image(label="Hasil", interactive=False)
                status = gr.Markdown()

        gr.on(
            triggers=[search_button.click, query_input.submit],
            fn=search,
            inputs=[image_input, query_input, threshold_input],
            outputs=[result_image, status],
        )
    return app


if __name__ == "__main__":
    build_app().launch(max_file_size=MAX_UPLOAD_SIZE)
