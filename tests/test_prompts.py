import pytest

from src.prompts import (
    MAX_QUERY_LENGTH,
    InvalidQueryError,
    normalize_query,
    prepare_query,
    translate_terms,
)


@pytest.mark.parametrize("query", ["", "   ", "\n\t"])
def test_normalize_query_rejects_blank(query):
    with pytest.raises(InvalidQueryError, match="Tulis deskripsi"):
        normalize_query(query)


def test_normalize_query_rejects_non_text():
    with pytest.raises(InvalidQueryError, match="berupa teks"):
        normalize_query(None)


def test_normalize_query_rejects_overlong_query():
    with pytest.raises(InvalidQueryError, match="terlalu panjang"):
        normalize_query("a" * (MAX_QUERY_LENGTH + 1))


def test_normalize_query_collapses_whitespace_and_lowercases():
    assert normalize_query("  Lubang   BESAR\ndi Kiri ") == "lubang besar di kiri"


def test_translate_terms_prefers_longest_phrase():
    assert translate_terms("retak memanjang di bahu jalan") == "longitudinal crack di bahu jalan"


def test_translate_terms_maps_single_term():
    assert translate_terms("retak kecil") == "crack kecil"


def test_translate_terms_ignores_partial_words():
    assert translate_terms("keretakan") == "keretakan"


def test_translate_terms_keeps_english_query():
    assert translate_terms("large pothole on the left lane") == "large pothole on the left lane"


def test_prepare_query_normalizes_then_translates():
    assert prepare_query("  LUBANG besar ") == "pothole besar"
