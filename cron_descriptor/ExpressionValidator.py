from __future__ import annotations

import re
from typing import ClassVar

from cron_descriptor import FormatError

from .ExpressionParser import _six_fields_have_year


class ExpressionValidator:
    """Check cron syntax and field ranges before describing user input.

    >>> from cron_descriptor.ExpressionValidator import ExpressionValidator
    >>> ExpressionValidator().validate("0 9 * * MON-FRI")
    """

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

    def validate(self, expression: str) -> None:
        """Validate a cron expression and return None on success.

        Six-field expressions use automatic detection of seconds or a year.

        Raises:
            FormatError: If the expression is empty or fails a validation check.
        """
        # Initialize all elements of parsed array to empty strings
        parsed = ["", "", "", "", "", "", ""]


        expression_parts_temp = expression.split()
        expression_parts_temp_length = len(expression_parts_temp)
        if expression_parts_temp_length < 5:
            msg = f"Error: Expression only has {expression_parts_temp_length} parts.  At least 5 part are required."
            raise FormatError(msg)
        if expression_parts_temp_length == 5:
            # 5 part cron so shift array past seconds element
            for i, expression_part_temp in enumerate(expression_parts_temp):
                parsed[i + 1] = expression_part_temp
        elif expression_parts_temp_length == 6:
            is_year_with_no_seconds_part = _six_fields_have_year(expression_parts_temp, self._cron_months, self._cron_days)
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

        # The layout above leaves the seconds or year slot empty when absent.
        if parsed[0]:
            self.second_minute(parsed[0], "Second and Minute")
        self.second_minute(parsed[1], "Second and Minute")
        self.hour(parsed[2], "Hour")
        self.dayofmonth(parsed[3], "DayOfMonth")
        self.month(parsed[4], "Month")
        self.dayofweek(parsed[5], "DayOfWeek")
        if parsed[6]:
            self.year(parsed[6], "Year")

    def second_minute(self, expr: str, prefix: str) -> None:
        """ sec/min expressions (n : Number, s: String)
        *
        nn (1~59)
        nn-nn
        nn/nn
        nn-nn/nn
        */nn
        nn,nn,nn (Maximum 24 elements)
        """
        mi, mx = (0, 59)
        if re.match(r"\d{1,2}$", expr):
            self.check_range(expr=expr, mi=mi, mx=mx, prefix=prefix)

        elif re.search(r"[-*,/]", expr):
            if expr == "*":
                pass

            elif re.match(r"\d{1,2}-\d{1,2}$", expr):
                parts = expr.split("-")
                self.check_range(expr=parts[0], mi=mi, mx=mx, prefix=prefix)
                self.check_range(expr=parts[1], mi=mi, mx=mx, prefix=prefix)
                self.compare_range(st=parts[0], ed=parts[1], mi=mi, mx=mx, prefix=prefix)

            elif re.match(r"\d{1,2}/\d{1,2}$", expr):
                parts = expr.split("/")
                self.check_range(expr=parts[0], mi=mi, mx=mx, prefix=prefix)
                self.check_range(type_="interval", expr=parts[1], mi=1, mx=mx, prefix=prefix)

            elif re.match(r"\d{1,2}-\d{1,2}/\d{1,2}$", expr):
                parts = expr.split("/")
                fst_parts = parts[0].split("-")
                self.check_range(expr=fst_parts[0], mi=mi, mx=mx, prefix=prefix)
                self.check_range(expr=fst_parts[1], mi=mi, mx=mx, prefix=prefix)
                self.compare_range(st=fst_parts[0], ed=fst_parts[1], mi=mi, mx=mx, prefix=prefix)
                self.check_range(type_="interval", expr=parts[1], mi=1, mx=mx, prefix=prefix)

            elif re.match(r"\*/\d{1,2}$", expr):
                parts = expr.split("/")
                self.check_range(type_="interval", expr=parts[1], mi=1, mx=mx, prefix=prefix)

            elif "," in expr:
                limit = 60
                expr_ls = expr.split(",")
                if len(expr_ls) > limit:
                    msg = f"({prefix}) Exceeded maximum number({limit}) of specified value. '{len(expr_ls)}' is provided"
                    raise FormatError(msg)
                # Each item can be anything the field allows on its own, like 6-23/2 in 0,6-23/2
                for n in expr_ls:
                    self.second_minute(n, prefix)
            else:
                msg = f"({prefix}) Illegal Expression Format '{expr}'"
                raise FormatError(msg)

        else:
            msg = f"({prefix}) Illegal Expression Format '{expr}'"
            raise FormatError(msg)

    def hour(self, expr: str, prefix: str) -> None:
        """ hour expressions (n : Number, s: String)
        *
        nn (1~23)
        nn-nn
        nn/nn
        nn-nn/nn
        */nn
        nn,nn,nn (Maximum 24 elements)
        """
        mi, mx = (0, 23)
        if re.match(r"\d{1,2}$", expr):
            self.check_range(expr=expr, mi=mi, mx=mx, prefix=prefix)

        elif re.search(r"[-*,/]", expr):
            if expr == "*":
                pass

            elif re.match(r"\d{1,2}-\d{1,2}$", expr):
                parts = expr.split("-")
                self.check_range(expr=parts[0], mi=mi, mx=mx, prefix=prefix)
                self.check_range(expr=parts[1], mi=mi, mx=mx, prefix=prefix)
                self.compare_range(st=parts[0], ed=parts[1], mi=mi, mx=mx, prefix=prefix)

            elif re.match(r"\d{1,2}/\d{1,2}$", expr):
                parts = expr.split("/")
                self.check_range(expr=parts[0], mi=mi, mx=mx, prefix=prefix)
                self.check_range(type_="interval", expr=parts[1], mi=1, mx=mx, prefix=prefix)

            elif re.match(r"\d{1,2}-\d{1,2}/\d{1,2}$", expr):
                parts = expr.split("/")
                fst_parts = parts[0].split("-")
                self.check_range(expr=fst_parts[0], mi=mi, mx=mx, prefix=prefix)
                self.check_range(expr=fst_parts[1], mi=mi, mx=mx, prefix=prefix)
                self.compare_range(st=fst_parts[0], ed=fst_parts[1], mi=mi, mx=mx, prefix=prefix)
                self.check_range(type_="interval", expr=parts[1], mi=1, mx=mx, prefix=prefix)

            elif re.match(r"\*/\d{1,2}$", expr):
                parts = expr.split("/")
                self.check_range(type_="interval", expr=parts[1], mi=1, mx=mx, prefix=prefix)

            elif "," in expr:
                limit = 24
                expr_ls = expr.split(",")
                if len(expr_ls) > limit:
                    msg = f"({prefix}) Exceeded maximum number({limit}) of specified value. '{len(expr_ls)}' is provided"
                    raise FormatError(msg)
                # Each item can be anything the field allows on its own, like 6-23/2 in 0,6-23/2
                for n in expr_ls:
                    self.hour(n, prefix)
            else:
                msg = f"({prefix}) Illegal Expression Format '{expr}'"
                raise FormatError(msg)
        else:
            msg = f"({prefix}) Illegal Expression Format '{expr}'"
            raise FormatError(msg)

    def dayofmonth(self, expr: str, prefix: str) -> None:
        """ DAYOfMonth expressions (n : Number, s: String)
        *
        ?
        nn (1~31)
        nn-nn
        nn/nn
        nn-nn/nn
        */nn
        nn,nn,nn (Maximum 31 elements)
        L-nn (0~30)
        LW
        nW
        """
        mi, mx = (1, 31)
        if re.match(r"\d{1,2}$", expr):
            self.check_range(expr=expr, mi=mi, mx=mx, prefix=prefix)
        elif re.search(r"[-*,/?]", expr):
            if expr in ("*", "?"):
                pass

            elif re.match(r"\d{1,2}-\d{1,2}$", expr):
                parts = expr.split("-")
                self.check_range(expr=parts[0], mi=mi, mx=mx, prefix=prefix)
                self.check_range(expr=parts[1], mi=mi, mx=mx, prefix=prefix)
                self.compare_range(st=parts[0], ed=parts[1], mi=mi, mx=mx, prefix=prefix)

            elif re.match(r"\d{1,2}/\d{1,2}$", expr):
                parts = expr.split("/")
                self.check_range(expr=parts[0], mi=mi, mx=mx, prefix=prefix)
                self.check_range(type_="interval", expr=parts[1], mi=1, mx=mx, prefix=prefix)

            elif re.match(r"\d{1,2}-\d{1,2}/\d{1,2}$", expr):
                parts = expr.split("/")
                fst_parts = parts[0].split("-")
                self.check_range(expr=fst_parts[0], mi=mi, mx=mx, prefix=prefix)
                self.check_range(expr=fst_parts[1], mi=mi, mx=mx, prefix=prefix)
                self.compare_range(st=fst_parts[0], ed=fst_parts[1], mi=mi, mx=mx, prefix=prefix)
                self.check_range(type_="interval", expr=parts[1], mi=1, mx=mx, prefix=prefix)

            elif re.match(r"\*/\d{1,2}$", expr):
                parts = expr.split("/")
                self.check_range(type_="interval", expr=parts[1], mi=1, mx=mx, prefix=prefix)

            elif re.fullmatch(r"(?:\d{1,2}(?:-\d{1,2})?(?:/\d{1,2})?|\*/\d{1,2}|[Ll](?:-\d{1,2}|[Ww])?|[Ww][Ll]|\d{1,2}[Ww]|[Ww]\d{1,2})"
                              r"(?:,(?:\d{1,2}(?:-\d{1,2})?(?:/\d{1,2})?|\*/\d{1,2}|[Ll](?:-\d{1,2}|[Ww])?|[Ww][Ll]|\d{1,2}[Ww]|[Ww]\d{1,2}))+", expr):
                limit = 31
                expr_ls = expr.split(",")
                if len(expr_ls) > 31:
                    msg = f"({prefix}) Exceeded maximum number({limit}) of specified value. '{len(expr_ls)}' is provided"
                    raise FormatError(msg)
                # Each item gets the same checks as on its own, like 1-10/2 in 1-10/2,15 or L-3 in 1,L-3
                for dayofmonth in expr_ls:
                    self.dayofmonth(dayofmonth, prefix)
            elif re.match(r"^([Ll])-(\d{1,2})$", expr):
                parts = expr.split("-")
                # n counts days back from the last day: 0 (L-0 is L) to 30, as in Quartz
                self.check_range(type_="offset", expr=parts[1], mi=0, mx=30, prefix=prefix)
            else:
                msg = f"Illegal Expression Format '{expr}'"
                raise FormatError(msg)

        elif re.match(r"^([Ll])([Ww])?$", expr) or re.match(r"^[Ww][Ll]$", expr):
            pass

        elif re.match(r"^(\d{1,2})([wW])$", expr):
            self.check_range(expr=expr[:-1], mi=mi, mx=mx, prefix=prefix)

        elif re.match(r"^([wW])(\d{1,2})$", expr):
            self.check_range(expr=expr[1:], mi=mi, mx=mx, prefix=prefix)

        else:
            msg = f"({prefix}) Illegal Expression Format '{expr}'"
            raise FormatError(msg)

    def _check_names(self, expr: str, names: dict[str, int], prefix: str) -> None:
        """Raise FormatError for a three letter name that is not one of names."""
        if any(name.upper() not in names for name in re.findall(r"[A-Za-z]{3}", expr)):
            msg = f"({prefix}) Invalid value '{expr}'"
            raise FormatError(msg)

    @staticmethod
    def _names_to_numbers(expr: str, names: dict[str, int]) -> str:
        """Replace each three letter name with its number, so 1-MAR is 1-3."""
        return re.sub(r"[A-Za-z]{3}", lambda match: str(names[match[0].upper()]), expr)

    def month(self, expr: str, prefix: str) -> None:
        """ month expressions (n : Number, s: String)
        *
        nn (1~12)
        sss (JAN~DEC)
        nn-nn
        sss-sss
        nn-sss, sss-nn, nn-sss/nn, sss-nn/nn
        nn/nn
        nn-nn/nn
        sss/nn
        sss-sss/nn
        */nn
        nn,nn,nn,nn-nn,sss-sss (Maximum 12 elements)
        """
        mi, mx = (1, 12)
        if re.match(r"\d{1,2}$", expr):
            self.check_range(expr=expr, mi=mi, mx=mx, prefix=prefix)

        elif re.match(r"\D{3}$", expr):
            matched_month = [m for m in self._cron_months.values() if expr.upper() == m]
            if len(matched_month) == 0:
                msg = f"Invalid Month value '{expr}'"
                raise FormatError(msg)

        elif re.match(r"[A-Za-z]{3}(-[A-Za-z]{3})?/\d{1,2}$", expr):
            # A name takes a step like its number, so JAN-JUN/2 is checked like 1-6/2
            parts = expr.split("/")
            self.month(parts[0], prefix)
            self.check_range(type_="interval", expr=parts[1], mi=1, mx=mx, prefix=prefix)

        elif re.search(r"[-*,/]", expr):
            if expr == "*":
                pass

            elif re.match(r"\d{1,2}-\d{1,2}$", expr):
                parts = expr.split("-")
                self.check_range(expr=parts[0], mi=mi, mx=mx, prefix=prefix)
                self.check_range(expr=parts[1], mi=mi, mx=mx, prefix=prefix)
                self.compare_range(st=parts[0], ed=parts[1], mi=mi, mx=mx, prefix=prefix)

            elif re.match(r"\D{3}-\D{3}$", expr):
                parts = expr.split("-")
                cron_months = {v: k for (k, v) in self._cron_months.items()}
                start, end = parts[0].upper(), parts[1].upper()
                if start not in cron_months or end not in cron_months:
                    msg = f"Invalid Month value '{expr}'"
                    raise FormatError(msg)
                self.compare_range(st=cron_months[start], ed=cron_months[end], mi=mi, mx=mx, prefix=prefix)

            elif re.match(r"\d{1,2}/\d{1,2}$", expr):
                parts = expr.split("/")
                self.check_range(expr=parts[0], mi=mi, mx=mx, prefix=prefix)
                self.check_range(type_="interval", expr=parts[1], mi=1, mx=mx, prefix=prefix)

            elif re.match(r"\d{1,2}-\d{1,2}/\d{1,2}$", expr):
                parts = expr.split("/")
                fst_parts = parts[0].split("-")
                self.check_range(expr=fst_parts[0], mi=mi, mx=mx, prefix=prefix)
                self.check_range(expr=fst_parts[1], mi=mi, mx=mx, prefix=prefix)
                self.compare_range(st=fst_parts[0], ed=fst_parts[1], mi=mi, mx=mx, prefix=prefix)
                self.check_range(type_="interval", expr=parts[1], mi=1, mx=12, prefix=prefix)

            elif re.match(r"\*/\d{1,2}$", expr):
                parts = expr.split("/")
                self.check_range(type_="interval", expr=parts[1], mi=1, mx=12, prefix=prefix)

            elif re.match(r"^\d{1,2}(,\d{1,2})+$", expr):
                limit = 12
                expr_ls = expr.split(",")
                if len(expr_ls) > limit:
                    msg = f"({prefix}) Exceeded maximum number({limit}) of specified value. '{len(expr_ls)}' is provided"
                    raise FormatError(msg)
                for month in expr_ls:
                    self.check_range(expr=month, mi=mi, mx=mx, prefix=prefix)

            elif re.match(r"(\d{1,2}-[A-Za-z]{3}|[A-Za-z]{3}-\d{1,2})(/\d{1,2})?$", expr):
                # A range can mix a name and a number, so 1-MAR/2 is checked like 1-3/2
                cron_months = {v: k for (k, v) in self._cron_months.items()}
                self._check_names(expr, cron_months, prefix)
                self.month(self._names_to_numbers(expr, cron_months), prefix)

            elif re.fullmatch(r"(?:(?:\d{1,2}|[A-Za-z]{3})(?:-(?:\d{1,2}|[A-Za-z]{3}))?(?:/\d{1,2})?|\*/\d{1,2})"
                              r"(?:,(?:(?:\d{1,2}|[A-Za-z]{3})(?:-(?:\d{1,2}|[A-Za-z]{3}))?(?:/\d{1,2})?|\*/\d{1,2}))*", expr):
                limit = 12
                expr_ls = expr.split(",")
                if len(expr_ls) > limit:
                    msg = f"({prefix}) Exceeded maximum number({limit}) of specified value. '{len(expr_ls)}' is provided"
                    raise FormatError(msg)
                cron_months = {v: k for (k, v) in self._cron_months.items()}
                self._check_names(expr, cron_months, prefix)
                # Each item gets the same checks as on its own, like DEC-JAN in 1,DEC-JAN or 1-6/2 in 1-6/2,12
                for month in expr_ls:
                    self.month(month, prefix)
            else:
                msg = f"({prefix}) Illegal Expression Format '{expr}'"
                raise FormatError(msg)
        else:
            msg = f"({prefix}) Illegal Expression Format '{expr}'"
            raise FormatError(msg)

    def dayofweek(self, expr: str, prefix: str) -> None:
        """ DAYOfWeek expressions (n : Number, s: String)
        *
        ?
        n (0~7) - 0 and 7 used interchangeable as Sunday
        sss (SUN~SAT)
        n/n
        n-n/n
        */n
        n-n
        sss-sss
        n-sss, sss-n, n-sss/n, sss-n/n
        sss/n
        sss-sss/n
        n|sss,n|sss,n|sss,n-n,sss-sss (maximum 7 elements)
        nL
        sssL
        L (last day of the week, Saturday)
        n#n
        sss#n
        """
        mi, mx = (0, 7)

        if expr in ("*", "?", "L", "l"):
            pass

        elif re.match(r"\d{1}$", expr):
            self.check_range(expr=expr, mi=mi, mx=mx, prefix=prefix)

        elif re.match(r"\D{3}$", expr):
            cron_days = {v: k for (k, v) in self._cron_days.items()}
            if expr.upper() in cron_days:
                pass
            else:
                msg = f"Invalid value '{expr}'"
                raise FormatError(msg)

        elif re.match(r"[A-Za-z]{3}(-[A-Za-z]{3})?/\d$", expr):
            # A name takes a step like its number, so MON-FRI/2 is checked like 1-5/2
            parts = expr.split("/")
            self.dayofweek(parts[0], prefix)
            self.check_range(type_="interval", expr=parts[1], mi=1, mx=mx, prefix=prefix)

        elif re.match(r"\d{1}/\d{1}$", expr):
            parts = expr.split("/")
            self.check_range(expr=parts[0], mi=mi, mx=mx, prefix=prefix)
            self.check_range(type_="interval", expr=parts[1], mi=1, mx=mx, prefix=prefix)

        elif re.match(r"\d{1}-\d{1}/\d{1}$", expr):
            parts = expr.split("/")
            fst_parts = parts[0].split("-")
            self.check_range(expr=fst_parts[0], mi=mi, mx=mx, prefix=prefix)
            self.check_range(expr=fst_parts[1], mi=mi, mx=mx, prefix=prefix)
            self.compare_range(st=fst_parts[0], ed=self._day_of_week_range_end(fst_parts[0], fst_parts[1]), mi=mi, mx=mx, prefix=prefix)
            self.check_range(type_="interval", expr=parts[1], mi=1, mx=mx, prefix=prefix)

        elif re.match(r"[*]/\d{1}$", expr):
            parts = expr.split("/")
            self.check_range(type_="interval", expr=parts[1], mi=1, mx=mx, prefix=prefix)

        elif re.match(r"\d{1}-\d{1}$", expr):
            parts = expr.split("-")
            self.check_range(expr=parts[0], mi=mi, mx=mx, prefix=prefix)
            self.check_range(expr=parts[1], mi=mi, mx=mx, prefix=prefix)
            self.compare_range(st=parts[0], ed=self._day_of_week_range_end(parts[0], parts[1]), mi=mi, mx=mx, prefix=prefix)

        elif re.match(r"\D{3}-\D{3}$", expr):
            parts = expr.split("-")
            cron_days = {v: k for (k, v) in self._cron_days.items()}
            try:
                st_day = cron_days[parts[0].upper()]
                ed_day = cron_days[parts[1].upper()]
            except KeyError as e:
                msg = f"({prefix}) Invalid value '{expr}'"
                raise FormatError(msg) from e
            self.compare_range(st=st_day, ed=self._day_of_week_range_end(st_day, ed_day), mi=mi, mx=mx, prefix=prefix, type_="dow")

        elif re.match(r"(\d-[A-Za-z]{3}|[A-Za-z]{3}-\d)(/\d)?$", expr):
            # A range can mix a name and a number, so 1-FRI/2 is checked like 1-5/2
            cron_days = {v: k for (k, v) in self._cron_days.items()}
            self._check_names(expr, cron_days, prefix)
            self.dayofweek(self._names_to_numbers(expr, cron_days), prefix)

        elif "," in expr and re.fullmatch(
                r"(?:(?:\d|[A-Za-z]{3})(?:-(?:\d|[A-Za-z]{3}))?(?:/\d)?|\*/\d|[lL]|\d[lL]|[A-Za-z]{3}[lL]|\d#\d|[A-Za-z]{3}#\d)"
                r"(?:,(?:(?:\d|[A-Za-z]{3})(?:-(?:\d|[A-Za-z]{3}))?(?:/\d)?|\*/\d|[lL]|\d[lL]|[A-Za-z]{3}[lL]|\d#\d|[A-Za-z]{3}#\d))*",
                expr,
        ):
            self._dayofweek_list(expr, prefix)

        elif re.match(r"\d{1}([lL])$", expr):
            parts = expr.upper().split("L")
            self.check_range(expr=parts[0], mi=mi, mx=mx, prefix=prefix)

        elif re.match(r"[A-Za-z]{3}([lL])$", expr):
            # A name takes L like its number, so MONL is checked like 1L
            cron_days = {v: k for (k, v) in self._cron_days.items()}
            if expr[:3].upper() not in cron_days:
                msg = f"({prefix}) Invalid value '{expr}'"
                raise FormatError(msg)
        elif re.match(r"\d#\d$", expr):
            parts = expr.split("#")
            self.check_range(expr=parts[0], mi=mi, mx=mx, prefix=prefix)
            self.check_range(expr=parts[1], mi=1, mx=5, prefix=prefix, type_="dow")
        elif re.match(r"\D{3}#\d$", expr):
            parts = expr.split("#")
            cron_days = {v: k for (k, v) in self._cron_days.items()}
            try:
                st_day = cron_days[parts[0].upper()]
            except KeyError as e:
                msg = f"({prefix}) Invalid value '{expr}'"
                raise FormatError(msg) from e
            self.check_range(expr=parts[1], mi=1, mx=5, prefix=prefix, type_="dow")
        else:
            msg = f"({prefix}) Illegal Expression Format '{expr}'"
            raise FormatError(msg)

    def _dayofweek_list(self, expr: str, prefix: str) -> None:
        limit = 7
        expr_ls = expr.split(",")
        if len(expr_ls) > limit:
            msg = f"({prefix}) Exceeded maximum number({limit}) of specified value. '{len(expr_ls)}' is provided"
            raise FormatError(msg)
        cron_days = {v: k for (k, v) in self._cron_days.items()}
        self._check_names(expr, cron_days, prefix)
        # Each item gets the same checks as on its own, like SAT-MON in 1,SAT-MON,
        # 1-5/2 in 1-5/2,0 or 5L in 5L,6L
        for day in expr_ls:
            self.dayofweek(day, prefix)

    @staticmethod
    def _day_of_week_range_end(st: str | int, ed: str | int) -> int:
        """Sunday ends a range as 7, as in cron, so SAT-SUN (6-0) is 6-7."""
        return 7 if int(ed) == 0 and int(st) > 0 else int(ed)

    def year(self, expr: str, prefix: str) -> None:
        """ Year - valid expression (n : Number)
        *
        nnnn(1970~2099) - 4 digits number
        nnnn-nnnn(1970~2099)
        nnnn/nnn(0~129)
        */nnn(0~129)
        nnnn,nnnn,nnnn(1970~2099) - maximum 86 elements
        """
        mi, mx = (1970, 2099)
        if re.match(r"\d{4}$", expr):
            self.check_range(expr=expr, mi=mi, mx=mx, prefix=prefix)

        elif re.search(r"[-*,/]", expr):

            if expr == "*":
                pass

            elif re.match(r"\d{4}-\d{4}$", expr):
                parts = expr.split("-")
                self.check_range(expr=parts[0], mi=mi, mx=mx, prefix=prefix)
                self.check_range(expr=parts[1], mi=mi, mx=mx, prefix=prefix)
                self.compare_range(st=parts[0], ed=parts[1], mi=mi, mx=mx, prefix=prefix)

            elif re.match(r"\d{4}/\d{1,3}$", expr):
                parts = expr.split("/")
                self.check_range(expr=parts[0], mi=mi, mx=mx, prefix=prefix)
                self.check_range(type_="interval", expr=parts[1], mi=1, mx=129, prefix=prefix)

            elif re.match(r"\d{4}-\d{4}/\d{1,3}$", expr):
                parts = expr.split("/")
                fst_parts = parts[0].split("-")
                self.check_range(expr=fst_parts[0], mi=mi, mx=mx, prefix=prefix)
                self.check_range(expr=fst_parts[1], mi=mi, mx=mx, prefix=prefix)
                self.compare_range(st=fst_parts[0], ed=fst_parts[1], mi=mi, mx=mx, prefix=prefix)
                self.check_range(type_="interval", expr=parts[1], mi=1, mx=129, prefix=prefix)

            elif re.match(r"\*/\d{1,3}$", expr):
                parts = expr.split("/")
                self.check_range(type_="interval", expr=parts[1], mi=1, mx=129, prefix=prefix)

            elif re.match(r"\d{1}/\d{1,3}$", expr):
                parts = expr.split("/")
                self.check_range(expr=parts[0], mi=0, mx=129, prefix=prefix)
                self.check_range(type_="interval", expr=parts[1], mi=1, mx=129, prefix=prefix)

            elif re.fullmatch(r"(?:\d{4}(?:-\d{4})?(?:/\d{1,3})?|\d/\d{1,3}|\*/\d{1,3})"
                              r"(?:,(?:\d{4}(?:-\d{4})?(?:/\d{1,3})?|\d/\d{1,3}|\*/\d{1,3}))+", expr):
                limit = 84
                expr_ls = expr.split(",")
                if len(expr_ls) > limit:
                    msg = f"({prefix}) Exceeded maximum number({limit}) of specified value. '{len(expr_ls)}' is provided"
                    raise FormatError(msg)
                # Each item gets the same checks as on its own, like 2020-2030/2 in 2020-2030/2,2040
                for year in expr_ls:
                    self.year(year, prefix)
            else:
                msg = f"({prefix}) Illegal Expression Format '{expr}'"
                raise FormatError(msg)
        else:
            msg = f"({prefix}) Illegal Expression Format '{expr}'"
            raise FormatError(msg)

    def check_range(self, prefix: str, mi: int, mx: int, expr: str | int, type_: str| None=None) -> None:
        """
        check if expression value within range of specified limit
        """
        if int(expr) < mi or mx < int(expr):
            if type_ is None:
                msg = f"{prefix} values must be between {mi} and {mx} but '{expr}' is provided"
            elif type_ == "interval":
                msg = f"({prefix}) Accepted increment value range is {mi}~{mx} but '{expr}' is provided"
            elif type_ == "dow":
                msg = f"({prefix}) Accepted week value is {mi}~{mx} but '{expr}' is provided"
            elif type_ == "offset":
                msg = f"({prefix}) Accepted last day offset value is {mi}~{mx} but '{expr}' is provided"
            else:
                msg  = ""
            raise FormatError(msg)

    def compare_range(self, prefix: str, st: str | int, ed: str | int, mi:int, mx: int, type_: str | None=None) -> None:
        """ check 2 expression values size
        does not allow {st} value to be greater than {ed} value
        """
        st_int = int(st)
        ed_int = int(ed)
        if st_int > ed_int:
            if type_ is None:
                msg = f"({prefix}) Invalid range '{st}-{ed}'. Accepted range is {mi}-{mx}"
            elif type_ == "dow":
                msg = f"({prefix}) Invalid range '{self._cron_days[st_int]}-{self._cron_days[ed_int]}'. Accepted range is {mi}-{mx}"
            else:
                msg = ""
            raise FormatError(msg)
