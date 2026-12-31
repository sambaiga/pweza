import math

import matplotlib.figure
import pytest

import pweza as pw
from pweza.diagrams import gauge_layout

SPAN = (1.0, 1.14)


def needle_angle(layout) -> float:
    """Degrees anticlockwise from the right of the needle, the rule that ends at the hub's centre."""
    needle = layout.rules[-1]
    return math.degrees(math.atan2(needle.end[1] - needle.start[1], needle.end[0] - needle.start[0]))


def test_the_low_end_of_the_scale_is_at_the_left_and_the_high_end_at_the_right():
    assert needle_angle(gauge_layout(1.0, limit=1.10, span=SPAN)) == pytest.approx(180.0)
    assert needle_angle(gauge_layout(1.14, limit=1.10, span=SPAN)) == pytest.approx(0.0, abs=1e-9)
    assert needle_angle(gauge_layout(1.07, limit=1.10, span=SPAN)) == pytest.approx(90.0)


def test_a_reading_beyond_the_span_is_held_to_the_end_of_the_scale():
    assert needle_angle(gauge_layout(2.0, limit=1.10, span=SPAN)) == pytest.approx(0.0, abs=1e-9)


def test_the_scale_changes_colour_at_the_limit():
    layout = gauge_layout(1.05, limit=1.10, span=SPAN)
    below, beyond = layout.shapes[:2]
    assert below.role == "muted" and beyond.role == "highlight"
    assert below.start == pytest.approx(beyond.end) and below.end == 180.0 and beyond.start == 0.0


def test_a_band_adds_a_wedge_in_the_needles_role():
    plain = gauge_layout(1.05, limit=1.10, span=SPAN, role="support")
    banded = gauge_layout(1.05, limit=1.10, span=SPAN, role="support", band=(1.03, 1.08))
    assert len(banded.shapes) == len(plain.shapes) + 1
    assert any(shape.kind == "wedge" and shape.role == "support" for shape in banded.shapes)


@pytest.mark.parametrize(
    ("keywords", "message"),
    [
        ({"span": (1.2, 1.0), "limit": 1.1}, "must run from a low to a higher value"),
        ({"span": SPAN, "limit": 2.0}, "limit 2.0 lies outside"),
        ({"span": SPAN, "limit": 1.1, "band": (1.0, 3.0)}, "band"),
    ],
)
def test_an_impossible_scale_is_refused(keywords, message):
    with pytest.raises(ValueError, match=message):
        gauge_layout(1.05, **keywords)


def test_the_builder_draws_a_figure():
    assert isinstance(pw.gauge(1.05, limit=1.10, span=SPAN, label="1.05"), matplotlib.figure.Figure)
