"""Stage 1 legend clearance: uv run --with pytest --with pillow pytest design/concept"""

import pytest

from clearance import EDGE_GAP, _edge_distance, _glyphs, problems, scale_numerals
from layout import BY_ID, DEMI_DIGITS, plate_shapes


def test_scale_numerals_clear_ticks_plate_edges_and_lettering():
    assert problems() == []


@pytest.mark.parametrize("dial", ["loudness_attack", "loudness_decay",
                                  "filter_attack", "filter_decay"])
def test_time_scales_print_every_value(dial):
    assert [v for v, _ in scale_numerals(BY_ID[dial])] == [".01", ".2", ".6", "1", "5", "10"]


def test_loudness_attack_scale_stays_on_the_amplifier_plate():
    # The round-3 critic Major: .2 and .01 ran into the jigsaw divider on the left.
    plate = dict(plate_shapes())["amplifier"]
    for value, box in scale_numerals(BY_ID["loudness_attack"]):
        assert _edge_distance(box, plate) >= EDGE_GAP, value


@pytest.mark.parametrize("ch", sorted(DEMI_DIGITS))
def test_digit_table_matches_the_vendored_font(ch):
    left, right, advance, _ = _glyphs(ch)
    table = DEMI_DIGITS[ch]
    assert table[0] == pytest.approx(left, abs=.002)
    assert table[1] == pytest.approx(right, abs=.002)
    assert table[2] == pytest.approx(advance, abs=.002)
