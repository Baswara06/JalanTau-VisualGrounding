import pytest

from src.prompts import (
    MAX_QUERY_LENGTH,
    InvalidQueryError,
    damage_class,
    mentions_road_damage,
    normalize_query,
    prepare_query,
    spatial_relation,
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
    assert translate_terms("retak memanjang baru") == "longitudinal crack baru"


def test_translate_terms_maps_single_term():
    assert translate_terms("retak baru") == "crack baru"


def test_translate_terms_ignores_partial_words():
    assert translate_terms("keretakan") == "keretakan"


def test_translate_terms_keeps_english_query():
    assert translate_terms("large pothole on the left lane") == "large pothole on the left lane"


def test_prepare_query_normalizes_then_translates():
    assert prepare_query("  LUBANG besar ") == "large pothole"


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("retak kulit buaya di jalan", "alligator crack on the road"),
        ("lubang yang paling kiri", "leftmost pothole"),
        ("retak melintang yang paling kanan", "rightmost transverse crack"),
        ("lubang terbesar", "largest pothole"),
        ("retak memanjang yang paling kecil", "smallest longitudinal crack"),
        ("lubang yang paling dekat", "nearest pothole"),
        ("lubang yang paling dekat dengan kamera", "pothole closest to the camera"),
        ("lubang yang paling jauh dari kamera", "pothole farthest from the camera"),
        ("retak buaya di sisi kanan gambar", "alligator crack on the right side of the image"),
        ("lubang di bagian tengah gambar", "pothole in the middle of the image"),
        ("lubang besar di lajur kiri", "large pothole in the left lane"),
        ("retak memanjang dekat marka", "longitudinal crack near the road marking"),
    ],
)
def test_translate_terms_handles_size_and_position(query, expected):
    assert translate_terms(query) == expected


@pytest.mark.parametrize(
    ("prepared", "expected"),
    [
        ("leftmost alligator crack", "alligator crack"),
        ("the pothole on the road", "pothole"),
        ("crack near the road marking", "crack"),
        ("pesawat terbang", None),
    ],
)
def test_damage_class(prepared, expected):
    assert damage_class(prepared) == expected


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("lubang yang paling kiri", "leftmost"),
        ("lubang terbesar", "largest"),
        ("the pothole closest to the camera", "nearest"),
        ("retak di sisi kanan gambar", "right_side"),
        ("lubang di bagian tengah gambar", "middle"),
        ("lubang di jalan", None),
    ],
)
def test_spatial_relation(query, expected):
    assert spatial_relation(prepare_query(query)) == expected


@pytest.mark.parametrize(
    "query",
    [
        "lubang",
        "lubang di dekat mobil putih",
        "Retak kulit buaya",
        "jalan rusak",
        "the largest pothole",
    ],
)
def test_mentions_road_damage_accepts_damage_queries(query):
    assert mentions_road_damage(query)


@pytest.mark.parametrize("query", ["pesawat terbang", "a red sports car", "mobil di jalan"])
def test_mentions_road_damage_flags_unrelated_queries(query):
    assert not mentions_road_damage(query)


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("lubang yang tergenang air", "pothole filled with water"),
        ("lubang berair", "pothole filled with water"),
        ("lubang besar dalam", "large deep pothole"),
        ("lubang dangkal", "shallow pothole"),
        ("retak parah", "severe crack"),
        ("retak rambut", "hairline crack"),
        ("retak di tepi jalan", "crack at the road edge"),
        ("lubang di tengah jalan", "pothole in the middle of the road"),
    ],
)
def test_translate_terms_handles_attributes_and_road_locations(query, expected):
    assert translate_terms(query) == expected


def test_road_middle_phrase_still_selects_middle_relation():
    assert spatial_relation(prepare_query("lubang di tengah jalan")) == "middle"

