"""Turn a user's damage description into a clean, model-ready query.

Grounding models are trained mostly on English captions, while our users type in
Indonesian. Common road-damage terms are therefore mapped to their English
equivalents before the query reaches the model. Model-specific formatting (for
example Grounding DINO's trailing period) belongs in predict.py, next to the model.
"""

import re

MAX_QUERY_LENGTH = 200

# Longer phrases first so "retak memanjang" wins over "retak".
TERM_MAP: dict[str, str] = {
    "retak memanjang": "longitudinal crack",
    "retak melintang": "transverse crack",
    "retak kulit buaya": "alligator crack",
    "retak buaya": "alligator crack",
    "jalan berlubang": "pothole",
    "lubang": "pothole",
    "retak": "crack",
}

_TERM_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(term) for term in sorted(TERM_MAP, key=len, reverse=True)) + r")\b"
)

# Applied after TERM_MAP, so damage names are already English. Indonesian puts the
# describing words after the noun, so most rules also move them to the English position.
_NOUN = r"\b((?:(?:longitudinal|transverse|alligator) )?crack|pothole)"
_PHRASE_RULES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(pattern), replacement)
    for pattern, replacement in (
        # Distance to the camera.
        (r"(?:yang )?paling dekat (?:dengan|ke|dari) kamera\b", "closest to the camera"),
        (r"(?:yang )?paling jauh dari kamera\b", "farthest from the camera"),
        # Superlatives: "pothole yang paling kiri" -> "leftmost pothole".
        (_NOUN + r" (?:yang )?paling kiri\b", r"leftmost \1"),
        (_NOUN + r" (?:yang )?paling kanan\b", r"rightmost \1"),
        (_NOUN + r" (?:yang )?(?:paling besar|terbesar)\b", r"largest \1"),
        (_NOUN + r" (?:yang )?(?:paling kecil|terkecil)\b", r"smallest \1"),
        (_NOUN + r" (?:yang )?(?:paling dekat|terdekat)\b", r"nearest \1"),
        (_NOUN + r" (?:yang )?(?:paling jauh|terjauh)\b", r"farthest \1"),
        # Plain size words.
        (_NOUN + r" (?:yang )?besar\b", r"large \1"),
        (_NOUN + r" (?:yang )?kecil\b", r"small \1"),
        # Location.
        (r"\bdi (?:sisi|sebelah) kiri gambar\b", "on the left side of the image"),
        (r"\bdi (?:sisi|sebelah) kanan gambar\b", "on the right side of the image"),
        (r"\bdi (?:sisi|sebelah) kiri\b", "on the left side"),
        (r"\bdi (?:sisi|sebelah) kanan\b", "on the right side"),
        (r"\bdi (?:bagian )?tengah gambar\b", "in the middle of the image"),
        (r"\bdi (?:bagian )?tengah\b", "in the middle"),
        (r"\bdi lajur kiri\b", "in the left lane"),
        (r"\bdi lajur kanan\b", "in the right lane"),
        (r"\bdi bahu jalan\b", "on the road shoulder"),
        (r"\bpada permukaan jalan\b", "on the road surface"),
        (r"\bdi jalan\b", "on the road"),
        (r"\bdekat marka(?: jalan)?\b", "near the road marking"),
    )
]


class InvalidQueryError(ValueError):
    """Raised when a query is empty or unusable."""


def normalize_query(query: object) -> str:
    """Validate the query and return it lowercased with collapsed whitespace."""
    if not isinstance(query, str):
        raise InvalidQueryError("Deskripsi kerusakan harus berupa teks.")

    cleaned = " ".join(query.split()).lower()
    if not cleaned:
        raise InvalidQueryError("Tulis deskripsi kerusakan yang ingin dicari.")
    if len(cleaned) > MAX_QUERY_LENGTH:
        raise InvalidQueryError(
            f"Deskripsi terlalu panjang ({len(cleaned)} karakter). "
            f"Maksimal {MAX_QUERY_LENGTH} karakter."
        )
    return cleaned


def translate_terms(query: str) -> str:
    """Translate known Indonesian damage, size and position phrases; other words are kept."""
    text = _TERM_PATTERN.sub(lambda match: TERM_MAP[match.group(1)], query)
    for pattern, replacement in _PHRASE_RULES:
        text = pattern.sub(replacement, text)
    return text


def prepare_query(query: object) -> str:
    """Normalize the query and translate known damage terms."""
    return translate_terms(normalize_query(query))
