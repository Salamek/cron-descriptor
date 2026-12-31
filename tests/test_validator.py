import subprocess
import sys

import pytest

from cron_descriptor import FormatError
from cron_descriptor.ExpressionValidator import ExpressionValidator

"""
Tests validator
"""

valid = [
    "57,59 * * 1 * 1",
    "1,2,3-15 * * 1 * 1",
    "1-2,2,3-15 * * 1 * 1",
    "* 1,59 * 1 * 1",
    "* 1,2,3-15 * 1 * 1",
    "* 1-2,2,3-15 * 1 * 1",
    "* * 1 ? * *",
    "* 1-12 ? * *",
    "* 1/12 ? * *",
    "* 1-5/12 ? * *",
    "* 1,23 ? * *",
    "* 1,2,7-23 ? * *",
    "* 1-2,2,7-23 ? * *",
    "* * ? * *",
    "* * 1 * *",
    "* * 31 * *",
    "* * 1-2/31 * *",
    "* * 1,20 * *",
    "* * LW * *",
    "* * 1W * *",
    "* * 31W * *",
    "* * ? 1 *",
    "* * ? 12 *",
    "* * ? JAN *",
    "* * ? 1-12 *",
    "* * ? JAN-DEC *",
    "* * ? 1/12 *",
    "* * ? 1-5/12 *",
    "* * ? 1,2,3 *",
    "* * ? 1,Feb,3 *",
    "* * ? 1,5,6-12 *",
    "* * ? 1-2,5,6-12 *",
    "* * ? JAN-FEB,5,6-12 *",
    "* * ? * 0",
    "* * ? * 6",
    "* * ? * SUN",
    "* * ? * 0/6",
    "* * ? * 0-1/6",
    "* * ? * 0-1",
    "* * ? * MON-wed",
    "* * ? * MON-wed,sun,4",
    "* * ? * MON,3",
    "* * ? * 2L",
    "* * ? * 6L",
    "* * ? * L",
    "* * ? * l",
    "* * ? * 0#3",
    "* * ? * * 1970",
    "* * ? * * 2099",
    "* * ? * * 1970-2099",
    "* * ? * * 1970/129",
    "* * * ? * * 1970-2001/129",
    "* * * ? * * 1970,1971,2099",
    "* * * ? * * 1970-1971,1972,2000-2002",
    "* * * * * 2013",
]

invalid = [

    "0-59 * * 1 * 1",     # invalid DOW range
    "1-2/59 * * 1 * 1",   # invalid step
    "* * /31 * *",        # stray slash
    "* * ? * /6",         # stray slash
    "* * ? * * /129",     # stray slash
    "* /12 ? * *",        # stray slash
    "* * W21 * * 0/2",    # W before number
]

def test_validator_expression() -> None:
    for expression in valid:
        ExpressionValidator().validate(expression)


@pytest.mark.parametrize(("field", "token"), [(2, "L-3"), (2, "15W"), (3, "1"), (3, "JAN"), (4, "1"), (4, "MON")])  # type: ignore[untyped-decorator]
def test_malformed_lists_finish_validation(field: int, token: str) -> None:
    code = """
import sys
from cron_descriptor import FormatError
from cron_descriptor.ExpressionValidator import ExpressionValidator

fields = ["*", "*", "*", "*", "*"]
fields[int(sys.argv[1])] = ",".join([sys.argv[2]] * 1000) + "X"
try:
    ExpressionValidator().validate(" ".join(fields))
except FormatError:
    pass
else:
    raise AssertionError("Malformed list was accepted")
"""
    subprocess.run(  # noqa: S603
        [sys.executable, "-c", code, str(field), token],
        check=True,
        capture_output=True,
        timeout=5,
    )


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    [
        "* * * JAN,2,MAR-MAY,6-12 *",
        "* * * 1-2,mar,4,may-jun *",
        "* * * * SUN,1,TUE-THU,5-6",
        "* * * * 0-1,tue,3,thu-sat",
        "* * * * 1,L",
        "* * * * l,MON",
        "* * * * MON-WED,L,5-6",
        "* * * * " + ",".join(["L"] * 7),
        "* * * " + ",".join(["JAN"] * 12) + " *",
        "* * * * " + ",".join(["MON"] * 7),
    ],
)
def test_valid_month_and_weekday_lists(expression: str) -> None:
    ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    [
        "* * * JAN,,FEB *",
        "* * * JAN, *",
        "* * * ,JAN *",
        "* * * JAN,2-3X *",
        "* * * * MON,,TUE",
        "* * * * MON,",
        "* * * * ,MON",
        "* * * * MON,2-3X",
        "* * * * L,",
        "* * * * ,L",
        "* * * * 1,,L",
        "* * * * L-6,MON",
        "* * * * 1,L/2",
        "* * * * 1,LL",
        "* * * * L,8",
        "* * * * " + ",".join(["L"] * 8),
        "* * * " + ",".join(["JAN"] * 13) + " *",
        "* * * * " + ",".join(["MON"] * 8),
    ],
)
def test_invalid_month_and_weekday_lists(expression: str) -> None:
    with pytest.raises(FormatError):
        ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    ["* * * * 1#0", "* * * * MON#0", "0 0 9 ? * 5#0"],
)
def test_weekday_occurrence_starts_at_one(expression: str) -> None:
    with pytest.raises(FormatError, match="Accepted week value is 1~5"):
        ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    ["* * * * SAT-SUN", "* * * * sat-sun", "* * * * MON-SUN", "* * * * 6-0", "* * * * 7-0", "* * * * 5-0/2", "* * * * 1,6-0"],
)
def test_weekday_range_can_end_on_sunday(expression: str) -> None:
    # Sunday is 0 or 7, so a range that ends on 0 ends at 7, as in cron
    ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    ["* * * * SAT-MON", "* * * * 6-1", "* * * * 7-1", "* * * * 5-1/2"],
)
def test_weekday_range_past_sunday_is_invalid(expression: str) -> None:
    with pytest.raises(FormatError, match="Invalid range"):
        ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    [
        "*/0 * * * *",
        "1/0 * * * *",
        "1-5/0 * * * *",
        "* */0 * * *",
        "* * */0 * *",
        "* * * */0 *",
        "* * * * */0",
        "* * ? * 1-3/0",
        "0 * * ? * * */0",
    ],
)
def test_step_of_zero_is_invalid(expression: str) -> None:
    with pytest.raises(FormatError, match="Accepted increment value range is 1~"):
        ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    ["* * * jan *", "* * * Jan *", "* * * jan-mar *", "* * * Jan-MAR *", "* * * jan-mar,jun *"],
)
def test_month_names_in_any_case(expression: str) -> None:
    ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    ["* * * foo *", "* * * jan-foo *", "* * * mar-jan *", "* * * foo-mar *"],
)
def test_invalid_month_names_in_any_case(expression: str) -> None:
    with pytest.raises(FormatError):
        ExpressionValidator().validate(expression)



@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    ["* * W * *", "* * w * *", "0 0 * * * W"],
)
def test_weekday_without_a_day_is_invalid(expression: str) -> None:
    with pytest.raises(FormatError):
        ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    ["* * LW * *", "* * WL * *", "* * wl * *", "* * 1W * *", "* * W21 * *"],
)
def test_weekday_of_the_month_is_valid(expression: str) -> None:
    ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    ["0 0 L-0 * *", "0 0 l-0 * *", "0 0 L-1 * *", "0 0 L-15 * *", "0 0 L-30 * *"],
)
def test_last_day_offset_from_zero_to_thirty_is_valid(expression: str) -> None:
    ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    ["0 0 L-31 * *", "0 0 l-31 * *", "0 0 L-32 * *", "0 0 L-99 * *"],
)
def test_last_day_offset_past_thirty_is_invalid(expression: str) -> None:
    with pytest.raises(FormatError, match="Accepted last day offset value is 0~30"):
        ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    ["* * * * MON,XXX", "* * * * XXX-MON,TUE", "* * * FOO,JAN *", "* * * JAN-FOO,MAR *"],
)
def test_unknown_name_in_a_list_is_invalid(expression: str) -> None:
    with pytest.raises(FormatError):
        ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    ["0 0 1-5,10-15 * *", "0 0 1,10-15 * *", "0 0 1-5,10 * *", "0 0 1-5,10-15,20 * *"],
)
def test_ranges_in_a_day_of_month_list_are_valid(expression: str) -> None:
    ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    ["0 0 1-5,10-32 * *", "0 0 0-5,10-15 * *", "0 0 1-5,15-10 * *", "0 0 5-1,10 * *"],
)
def test_invalid_ranges_in_a_day_of_month_list_are_invalid(expression: str) -> None:
    with pytest.raises(FormatError):
        ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    [
        "0 0 L,15 * *",
        "0 0 1,l * *",
        "0 0 L-2,15 * *",
        "0 0 1,L-3 * *",
        "0 0 L-0,L-30 * *",
        "0 0 1-5,L * *",
        "0 0 LW,15 * *",
        "0 0 1,WL * *",
        "0 0 15W,20 * *",
        "0 0 1,W15 * *",
        "0 0 1W,15W,L * *",
    ],
)
def test_last_day_and_weekday_items_in_a_day_of_month_list_are_valid(expression: str) -> None:
    ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("expression", "message"),
    [
        ("0 0 L-31,15 * *", "Accepted last day offset value is 0~30"),
        ("0 0 1,L-99 * *", "Accepted last day offset value is 0~30"),
        ("0 0 32W,1 * *", "values must be between 1 and 31"),
        ("0 0 1,W0 * *", "values must be between 1 and 31"),
        ("0 0 L,W * *", "Illegal Expression Format"),
        ("0 0 1,LL * *", "Illegal Expression Format"),
        ("0 0 L-,1 * *", "Illegal Expression Format"),
        ("0 0 L/2,1 * *", "Illegal Expression Format"),
    ],
)
def test_invalid_last_day_and_weekday_items_in_a_day_of_month_list_are_invalid(expression: str, message: str) -> None:
    with pytest.raises(FormatError, match=message):
        ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    ["5 7 1 * * 2016/4", "23 12 * JAN-MAR * 2013-2021/2"],
)
def test_six_fields_accept_stepped_years(expression: str) -> None:
    ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    ["30 9 15 jan-mar * *", "0 9 * * MON-FRI */2", "0 9 * * fri#2 *", "30 15 10 * JAN MON"],
)
def test_six_fields_with_month_or_weekday_names(expression: str) -> None:
    ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    ["5 7 1 * * 2016/0", "5 7 ? * * 2016/0", "5 7 ? * * */0"],
)
def test_six_fields_validate_the_detected_year(expression: str) -> None:
    with pytest.raises(FormatError, match=r"\(Year\) Accepted increment value range"):
        ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    [
        "0 0,6-23/2 * * *",
        "0 8-21/3,21 * * *",
        "0 */2,5 * * *",
        "0 9/4,1 * * *",
        "*/5,7 * * * *",
        "0-30/5,45 * * * *",
        "5,10/15 * * * *",
        "*/10,5 0 * * * *",
    ],
)
def test_steps_in_a_time_list_are_valid(expression: str) -> None:
    ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    [
        "0 0,6-24/2 * * *",
        "0 0,23-6/2 * * *",
        "0 0,6-23/0 * * *",
        "*/5,60 * * * *",
        "0-30/5,45-40 * * * *",
        "*/60,5 0 * * * *",
        "0 0,6-23/ * * *",
    ],
)
def test_invalid_steps_in_a_time_list_are_invalid(expression: str) -> None:
    with pytest.raises(FormatError):
        ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    [
        "0 0 1-10/2,15 * *",
        "0 0 */5,31 * *",
        "0 0 15,1/10 * *",
        "0 0 * 1-6/2,12 *",
        "0 0 * */3,DEC *",
        "0 0 * JAN-MAR,8/2 *",
        "0 0 * * 1-5/2,0",
        "0 0 * * */2,SUN",
        "0 0 * * MON-WED,0/3",
        "0 0 0 1 1 ? 2020-2030/2,2040",
        "0 0 0 1 1 ? */4,2030",
        "0 0 0 1 1 ? 2040,2020/4",
        "0 0 0 1 1 ? 1/4,2040",
        "0 0 0 1 1 ? 2040,0/4",
    ],
)
def test_steps_in_a_date_list_are_valid(expression: str) -> None:
    ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    [
        "0 0 1-32/2,15 * *",
        "0 0 10-1/2,15 * *",
        "0 0 1-10/0,15 * *",
        "0 0 1-10/,15 * *",
        "0 0 * 1-13/2,12 *",
        "0 0 * 6-1/2,12 *",
        "0 0 * */13,12 *",
        "0 0 * * 1-8/2,0",
        "0 0 * * 5-1/2,0",
        "0 0 * * */0,1",
        "0 0 0 1 1 ? 2020-2100/2,2040",
        "0 0 0 1 1 ? 2030-2020/2,2040",
        "0 0 0 1 1 ? */130,2030",
        "0 0 0 1 1 ? 1/130,2040",
        "0 0 0 1 1 ? 1/0,2040",
        "0 0 0 1 1 ? 12/4,2040",
    ],
)
def test_invalid_steps_in_a_date_list_are_invalid(expression: str) -> None:
    with pytest.raises(FormatError):
        ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    [
        "0 0 * JAN-JUN/2 *",
        "0 0 * jan-jun/2 *",
        "0 0 * JAN/2 *",
        "0 0 * JAN-DEC/12 *",
        "0 0 * 1,JAN-JUN/2 *",
        "0 0 * JAN-JUN/2,DEC *",
        "0 0 * * MON-FRI/2",
        "0 0 * * mon-fri/2",
        "0 0 * * MON/2",
        "0 0 * * SUN/2",
        "0 0 * * SUN-SAT/7",
        "0 0 * * 0,MON-FRI/2",
        "0 0 * * MON-FRI/2,SUN",
    ],
)
def test_steps_after_names_are_valid(expression: str) -> None:
    # A name takes a step like its number, so JAN-JUN/2 is checked like 1-6/2
    ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("expression", "message"),
    [
        ("0 0 * JUN-JAN/2 *", "Invalid range"),
        ("0 0 * 1,JUN-JAN/2 *", "Invalid range"),
        ("0 0 * * FRI-MON/2", "Invalid range"),
        ("0 0 * * 0,FRI-MON/2", "Invalid range"),
        ("0 0 * JAN-JUN/0 *", "Accepted increment value range"),
        ("0 0 * JAN/13 *", "Accepted increment value range"),
        ("0 0 * * MON-FRI/0", "Accepted increment value range"),
        ("0 0 * * MON/8", "Accepted increment value range"),
        ("0 0 * JAN-FOO/2 *", "Invalid Month value"),
        ("0 0 * * FOO/2", "Invalid value"),
    ],
)
def test_invalid_steps_after_names_are_invalid(expression: str, message: str) -> None:
    with pytest.raises(FormatError, match=message):
        ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    [
        "0 0 * JAN-JUN,DEC *",
        "0 0 * 1,JAN-DEC *",
        "0 0 * jan-mar,oct-dec *",
        "0 0 * * 1,MON-FRI",
        "0 0 * * mon-wed,fri-sun",
        "0 0 * * 1,SAT-SUN",
        "0 0 * * SAT-SUN,1",
        "0 0 * * 1,MON-FRI/2",
        "0 0 * * 1,FRI-SUN/2",
    ],
)
def test_name_ranges_in_a_list_are_valid(expression: str) -> None:
    ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    [
        "0 0 * 1,JUN-JAN *",
        "0 0 1 1,DEC-JAN *",
        "0 0 * dec-jan,1 *",
        "0 0 * DEC-JAN/2,1 *",
        "0 0 * * 1,SAT-MON",
        "0 0 * * 1,FRI-MON",
        "0 0 * * sat-mon,1",
        "0 0 * * 1,SAT-MON/2",
    ],
)
def test_reversed_name_ranges_in_a_list_are_invalid(expression: str) -> None:
    # A list item is checked as on its own, so 1,SAT-MON fails like SAT-MON
    with pytest.raises(FormatError, match="Invalid range"):
        ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    [
        "0 0 * JAN-6 *",
        "0 0 * 3-DEC *",
        "0 0 * jan-6 *",
        "0 0 * 1-MAR/2 *",
        "0 0 * JAN-12/3 *",
        "0 0 * 1-MAR,DEC *",
        "0 0 * 12,JAN-6/2 *",
        "0 0 * * 1-FRI",
        "0 0 * * MON-5",
        "0 0 * * 1-fri",
        "0 0 * * 1-FRI/2",
        "0 0 * * MON-5/2",
        "0 0 * * 0,1-FRI",
        "0 0 * * MON-5/2,0",
        "0 0 * * SAT-0",
        "0 0 * * 6-SUN",
        "0 0 * * 1,5-SUN",
        "0 0 * * 0-SAT",
        "0 0 * * SUN-7",
    ],
)
def test_ranges_mixing_a_name_and_a_number_are_valid(expression: str) -> None:
    # Each end can be a name or a number, as in cron, so 1-FRI is checked like 1-5
    ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("expression", "message"),
    [
        ("0 0 * DEC-3 *", "Invalid range"),
        ("0 0 * 12-JAN *", "Invalid range"),
        ("0 0 * 6-JAN/2 *", "Invalid range"),
        ("0 0 * 1,DEC-3 *", "Invalid range"),
        ("0 0 * * FRI-1", "Invalid range"),
        ("0 0 * * 5-MON", "Invalid range"),
        ("0 0 * * SAT-1/2", "Invalid range"),
        ("0 0 * * 0,FRI-1", "Invalid range"),
        ("0 0 * 0-MAR *", "values must be between 1 and 12"),
        ("0 0 * JAN-13 *", "values must be between 1 and 12"),
        ("0 0 * * 8-SUN", "values must be between 0 and 7"),
        ("0 0 * JAN-6/13 *", "Accepted increment value range"),
        ("0 0 * * MON-5/0", "Accepted increment value range"),
        ("0 0 * 1-FOO *", "Invalid value"),
        ("0 0 * * FOO-5", "Invalid value"),
        ("0 0 * * 1,1-FOO", "Invalid value"),
    ],
)
def test_invalid_ranges_mixing_a_name_and_a_number_are_invalid(expression: str, message: str) -> None:
    with pytest.raises(FormatError, match=message):
        ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    [
        "0 0 * 100-DEC *",
        "0 0 * JAN-6-9 *",
        "0 0 * JAN-6/100 *",
        "0 0 * * 10-FRI",
        "0 0 * * 1-FRIDAY",
        "0 0 * * MO-5",
        "0 0 * * 1-L",
        "0 0 * * MON-5#2",
    ],
)
def test_malformed_ranges_mixing_a_name_and_a_number_are_invalid(expression: str) -> None:
    with pytest.raises(FormatError, match="Illegal Expression Format"):
        ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    [
        "0 0 * * MONL",
        "0 0 * * monl",
        "0 0 * * SATL",
        "0 0 * * 5L,6L",
        "0 0 * * MONL,FRIL",
        "0 0 * * 5#3,6#2",
        "0 0 * * MON#3,FRI#2",
        "0 0 * * 5L,MON",
        "0 0 * * 5#3,MON",
        "0 0 * * L,5L",
        "0 0 * * 1,5L,6#2",
    ],
)
def test_last_and_nth_weekdays_are_valid(expression: str) -> None:
    # The descriptor describes these, so the validator accepts a name with L
    # like its number and L/# items inside a list, each checked on its own
    ExpressionValidator().validate(expression)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("expression", "message"),
    [
        ("0 0 * * FOOL", "Invalid value"),
        ("0 0 * * 5L,8L", "values must be between 0 and 7"),
        ("0 0 * * 5L,FOOL", "Invalid value"),
        ("0 0 * * 5#6,6#2", "Accepted week value"),
        ("0 0 * * 5#0,6#2", "Accepted week value"),
        ("0 0 * * MON#6,FRI#2", "Accepted week value"),
        ("0 0 * * 1,2,3,4,5,6,7,5L", "Exceeded maximum number"),
    ],
)
def test_invalid_last_and_nth_weekdays_are_invalid(expression: str, message: str) -> None:
    with pytest.raises(FormatError, match=message):
        ExpressionValidator().validate(expression)
