from scripts.run_yolo_predictions import answer

LEFT = ("D40", (0.0, 0.0, 100.0, 100.0), 0.05)
MIDDLE = ("D40", (400.0, 0.0, 500.0, 100.0), 0.30)
RIGHT = ("D40", (800.0, 0.0, 900.0, 100.0), 0.60)
CRACK = ("D00", (0.0, 500.0, 900.0, 600.0), 0.90)
RAW = [LEFT, MIDDLE, RIGHT, CRACK]


def boxes(prepared, mode, select_thr=0.0, raw=RAW):
    return [det.box for det in answer(raw, prepared, 1000, mode, select_thr)]


def test_yolo_mode_returns_named_class_by_score_and_ignores_position():
    assert boxes("leftmost pothole", "yolo") == [RIGHT[1], MIDDLE[1], LEFT[1]]


def test_hybrid_mode_applies_position_rule():
    assert boxes("leftmost pothole", "hybrid") == [LEFT[1]]


def test_fallback_mode_only_selects_among_confident_boxes():
    assert boxes("leftmost pothole", "hybrid-fallback", 0.1) == [MIDDLE[1]]


def test_fallback_mode_uses_best_box_when_none_is_confident():
    assert boxes("leftmost pothole", "hybrid-fallback", 0.95) == [RIGHT[1]]


def test_fallback_mode_keeps_every_box_without_position_word():
    assert boxes("pothole", "hybrid-fallback", 0.95) == [RIGHT[1], MIDDLE[1], LEFT[1]]


def test_no_damage_class_or_no_box_gives_no_detection():
    assert boxes("white car", "hybrid-fallback") == []
    assert boxes("leftmost pothole", "hybrid-fallback", raw=[CRACK]) == []
