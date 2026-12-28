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
from typing import ClassVar

from .Exception import FormatError, MissingFieldError


def _six_fields_have_year(parts: list[str]) -> bool:
    """Detect a year from the last field or a question mark in a day field."""
    year_item = r"(?:^|,)\d{4}(?:-\d{4})?(?:/\d+)?(?=,|$)"
    return bool(re.search(year_item, parts[5])) or "?" in (parts[2], parts[4])


class ExpressionParser:
    _expression = ""

    _cron_days: ClassVar[dict[int, str]] = {
        0: "SUN",
        1: "MON",
        2: "TUE",
        3: "WED",
        4: "THU",
        5: "FRI",
        6: "SAT",
    }

    _cron_months: ClassVar[dict[int, str]] = {
        1: "JAN",
        2: "FEB",
        3: "MAR",
        4: "APR",
        5: "MAY",
        6: "JUN",
        7: "JUL",
        8: "AUG",
        9: "SEP",
        10: "OCT",
        11: "NOV",
        12: "DEC",
    }

    def __init__(self, expression: str, *, six_field_expression_has_seconds: bool | None, day_of_week_start_index_zero: bool) -> None:
        """Initializes a new instance of the ExpressionParser class
        Args:
            expression: The cron expression string
            options: Parsing options

        """
        self._expression = expression
        self._six_field_expression_has_seconds = six_field_expression_has_seconds
        self._day_of_week_start_index_zero = day_of_week_start_index_zero
        # Set by normalize_expression, before a leading "1/" is rewritten to "*/"
        self.either_day_field_matches = False

    def parse(self) -> list[str]:
        """Parses the cron expression string
        Returns:
            A 7 part string array, one part for each component of the cron expression (seconds, minutes, etc.)

        Raises:
            MissingFieldException: if _expression is empty or None
            FormatException: if _expression has wrong format

        """
        # Initialize all elements of parsed array to empty strings
        parsed = ["", "", "", "", "", "", ""]

        if not self._expression:
            msg = "ExpressionDescriptor.expression"
            raise MissingFieldError(msg)

        expression_parts_temp = self._expression.split()
        expression_parts_temp_length = len(expression_parts_temp)
        if expression_parts_temp_length < 5:
            msg = f"Error: Expression only has {expression_parts_temp_length} parts.  At least 5 part are required."
            raise FormatError(msg)
        if expression_parts_temp_length == 5:
            # 5 part cron so shift array past seconds element
            for i, expression_part_temp in enumerate(expression_parts_temp):
                parsed[i + 1] = expression_part_temp
        elif expression_parts_temp_length == 6:
            has_seconds = self._six_field_expression_has_seconds
            is_year_with_no_seconds_part = _six_fields_have_year(expression_parts_temp) if has_seconds is None else not has_seconds
            for i, expression_part_temp in enumerate(expression_parts_temp):
                if is_year_with_no_seconds_part:
                    # Shift parts over by one
                    parsed[i + 1] = expression_part_temp
                else:
                    parsed[i] = expression_part_temp

        elif expression_parts_temp_length == 7:
            parsed = expression_parts_temp
        else:
            msg = f"Error: Expression has too many parts ({expression_parts_temp_length}).  Expression must not have more than 7 parts."
            raise FormatError(msg)
        self.normalize_expression(parsed)

        return parsed

    def normalize_expression(self, expression_parts: list[str]) -> None:
        """Converts cron expression components into consistent, predictable formats.

        Args:
            expression_parts: A 7 part string array, one part for each component of the cron expression
        Returns:
            None

        """
        # Before any rewriting, so that names such as JAN are still names and errors quote the input
        self._check_steps(expression_parts)
        self._check_ranges(expression_parts)

        # A zero-padded number reads as its value: 00 is 0 and 5/01 is 5/1, so 00 * * * * is "every hour",
        # not "at 00 minutes past the hour"
        expression_parts[:] = [re.sub(r"(?<!\d)0+(?=\d)", "", part) for part in expression_parts]

        # convert ? to * only for DOM and DOW
        # (DOM is upper-cased too: l/w mean L/W, as the validator allows)
        expression_parts[3] = expression_parts[3].replace("?", "*").upper()
        expression_parts[5] = expression_parts[5].replace("?", "*")

        # As in Cronie: if neither day field starts with "*", a day that matches either of them is enough.
        # Check this before the "1/" start values below are rewritten.
        self.either_day_field_matches = not any(expression_parts[i].startswith("*") for i in (3, 5))

        # convert 0/, 1/ to */
        if expression_parts[0].startswith("0/"):
            expression_parts[0] = expression_parts[0].replace("0/", "*/", 1)  # seconds

        if expression_parts[1].startswith("0/"):
            expression_parts[1] = expression_parts[1].replace("0/", "*/", 1)  # minutes

        if expression_parts[2].startswith("0/"):
            expression_parts[2] = expression_parts[2].replace("0/", "*/", 1)  # hours

        if expression_parts[3].startswith("1/"):
            expression_parts[3] = expression_parts[3].replace("1/", "*/", 1)  # DOM

        if expression_parts[4].startswith("1/"):
            expression_parts[4] = expression_parts[4].replace("1/", "*/", 1)  # Month

        if not self._day_of_week_start_index_zero and expression_parts[5].startswith("1/"):
            expression_parts[5] = expression_parts[5].replace("1/", "*/", 1)  # DOW

        if expression_parts[6].startswith("1/"):
            expression_parts[6] = expression_parts[6].replace("1/", "*/", 1)  # Years

        self._check_day_of_week_occurrences(expression_parts[5])

        # Resolve step bounds before Sunday aliases and one-based digits are adjusted.
        expression_parts[5] = self._normalize_day_of_week_steps(expression_parts[5])
        expression_parts[5] = self._normalize_day_of_week_full_week_range(expression_parts[5])

        # Adjust DOW based on dayOfWeekStartIndexZero option
        expression_parts[5] = re.sub(r"(^\d+)|([^#/\s\d]\d+)", self._adjust_day_of_week_digit, expression_parts[5])

        # Convert DOM '?' to '*'
        if expression_parts[3] == "?":
            expression_parts[3] = "*"

        # convert SUN-SAT format to 0-6 format
        expression_parts[5] = self._normalize_day_of_week_names(expression_parts[5])

        # 0 and 7 are both Sunday, so "0,7" ends up as "0,0" here; name each day once.
        expression_parts[5] = ",".join(dict.fromkeys(expression_parts[5].split(",")))

        # convert JAN-DEC format to 1-12 format
        for month_number in self._cron_months:
            expression_parts[4] = expression_parts[4].upper().replace(
                self._cron_months[month_number], str(month_number))

        # convert 0 second to (empty)
        if expression_parts[0] == "0":
            expression_parts[0] = ""

        # Resolve this first: a "/" left in the list would change how the next time part is read.
        # A lone "1/1", rewritten to "*/1" above, matches every day too.
        covers_every_day = self.either_day_field_matches and any(
            expression_parts[i] == "*/1" or self._list_covers_all_values(expression_parts[i]) for i in (3, 5))
        expression_parts[:] = [self._normalize_list(part) for part in expression_parts]
        if covers_every_day:
            expression_parts[3] = expression_parts[5] = "*"

        # If time interval is specified for seconds or minutes and next time part is single item, make it a "self-range" so
        # the expression can be interpreted as an interval 'between' range.
        # For example:
        # 0-20/3 9 * * * => 0-20/3 9-9 * * * (9 => 9-9)
        # */5 3 * * * => */5 3-3 * * * (3 => 3-3)
        star_and_slash = ["*", "/"]
        has_part_zero_star_and_slash = any(ext in expression_parts[0] for ext in star_and_slash)
        has_part_one_star_and_slash = any(ext in expression_parts[1] for ext in star_and_slash)
        has_part_two_special_chars = any(ext in expression_parts[2] for ext in ["*", "-", ",", "/"])
        if not has_part_two_special_chars and (has_part_zero_star_and_slash or has_part_one_star_and_slash):
            expression_parts[2] += f"-{expression_parts[2]}"

        # Loop through all parts and apply global normalization
        length = len(expression_parts)
        for i in range(length):

            # convert all '*/1' to '*'
            if expression_parts[i] == "*/1":
                expression_parts[i] = "*"

            expression_parts[i] = self._step_starts_to_ranges(i, expression_parts[i])

    @staticmethod
    def _step_starts_to_ranges(index: int, expression: str) -> str:
        """Convert Month,Year step values with a starting value (i.e. not '*') to between expressions.

        This allows us to reuse the between expression handling for step values.
        Each item of a list of steps ("1-6/2,3/4") is converted too, as such lists are described item by item.
        In a list with other values, a start with a step of one is the range it covers ("1,3/1" is "1,3-12").

        For Example:
        - month part '3/2' will be converted to '3-12/2' (every 2 months between March and December)
        """
        step_range_through = {4: "12", 6: "9999"}.get(index)
        if step_range_through is None:
            return expression
        items = expression.split(",")
        for i, item in enumerate(items):
            if "/" in item and not any(exp in item for exp in ["*", "-"]):
                start = item.split("/")[0]
                if start.isdigit() and int(start) == int(step_range_through):
                    # Starting at the last value, only that value is matched: "12/1" is "12".
                    # Done first, so "3/1,12/1" is a list with a value, as "3/1,12" is
                    items[i] = str(int(start))
        only_steps = all("/" in item for item in items)
        for i, item in enumerate(items):
            if "/" in item and not any(exp in item for exp in ["*", "-"]):
                start, step = item.split("/")
                if only_steps:
                    items[i] = f"{start}-{step_range_through}/{step}"
                elif step == "1":
                    items[i] = f"{start}-{step_range_through}"
        return ",".join(items)

    def _list_covers_all_values(self, expression: str) -> bool:
        """Check for a list item that matches every value in the field."""
        items = expression.split(",")
        return len(items) > 1 and ("*" in items or "*/1" in items)

    def _normalize_list(self, expression: str) -> str:
        """Collapse lists with "*" or "*/1", and simplify ranges with a step of one."""
        if self._list_covers_all_values(expression):
            return "*"
        items = expression.split(",")
        if len(items) == 1:
            return expression
        return ",".join(re.sub(r"^(\w+-\w+)/1$", r"\1", item) for item in items)

    def _normalize_day_of_week_names(self, expression: str) -> str:
        """Convert SUN-SAT names to 0-6, and a bare L to 6."""
        expression = expression.upper()
        for day_number, day_name in self._cron_days.items():
            expression = expression.replace(day_name, str(day_number))
        # A bare L is the last day of the week, Saturday (as in Quartz), also as a list item
        return ",".join("6" if item == "L" else item for item in expression.split(","))

    def _normalize_day_of_week_steps(self, expression: str) -> str:
        """Keep weekday steps within their list item and the selected numbering scheme."""
        offset = 0 if self._day_of_week_start_index_zero else 1
        day_names = {name: number + offset for number, name in self._cron_days.items()}

        def day_number(value: str) -> int | None:
            return int(value) if value.isdigit() else day_names.get(value.upper())

        segments = expression.split(",")
        for i, segment in enumerate(segments):
            match = re.fullmatch(r"(\d+|[A-Za-z]{3})(?:-(\d+|[A-Za-z]{3}))?/(\d+)", segment)
            if match is None:
                continue
            start = day_number(match[1])
            end = day_number(match[2]) if match[2] is not None else 7
            if start is None or end is None:
                continue
            # In zero-based mode, a range ending in Sunday can use 0 or 7.
            if self._day_of_week_start_index_zero:
                if end == 0 and start > 0:
                    end = 7
                # Sunday already occurs at 0 in this full-week range.
                if start == 0 and end == 7:
                    end = 6
            step = int(match[3])
            if end >= start and step > end - start:
                segments[i] = str(start)
            elif step == 1:
                segments[i] = f"{start}-{end}"
            else:
                segments[i] = f"{start}-{end}/{step}"
        return ",".join(segments)

    def _normalize_day_of_week_full_week_range(self, expression: str) -> str:
        """Read a zero-based Sunday-to-Sunday range (0-7) as 0-6, so 7 does not wrap it to 0-0."""
        if not self._day_of_week_start_index_zero:
            return expression
        segments = expression.split(",")
        for i, segment in enumerate(segments):
            if re.fullmatch(r"(?:0+|SUN)-0*7", segment, flags=re.IGNORECASE):
                segments[i] = "0-6"
        return ",".join(segments)

    @staticmethod
    def _check_steps(expression_parts: list[str]) -> None:
        """A step is a start and a positive number, as in "*/5" (every 5 minutes)."""
        for item in (item for part in expression_parts for item in part.split(",") if "/" in item):
            start, _, step = item.partition("/")
            if not (start and step.isdecimal() and int(step) > 0):
                msg = f"Error: Step '{item}' is not valid.  Expected a value such as */5 or 0/15."
                raise FormatError(msg)

    @staticmethod
    def _check_ranges(expression_parts: list[str]) -> None:
        """Numbers of the time, day of month and month fields are within the field's range (weekdays are checked later)."""
        fields = (("Second", 0, 59), ("Minute", 0, 59), ("Hour", 0, 23), ("Day of month", 1, 31), ("Month", 1, 12))
        for part, (name, minimum, maximum) in zip(expression_parts, fields, strict=False):
            for item in part.split(","):
                value = re.fullmatch(r"(-?\d+)(?:-(\d+))?", item.partition("/")[0])
                for number in value.groups() if value else ():
                    if number is not None and not minimum <= int(number) <= maximum:
                        msg = f"Error: {name} '{number}' is out of range.  Expected values are {minimum}-{maximum}."
                        raise FormatError(msg)

    @staticmethod
    def _check_day_of_week_occurrences(expression: str) -> None:
        """The weekday of the month is the first to the fifth, as in "1#2" (the second Monday)."""
        for occurrence in re.findall(r"#([^,]*)", expression):
            if not (occurrence.isdecimal() and 1 <= int(occurrence) <= 5):
                msg = f"Error: Weekday occurrence '{occurrence}' is out of range.  Expected values are 1-5."
                raise FormatError(msg)

    def _adjust_day_of_week_digit(self, match: re.Match[str]) -> str:
        """Adjusts a single day-of-week digit based on the dayOfWeekStartIndexZero option."""
        match_value = match.group()
        dow_digits = re.sub(r"\D", "", match_value)
        day_number = int(dow_digits)
        minimum = 0 if self._day_of_week_start_index_zero else 1
        if not minimum <= day_number <= 7:
            msg = f"Error: Day of week '{dow_digits}' is out of range.  Expected values are {minimum}-7."
            raise FormatError(msg)
        day_number_adjusted = day_number % 7 if self._day_of_week_start_index_zero else day_number - 1

        return match_value.replace(dow_digits, str(day_number_adjusted))
