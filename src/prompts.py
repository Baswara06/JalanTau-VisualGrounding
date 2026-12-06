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
    "retak buaya": "alligator crack",
    "jalan berlubang": "pothole",
    "lubang": "pothole",
    "retak": "crack",
}

_TERM_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(term) for term in sorted(TERM_MAP, key=len, reverse=True)) + r")\b"
)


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
    """Replace known Indonesian road-damage terms with English ones; other words are kept."""
    return _TERM_PATTERN.sub(lambda match: TERM_MAP[match.group(1)], query)


def prepare_query(query: object) -> str:
    """Normalize the query and translate known damage terms."""
    return translate_terms(normalize_query(query))
