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

import pytest

from cron_descriptor import Options, get_description

"""
Tests formatted cron expressions
"""

def test_every_minute(options: Options) -> None:
    assert get_description("* * * * *", options) == "Every minute"

def test_every1_minute(options: Options) -> None:
    assert get_description("*/1 * * * *", options) == "Every minute"
    assert get_description("0 0/1 * * * ?", options) == "Every minute"

def test_every_hour(options: Options) -> None:
    assert get_description("0 0 * * * ?", options) == "Every hour"
    assert get_description("0 0 0/1 * * ?", options) == "Every hour"

def test_time_of_day_certain_days_of_week(options: Options) -> None:
    assert get_description("0 23 ? * MON-FRI", options) == "At 11:00 PM, Monday through Friday"

def test_every_second(options: Options) -> None:
    assert get_description("* * * * * *", options) == "Every second"

def test_every45_seconds(options: Options) -> None:
    assert get_description("*/45 * * * * *", options) == "Every 45 seconds"

def test_every5_minutes(options: Options) -> None:
    assert get_description("*/5 * * * *", options) == "Every 5 minutes"
    assert get_description("0 0/10 * * * ?", options) == "Every 10 minutes"

def test_every5_minutes_on_the_second(options: Options) -> None:
    assert get_description("0 */5 * * * *", options) == "Every 5 minutes"

def test_weekdays_at_time(options: Options) -> None:
    assert get_description("30 11 * * 1-5", options) == "At 11:30 AM, Monday through Friday"

def test_daily_at_time(options: Options) -> None:
    assert get_description("30 11 * * *", options) == "At 11:30 AM"

def test_minute_span(options: Options) -> None:
    assert get_description("0-10 11 * * *", options) == "Every minute between 11:00 AM and 11:10 AM"

def test_one_month_only(options: Options) -> None:
    assert get_description("* * * 3 *", options) == "Every minute, only in March"

def test_two_months_only(options: Options) -> None:
    assert get_description("* * * 3,6 *", options) == "Every minute, only in March and June"

def test_two_times_each_afternoon(options: Options) -> None:
    assert get_description("30 14,16 * * *", options) == "At 02:30 PM and 04:30 PM"

def test_three_times_daily(options: Options) -> None:
    assert get_description("30 6,14,16 * * *", options) == "At 06:30 AM, 02:30 PM and 04:30 PM"

def test_once_a_week(options: Options) -> None:
    assert get_description("46 9 * * 1", options) == "At 09:46 AM, only on Monday"

def test_day_of_month(options: Options) -> None:
    assert get_description("23 12 15 * *", options) == "At 12:23 PM, on day 15 of the month"

def test_month_name(options: Options) -> None:
    assert get_description("23 12 * JAN *", options) == "At 12:23 PM, only in January"

def test_lowercase_month_name(options: Options) -> None:
    assert get_description("23 12 * jan *", options) == "At 12:23 PM, only in January"

def test_day_of_month_with_question_mark(options: Options) -> None:
    assert get_description("23 12 ? JAN *", options) == "At 12:23 PM, only in January"

def test_month_name_range2(options: Options) -> None:
    assert get_description("23 12 * JAN-FEB *", options) == "At 12:23 PM, January through February"

def test_month_name_range3(options: Options) -> None:
    assert get_description("23 12 * JAN-MAR *", options) == "At 12:23 PM, January through March"

def test_day_of_week_name(options: Options) -> None:
    assert get_description("23 12 * * SUN", options) == "At 12:23 PM, only on Sunday"

def test_day_of_week_name_lowercase(options: Options) -> None:
    assert get_description("23 12 * * sun", options) == "At 12:23 PM, only on Sunday"

def test_day_of_week_range(options: Options) -> None:
    assert get_description("*/5 15 * * MON-FRI", options) == "Every 5 minutes, between 03:00 PM and 03:59 PM, Monday through Friday"

def test_day_of_week_range_lowercase(options: Options) -> None:
    assert get_description("*/5 15 * * MoN-fri", options) == "Every 5 minutes, between 03:00 PM and 03:59 PM, Monday through Friday"

def test_day_of_week_once_in_month(options: Options) -> None:
    assert get_description("* * * * MON#3", options) == "Every minute, on the third Monday of the month"

def test_day_of_week_once_in_month_fourth(options: Options) -> None:
    assert get_description("36 12 * * 2#4", options) == "At 12:36 PM, on the fourth Tuesday of the month"

def test_day_of_month_and_day_of_week_uses_or(options: Options) -> None:
    assert get_description("* * 2 * 1", options) == "Every minute, on day 2 of the month, or on Monday"

def test_day_of_month_step_and_day_of_week_uses_only_on(options: Options) -> None:
    # "*/2" still starts with "*", so this hits cron's asterisk bug (crontab.guru/cron-bug.html):
    # real cron ANDs it with day-of-week instead of ORing it, unlike a plain list such as "1,15".
    assert get_description("* * */2 * 1", options) == "Every minute, every 2 days, only on Monday"

def test_day_of_month_list_and_day_of_week_uses_or(options: Options) -> None:
    assert get_description("30 4 1,15 * FRI", options) == \
        "At 04:30 AM, on day 1 and 15 of the month, or on Friday"


def test_day_of_month_and_day_of_week_range_or_step_uses_or(options: Options) -> None:
    # cron ORs a lone range or step with the day of the month just like a lone day,
    # e.g. "0 0 1 * 1-5" also runs on the 1st when it is a Sunday
    assert get_description("0 0 1 * 1-5", options) == "At 12:00 AM, on day 1 of the month, or on Monday through Friday"
    assert get_description("0 0 1,15 * MON-FRI", options) == (
        "At 12:00 AM, on day 1 and 15 of the month, or on Monday through Friday"
    )
    assert get_description("0 0 1 * 1-5/2", options) == (
        "At 12:00 AM, on day 1 of the month, or on every 2 days of the week, Monday through Friday"
    )
    assert get_description("0 0 1 * 1-3,5L", options) == (
        "At 12:00 AM, on day 1 of the month, or on Monday through Wednesday and on the last Friday of the month"
    )
    # A day of the month starting with "*" is still ANDed (cron's asterisk bug)
    assert get_description("0 0 */2 * 1-5", options) == "At 12:00 AM, every 2 days, Monday through Friday"
    assert get_description("0 0 * * 1-5", options) == "At 12:00 AM, Monday through Friday"


def test_day_of_month_step_starting_on_day_one_and_day_of_week_uses_or(options: Options) -> None:
    # "1/2" is described like "*/2", but it does not start with "*", so cron ORs it with the
    # day of the week, like "1-31/2" or "2/2"
    assert get_description("0 0 1/2 * MON", options) == "At 12:00 AM, every 2 days, or on Monday"
    assert get_description("0 0 1/2 * 1-5", options) == "At 12:00 AM, every 2 days, or on Monday through Friday"
    assert get_description("0 0 1/2,15 * MON", options) == (
        "At 12:00 AM, every 2 days and on day 15 of the month, or on Monday"
    )
    # "1/1" matches every day, so either field matching is every day
    assert get_description("0 0 1/1 * MON", options) == "At 12:00 AM"
    # Without a restricted day of the week, there is nothing to OR it with
    assert get_description("0 0 1/2 * *", options) == "At 12:00 AM, every 2 days"


def test_day_of_week_step_starting_on_sunday_one_indexed_and_day_of_month_uses_or(options: Options) -> None:
    # With one-based weekdays, "1/2" is also described like "*/2" but is ORed with the day of the month
    options.day_of_week_start_index_zero = False
    assert get_description("0 0 1 * 1/2", options) == "At 12:00 AM, on day 1 of the month, or on every 2 days of the week"
    assert get_description("0 0 1 * 1/1", options) == "At 12:00 AM"
    assert get_description("0 0 1 * */2", options) == "At 12:00 AM, on day 1 of the month, only on every 2 days of the week"


def test_day_of_week_step_after_last_or_nth_weekday_uses_or(options: Options) -> None:
    # cron decides between AND and OR by the first character of the whole field: "5L,*/2"
    # does not start with "*", so it is ORed with the day of the month
    assert get_description("0 0 1 * 5L,*/2", options) == (
        "At 12:00 AM, on day 1 of the month, or on every 2 days of the week and on the last Friday of the month"
    )
    assert get_description("0 0 1 * 1#2,*/2", options) == (
        "At 12:00 AM, on day 1 of the month, or on every 2 days of the week and on the second Monday of the month"
    )
    # "*/2,5L" starts with "*", so it is ANDed (cron's asterisk bug)
    assert get_description("0 0 1 * */2,5L", options) == (
        "At 12:00 AM, on day 1 of the month, only on every 2 days of the week and on the last Friday of the month"
    )
    assert get_description("0 0 1 * */2,1#2", options) == (
        "At 12:00 AM, on day 1 of the month, only on every 2 days of the week and on the second Monday of the month"
    )


def test_weekday_step_includes_sunday(options: Options) -> None:
    assert get_description("0 0 12 ? * FRI/2", options) == "At 12:00 PM, every 2 days of the week, Friday through Sunday"

def test_weekday_step_selects_range_start(options: Options) -> None:
    assert get_description("0 0 12 ? * WED-FRI/3", options) == "At 12:00 PM, only on Wednesday"

def test_weekday_step_applies_to_its_list_item(options: Options) -> None:
    assert get_description("0 0 12 ? * TUE,FRI/4", options) == "At 12:00 PM, only on Tuesday and Friday"

def test_every_x_days_of_the_week_range_ending_on_sunday(options: Options) -> None:
    # 7 is Sunday at the end of an inclusive weekday range.
    assert get_description("0 0 12 ? * 1-7/2", options) == "At 12:00 PM, every 2 days of the week, Monday through Sunday"
    assert get_description("0 0 12 ? * FRI-SUN/2", options) == "At 12:00 PM, every 2 days of the week, Friday through Sunday"

def test_sunday_as_0_and_7_in_a_list(options: Options) -> None:
    # 0 and 7 are both Sunday, so the list names it once.
    assert get_description("0 0 * * 0,7", options) == "At 12:00 AM, only on Sunday"
    assert get_description("0 0 * * SUN,7", options) == "At 12:00 AM, only on Sunday"
    assert get_description("0 0 * * 0,1,7", options) == "At 12:00 AM, only on Sunday and Monday"

def test_sunday_to_sunday_range_is_the_whole_week(options: Options) -> None:
    # 0-7 covers every day; it is not a one-day range from Sunday to Sunday.
    assert get_description("0 0 * * 0-7", options) == "At 12:00 AM, Sunday through Saturday"
    assert get_description("0 0 * * SUN-7", options) == "At 12:00 AM, Sunday through Saturday"
    assert get_description("0 0 * * 00-7", options) == "At 12:00 AM, Sunday through Saturday"
    assert get_description("0 0 * * 0-07", options) == "At 12:00 AM, Sunday through Saturday"
    assert get_description("0 0 * * sun-07", options) == "At 12:00 AM, Sunday through Saturday"

def test_last_day_of_the_week_of_the_month(options: Options) -> None:
    assert get_description("* * * * 4L", options) == "Every minute, on the last Thursday of the month"

def test_last_day_of_the_week_alone(options: Options) -> None:
    # A bare L in day-of-week is the last day of the week (Saturday), like Quartz
    assert get_description("0 0 0 ? * L", options) == "At 12:00 AM, only on Saturday"
    assert get_description("* * * * l", options) == "Every minute, only on Saturday"
    assert get_description("* * * * 1,L", options) == "Every minute, only on Monday and Saturday"
    assert get_description("0 0 0 ? 1 L", options) == "At 12:00 AM, only on Saturday, only in January"

def test_last_day_of_the_week_alone_with_sunday_start_one(options: Options) -> None:
    options.day_of_week_start_index_zero = False
    assert get_description("* * * ? * L", options) == "Every second, only on Saturday"
    assert get_description("* * * * l", options) == "Every minute, only on Saturday"
    assert get_description("* * * * 2,L", options) == "Every minute, only on Monday and Saturday"

def test_last_day_of_the_month(options: Options) -> None:
    assert get_description(
        "*/5 * L JAN *",
        options,
    ) == "Every 5 minutes, on the last day of the month, only in January"

def test_last_day_offset(options: Options) -> None:
    assert get_description(
        "0 0 0 L-5 * ?",
        options,
    ) == "At 12:00 AM, 5 days before the last day of the month"


@pytest.mark.parametrize("days", ["L-1", "L-01"])  # type: ignore[untyped-decorator]
def test_last_day_offset_of_one_is_singular(days: str, options: Options) -> None:
    assert get_description(f"0 0 {days} * *", options) == "At 12:00 AM, 1 day before the last day of the month"


def test_last_day_offset_other_than_one_keeps_its_text(options: Options) -> None:
    assert get_description("0 0 L-3 * *", options) == "At 12:00 AM, 3 days before the last day of the month"
    assert get_description("0 0 L-0 * *", options) == "At 12:00 AM, on the last day of the month"


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("days", "expected"),
    [
        ("L-3,1,15", "on day 1 and 15 of the month and 3 days before the last day of the month"),
        ("1,L-3", "on day 1 of the month and 3 days before the last day of the month"),
        ("1-5,L-2", "between day 1 and 5 of the month and 2 days before the last day of the month"),
        ("L-1,L", "on the last day of the month and 1 day before the last day of the month"),
        ("L-3,L-1", "3 days before the last day of the month and 1 day before the last day of the month"),
        ("L,1,15", "on day 1 and 15 of the month and on the last day of the month"),
        ("1,L", "on day 1 of the month and on the last day of the month"),
        ("l-3,1,l,15", "on day 1 and 15 of the month and on the last day of the month and 3 days before the last day of the month"),
    ],
)
def test_last_days_in_day_of_month_lists(days: str, expected: str, options: Options) -> None:
    assert get_description(f"0 0 {days} * *", options) == f"At 12:00 AM, {expected}"


def test_last_weekday_of_the_month(options: Options) -> None:
    assert get_description("* * LW * *", options) == "Every minute, on the last weekday of the month"

def test_last_weekday_of_the_month2(options: Options) -> None:
    assert get_description("* * WL * *", options) == "Every minute, on the last weekday of the month"

def test_day_of_month_specials_lowercase(options: Options) -> None:
    assert get_description("* * l * *", options) == "Every minute, on the last day of the month"
    assert get_description("0 0 0 l-5 * ?", options) == "At 12:00 AM, 5 days before the last day of the month"
    assert get_description("* * lw * *", options) == "Every minute, on the last weekday of the month"
    assert get_description("* * wl * *", options) == "Every minute, on the last weekday of the month"
    assert get_description("* * 13w * *", options) == "Every minute, on the weekday nearest day 13 of the month"
    assert get_description("* * w1 * *", options) == "Every minute, on the first weekday of the month"

def test_first_weekday_of_the_month(options: Options) -> None:
    assert get_description("* * 1W * *", options) == "Every minute, on the first weekday of the month"

def test_thirteenth_weekday_of_the_month(options: Options) -> None:
    assert get_description("* * 13W * *", options) == "Every minute, on the weekday nearest day 13 of the month"

def test_first_weekday_of_the_month2(options: Options) -> None:
    assert get_description("* * W1 * *", options) == "Every minute, on the first weekday of the month"

def test_particular_weekday_of_the_month(options: Options) -> None:
    assert get_description("* * 5W * *", options) == "Every minute, on the weekday nearest day 5 of the month"

def test_particular_weekday_of_the_month2(options: Options) -> None:
    assert get_description("* * W5 * *", options) == "Every minute, on the weekday nearest day 5 of the month"

def test_time_of_day_with_seconds(options: Options) -> None:
    assert get_description("30 02 14 * * *", options) == "At 02:02:30 PM"

def test_second_intervals(options: Options) -> None:
    assert get_description("5-10 * * * * *", options) == "Seconds 5 through 10 past the minute"

def test_multi_part_second(options: Options) -> None:
    assert get_description("15,45 * * * * *", options) == "At 15 and 45 seconds past the minute"


def test_second_minutes_hours_intervals(options: Options) -> None:
    assert get_description("5-10 30-35 10-12 * * *", options) == (
        "Seconds 5 through 10 past the minute, "
        "minutes 30 through 35 past the hour, "
        "between 10:00 AM and 12:59 PM")

def test_every5_minutes_at30_seconds(options: Options) -> None:
    assert get_description("30 */5 * * * *", options) == "At 30 seconds past the minute, every 5 minutes"

def test_minutes_past_the_hour_range(options: Options) -> None:
    assert get_description("0 30 10-13 ? * WED,FRI", options) == (
        "At 30 minutes past the hour, "
        "between 10:00 AM and 01:59 PM, "
        "only on Wednesday and Friday")

def test_seconds_past_the_minute_interval(options: Options) -> None:
    assert get_description("10 0/5 * * * ?", options) == "At 10 seconds past the minute, every 5 minutes"


def test_between_with_interval(options: Options) -> None:

    assert get_description("2-59/3 1,9,22 11-26 1-6 ?", options) == ("Every 3 minutes, minutes 2 through 59 past the hour, "
         "at 01:00 AM, 09:00 AM, and 10:00 PM, between day 11 and 26 of the month, "
         "January through June")

def test_recurring_first_of_month(options: Options) -> None:
    assert get_description("0 0 6 1/1 * ?", options) == "At 06:00 AM"

def test_minutes_past_the_hour(options: Options) -> None:
    assert get_description("0 5 0/1 * * ?", options) == "At 5 minutes past the hour"


def test_one_year_only_with_seconds(options: Options) -> None:
    assert get_description("* * * * * * 2013", options) == "Every second, only in 2013"

def test_one_year_only_without_seconds(options: Options) -> None:
    assert get_description("* * * * * 2013", options) == "Every minute, only in 2013"

def test_two_years_only(options: Options) -> None:
    assert get_description("* * * * * 2013,2014", options) == "Every minute, only in 2013 and 2014"

def test_year_range2(options: Options) -> None:
    assert get_description(
        "23 12 * JAN-FEB * 2013-2014",
        options,
    ) == "At 12:23 PM, January through February, 2013 through 2014"


def test_year_range3(options: Options) -> None:
    assert get_description(
        "23 12 * JAN-MAR * 2013-2015",
        options,
    ) == "At 12:23 PM, January through March, 2013 through 2015"


def test_hour_range(options: Options) -> None:
    assert get_description("0 0/30 8-9 5,20 * ?", options) == ("Every 30 minutes, between 08:00 AM and 09:59 AM, "
        "on day 5 and 20 of the month")

def test_day_of_week_modifier(options: Options) -> None:
    assert get_description("23 12 * * SUN#2", options) == "At 12:23 PM, on the second Sunday of the month"

def test_day_of_week_modifier_with_sunday_start_one(options: Options) -> None:

    options.day_of_week_start_index_zero = False
    assert get_description("23 12 * * 1#2", options) == "At 12:23 PM, on the second Sunday of the month"

def test_hour_range_with_every_portion(options: Options) -> None:
    assert get_description("0 25 7-19/8 ? * *", options) == (
        "At 25 minutes past the hour, every 8 hours, "
        "between 07:00 AM and 07:59 PM")

def test_hour_range_with_trailing_zero_with_every_portion(options: Options) -> None:
    assert get_description("0 25 7-20/13 ? * *", options) == (
        "At 25 minutes past the hour, every 13 hours, "
        "between 07:00 AM and 08:59 PM")

def test_every3_day(options: Options) -> None:
    assert get_description("0 0 8 1/3 * ? *", options) == "At 08:00 AM, every 3 days"

def tests_every3_day_of_the_week(options: Options) -> None:
    assert get_description("0 15 10 ? * */3", options) == "At 10:15 AM, every 3 days of the week"

def test_every_7_day_of_the_week(options: Options) -> None:
    assert get_description("0 * * * */7", options) == "Every hour, every 7 days of the week"

def test_every_2_day_of_the_week_in_range(options: Options) -> None:
    assert get_description("* * * ? * 1-5/2", options) == "Every second, every 2 days of the week, Monday through Friday"

def test_every_2_day_of_the_week_in_range_with_sunday_start_one(options: Options) -> None:
    options.day_of_week_start_index_zero = False
    assert get_description("* * * ? * 2-6/2", options) == "Every second, every 2 days of the week, Monday through Friday"

def test_multi_with_day_of_week_start_index_zero_false(options: Options) -> None:
    options.day_of_week_start_index_zero = False

    assert get_description("* * * ? * 1,2,3", options) == "Every second, only on Sunday, Monday, and Tuesday"

def test_saturday_with_day_of_week_start_index_zero_false(options: Options) -> None:
    options.day_of_week_start_index_zero = False

    assert get_description("* * * ? * 7", options) == "Every second, only on Saturday"

def test_every3_month(options: Options) -> None:
    assert get_description("0 5 7 2 1/3 ? *", options) == "At 07:05 AM, on day 2 of the month, every 3 months"

def test_every2_years(options: Options) -> None:
    assert get_description(
        "0 15 6 1 1 ? 1/2",
        options,
    ) == "At 06:15 AM, on day 1 of the month, only in January, every 2 years"


def test_multi_part_range_minutes(options: Options) -> None:
    assert get_description("2,4-5 1 * * *", options) == "At 2 and 4 through 5 minutes past the hour, at 01:00 AM"

def test_multi_part_range_minutes_2(options: Options) -> None:
    assert get_description(
        "2,26-28 18 * * *",
        options,
    ) == "At 2 and 26 through 28 minutes past the hour, at 06:00 PM"


def test_trailing_space_does_not_cause_a_wrong_description(options: Options) -> None:
    assert get_description("0 7 * * * ", options) == "At 07:00 AM"

def test_multi_part_day_of_the_week(options: Options) -> None:
    assert get_description("0 00 10 ? * MON-THU,SUN *", options) == "At 10:00 AM, only on Monday through Thursday and Sunday"


def test_day_of_week_with_day_of_month(options: Options) -> None:
    assert get_description(
        "0 0 0 1,2,3 * WED,FRI",
        options,
    ) == "At 12:00 AM, on day 1, 2, and 3 of the month, or on Wednesday and Friday"


def test_seconds_interval_with_step_value(options: Options) -> None:
    assert get_description("5/30 * * * * ?", options) == "Every 30 seconds, starting at 5 seconds past the minute"

def test_minutes_interval_with_step_value(options: Options) -> None:
    assert get_description("0 5/30 * * * ?", options) == "Every 30 minutes, starting at 5 minutes past the hour"

def test_hours_interval_with_step_value(options: Options) -> None:
    assert get_description("* * 5/8 * * ?", options) == "Every second, every 8 hours, starting at 05:00 AM"

def test_seconds_interval_with_step_of_one(options: Options) -> None:
    assert get_description("5/1 * * * * ?", options) == "Every second, starting at 5 seconds past the minute"

def test_minutes_interval_with_step_of_one(options: Options) -> None:
    assert get_description("0 5/1 * * * ?", options) == "Every minute, starting at 5 minutes past the hour"

def test_hours_interval_with_step_of_one(options: Options) -> None:
    assert get_description("0 0 1/1 * * ?", options) == "Every hour, starting at 01:00 AM"


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("expression", "expected"),
    [
        ("10 5/1 * * * *", "At 10 seconds past the minute, every minute, starting at 5 minutes past the hour"),
        ("*/10 5/1 * * * *", "Every 10 seconds, every minute, starting at 5 minutes past the hour"),
        ("30 5/1 * * *", "At 30 minutes past the hour, every hour, starting at 05:00 AM"),
        ("*/5 5/1 * * *", "Every 5 minutes, every hour, starting at 05:00 AM"),
        ("10 30 5/1 * * *", "At 10 seconds past the minute, at 30 minutes past the hour, every hour, starting at 05:00 AM"),
        ("0 0 5/1 * *", "At 12:00 AM, every day, starting on day 5 of the month"),
        ("0 0 5/01 * *", "At 12:00 AM, every day, starting on day 5 of the month"),
        ("0 0 5/1 * MON", "At 12:00 AM, every day, starting on day 5 of the month, or on Monday"),
        ("0 0 5/1,L * *", "At 12:00 AM, every day, starting on day 5 of the month and on the last day of the month"),
        ("0 0 5/1,15W * *", "At 12:00 AM, every day, starting on day 5 of the month and on the weekday nearest day 15 of the month"),
        (
            "10 5/1 6/1 7/1 * *",
            "At 10 seconds past the minute, every minute, starting at 5 minutes past the hour, every hour, starting at 06:00 AM, every day, starting on day 7 of the month",
        ),
    ],
)
def test_step_of_one_with_start_keeps_frequency(options: Options, expression: str, expected: str) -> None:
    # Non-verbose output strips standalone ", every minute/hour/day", which must not drop the frequency before ", starting ..."
    assert get_description(expression, options) == expected


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("locale_code", "expression", "expected"),
    [
        ("de_DE", "0 0 5/1 * *", "Um 00:00, jeden Tag, beginnend am 5 Tag des Monats"),
        ("de_DE", "30 5/1 * * *", "Bei Minute 30, jede Stunde, beginnend um 05:00"),
        ("fr_FR", "0 0 5/1 * *", "À 00:00, tous les jours, départ le 5 du mois"),
        ("ja_JP", "0 5/1 * * * *", "毎分、毎時 5 分過ぎ に開始"),
        ("ja_JP", "0 0 5/1 * *", "次において実施 00:00、毎日、月の 5 日目 に開始"),
    ],
)
def test_step_of_one_with_start_keeps_frequency_in_locales(locale_code: str, expression: str, expected: str) -> None:
    assert get_description(expression, Options(locale_code=locale_code)) == expected

def test_years_interval_with_step_of_one(options: Options) -> None:
    assert get_description("0 0 12 * * ? 2025/1", options) == "At 12:00 PM, 2025 through 9999"

def test_day_of_month_interval_with_step_value(options: Options) -> None:
    assert get_description("0 5 7 2/3 * ? *", options) == "At 07:05 AM, every 3 days, starting on day 2 of the month"

def test_month_interval_with_step_value(options: Options) -> None:
    assert get_description("0 5 7 ? 3/2 ? *", options) == "At 07:05 AM, every 2 months, March through December"

def test_day_of_week_interval_with_step_value(options: Options) -> None:
    assert get_description("0 5 7 ? * 2/3 *", options) == "At 07:05 AM, every 3 days of the week, Tuesday through Sunday"

def test_day_of_week_interval_preserves_monday_start(options: Options) -> None:
    assert get_description("0 0 * * 1/1", options) == "At 12:00 AM, Monday through Sunday"
    assert get_description("0 0 * * 1/2", options) == "At 12:00 AM, every 2 days of the week, Monday through Sunday"

def test_day_of_week_interval_one_indexed_sunday_start(options: Options) -> None:
    options.day_of_week_start_index_zero = False
    assert get_description("0 0 * * 1/1", options) == "At 12:00 AM"
    assert get_description("0 0 * * 1/2", options) == "At 12:00 AM, every 2 days of the week"

def test_year_interval_with_step_value(options: Options) -> None:
    assert get_description("0 5 7 ? * ? 2016/4", options) == "At 07:05 AM, every 4 years, 2016 through 9999"

def test_minutes_combined_with_multiple_hour_ranges(options: Options) -> None:
    assert get_description("1 1,3-4 * * *", options) == "At 1 minute past the hour, at 01:00 AM and 03:00 AM through 04:59 AM"


def test_minute_one_and_second_one_are_singular(options: Options) -> None:
    assert get_description("1 * * * *", options) == "At 1 minute past the hour"
    assert get_description("1 * * * * *", options) == "At 1 second past the minute"
    assert get_description("1 1 * * * *", options) == "At 1 second past the minute, at 1 minute past the hour"
    assert get_description("1/5 * * * *", options) == "Every 5 minutes, starting at 1 minute past the hour"
    assert get_description("1/5 * * * * *", options) == "Every 5 seconds, starting at 1 second past the minute"


def test_other_minutes_and_a_list_starting_with_one_stay_plural(options: Options) -> None:
    assert get_description("2 * * * *", options) == "At 2 minutes past the hour"
    assert get_description("21 * * * *", options) == "At 21 minutes past the hour"
    assert get_description("1,5 * * * *", options) == "At 1 and 5 minutes past the hour"
    assert get_description("1,5 * * * * *", options) == "At 1 and 5 seconds past the minute"


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("field", "minutes", "seconds"),
    [
        ("1,*/5", "At 1 minute past the hour and every 5 minutes", "At 1 second past the minute and every 5 seconds"),
        ("*/5,1", "Every 5 minutes and at 1 minute past the hour", "Every 5 seconds and at 1 second past the minute"),
        (
            "*/5,1,*/7",
            "Every 5 minutes, at 1 minute past the hour, and every 7 minutes",
            "Every 5 seconds, at 1 second past the minute, and every 7 seconds",
        ),
    ],
)
def test_one_as_the_only_value_next_to_steps_is_singular(options: Options, field: str, minutes: str, seconds: str) -> None:
    assert get_description(f"{field} * * * *", options) == minutes
    assert get_description(f"{field} * * * * *", options) == seconds


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("expression", "expected"),
    [
        ("2,*/5 * * * *", "At 2 minutes past the hour and every 5 minutes"),
        ("1,3,*/5 * * * *", "At 1, 3 minutes past the hour, and every 5 minutes"),
        ("*/5,1,3 * * * *", "Every 5 minutes, at 1, and 3 minutes past the hour"),
        ("1,*/5,3 * * * *", "At 1, every 5 minutes, and 3 minutes past the hour"),
        ("1,10-20 * * * *", "At 1 and 10 through 20 minutes past the hour"),
    ],
)
def test_other_mixed_lists_stay_plural(options: Options, expression: str, expected: str) -> None:
    assert get_description(expression, options) == expected


def test_minute_range_conbined_with_second_range(options: Options) -> None:
    assert get_description("12-50 0-10 6 * * * 2022", options) == "Seconds 12 through 50 past the minute, minutes 0 through 10 past the hour, at 06:00 AM, only in 2022"


def test_seconds_expression_combined_with_hours_list_and_single_minute(options: Options) -> None:
    assert get_description("5 30 6,14,16 5 * *", options) == "At 5 seconds past the minute, at 30 minutes past the hour, at 06:00 AM, 02:00 PM, and 04:00 PM, on day 5 of the month"


def test_minute_range_with_interval(options: Options) -> None:
    assert get_description("0-20/3 9 * * *", options) == "Every 3 minutes, minutes 0 through 20 past the hour, between 09:00 AM and 09:59 AM"

def test_minutes_zero_1(options: Options) -> None:
    assert get_description("* 0 */4 * * *", options) == "Every second, at 0 minutes past the hour, every 4 hours"


def test_minutes_zero_2(options: Options) -> None:
    assert get_description("*/10 0 * * * *", options) == "Every 10 seconds, at 0 minutes past the hour"

def test_minutes_zero_3(options: Options) -> None:
    assert get_description("* 0 0 * * *", options) == "Every second, at 0 minutes past the hour, between 12:00 AM and 12:59 AM"


def test_minutes_zero_4(options: Options) -> None:
    assert get_description("* 0 * * *", options) == "Every minute, between 12:00 AM and 12:59 AM"


def test_minutes_zero_5(options: Options) -> None:
    assert get_description("* 0 * * * *",options) == "Every second, at 0 minutes past the hour"


def test_sunday_7(options: Options) -> None:
    assert get_description("0 0 9 ? * 7", options) == "At 09:00 AM, only on Sunday"


def test_every_10_minutes_monday_through_friday(options: Options) -> None:
    assert get_description("0/10 * ? * MON-FRI *", options) == "Every 10 minutes, Monday through Friday"

def test_tuesday_9(options: Options) -> None:
    assert get_description("0 9 * * 2", options) == "At 09:00 AM, only on Tuesday"


def test_comma_with_step_in_hours(options: Options) -> None:
    """Issue #21: comma combined with step expression in the same field"""
    assert get_description("0 0,6-23/2 * * *", options) == "At 12:00 AM and every 2 hours, 06:00 AM through 11:59 PM"


def test_comma_with_step_in_minutes(options: Options) -> None:
    """Issue #21: comma combined with step expression in minutes"""
    assert get_description("5,10-30/5 9 * * *", options) == (
        "At 5 and every 5 minutes, 10 through 30 minutes past the hour, between 09:00 AM and 09:59 AM"
    )


def test_multiple_commas_with_step(options: Options) -> None:
    """Issue #21: multiple values and a step expression"""
    assert get_description("0 0,12,18-23/2 * * *", options) == (
        "At 12:00 AM, 12:00 PM, and every 2 hours, 06:00 PM through 11:59 PM"
    )


def test_comma_with_step_in_days_of_month(options: Options) -> None:
    assert get_description("0 0 10,1-5/2 * *", options) == "At 12:00 AM, on day 10 and every 2 days, 1 through 5 of the month"


def test_comma_with_step_in_months(options: Options) -> None:
    assert get_description("0 0 1 1-5/2,10 *", options) == (
        "At 12:00 AM, on day 1 of the month, every 2 months, January through May and in October"
    )


def test_comma_with_step_in_days_of_week(options: Options) -> None:
    assert get_description("0 0 * * 1-3/2,5", options) == (
        "At 12:00 AM, every 2 days of the week, Monday through Wednesday and on Friday"
    )


def test_comma_with_start_step_in_minutes(options: Options) -> None:
    assert get_description("5,10/15 9 * * *", options) == (
        "At 5 and every 15 minutes, starting 10 minutes past the hour, between 09:00 AM and 09:59 AM"
    )


def test_comma_with_start_step_in_hours(options: Options) -> None:
    assert get_description("0 0,12/6 * * *", options) == "At 12:00 AM and every 6 hours, starting 12:00 PM"
    assert get_description("30 9,17/4 * * *", options) == (
        "At 30 minutes past the hour, at 09:00 AM and every 4 hours, starting 05:00 PM"
    )


def test_comma_with_start_step_in_days_of_month(options: Options) -> None:
    assert get_description("0 0 10,2/3 * *", options) == (
        "At 12:00 AM, on day 10 and every 3 days, starting 2 of the month"
    )


def test_comma_with_start_step_in_months(options: Options) -> None:
    assert get_description("0 0 1 2/3,12 *", options) == (
        "At 12:00 AM, on day 1 of the month, every 3 months, starting February and in December"
    )


def test_comma_with_leading_step(options: Options) -> None:
    # A step that comes first names its own unit, like a leading */N, so it is left out of the field format
    assert get_description("0-30/10,45 * * * *", options) == "Every 10 minutes, 0 through 30 and at 45 minutes past the hour"
    assert get_description("10/15,5 9 * * *", options) == (
        "Every 15 minutes, starting 10 and at 5 minutes past the hour, between 09:00 AM and 09:59 AM"
    )
    assert get_description("0 6-23/2,1 * * *", options) == "Every 2 hours, 06:00 AM through 11:59 PM and at 01:00 AM"
    assert get_description("0 0 1-5/2,20 * *", options) == "At 12:00 AM, every 2 days, 1 through 5 and on day 20 of the month"
    assert get_description("0 0 5/7,20 * *", options) == "At 12:00 AM, every 7 days, starting 5 and on day 20 of the month"
    assert get_description("0 0 2-10/3,*/4,20 * *", options) == (
        "At 12:00 AM, every 3 days, 2 through 10, every 4 days, and on day 20 of the month"
    )
    # cron ORs this day-of-week list with the day of the month, so "or on" goes before the whole list
    assert get_description("0 0 10 * 1-5/2,0", options) == (
        "At 12:00 AM, on day 10 of the month, or on every 2 days of the week, Monday through Friday and Sunday"
    )
    assert get_description("0 0 * * 1-5/2,0", options) == (
        "At 12:00 AM, every 2 days of the week, Monday through Friday and on Sunday"
    )
    # "only in" after the step would read as if 2035 excluded the earlier years
    assert get_description("0 0 0 1 1 ? 2020-2030/2,2035", options) == (
        "At 12:00 AM, on day 1 of the month, only in January, every 2 years, 2020 through 2030 and in 2035"
    )


def test_comma_with_leading_step_and_later_steps(options: Options) -> None:
    # Another step after a value does not pull the leading step into the field format ("on day every 3 days")
    assert get_description("0-30/10,45,10/15 * * * *", options) == (
        "Every 10 minutes, 0 through 30, at 45, and every 15 minutes, starting 10 minutes past the hour"
    )
    assert get_description("0 6-20/2,22,12/4 * * *", options) == (
        "Every 2 hours, 06:00 AM through 08:59 PM, at 10:00 PM, and every 4 hours, starting 12:00 PM"
    )
    assert get_description("0 0 2-10/3,20,5/7 * *", options) == (
        "At 12:00 AM, every 3 days, 2 through 10, on day 20, and every 7 days, starting 5 of the month"
    )
    assert get_description("0 0 */4,1,2-10/3 * *", options) == (
        "At 12:00 AM, every 4 days, on day 1, and every 3 days, 2 through 10 of the month"
    )
    assert get_description("0 0 1 2-8/2,12,3/4 *", options) == (
        "At 12:00 AM, on day 1 of the month, every 2 months, February through August, in December, "
        "and every 4 months, starting March"
    )
    assert get_description("0 0 * * 1-5/2,6,2/3", options) == (
        "At 12:00 AM, every 2 days of the week, Monday through Friday, on Saturday, "
        "and every 3 days of the week, Tuesday through Sunday"
    )


def test_comma_with_only_steps(options: Options) -> None:
    # Each step is described as on its own, not wrapped in the field format ("at every 10 minutes")
    assert get_description("0-30/10,40-59/5 * * * *", options) == (
        "Every 10 minutes, minutes 0 through 30 past the hour and every 5 minutes, minutes 40 through 59 past the hour"
    )
    assert get_description("*/15,5/30 * * * *", options) == (
        "Every 15 minutes and every 30 minutes, starting at 5 minutes past the hour"
    )
    assert get_description("0 0-6/2,18-23/3 * * *", options) == (
        "Every 2 hours, between 12:00 AM and 06:59 AM and every 3 hours, between 06:00 PM and 11:59 PM"
    )
    assert get_description("0 0 1-10/2,20-30/5 * *", options) == (
        "At 12:00 AM, every 2 days, between day 1 and 10 of the month and every 5 days, between day 20 and 30 of the month"
    )
    assert get_description("0 0 */4,5/7 * *", options) == (
        "At 12:00 AM, every 4 days and every 7 days, starting on day 5 of the month"
    )
    assert get_description("0 0 1 1-6/2,3/4 *", options) == (
        "At 12:00 AM, on day 1 of the month, every 2 months, January through June and every 4 months, March through December"
    )
    assert get_description("0 0 * * 1-5/2,0-6/3", options) == (
        "At 12:00 AM, only on every 2 days of the week, Monday through Friday and every 3 days of the week, Sunday through Saturday"
    )
    assert get_description("0 0 0 1 1 ? 2020-2030/2,2040/5", options) == (
        "At 12:00 AM, on day 1 of the month, only in January, every 2 years, 2020 through 2030 and every 5 years, 2040 through 9999"
    )


def test_list_of_only_steps_keeps_a_start_of_zero(options: Options) -> None:
    # A lone minute 0 is left out ("every hour"), but a step in a list needs it after "starting"
    assert get_description("5/10,0/15 * * * *", options) == (
        "Every 10 minutes, starting at 5 minutes past the hour and every 15 minutes, starting at 0 minutes past the hour"
    )
    assert get_description("*/10,0/15 * * * *", options) == (
        "Every 10 minutes and every 15 minutes, starting at 0 minutes past the hour"
    )
    assert get_description("0-30/10,0/20,5/15 * * * *", options) == (
        "Every 10 minutes, minutes 0 through 30 past the hour, every 20 minutes, starting at 0 minutes past the hour, "
        "and every 15 minutes, starting at 5 minutes past the hour"
    )
    assert get_description("5/10,0/15 * * * * *", options) == (
        "Every 10 seconds, starting at 5 seconds past the minute and every 15 seconds, starting at 0 seconds past the minute"
    )


def test_day_of_week_list_of_only_steps_keeps_and_or(options: Options) -> None:
    # The whole day-of-week field decides between AND and OR, as for other lists
    assert get_description("0 0 1 * 1-5/2,*/3", options) == (
        "At 12:00 AM, on day 1 of the month, or on every 2 days of the week, Monday through Friday and every 3 days of the week"
    )
    assert get_description("0 0 1 * */3,1-5/2", options) == (
        "At 12:00 AM, on day 1 of the month, only on every 3 days of the week and every 2 days of the week, Monday through Friday"
    )
    assert get_description("0 0 * * 1-5/2,*/3", options) == (
        "At 12:00 AM, only on every 2 days of the week, Monday through Friday and every 3 days of the week"
    )


def test_list_of_only_steps_keeps_a_step_of_one(options: Options) -> None:
    # Non-verbose output strips "every day", which here would drop the item's frequency
    assert get_description("0 0 5/1,10/2 * *", options) == (
        "At 12:00 AM, every day, starting on day 5 of the month and every 2 days, starting on day 10 of the month"
    )
    assert get_description("0 0 10/2,5/1,20/3 * *", options) == (
        "At 12:00 AM, every 2 days, starting on day 10 of the month, every day, starting on day 5 of the month, "
        "and every 3 days, starting on day 20 of the month"
    )


def test_mixed_list_keeps_a_step_of_one(options: Options) -> None:
    # Same as above when the list also has values
    assert get_description("0 0 15/1,2,4-8/2 * *", options) == (
        "At 12:00 AM, every day, starting 15, on day 2, and every 2 days, 4 through 8 of the month"
    )
    assert get_description("0 0 15/1,2 * *", options) == "At 12:00 AM, every day, starting 15 and on day 2 of the month"
    assert get_description("0 0 2,15/1,20 * *", options) == (
        "At 12:00 AM, on day 2, every day, starting 15, and 20 of the month"
    )


def test_mixed_list_with_a_start_and_a_step_of_one(options: Options) -> None:
    # As outside a list, a step of 1 is not "every 1 hours"
    assert get_description("0 1,5/1 * * *", options) == "At 01:00 AM and every hour, starting 05:00 AM"
    assert get_description("0 5/1,1 * * *", options) == "Every hour, starting 05:00 AM and at 01:00 AM"
    assert get_description("10,15/1 * * * *", options) == "At 10 and every minute, starting 15 minutes past the hour"
    assert get_description("5,15/1 * * * * *", options) == (
        "At 5 and every second, starting 15 seconds past the minute"
    )
    # A month or year start with a step of 1 is the range it covers, as when it is on its own
    assert get_description("0 0 1 1,3/1 *", options) == (
        "At 12:00 AM, on day 1 of the month, only in January and March through December"
    )
    assert get_description("0 0 1 2/3,10,11/1 *", options) == (
        "At 12:00 AM, on day 1 of the month, every 3 months, starting February, in October, "
        "and November through December"
    )
    assert get_description("0 0 0 1 1 * 2020,2030/1", options) == (
        "At 12:00 AM, on day 1 of the month, only in January, only in 2020 and 2030 through 9999"
    )


def test_zero_padded_step_of_one(options: Options) -> None:
    # 5/01 is 5/1: "every hour", not "every 01 hours"
    assert get_description("0 1,5/01 * * *", options) == "At 01:00 AM and every hour, starting 05:00 AM"
    assert get_description("0 5/01 * * *", options) == "Every hour, starting at 05:00 AM"
    assert get_description("10,15/001 * * * *", options) == (
        "At 10 and every minute, starting 15 minutes past the hour"
    )
    assert get_description("0 0 1 1,3/01 *", options) == (
        "At 12:00 AM, on day 1 of the month, only in January and March through December"
    )


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("expression", "expected"),
    [
        ("00 * * * *", "Every hour"),
        ("05 * * * *", "At 5 minutes past the hour"),
        ("00,30 * * * *", "At 0 and 30 minutes past the hour"),
        ("00-09 * * * *", "Minutes 0 through 9 past the hour"),
        ("00/15 * * * *", "Every 15 minutes"),
        ("00 */2 * * *", "Every 2 hours"),
        ("00 00/6 * * *", "Every 6 hours"),
        ("00 */5 * * * *", "Every 5 minutes"),
        ("00 0 12 * * *", "At 12:00 PM"),
        ("0 0 01 * *", "At 12:00 AM, on day 1 of the month"),
        ("0 0 01/5 * *", "At 12:00 AM, every 5 days"),
        ("0 0 08-14 * *", "At 12:00 AM, between day 8 and 14 of the month"),
        ("0 0 L-03 * *", "At 12:00 AM, 3 days before the last day of the month"),
        ("0 0 * 01/3 *", "At 12:00 AM, every 3 months"),
        ("0 0 * * 01#02", "At 12:00 AM, on the second Monday of the month"),
        # zeros that are not padding
        ("10 20 30 10 *", "At 08:10 PM, on day 30 of the month, only in October"),
    ],
)
def test_zero_padded_values(expression: str, expected: str, options: Options) -> None:
    # 00 is 0 and 05 is 5, as cron reads them
    assert get_description(expression, options) == expected


def test_step_starting_at_the_last_month_or_year(options: Options) -> None:
    # Starting at the last month or year, only that one is matched: not "December through December"
    assert get_description("0 0 1 1,12/1 *", options) == (
        "At 12:00 AM, on day 1 of the month, only in January and December"
    )
    assert get_description("0 0 1 12/1,1 *", options) == (
        "At 12:00 AM, on day 1 of the month, only in December and January"
    )
    assert get_description("0 0 1 12/1 *", options) == "At 12:00 AM, on day 1 of the month, only in December"
    # Simplified before the list is checked for steps only: 3/1,12/1 is the list 3/1,12
    assert get_description("0 0 1 3/1,12/1 *", options) == (
        "At 12:00 AM, on day 1 of the month, only in March through December and December"
    )
    assert get_description("0 0 1 12/1,3/1 *", options) == (
        "At 12:00 AM, on day 1 of the month, only in December and March through December"
    )
    assert get_description("0 0 1 3/1,12/1 *", options) == get_description("0 0 1 3/1,12 *", options)
    assert get_description("0 0 0 1 1 * 2020/1,9999/1", options) == (
        "At 12:00 AM, on day 1 of the month, only in January, only in 2020 through 9999 and 9999"
    )
    assert get_description("0 0 0 1 1 * 2020,9999/1", options) == (
        "At 12:00 AM, on day 1 of the month, only in January, only in 2020 and 9999"
    )


def test_comma_with_trailing_every_step(options: Options) -> None:
    assert get_description("5,*/10 * * * *", options) == "At 5 minutes past the hour and every 10 minutes"
    assert get_description("5,15,*/10 * * * *", options) == "At 5, 15 minutes past the hour, and every 10 minutes"
    assert get_description("5,*/10 * * * * *", options) == "At 5 seconds past the minute and every 10 seconds"
    assert (
        get_description("5,*/10,*/15 * * * *", options)
        == "At 5 minutes past the hour, every 10 minutes, and every 15 minutes"
    )
    assert get_description("0 0 10,*/3 * *", options) == "At 12:00 AM, on day 10 of the month and every 3 days"


def test_comma_with_leading_every_step(options: Options) -> None:
    assert get_description("*/10,5 * * * *", options) == "Every 10 minutes and at 5 minutes past the hour"
    assert get_description("*/10,5 * * * * *", options) == "Every 10 seconds and at 5 seconds past the minute"
    assert get_description("0 */6,1 * * *", options) == "Every 6 hours and at 01:00 AM"
    assert get_description("0 0 */5,3 * *", options) == "At 12:00 AM, every 5 days and on day 3 of the month"
    assert get_description("0 0 1 */3,2 *", options) == (
        "At 12:00 AM, on day 1 of the month, every 3 months and only in February"
    )
    assert get_description("0 0 * * */2,4", options) == "At 12:00 AM, every 2 days of the week and only on Thursday"
    assert get_description("*/10,5,*/15 * * * *", options) == (
        "Every 10 minutes, at 5 minutes past the hour, and every 15 minutes"
    )


def test_day_of_month_with_day_of_week_list(options: Options) -> None:
    # Cron ANDs the two fields when day-of-week starts with "*" and ORs them when it starts with a value
    assert get_description("0 0 10 * */2,4", options) == (
        "At 12:00 AM, on day 10 of the month, only on every 2 days of the week and Thursday"
    )
    assert get_description("0 0 10 * */2", options) == (
        "At 12:00 AM, on day 10 of the month, only on every 2 days of the week"
    )
    assert get_description("0 0 10 * 4,*/2", options) == (
        "At 12:00 AM, on day 10 of the month, or on Thursday and every 2 days of the week"
    )


def test_comma_with_only_every_steps(options: Options) -> None:
    assert get_description("*/10,*/15 * * * *", options) == "Every 10 minutes and every 15 minutes"
    assert get_description("*/10,*/15 * * * * *", options) == "Every 10 seconds and every 15 seconds"
    assert get_description("0 */2,*/3 * * *", options) == "Every 2 hours and every 3 hours"
    assert get_description("5 */2,*/3 * * *", options) == (
        "At 5 minutes past the hour, every 2 hours and every 3 hours"
    )
    assert get_description("*/5,*/10,*/15 * * * *", options) == (
        "Every 5 minutes, every 10 minutes, and every 15 minutes"
    )
    assert get_description("0 0 */2,*/3 * *", options) == "At 12:00 AM, every 2 days and every 3 days"
    assert get_description("0 0 1 */2,*/3 *", options) == (
        "At 12:00 AM, on day 1 of the month, every 2 months and every 3 months"
    )
    assert get_description("0 0 * * */2,*/3", options) == (
        "At 12:00 AM, every 2 days of the week and every 3 days of the week"
    )


def test_comma_with_only_every_steps_keeps_locale_separator_once() -> None:
    # ja_JP interval formats start with "、" and fa_IR ones with "، ": it belongs before the
    # whole list, not before each item
    ja = Options(locale_code="ja_JP")
    assert get_description("0 0 */2,*/3 * *", ja) == "次において実施 00:00、2 日ごと と 3 日ごと"
    assert get_description("0 0 1 */2,*/3 *", ja) == "次において実施 00:00、月の 1 日目、2 か月ごと と 3 か月ごと"
    assert get_description("0 0 1,*/3 * *", ja) == "次において実施 00:00、月の 1 日目 と 3 日ごと"
    fa = Options(locale_code="fa_IR")
    assert get_description("0 0 */2,*/3 * *", fa) == "در 00:00، هر 2 روز و هر 3 روز"


def test_ranges_in_a_list_drop_the_locale_separator() -> None:
    # Range formats start with "、" in ja_JP and "، " in fa_IR; inside a list it was left in
    # after the step or the "and" ("2 日ごと, 、1 から 5 まで")
    ja = Options(locale_code="ja_JP")
    assert get_description("0 0 1-5/2,20 * *", ja) == "次において実施 00:00、2 日ごと、1 から 5 まで と 月の 20 日目"
    assert get_description("0 0,6-23/2 * * *", ja) == "次において実施 00:00 と 2 時間ごと、06:00 から 23:59 まで"
    assert get_description("0 0 * * 0,1-3", ja) == "次において実施 00:00、日曜日 と 月曜日 から 水曜日 まで にのみ"
    fa = Options(locale_code="fa_IR")
    assert get_description("0 0 1-5/2,20 * *", fa) == "در 00:00، هر 2 روز، از 1 تا 5 و در روز 20 ماه"
    assert get_description("0 0 1,12-14 * *", fa) == "در 00:00، در روز 1 و از 12 تا 14 ماه"


def test_stepped_range_in_a_list_keeps_the_locale_separator() -> None:
    # A stepped range in a list put ", " before its range ("2 日ごと, 1 から 5 まで") instead of the
    # range format's own separator, which the same step outside a list keeps ("2 日ごと、...")
    ja = Options(locale_code="ja_JP")
    assert get_description("0 0 * * 1-5/2,3", ja) == "次において実施 00:00、週のうち 2 日ごと、月曜日 から 金曜日 まで と 水曜日 にのみ"
    assert get_description("0 0 * 3,1-5/2 *", ja) == "次において実施 00:00、3月 と 2 か月ごと、1月 から 5月 まで でのみ"
    assert get_description("0 0 * * 2/3,4-5", ja) == (
        "次において実施 00:00、週のうち 3 日ごと、火曜日 から 日曜日 まで と 木曜日 から 金曜日 まで にのみ"
    )
    fa = Options(locale_code="fa_IR")
    assert get_description("0 0 * * 1-5/2,3", fa) == "در 00:00، هر 2 روز هفته، از دوشنبه تا جمعه و فقط در چهارشنبه"
    assert get_description("0 0 * 3,1-5/2 *", fa) == "در 00:00، فقط در مارس و هر 2 ماه، از ژانویه تا مه"
    en = Options(locale_code="en_US")
    assert get_description("0 0 * * 1-5/2,3", en) == (
        "At 12:00 AM, every 2 days of the week, Monday through Friday and on Wednesday"
    )


def test_stepped_range_and_step_start_keep_one_locale_separator() -> None:
    # Outside a list, a stepped range or a step start got ", " added in front of the "、" or "، "
    # its format already starts with ("2 日ごと, 、月の 1 日から 10 日の間")
    ja = Options(locale_code="ja_JP", use_24hour_time_format=True)
    assert get_description("0 0 1-10/2 * *", ja) == "次において実施 00:00、2 日ごと、月の 1 日から 10 日の間"
    assert get_description("0 0 * * 1-5/2", ja) == "次において実施 00:00、週のうち 2 日ごと、月曜日 から 金曜日 まで"
    assert get_description("0 0 6/15 * *", ja) == "次において実施 00:00、15 日ごと、月の 6 日目 に開始"
    fa = Options(locale_code="fa_IR", use_24hour_time_format=True)
    assert get_description("0 0 1-10/2 * *", fa) == "در 00:00، هر 2 روز، بین روز 1 و 10 از ماه"
    assert get_description("0 0 6/15 * *", fa) == "در 00:00، هر 15 روز، در حال شروع در روز 6 ماه"


def test_day_of_week_nth_list_same_day(options: Options) -> None:
    assert get_description("0 0 9 * * 1#2,1#4", options) == "At 09:00 AM, on the second and fourth Monday of the month"
    assert get_description("0 45 7 * * 5#1,5#3,5#5", options) == (
        "At 07:45 AM, on the first, third, and fifth Friday of the month"
    )


def test_day_of_week_nth_list_different_days(options: Options) -> None:
    assert get_description("0 0 9 * * 1#2,3#4", options) == (
        "At 09:00 AM, on the second Monday and fourth Wednesday of the month"
    )


def test_day_of_week_nth_list_with_plain_day(options: Options) -> None:
    assert get_description("0 0 * * 1#2,5", options) == (
        "At 12:00 AM, only on Friday and on the second Monday of the month"
    )


def test_day_of_week_list_mixing_plain_and_nth_days(options: Options) -> None:
    # The ordinal belongs to its own item, not to the whole list
    assert get_description("* * * * 1,3#2", options) == (
        "Every minute, only on Monday and on the second Wednesday of the month"
    )
    assert get_description("* * * * 3#2,1-2", options) == (
        "Every minute, Monday through Tuesday and on the second Wednesday of the month"
    )
    assert get_description("* * * * 1,2,3#2", options) == (
        "Every minute, only on Monday and Tuesday, and on the second Wednesday of the month"
    )
    assert get_description("0 9 15 * 1,3#2", options) == (
        "At 09:00 AM, on day 15 of the month, or on Monday and on the second Wednesday of the month"
    )


def test_day_of_week_list_mixing_plain_and_last_days(options: Options) -> None:
    assert get_description("* * * * 5L,1", options) == (
        "Every minute, only on Monday and on the last Friday of the month"
    )
    assert get_description("* * * * 1,3#2,5L", options) == (
        "Every minute, only on Monday, on the second Wednesday of the month, and on the last Friday of the month"
    )
    assert get_description("* * * * 1,2,3#2,5L", options) == (
        "Every minute, only on Monday and Tuesday, on the second Wednesday of the month, and on the last Friday of the month"
    )


def test_list_starting_with_zero_or_one_step(options: Options) -> None:
    # Only the leading 0/ or 1/ becomes */, not the same text inside a later item
    assert get_description("0/20,10/20 * * * *", options) == (
        "Every 20 minutes and every 20 minutes, starting at 10 minutes past the hour"
    )
    assert get_description("0 0 1/7,11/7 * *", options) == (
        "At 12:00 AM, every 7 days and every 7 days, starting on day 11 of the month"
    )
    assert get_description("0 0 1 1/6,11/6 *", options) == (
        "At 12:00 AM, on day 1 of the month, every 6 months and every 6 months, November through December"
    )


def test_step_of_one_in_list(options: Options) -> None:
    # "*/1" covers every value, so the whole list does
    assert get_description("* * */1,5 * *", options) == "Every minute"
    assert get_description("* * * 5,*/1 *", options) == "Every minute"
    assert get_description("0 0/1,30 * * * ?", options) == "Every minute"
    # "1-3/1" is the range "1-3"
    assert get_description("* * * 1-3/1,8 *", options) == "Every minute, only in January through March and August"
    assert get_description("* * 1-5/1,20 * *", options) == "Every minute, on day 1 through 5 and 20 of the month"
    # the hour reads as it does without the "/1"
    assert get_description("0,8-31/1 23 * * *", options) == get_description("0,8-31 23 * * *", options)
    # other steps are kept
    assert get_description("5,*/10 * * * *", options) == "At 5 minutes past the hour and every 10 minutes"


@pytest.mark.parametrize(("expression", "expected"), [  # type: ignore[untyped-decorator]
    # neither day field starts with "*", so either one may match and every day does
    ("0 0 10,*/1 * MON", "At 12:00 AM"),
    ("0 0 10 * MON,*/1", "At 12:00 AM"),
    ("0 0 1/1,10 * MON", "At 12:00 AM"),
    # one day field starts with "*", so both have to match
    ("0 0 */1,10 * MON", "At 12:00 AM, only on Monday"),
    ("0 0 10 * */1,MON", "At 12:00 AM, on day 10 of the month"),
    ("0 0 10,*/1 * *", "At 12:00 AM"),
    ("0 0 * * MON,*/1", "At 12:00 AM"),
    ("0 0 10,*/1 * */2", "At 12:00 AM, every 2 days of the week"),
])
def test_step_of_one_in_day_list(options: Options, expression: str, expected: str) -> None:
    assert get_description(expression, options) == expected


@pytest.mark.parametrize(("expression", "expected"), [  # type: ignore[untyped-decorator]
    ("*,5 * * * * *", "Every second"),
    ("*,5 * * * *", "Every minute"),
    ("0 *,5 * * *", "Every hour"),
    ("*/5 9,* * * *", "Every 5 minutes"),
    ("0 0 *,15 * *", "At 12:00 AM"),
    ("0 0 * *,3 *", "At 12:00 AM"),
    ("0 0 * * MON,*", "At 12:00 AM"),
    ("0 0 12 ? * * 2030,*", "At 12:00 PM"),
    # A leading wildcard makes both day fields required.
    ("0 0 *,5 * MON", "At 12:00 AM, only on Monday"),
    ("0 0 5 * *,MON", "At 12:00 AM, on day 5 of the month"),
    # With neither day field starting with "*", either field can match.
    ("0 0 5,* * MON", "At 12:00 AM"),
    ("0 0 5 * MON,*", "At 12:00 AM"),
])
def test_wildcard_item_in_list(options: Options, expression: str, expected: str) -> None:
    assert get_description(expression, options) == expected
