import numpy as np
import pytest

from pweza.axes import horizontal_ticks, integer_ticks, log_limits, nice_limits, round_step


@pytest.mark.parametrize(
    ("span", "step"), [(61.4, 20.0), (1.0, 0.25), (0.07, 0.02), (100.0, 25.0), (3.9, 1.0), (4.0, 1.0), (4.1, 2.0)]
)
def test_the_step_is_the_smallest_round_one_with_at_most_four_intervals(span, step):
    assert round_step(span) == pytest.approx(step)
    assert span / round_step(span) <= 4 + 1e-9


@pytest.mark.parametrize(("span", "intervals"), [(0, 4), (-1, 4), (1, 0)])
def test_a_step_needs_a_positive_span_and_interval_count(span, intervals):
    with pytest.raises(ValueError, match="must be positive"):
        round_step(span, intervals)


def test_the_limits_reproduce_the_worked_example_of_the_fpqr_axis():
    limits = nice_limits([14.6, 71.4])
    assert (limits.bottom, limits.top, limits.ticks) == (10.0, 80.0, (20.0, 40.0, 60.0, 80.0))


def test_a_rate_is_fixed_to_the_unit_interval_whatever_the_data():
    limits = nice_limits([0.2, 0.9], unit_interval=True)
    assert (limits.bottom, limits.top, limits.ticks) == (0.0, 1.0, (0.0, 0.25, 0.5, 0.75, 1.0))


def test_an_error_starts_at_zero_and_its_ticks_never_show_negative_zero():
    limits = nice_limits([3.1, 9.8], from_zero=True)
    assert limits.bottom == 0.0 and limits.top >= 9.8
    assert str(limits.ticks[0]) == "0.0"


def test_floor_and_cap_bound_the_limits():
    limits = nice_limits([0.1, 0.95], floor=0.0, cap=1.0)
    assert limits.bottom >= 0.0 and limits.top <= 1.0


@pytest.mark.parametrize("values", [[1.0, 5.0, 9.0], [-40.0, -3.0], [1e-4, 5e-4], [1e6, 3e6], [2.0, 2.0]])
def test_the_data_always_lies_inside_the_limits_and_there_are_a_few_ticks(values):
    limits = nice_limits(values)
    assert limits.bottom <= min(values) and limits.top >= max(values)
    assert 2 <= len(limits.ticks) <= 6
    assert all(limits.bottom <= tick <= limits.top for tick in limits.ticks)


def test_several_arrays_and_missing_values_are_handled():
    assert nice_limits([1.0, np.nan], np.array([9.0])) == nice_limits([1.0, 9.0])


def test_an_axis_without_a_finite_value_is_refused():
    with pytest.raises(ValueError, match="at least one finite value"):
        nice_limits([np.nan])
    with pytest.raises(ValueError, match="at least one finite value"):
        nice_limits()


@pytest.mark.parametrize(
    ("low", "high", "expected"),
    [
        (1, 9, tuple(float(tick) for tick in range(1, 10))),
        (0, 100, (0.0, 20.0, 40.0, 60.0, 80.0, 100.0)),
        (3, 3, (3.0,)),
    ],
)
def test_whole_number_ticks_are_whole_and_at_most_eight_intervals(low, high, expected):
    assert integer_ticks(low, high) == expected


@pytest.mark.parametrize("bad", [(5, 1, 8), (1, 9, 0)])
def test_whole_number_ticks_refuse_a_reversed_range_and_no_intervals(bad):
    with pytest.raises(ValueError, match="need low <= high"):
        integer_ticks(*bad)


def test_a_fractional_axis_keeps_round_steps_inside_the_data_and_a_whole_one_never_shows_a_half():
    assert horizontal_ticks(np.array([0.5, 1.0, 2.5])) == (1.0, 2.0)
    assert all(tick == round(tick) for tick in horizontal_ticks(np.arange(1, 10)))


def test_log_limits_are_whole_powers_of_ten_with_a_tick_at_each():
    limits = log_limits([0.004, 0.6])
    assert (limits.bottom, limits.top) == (0.001, 1.0)
    assert limits.ticks == (0.001, 0.01, 0.1, 1.0)


def test_log_limits_of_values_on_a_power_of_ten_do_not_widen_and_one_decade_is_the_least():
    assert log_limits([0.01, 1.0]).ticks == (0.01, 0.1, 1.0)
    assert log_limits([5.0, 6.0]).ticks == (1.0, 10.0)


@pytest.mark.parametrize("values", [[0.0, 1.0], [-1.0, 2.0]])
def test_log_limits_refuse_a_value_that_is_not_above_zero(values):
    with pytest.raises(ValueError, match="above zero"):
        log_limits(values)


def test_log_limits_refuse_an_empty_axis():
    with pytest.raises(ValueError, match="at least one finite"):
        log_limits([np.nan])


def test_tick_text_writes_whole_numbers_without_a_separator_or_decimals():
    from pweza.axes import tick_text

    assert tick_text([2023, 2024.0, 0.25, 1_000_000]) == ["2023", "2024", "0.25", "1000000"]


def test_a_line_chart_of_years_gives_the_engine_its_own_tick_text():
    import pandas as pd

    import pweza as pw

    frame = pd.DataFrame({"year": [2023, 2024], "value": [1.0, 2.0]})
    specification = pw.line(frame, "year", "value", xticks=[2023, 2024], backend="letsplot").as_dict()
    scales = [scale for scale in specification["scales"] if scale.get("aesthetic") == "x"]
    assert scales[0]["labels"] == ["2023", "2024"]
