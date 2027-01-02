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
from __future__ import annotations

import datetime
import locale
import re
import warnings
from typing import TYPE_CHECKING

from .CasingTypeEnum import CasingTypeEnum
from .DescriptionTypeEnum import DescriptionTypeEnum
from .Exception import FormatError
from .ExpressionParser import ExpressionParser
from .GetText import GetText
from .StringBuilder import StringBuilder

if TYPE_CHECKING:
    from collections.abc import Callable

    from babel import Locale as BabelLocale

    from .Options import Options


class _Unset:
    """Distinguishes an omitted argument from an explicit None."""


_UNSET = _Unset()


class ExpressionDescriptor:
    """Convert a cron expression into a human-readable string.

    For user-supplied expressions, call ExpressionValidator().validate(expression)
    before constructing the descriptor. Validation is optional and runs separately.
    """

    _special_characters = ("/", "-", ",", "*")
    _last_day_offset = re.compile(r"L-(\d{1,2})")
    _nearest_weekday = re.compile(r"(\d{1,2})W|W(\d{1,2})")

    _twelve_hour_locales = (
         "en_US",  # United States
         "en_CA",  # Canada (English)
         "fr_CA",  # Canada (French)
         "en_AU",  # Australia
         "en_NZ",  # New Zealand
         "en_IE",  # Ireland
         "en_PH",  # Philippines
         "es_MX",  # Mexico
         "en_PK",  # Pakistan
         "en_IN",  # India
         "ar_SA",  # Saudi Arabia
         "bn_BD",  # Bangladesh
         "es_HN",  # Honduras
         "es_SV",  # El Salvador
         "es_NI",  # Nicaragua
         "ar_JO",  # Jordan
         "ar_EG",  # Egypt
         "es_CO",  # Colombia
     )

    _expression = ""
    _expression_parts: list[str]

    def __init__(
        self,
        expression: str,
        options: Options | None=None,
        *,
        casing_type: CasingTypeEnum | None = None,
        locale_code: str | _Unset | None = _UNSET,
        locale_location: str | _Unset | None = _UNSET,
        verbose: bool | None = None,
        day_of_week_start_index_zero: bool| None = None,
        use_24hour_time_format: bool | _Unset | None = _UNSET,
        six_field_expression_has_seconds: bool | _Unset | None = _UNSET,
    ) -> None:
        """Initializes a new instance of the ExpressionDescriptor

        Args:
            expression: The cron expression string
            options: Options to control the output description

        """
        self._expression = expression
        self._expression_parts = []
        self._either_day_field_matches = False

        # Resolve omitted arguments before passing configuration to other components.
        # None explicitly requests autodetection (or the default locale location).
        if isinstance(locale_code, _Unset):
            locale_code = options.locale_code if options is not None else None
        if isinstance(locale_location, _Unset):
            locale_location = options.locale_location if options is not None else None
        if isinstance(use_24hour_time_format, _Unset):
            use_24hour_time_format = options.use_24hour_time_format if options is not None else None
        if isinstance(six_field_expression_has_seconds, _Unset):
            six_field_expression_has_seconds = options.six_field_expression_has_seconds if options is not None else None

        if verbose is None:
            verbose = options.verbose if options is not None else False
        if casing_type is None:
            casing_type = options.casing_type if options is not None else CasingTypeEnum.Sentence
        if day_of_week_start_index_zero is None:
            day_of_week_start_index_zero = options.day_of_week_start_index_zero if options is not None else True

        self._verbose = verbose
        self._kept_verbose_items: dict[str, None] = {}
        self._casing_type = casing_type

        if not locale_code:
            # Autodetect
            code, _encoding = locale.getlocale()
            if not code:
                warnings.warn(
                    "No system locale set. Falling back to 'en_US'. "
                    "Set LANG/LC_ALL or pass locale_code to override.",
                    stacklevel=2,
                )
                code = "en_US"
            locale_code = code

        if use_24hour_time_format is None:
            # Autodetect
            self._use_24hour_time_format = locale_code not in self._twelve_hour_locales
        else:
            self._use_24hour_time_format = use_24hour_time_format

        # Initializes localization
        self.get_text = GetText(locale_code, locale_location)

        # Parse expression
        parser = ExpressionParser(
            self._expression,
            six_field_expression_has_seconds=six_field_expression_has_seconds,
            day_of_week_start_index_zero=day_of_week_start_index_zero,
        )
        try:
            self._expression_parts = parser.parse()
            self._either_day_field_matches = parser.either_day_field_matches
        except (ValueError, IndexError, KeyError, OverflowError) as e:
            raise FormatError(self._get_format_error_message()) from e

    def translate(self, message: str) -> str:
        return self.get_text.trans.gettext(message)

    def get_description(self, description_type: DescriptionTypeEnum = DescriptionTypeEnum.FULL) -> str:
        """Generates a humanreadable string for the Cron Expression

        Args:
            description_type: Which part(s) of the expression to describe
        Returns:
            The cron expression description
        Raises:
            FormatError: if the requested description cannot be generated from the expression

        """
        choices = {
            DescriptionTypeEnum.FULL: self.get_full_description,
            DescriptionTypeEnum.TIMEOFDAY: self.get_time_of_day_description,
            DescriptionTypeEnum.HOURS: self.get_hours_description,
            DescriptionTypeEnum.MINUTES: self.get_minutes_description,
            DescriptionTypeEnum.SECONDS: self.get_seconds_description,
            DescriptionTypeEnum.DAYOFMONTH: self.get_day_of_month_description,
            DescriptionTypeEnum.MONTH: self.get_month_description,
            DescriptionTypeEnum.DAYOFWEEK: self.get_day_of_week_description,
            DescriptionTypeEnum.YEAR: self.get_year_description,
        }

        try:
            return choices.get(description_type, self.get_seconds_description)()
        except (ValueError, IndexError, KeyError, OverflowError) as e:
            raise FormatError(self._get_format_error_message()) from e

    def _get_format_error_message(self) -> str:
        message = "An error occurred when generating the expression description.  Check the cron expression syntax."
        return self.translate(message) or message

    def get_full_description(self) -> str:
        """Generates the FULL description

        Returns:
            The FULL description
        Raises:
            FormatException: if formatting fails

        """
        try:
            time_segment = self.get_time_of_day_description()
            day_of_month_desc = self.get_day_of_month_description()
            month_desc = self.get_month_description()
            day_of_week_desc = self.get_day_of_week_description()
            year_desc = self.get_year_description()

            description = f"{time_segment}{day_of_month_desc}{day_of_week_desc}{month_desc}{year_desc}"

            description = self.transform_verbosity(description, use_verbose_format=self._verbose)
            description = ExpressionDescriptor.transform_case(description, self._casing_type)
        except FormatError:
            raise
        except Exception as e:
            raise FormatError(self._get_format_error_message()) from e

        return description

    def get_time_of_day_description(self) -> str:
        """Generates a description for only the TIMEOFDAY portion of the expression

        Returns:
            The TIMEOFDAY description

        """
        seconds_expression = self._expression_parts[0]
        minute_expression = self._expression_parts[1]
        hour_expression = self._expression_parts[2]

        description = StringBuilder()

        # handle special cases first
        if any(exp in minute_expression for exp in self._special_characters) is False and \
            any(exp in hour_expression for exp in self._special_characters) is False and \
                any(exp in seconds_expression for exp in self._special_characters) is False:
            # specific time of day (i.e. 10 14)
            description.append(self.translate("At "))
            description.append(
                self.format_time(
                    hour_expression,
                    minute_expression,
                    seconds_expression))
        elif seconds_expression == "" and "-" in minute_expression and \
            "," not in minute_expression and \
                any(exp in hour_expression for exp in self._special_characters) is False:
            # minute range in single hour (i.e. 0-10 11)
            minute_parts = minute_expression.split("-")
            description.append(self.translate("Every minute between {0} and {1}").format(
                self.format_time(hour_expression, minute_parts[0]), self.format_time(hour_expression, minute_parts[1])))
        elif seconds_expression == "" and "," in hour_expression and "-" not in hour_expression and \
                "/" not in hour_expression and any(exp in minute_expression for exp in self._special_characters) is False:
            # hours list with single minute (o.e. 30 6,14,16)
            hour_parts = hour_expression.split(",")
            description.append(self.translate("At"))
            for i, hour_part in enumerate(hour_parts):
                if description:
                    description.append(" ")
                description.append(self.format_time(hour_part, minute_expression))

                if i < (len(hour_parts) - 2):
                    description.append(",")

                if i == len(hour_parts) - 2:
                    description.append(self.translate(" and"))
        else:
            # default time description
            seconds_description = self.get_seconds_description()
            minutes_description = self.get_minutes_description()
            hours_description = self.get_hours_description()

            description.append(seconds_description)

            if description and minutes_description:
                description.append(", ")

            description.append(minutes_description)

            if description and hours_description:
                description.append(", ")

            description.append(hours_description)
        return str(description)

    def get_seconds_description(self) -> str:
        """Generates a description for only the SECONDS portion of the expression

        Returns:
            The SECONDS description

        """

        def get_description_format(s: str) -> str:
            try:
                if self._field_format_is_singular(s):
                    # a catalog without the singular keeps the plural message
                    return self.translate("at {0} seconds past the minute [singular]") or self.translate("at {0} seconds past the minute")

                if int(s) < 20:
                    return self.translate("at {0} seconds past the minute")

                return self.translate("at {0} seconds past the minute [grThen20]") or self.translate("at {0} seconds past the minute")
            except ValueError:
                return self.translate("at {0} seconds past the minute")

        return self.get_segment_description(
            self._expression_parts[0],
            self.translate("every second"),
            lambda s: s,
            lambda s: self.translate("every {0} seconds").format(s),
            lambda _: self.translate("seconds {0} through {1} past the minute"),
            get_description_format,
            lambda _: self.translate(", second {0} through second {1}") or self.translate(", {0} through {1}"),
        )

    def get_minutes_description(self) -> str:
        """Generates a description for only the MINUTE portion of the expression

        Returns:
            The MINUTE description

        """
        seconds_expression = self._expression_parts[0]
        minute_expression = self._expression_parts[1]
        hour_expression = self._expression_parts[2]
        # A range of hours (9-17), also as a list item (9-11,13-17), reads as a whole time window,
        # so minute 0 is kept. A stepped range (9-17/2) already reads "every 2 hours".
        is_hour_range = any("-" in item and "/" not in item for item in hour_expression.split(","))

        def get_description_format(s: str) -> str:
            # Only a lone minute 0 is left out: a list item such as 0/15 needs the 0 after "starting"
            if minute_expression == "0" and seconds_expression == "" and not is_hour_range:
                return ""

            try:
                if self._field_format_is_singular(s):
                    # a catalog without the singular keeps the plural message
                    return self.translate("at {0} minutes past the hour [singular]") or self.translate("at {0} minutes past the hour")

                if int(s) < 20:
                    return self.translate("at {0} minutes past the hour")

                return self.translate("at {0} minutes past the hour [grThen20]") or self.translate("at {0} minutes past the hour")
            except ValueError:
                return self.translate("at {0} minutes past the hour")

        return self.get_segment_description(
            minute_expression,
            self.translate("every minute"),
            lambda s: s,
            lambda s: self.translate("every {0} minutes").format(s),
            lambda _: self.translate("minutes {0} through {1} past the hour"),
            get_description_format,
            lambda _: self.translate(", minute {0} through minute {1}") or self.translate(", {0} through {1}"),
        )

    def get_hours_description(self) -> str:
        """Generates a description for only the HOUR portion of the expression

        Returns:
            The HOUR description

        """
        expression = self._expression_parts[2]

        # Some locales give each range its own preposition. In mixed lists,
        # single hours also need their preposition instead of one for the whole list.
        list_format = ""
        if "," in expression and any("-" in part and "/" not in part for part in expression.split(",")):
            list_format = self.translate("at {0} [hourRanges]")

        return self.get_segment_description(
            expression,
            self.translate("every hour"),
            lambda s: self.format_time(s, "0"),
            lambda s: self.translate("every {0} hours").format(s),
            lambda _: self.translate("between {0} and {1}"),
            lambda _: list_format or self.translate("at {0}"),
            lambda _: self.translate(", hour {0} through hour {1}") or self.translate(", {0} through {1}"),
            get_list_item_description=(
                (lambda s: self.translate("at {0}").format(self.format_time(s, "0"))) if list_format else None
            ),
        )

    def get_day_of_week_description(self) -> str:
        """Generates a description for only the DAYOFWEEK portion of the expression

        Returns:
            The DAYOFWEEK description

        """
        if self._expression_parts[5] == "*":
            # DOW is specified as * so we will not generate a description and defer to DOM part.
            # Otherwise, we could get a contradiction like "on day 1 of the month, every day"
            # or a dupe description like "every day, every day".
            return ""

        def get_day_name(s: str) -> str:
            exp = s
            if "#" in s:
                exp, _ = s.split("#", 2)
            elif "L" in s:
                exp = exp.replace("L", "")
            return self.get_text.day_name(int(exp))

        def get_ordinal(value: int) -> str:
            keys = {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth"}
            key = keys.get(value)
            return self.translate(key) if key else ""

        def format_nth_days(items: str) -> str:
            # The month text can precede the placeholder in some locales.
            return self.translate(", on the ") + self.translate(" {0} of the month").removeprefix(" ").format(items)

        def get_format(s: str) -> str:
            if "#" in s:
                day_of_week_of_month = s[s.find("#") + 1:]

                try:
                    day_of_week_of_month_number = int(day_of_week_of_month)
                    day_of_week_of_month_description = get_ordinal(day_of_week_of_month_number)
                except ValueError:
                    day_of_week_of_month_description = ""

                formatted = "{}{}{}".format(self.translate(", on the "), day_of_week_of_month_description, self.translate(" {0} of the month"))
            elif "L" in s:
                formatted = self.translate(", on the last {0} of the month")
            elif self._expression_parts[3] != "*" and not self._day_field_starts_with_asterisk(self._expression_parts[3]):
                # When day-of-month is also restricted (e.g. "1,15"), cron fires on either
                # match (OR), so prefer "or on"; locales lacking that translation keep
                # their existing "only on" wording. The days after a leading step such as */N are
                # only named, as "every 2 days of the week and or on Monday" would not read.
                formatted = (
                    ", {0}" if "," in s and (s.startswith("*/") or self._starts_with_step_then_day(s))
                    else self.translate(", or on {0}") or self.translate(", only on {0}")
                )
            else:
                # A day-of-month field that still starts with "*" (e.g. "*/2") hits cron's
                # long-standing "asterisk bug" (see crontab.guru/cron-bug.html): real cron
                # implementations AND it with day-of-week instead of ORing it, so keep
                # "only on" to match actual cron behavior, not the POSIX spec.
                formatted = self._after_step_format(s, ", on {0}", self.translate(", only on {0}"))

            return formatted

        dow_expression = self._expression_parts[5]

        # A list of nth weekdays (e.g. 1#2,3#4) carries an ordinal on each item
        if "," in dow_expression and "#" in dow_expression:
            matches = [re.fullmatch(r"(\d+)#(0*[1-5])", s) for s in dow_expression.split(",")]
            parts = [(m[1], get_ordinal(int(m[2]))) for m in matches if m]
            if len(parts) == len(matches):
                if len({day for day, _ in parts}) == 1:
                    items = self.get_list_description([ordinal for _, ordinal in parts]) + " " + get_day_name(parts[0][0])
                else:
                    items = self.get_list_description([f"{ordinal} {get_day_name(day)}" for day, ordinal in parts])
                return format_nth_days(items)

        if "," in dow_expression and ("#" in dow_expression or "L" in dow_expression):
            segments = dow_expression.split(",")
            special = [s for s in segments if re.fullmatch(r"\d+(#0*[1-5]|L)", s)]
            plain = [s for s in segments if "#" not in s and "L" not in s]
            if special and (plain or "#" in dow_expression) and len(special) + len(plain) == len(segments):
                description = self._day_of_week_list_prefix(",".join(plain), dow_expression, self.get_segment_description(
                    ",".join(plain),
                    self.translate(", every day"),
                    get_day_name,
                    lambda s: self.translate(", every {0} days of the week").format(s),
                    lambda _: self.translate(", {0} through {1}"),
                    get_format,
                    lambda _: self.translate(", {0} through {1}"),
                ))
                groups = [description] if description else []
                for s in special:
                    _, separator, ordinal = s.partition("#")
                    day = get_day_name(s)
                    item = format_nth_days(f"{get_ordinal(int(ordinal))} {day}") if separator else get_format(s).format(day)
                    groups.append(item.lstrip(" ,、،") if groups else item)
                if len(groups) == 2 and len(plain) > 1:
                    groups[0] += ","
                return self.get_list_description(groups)

        description = self.get_segment_description(
            self._expression_parts[5],
            self.translate(", every day"),
            get_day_name,
            lambda s: self.translate(", every {0} days of the week").format(s),
            lambda _: self.translate(", {0} through {1}"),
            get_format,
            lambda _: self.translate(", {0} through {1}"),
        )
        return self._day_of_week_list_prefix(
            dow_expression, dow_expression, self._format_list_of_steps(dow_expression, description, get_format),
        )

    def _format_list_of_steps(self, expression: str, description: str, get_format: Callable[[str], str]) -> str:
        """Puts a list of only steps, whose items are described on their own, in the field format.

        So "or on" / "only on" still follows the whole day-of-week field, as for other lists.
        """
        if not description or not self._is_list_of_steps(expression):
            return description
        return get_format(expression).format(description[len(self._leading_separator(description)):])

    def _day_of_week_list_prefix(self, dow_expression: str, dow_field: str, description: str) -> str:
        """Puts "only on" or "or on" before a day-of-week list that starts with a step, or a lone range or step.

        Its days are only named in the list, so the word goes before the whole list.
        dow_expression is the part being described, dow_field the whole day-of-week field:
        cron decides between AND and OR by the first character of the whole field.
        """
        if not description or self._day_field_starts_with_asterisk(self._expression_parts[3]):
            return description
        # A day-of-week field starting with "*" (e.g. "*/2,4") makes cron AND it with a
        # restricted day-of-month, the same "asterisk bug" as above, so say "only on"
        if dow_expression.startswith("*/") and self._day_field_starts_with_asterisk(dow_field):
            prefix = self.translate(", only on {0}")
        # The same step after a leading "5L" or "1#2" (e.g. "5L,*/2") is ORed, and so is
        # another leading step followed by a day (e.g. "1-5/2,0"), so say "or on"
        elif dow_expression.startswith("*/") or self._starts_with_step_then_day(dow_expression):
            prefix = self.translate(", or on {0}") or self.translate(", only on {0}")
        # So is a lone range or step (e.g. "1-5", "1-5/2"); without an "or on" translation keep it as is,
        # since "only on" would read even more like both fields had to match
        elif re.fullmatch(r"\d+(-\d+)?/\d+|\d+-\d+", dow_expression) and self.translate(", or on {0}"):
            prefix = self.translate(", or on {0}")
        else:
            return description
        return prefix.format(description[len(self._leading_separator(description)):])

    def _day_field_starts_with_asterisk(self, expression: str) -> bool:
        """Whether a day field starts with "*", so that cron ANDs it with the other day field.

        The parser rewrites a leading "1/" to "*/" ("1/2" to "*/2"), but cron still reads "1/2" as
        not starting with "*", and ORs the two day fields when neither of them did.
        """
        return expression.startswith("*") and not self._either_day_field_matches

    @staticmethod
    def _is_list_of_steps(expression: str) -> bool:
        """Whether a list has only steps, not all of them */N ("0-30/10,40-59/5", "1-5/2,*/3")."""
        segments = expression.split(",")
        return (
            len(segments) > 1
            and all("/" in segment for segment in segments)
            and not all(segment.startswith("*/") for segment in segments)
        )

    @staticmethod
    def _starts_with_step_then_day(expression: str) -> bool:
        """Whether a list starts with a step (1-5/2, 2/3) and has a plain item after it ("1-5/2,0")."""
        items = expression.split(",")
        return len(items) > 1 and "/" in items[0] and any("/" not in item for item in items)

    def get_month_description(self) -> str:
        """Generates a description for only the MONTH portion of the expression

        Returns:
            The MONTH description

        """
        return self.get_segment_description(
            self._expression_parts[4],
            "",
            lambda s: self.get_text.month_name(int(s)),
            lambda s: self.translate(", every {0} months").format(s),
            lambda _: self.translate(", month {0} through month {1}") or self.translate(", {0} through {1}"),
            lambda s: self._after_step_format(s, ", in {0}", self.translate(", only in {0}")),
            lambda _: self.translate(", month {0} through month {1}") or self.translate(", {0} through {1}"),
        )

    def get_day_of_month_description(self) -> str:
        """Generates a description for only the DAYOFMONTH portion of the expression

        Returns:
            The DAYOFMONTH description

        """
        expression = self._expression_parts[3]
        items = expression.split(",")
        for item in items:
            self._check_day_of_month_item(item)
        if "," not in expression:
            return self._describe_day_of_month(expression)

        # Keep ordinary days together and describe each month-end or weekday item separately.
        ordinary_days = []
        last_days = []
        offsets = []
        weekdays = []
        for item in items:
            if item == "L":
                last_days.append(item)
            elif self._last_day_offset.fullmatch(item):
                offsets.append(item)
            elif item in ("LW", "WL") or self._nearest_weekday.fullmatch(item):
                weekdays.append(item)
            else:
                ordinary_days.append(item)

        if not (last_days or offsets or weekdays):
            return self._describe_day_of_month(expression)

        groups = ([",".join(ordinary_days)] if ordinary_days else []) + last_days + offsets + weekdays
        descriptions = [description for group in groups if (description := self._describe_day_of_month(group))]
        if not descriptions:
            return ""
        first, *rest = descriptions
        return self.translate(" and ").join([first, *(part.removeprefix(self._leading_separator(part)) for part in rest)])

    def _check_day_of_month_item(self, item: str) -> None:
        """Raise FormatError for an L or W item that is not LW, WL, L-n, nW or Wn.

        W refers to a day number, from 1 to 31. The offset of L-n is from 0 (L-0 is the last
        day of the month, as in Quartz) to 30.
        """
        if "W" not in item and not item.startswith("L-"):
            return
        if item in ("LW", "WL"):
            return
        offset = self._last_day_offset.fullmatch(item)
        if offset and int(offset[1]) <= 30:
            return
        weekday = self._nearest_weekday.fullmatch(item)
        if weekday and 1 <= int(weekday[1] or weekday[2]) <= 31:
            return
        msg = (
            f"Error: Day of month '{item}' is not valid.  "
            "Expected LW, L-n with n from 0 to 30, nW or Wn with n from 1 to 31."
        )
        raise FormatError(msg)

    def _describe_day_of_month(self, expression: str) -> str:
        if expression == "L":
            return self.translate(", on the last day of the month")
        if expression in ("LW", "WL"):
            return self.translate(", on the last weekday of the month")

        weekday = self._nearest_weekday.fullmatch(expression)
        if weekday:
            day_number = int(weekday[1] or weekday[2])
            day_string = self.translate("first weekday") if day_number == 1 else self.translate("weekday nearest day {0}").format(day_number)
            return self.translate(", on the {0} of the month").format(day_string)

        if expression == "*" and self._expression_parts[5] != "*":
            # Avoid a redundant day-of-month clause when the weekday is specified.
            return ""

        offset = self._last_day_offset.fullmatch(expression)
        if offset:
            if int(offset[1]) == 0:
                return self.translate(", on the last day of the month")
            if int(offset[1]) == 1:
                # a catalog without the singular keeps the plural message
                message = (
                    self.translate(", {0} days before the last day of the month [singular]")
                    or self.translate(", {0} days before the last day of the month")
                )
            else:
                message = self.translate(", {0} days before the last day of the month")
            return message.format(offset[1])

        return self.get_segment_description(
            expression,
            self.translate(", every day"),
            lambda s: s,
            lambda s: self.translate(", every day") if s == "1" else self.translate(", every {0} days"),
            lambda _: self.translate(", between day {0} and {1} of the month"),
            lambda _: self.translate(", on day {0} of the month"),
            lambda _: self.translate(", {0} through {1}"),
        )

    def get_year_description(self) -> str:
        """Generates a description for only the YEAR portion of the expression

        Returns:
            The YEAR description

        """

        def format_year(s: str) -> str:
            regex = re.compile(r"^\d+$")
            if regex.match(s):
                year_int = int(s)
                if year_int < 1900:
                    return str(year_int)
                return datetime.date(year_int, 1, 1).strftime("%Y")

            return s

        return self.get_segment_description(
            self._expression_parts[6],
            "",
            format_year,
            lambda s: self.translate(", every {0} years").format(s),
            lambda _: self.translate(", year {0} through year {1}") or self.translate(", {0} through {1}"),
            lambda s: self._after_step_format(
                s, ", in {0}", self.translate(", only in year {0}") or self.translate(", only in {0}"),
            ),
            lambda _: self.translate(", year {0} through year {1}") or self.translate(", {0} through {1}"),
        )

    def get_list_description(self, items: list[str]) -> str:
        """Joins items as "a and b" or "a, b, and c" """
        description = ""
        for i, item in enumerate(items):
            if i > 0 and len(items) > 2:
                description += ","
                if i < len(items) - 1:
                    description += " "
            if i > 0 and (i == len(items) - 1 or len(items) == 2):
                description += self.translate(" and ")
            description += item
        return description

    def get_segment_description(
        self,
        expression: str,
        all_description: str,
        get_single_item_description: Callable[[str], str],
        get_interval_description_format: Callable[[str], str],
        get_between_description_format: Callable[[str], str],
        get_description_format: Callable[[str], str],
        get_range_format: Callable[[str], str],
        get_list_item_description: Callable[[str], str] | None = None,
    ) -> str:
        """Returns segment description
        Args:
            expression: Segment to descript
            all_description: *
            get_single_item_description: 1
            get_interval_description_format: 1/2
            get_between_description_format: 1-2
            get_description_format: format get_single_item_description
            get_list_item_description: optional formatter for single items in a comma-separated list
            get_range_format: function that formats range expressions depending on cron parts
        Returns:
            segment description

        """
        if not expression:
            return ""

        if expression == "*":
            return all_description

        if not any(ext in expression for ext in ["/", "-", ","]):
            return get_description_format(expression).format(get_single_item_description(expression))

        if "," in expression:
            return self._get_list_segment_description(
                expression,
                all_description,
                get_single_item_description,
                get_interval_description_format,
                get_between_description_format,
                get_description_format,
                get_range_format,
                get_list_item_description,
            )

        if "/" in expression:
            segments = expression.split("/")
            # a step of 1 is the same as "*": "every minute", not "every 1 minutes"
            description = (
                all_description
                if segments[1] == "1"
                else get_interval_description_format(segments[1]).format(segments[1])
            )

            # interval contains 'between' piece (i.e. 2-59/3 )
            if "-" in segments[0]:
                between_segment_description = self.generate_between_segment_description(
                    segments[0],
                    get_between_description_format,
                    get_single_item_description,
                )
                if not self._leading_separator(between_segment_description):
                    description += ", "

                description += between_segment_description
            elif not any(ext in segments[0] for ext in ["*", ","]):
                range_item_description = get_description_format(segments[0]).format(
                    get_single_item_description(segments[0]),
                )
                range_item_description = range_item_description.removeprefix(self._leading_separator(range_item_description))

                description += self.translate(", starting {0}").format(range_item_description)
                # A step of one (5/1) reads "every day, starting on day 5": keep its "every ..."
                # in the non-verbose format, or the clause would lose its frequency.
                if segments[1] == "1" and all_description:
                    item = description.removeprefix(self._leading_separator(description))
                    self._kept_verbose_items[item] = None
            return description

        if "-" in expression:
            return self.generate_between_segment_description(
                expression,
                get_between_description_format,
                get_single_item_description,
            )

        return "?"

    def _get_list_segment_description(
        self,
        expression: str,
        all_description: str,
        get_single_item_description: Callable[[str], str],
        get_interval_description_format: Callable[[str], str],
        get_between_description_format: Callable[[str], str],
        get_description_format: Callable[[str], str],
        get_range_format: Callable[[str], str],
        get_list_item_description: Callable[[str], str] | None,
    ) -> str:
        """Returns the description of a comma-separated list, see get_segment_description"""
        segments = expression.split(",")
        if self._is_list_of_steps(expression):
            # Only steps, like 0-30/10,40-59/5: describe each as on its own, since the field
            # format would read "at every 10 minutes, 0 through 30 and ... minutes past the hour"
            first, *rest = (
                self.get_segment_description(
                    segment,
                    all_description,
                    get_single_item_description,
                    get_interval_description_format,
                    get_between_description_format,
                    get_description_format,
                    get_range_format,
                )
                for segment in segments
            )
            return self.get_list_description([first, *(part.removeprefix(self._leading_separator(part)) for part in rest)])

        description_content = ""
        item_starts = []
        text_starts = []
        for i, segment in enumerate(segments):
            item_starts.append(len(description_content))

            if i > 0 and len(segments) > 2:
                description_content += ","

                if i < len(segments) - 1:
                    description_content += " "

            if i > 0 and len(segments) > 1 and (i == len(segments) - 1 or len(segments) == 2):
                description_content += self.translate(" and ")

            text_starts.append(len(description_content))

            if "/" in segment:
                step_description = self._describe_step_in_comma(
                    segment, all_description, get_interval_description_format, get_range_format,
                    get_single_item_description,
                )
                # As in a list of steps, 15/1 keeps its "every day" in the non-verbose format
                if segment.endswith("/1") and not segment.startswith("*/"):
                    self._kept_verbose_items[step_description] = None
                description_content += step_description
            elif "-" in segment:
                between_segment_description = self.generate_between_segment_description(
                    segment,
                    get_range_format,
                    get_single_item_description,
                )

                between_segment_description = between_segment_description.removeprefix(
                    self._leading_separator(between_segment_description),
                )

                description_content += between_segment_description
            else:
                description_content += (get_list_item_description or get_single_item_description)(segment)

        item_starts.append(len(description_content))
        return self._wrap_list_description(
            expression, segments, description_content, item_starts, text_starts,
            get_interval_description_format, get_description_format,
        )

    def generate_between_segment_description(
            self,
            between_expression: str,
            get_between_description_format: Callable[[str], str],
            get_single_item_description: Callable[[str], str],
    ) -> str:
        """Generates the between segment description
        :param between_expression:
        :param get_between_description_format:
        :param get_single_item_description:
        :return: The between segment description
        """
        description = ""
        between_segments = between_expression.split("-")
        between_segment_1_description = get_single_item_description(between_segments[0])
        between_segment_2_description = get_single_item_description(between_segments[1])
        between_segment_2_description = between_segment_2_description.replace(":00", ":59")

        between_description_format = get_between_description_format(between_expression)
        description += between_description_format.format(between_segment_1_description, between_segment_2_description)

        return description

    @staticmethod
    def _wrap_list_description(
        expression: str,
        segments: list[str],
        description_content: str,
        item_starts: list[int],
        text_starts: list[int],
        get_interval_description_format: Callable[[str], str],
        get_description_format: Callable[[str], str],
    ) -> str:
        """Wraps the described list items in the field format.

        Items like */10 already name their unit ("every 10 minutes"), so they are left out of
        the field format ("at {0} minutes past the hour") when they come first or last. So are
        other steps (0-30/10, 10/15) that come first, as "at every 10 minutes" would not read.
        item_starts holds where each item starts with its separator, text_starts where its text starts.
        """
        if all(segment.startswith("*/") for segment in segments):
            # Only steps: the field format is not used. Keep the separator that some fields'
            # interval formats start with (", every 2 days") once, before the whole list
            step = segments[0].split("/")[1]
            return ExpressionDescriptor._leading_separator(
                get_interval_description_format(step).format(step),
            ) + description_content

        description_format = get_description_format(expression)
        first_other, last_other = ExpressionDescriptor._field_format_bounds(segments)
        wrapped_length = item_starts[last_other + 1]
        if first_other == 0:
            return description_format.format(
                description_content[:wrapped_length],
            ) + description_content[wrapped_length:]

        # Leading steps: the field's separator (", on day {0} of the month") goes before the whole list
        separator = ExpressionDescriptor._leading_separator(description_format.format("0"))
        wrapped_start = text_starts[first_other]
        return separator + description_content[:wrapped_start] + description_format[len(separator):].format(
            description_content[wrapped_start:wrapped_length],
        ) + description_content[wrapped_length:]

    @staticmethod
    def _leading_steps_end(segments: list[str]) -> int:
        """Returns where the items after the leading steps of a list start, or 0.

        It is 0 when the list does not start with a step. Steps after that item (1-5/2,10,20-25/2)
        are wrapped in the field format with it, as in lists that start with a value.
        """
        return next((i for i, segment in enumerate(segments) if "/" not in segment), 0)

    @staticmethod
    def _field_format_bounds(segments: list[str]) -> tuple[int, int]:
        """Returns the first and last list items that the field format is applied to, see _wrap_list_description"""
        first = ExpressionDescriptor._leading_steps_end(segments)
        last = next((i for i in range(len(segments) - 1, 0, -1) if not segments[i].startswith("*/")), 0)
        return first, last

    @staticmethod
    def _field_format_is_singular(expression: str) -> bool:
        """Check whether the field format applies to just the value 1, as in "*/5,1"."""
        if "," in expression:
            segments = expression.split(",")
            first, last = ExpressionDescriptor._field_format_bounds(segments)
            if first != last:
                return False
            expression = segments[first]
        return expression.isdecimal() and int(expression) == 1

    def _after_step_format(self, expression: str, message: str, default: str) -> str:
        """Returns the translated message for the items after a leading 1-5/2 or 2/3 step, else default.

        After "every 2 months, January through May", "and only in October" would read as if
        October excluded the earlier months, so "and in October" is used where translated.
        """
        segments = expression.split(",")
        if len(segments) > 1 and not segments[0].startswith("*/") and self._leading_steps_end(segments):
            return self.translate(message) or default
        return default

    @staticmethod
    def _leading_separator(description: str) -> str:
        """Returns the separator a description starts with, if any.

        Interval formats of some fields start with one, and it differs per locale:
        ", " in en_US, "、" in ja_JP, "، " in fa_IR.
        """
        match = re.match(r"\W*", description)
        return match.group() if match else ""

    def _describe_step_in_comma(
        self,
        segment: str,
        all_description: str,
        get_interval_description_format: Callable[[str], str],
        get_range_format: Callable[[str], str],
        get_single_item_description: Callable[[str], str],
    ) -> str:
        """Describes a step expression that appears inside a comma-separated list.

        For example, given "6-23/2" from the expression "0,6-23/2", this produces
        "every 2 hours, 06:00 AM through 11:59 PM".
        """
        sub_segments = segment.split("/")
        # As outside a list, a step of 1 reads "every hour", not "every 1 hours"
        step_description = (
            all_description
            if sub_segments[1] == "1" and all_description
            else get_interval_description_format(sub_segments[1]).format(sub_segments[1])
        )
        # Some fields' interval formats start with a separator (", every 2 days"), which would
        # leave a dangling separator once the list is wrapped in the field's format
        step_description = step_description.removeprefix(self._leading_separator(step_description))
        if "-" in sub_segments[0]:
            between_desc = self.generate_between_segment_description(
                sub_segments[0], get_range_format, get_single_item_description,
            )
            # Keep the range format's own separator ("、" in ja_JP, "، " in fa_IR), as outside a list
            separator = self._leading_separator(between_desc)
            step_description += (separator or ", ") + between_desc.removeprefix(separator)
        elif sub_segments[0] != "*":
            range_item = get_single_item_description(sub_segments[0])
            step_description += self.translate(", starting {0}").format(range_item)
        return step_description

    def format_time(
        self,
        hour_expression: str,
        minute_expression: str,
        second_expression: str | None=None,
    ) -> str:
        """Given time parts, will construct a formatted time description
        Args:
            hour_expression: Hours part
            minute_expression: Minutes part
            second_expression: Seconds part
        Returns:
            Formatted time description

        """
        hour = int(hour_expression)

        period = ""
        if self._use_24hour_time_format is False:
            # Most catalogs do not translate AM and PM; without a marker 09:00 could be morning or evening
            period = " " + (self.translate("PM" if hour >= 12 else "AM") or self.get_text.day_period(hour))

            if hour > 12:
                hour -= 12

            if hour == 0:
                hour = 12

        minute = str(int(minute_expression))  # Removes leading zero if any
        second = ""
        if second_expression is not None and second_expression:
            second = "{}{}".format(":", str(int(second_expression)).zfill(2))

        return f"{str(hour).zfill(2)}:{minute.zfill(2)}{second}{period}"

    def transform_verbosity(self, description: str, *, use_verbose_format: bool = False) -> str:
        """Transforms the verbosity of the expression description by stripping verbosity from original description
        Args:
            description: The description to transform
            use_verbose_format: If True, will leave description as it, if False, will strip verbose parts
        Returns:
            The transformed description with proper verbosity

        """
        if not use_verbose_format:
            # Steps of one with a start value (e.g. 5/1) keep their "every ..." clause (see get_segment_description)
            kept = {f"\x00{i}\x00": item for i, item in enumerate(self._kept_verbose_items)}
            for placeholder, item in kept.items():
                description = description.replace(item, placeholder)
            description = description.replace(self.translate(", every minute"), "")
            description = description.replace(self.translate(", every hour"), "")
            description = description.replace(self.translate(", every day"), "")
            # Time segments use a literal separator, which may differ from the
            # punctuation in the catalog's complete hourly clause.
            hourly = self.translate("every hour")
            if hourly:
                description = re.sub(re.escape(", " + hourly) + r"(?=$|[,\u060c\u3001\uff0c])", "", description)
            description = re.sub(r", ?$", "", description)
            for placeholder, item in kept.items():
                description = description.replace(placeholder, item)
        return description

    @staticmethod
    def transform_case(description: str, case_type: CasingTypeEnum) -> str:
        """Transforms the case of the expression description, based on options
        Args:
            description: The description to transform
            case_type: The casing type that controls the output casing
        Returns:
            The transformed description with proper casing
        """
        if case_type == CasingTypeEnum.Sentence:
            description = f"{description[0].upper()}{description[1:]}"
        elif case_type == CasingTypeEnum.Title:
            # Unlike str.title(), keep the case of the other letters, as in PM
            description = re.sub(r"(?<![\w'\u2019])[^\W\d_]", lambda match: match.group().upper(), description)
        else:
            description = description.lower()
        return description

    @staticmethod
    def number_to_day(day_number: int, babel_locale: BabelLocale | None = None) -> str:
        """Returns localized day name by its CRON number

        Args:
            day_number: Number of a day
            babel_locale: Locale for weekday names; uses the default locale when omitted
        Returns:
            Day corresponding to day_number
        Raises:
            IndexError: When day_number is not found

        """
        return GetText.weekday_name(day_number, babel_locale)

    def __str__(self) -> str:
        return self.get_description()

    def __repr__(self) -> str:
        return self.get_description()


def get_description(expression: str, options: Options | None=None) -> str:
    """Describe a cron expression without automatically validating it.

    >>> from cron_descriptor import Options, get_description
    >>> from cron_descriptor.ExpressionValidator import ExpressionValidator
    >>> expression = "*/15 * * * *"
    >>> ExpressionValidator().validate(expression)
    >>> get_description(expression, Options(locale_code="en_US"))
    'Every 15 minutes'

    Args:
        expression: The cron expression string
        options: Options to control the output description
    Returns:
        The cron expression description

    """
    descriptor = ExpressionDescriptor(expression, options)
    return descriptor.get_description(DescriptionTypeEnum.FULL)
