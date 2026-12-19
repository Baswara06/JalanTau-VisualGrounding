"""Shared image and bounding-box helpers used by the app, inference, and evaluation."""

from pathlib import Path

from PIL import ExifTags, Image, ImageDraw, UnidentifiedImageError

# (x_min, y_min, x_max, y_max) in pixel coordinates of the image it belongs to.
Box = tuple[float, float, float, float]

MIN_IMAGE_SIDE = 32
MAX_DISPLAY_SIDE = 1600

NOT_AN_IMAGE_MESSAGE = "Berkas yang diunggah bukan gambar yang valid."


class InvalidImageError(ValueError):
    """Raised when an input image cannot be used for inference."""


def load_image(path: str | Path | None) -> Image.Image:
    """Open and decode an image file, or raise InvalidImageError with a user-facing message."""
    if path is None:
        raise InvalidImageError("Unggah foto jalan terlebih dahulu.")
    try:
        with Image.open(path) as image:
            image.load()
            return validate_image(image)
    except Image.DecompressionBombError as error:
        raise InvalidImageError("Resolusi gambar terlalu besar untuk diproses.") from error
    except (UnidentifiedImageError, OSError) as error:
        raise InvalidImageError(NOT_AN_IMAGE_MESSAGE) from error


def photo_location(path: str | Path) -> tuple[float, float] | None:
    """Latitude and longitude from the GPS data a phone or camera saved in the photo, if any."""
    try:
        with Image.open(path) as image:
            gps = image.getexif().get_ifd(ExifTags.IFD.GPSInfo)
        degrees = []
        for value, ref, negative in ((2, 1, "S"), (4, 3, "W")):
            d, m, s = (float(part) for part in gps[value])
            degrees.append((d + m / 60 + s / 3600) * (-1 if gps[ref] == negative else 1))
    except (KeyError, TypeError, ValueError, ZeroDivisionError, OSError, SyntaxError):
        return None
    latitude, longitude = degrees
    # Cameras without a fix often write zeros or NaN; those fail this check too.
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180) or latitude == longitude == 0:
        return None
    return latitude, longitude


def validate_image(image: object) -> Image.Image:
    """Return the image as RGB, or raise InvalidImageError with a user-facing message."""
    if image is None:
        raise InvalidImageError("Unggah foto jalan terlebih dahulu.")
    if not isinstance(image, Image.Image):
        raise InvalidImageError(NOT_AN_IMAGE_MESSAGE)

    width, height = image.size
    if min(width, height) < MIN_IMAGE_SIDE:
        raise InvalidImageError(
            f"Gambar terlalu kecil ({width}x{height} px). "
            f"Sisi terpendek minimal {MIN_IMAGE_SIDE} px."
        )
    return image.convert("RGB") if image.mode != "RGB" else image


def downscale(image: Image.Image, max_side: int = MAX_DISPLAY_SIDE) -> Image.Image:
    """Shrink the image so its longest side is at most max_side, keeping aspect ratio."""
    if max(image.size) <= max_side:
        return image
    resized = image.copy()
    resized.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    return resized


def box_iou(a: Box, b: Box) -> float:
    """Intersection over union of two boxes; 0.0 when they do not overlap."""
    inter_w = min(a[2], b[2]) - max(a[0], b[0])
    inter_h = min(a[3], b[3]) - max(a[1], b[1])
    if inter_w <= 0 or inter_h <= 0:
        return 0.0
    intersection = inter_w * inter_h
    area_a = (a[2] - a[0]) * (a[3] - a[1])
    area_b = (b[2] - b[0]) * (b[3] - b[1])
    return intersection / (area_a + area_b - intersection)


def draw_boxes(
    image: Image.Image,
    boxes: list[tuple[Box, str]],
    color: str = "#ff3b30",
) -> Image.Image:
    """Return a copy of the image with each (box, caption) pair drawn on it."""
    annotated = image.copy()
    draw = ImageDraw.Draw(annotated)
    line_width = max(2, round(max(image.size) / 400))
    for box, caption in boxes:
        draw.rectangle(box, outline=color, width=line_width)
        text_top = max(0, box[1] - 14)
        draw.text((box[0] + 2, text_top), caption, fill=color)
    return annotated
