# The MIT License (MIT)
#
# Copyright (c) 2016 Adam Schubert
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

import re

import pytest

from cron_descriptor import DescriptionTypeEnum, ExpressionDescriptor, FormatError, MissingFieldError, Options

"""
Tests that Exceptions are/not properly raised
"""

def test_empty_cron_expression_exception(options: Options) -> None:
    with pytest.raises(MissingFieldError):
        ExpressionDescriptor("", options)

def test_invalid_cron_expression_exception(options: Options) -> None:
    with pytest.raises(FormatError):
        ExpressionDescriptor("INVALID", options)

def test_invalid_syntax_exception(options: Options) -> None:
    ceh = ExpressionDescriptor("* $ * * *", options)
    with pytest.raises(FormatError):
        ceh.get_description(DescriptionTypeEnum.FULL)


def test_invalid_syntax_exception_message(options: Options) -> None:
    ceh = ExpressionDescriptor("* $ * * *", options)
    with pytest.raises(FormatError, match=r"^An error occurred when generating the expression description"):
        ceh.get_description(DescriptionTypeEnum.FULL)

@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("locale_code", "message"),
    [
        ("cs_CZ", "Nastala chyba při generování popisu výrazu"),
        ("es_ES", "Ocurrió un error mientras se generaba la descripción de la expresión"),
        ("th_TH", "เกิดข้อผิดพลาดเมื่อสร้างคําอธิบายนิพจน์ ตรวจสอบไวยากรณ์นิพจน์ cron"),
    ],
)
def test_invalid_syntax_exception_message_translated(locale_code: str, message: str) -> None:
    ceh = ExpressionDescriptor("* $ * * *", Options(locale_code=locale_code))
    with pytest.raises(FormatError, match=f"^{message}"):
        ceh.get_description(DescriptionTypeEnum.FULL)

def test_day_of_week_zero_with_start_index_zero_false_exception(options: Options) -> None:
    options.day_of_week_start_index_zero = False
    with pytest.raises(FormatError):
        ExpressionDescriptor("* * * * 0", options).get_description(DescriptionTypeEnum.FULL)

def test_day_of_week_out_of_range_with_start_index_zero_false_exception(options: Options) -> None:
    options.day_of_week_start_index_zero = False
    with pytest.raises(FormatError):
        ExpressionDescriptor("* * * * 8", options).get_description(DescriptionTypeEnum.FULL)


@pytest.mark.parametrize("one_based", [False, True])  # type: ignore[untyped-decorator]
@pytest.mark.parametrize("weekday", ["8", "10", "1,10", "1-10", "10L", "10#2", "10/2"])  # type: ignore[untyped-decorator]
def test_out_of_range_weekday_tokens(weekday: str, *, one_based: bool) -> None:
    with pytest.raises(FormatError, match=r"Day of week '(8|10)' is out of range"):
        ExpressionDescriptor(f"0 0 * * {weekday}", locale_code="en_US", day_of_week_start_index_zero=not one_based)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("expression", "message"),
    [
        ("60 * * * * *", "Second '60' is out of range.  Expected values are 0-59."),
        ("60 * * * *", "Minute '60' is out of range.  Expected values are 0-59."),
        ("-1 * * * *", "Minute '-1' is out of range.  Expected values are 0-59."),
        ("0 24 * * *", "Hour '24' is out of range.  Expected values are 0-23."),
        ("0 9-24 * * *", "Hour '24' is out of range.  Expected values are 0-23."),
        ("0 1,25/2 * * *", "Hour '25' is out of range.  Expected values are 0-23."),
        ("0 0 0 * *", "Day of month '0' is out of range.  Expected values are 1-31."),
        ("0 0 32 * *", "Day of month '32' is out of range.  Expected values are 1-31."),
        ("0 0 * 0 *", "Month '0' is out of range.  Expected values are 1-12."),
        ("0 0 * 13 *", "Month '13' is out of range.  Expected values are 1-12."),
    ],
)
def test_out_of_range_values(expression: str, message: str) -> None:
    with pytest.raises(FormatError, match=f"^Error: {re.escape(message)}$"):
        ExpressionDescriptor(expression, locale_code="en_US").get_description()


@pytest.mark.parametrize("expression", ["59 59 23 31 12 *", "0 0 0 1 1 *", "0 22-2 * * *", "00 00 01 01 *"])  # type: ignore[untyped-decorator]
def test_values_at_the_ends_of_the_ranges(expression: str) -> None:
    assert ExpressionDescriptor(expression, locale_code="en_US").get_description()


@pytest.mark.parametrize("weekday", ["1#0", "1#6", "1#9", "MON#0", "5#7", "1#", "1#a", "1#-1", "1#2,3#0", "1#10"])  # type: ignore[untyped-decorator]
def test_out_of_range_weekday_occurrence(weekday: str) -> None:
    with pytest.raises(FormatError, match=r"Weekday occurrence '.*' is out of range"):
        ExpressionDescriptor(f"0 0 * * {weekday}", locale_code="en_US")


@pytest.mark.parametrize(("weekday", "expected"), [("1#1", "first"), ("MON#2", "second"), ("1#5", "fifth"), ("1#3,2#4", "third"), ("1#02", "second")])  # type: ignore[untyped-decorator]
def test_weekday_occurrence_one_to_five(weekday: str, expected: str) -> None:
    assert expected in ExpressionDescriptor(f"0 0 * * {weekday}", locale_code="en_US").get_description()


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "day",
    ["W", "0W", "32W", "100W", "W0", "W32", "L-31", "L-32", "L-x", "L-3W", "15W-20", "1,W", "W,1", "15W,32W", "L-"],
)
def test_invalid_day_of_month_special_tokens(day: str) -> None:
    descriptor = ExpressionDescriptor(f"0 0 {day} * *", locale_code="en_US")
    with pytest.raises(FormatError, match=r"Day of month '.*' is not valid"):
        descriptor.get_description()
    with pytest.raises(FormatError, match=r"Day of month '.*' is not valid"):
        descriptor.get_description(DescriptionTypeEnum.DAYOFMONTH)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("day", "expected"),
    [
        ("LW", "last weekday"),
        ("lw", "last weekday"),
        ("L-0", "on the last day of the month"),
        ("L-1", "1 days before"),
        ("L-30", "30 days before"),
        ("1W", "first weekday"),
        ("15W", "nearest day 15"),
        ("W15", "nearest day 15"),
        ("31W", "nearest day 31"),
        ("1,L", "last day"),
        ("1,LW", "on day 1 of the month and on the last weekday of the month"),
        ("20,15W", "on day 20 of the month and on the weekday nearest day 15 of the month"),
        ("15W,20", "on day 20 of the month and on the weekday nearest day 15 of the month"),
        ("1W,15W", "on the first weekday of the month and on the weekday nearest day 15 of the month"),
    ],
)
def test_valid_day_of_month_special_tokens(day: str, expected: str) -> None:
    assert expected in ExpressionDescriptor(f"0 0 {day} * *", locale_code="en_US").get_description()


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    "expression",
    ["*/0 * * * *", "* */0 * * *", "*/ * * * *", "/5 * * * *", "5/ * * * *", "1//2 * * * *", "*/x * * * *", "0 0 * */0 *", "1,*/0 * * * *", "0 0 * */JAN *", "0 0 * * */MON"],
)
def test_invalid_step(expression: str) -> None:
    with pytest.raises(FormatError, match=r"^Error: Step "):
        ExpressionDescriptor(expression).get_description()


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("expression", "description_type", "cause"),
    [
        ("* $ * * *", DescriptionTypeEnum.HOURS, ValueError),
        ("* $ * * *", DescriptionTypeEnum.TIMEOFDAY, ValueError),
        ("* $ * * *", DescriptionTypeEnum.FULL, ValueError),
        ("0 0 * $ *", DescriptionTypeEnum.MONTH, ValueError),
        ("0 0 * $ *", DescriptionTypeEnum.FULL, ValueError),
        ("0 0 * * BAD", DescriptionTypeEnum.DAYOFWEEK, ValueError),
    ],
)
@pytest.mark.parametrize("locale_code", ["en_US", "cs_CZ"])  # type: ignore[untyped-decorator]
def test_description_conversion_errors(expression: str, description_type: DescriptionTypeEnum, cause: type[Exception], locale_code: str) -> None:
    descriptor = ExpressionDescriptor(expression, locale_code=locale_code)
    message = "An error occurred" if locale_code == "en_US" else "Nastala chyba"
    with pytest.raises(FormatError, match=f"^{message}") as error:
        descriptor.get_description(description_type)
    assert isinstance(error.value.__cause__, cause)
