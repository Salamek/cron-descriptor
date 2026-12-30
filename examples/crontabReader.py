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

# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "cron-descriptor",
# ]
# ///
import re
from pathlib import Path

try:
    from cron_descriptor import ExpressionDescriptor, FormatError, MissingFieldError, Options
    from cron_descriptor.ExpressionValidator import ExpressionValidator
except ImportError:
    print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
    print('\033[1mFailed to import cron_descriptor, maybe ? "pip install cron-descriptor ?"\033[0m')
    print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
    raise


class CrontabReader:
    """Validate and describe five-field schedules from /etc/crontab."""

    def __init__(self, cronfile: Path) -> None:
        """Initialize CrontabReader

        Args:
            cronfile: Path to cronfile
        Returns:
            None
        """
        validator = ExpressionValidator()
        options = Options(use_24hour_time_format=True)
        with cronfile.open("r", encoding="utf-8") as f:
            for line_number, line in enumerate(f, start=1):
                expression = self.parse_cron_line(line)
                if expression is None:
                    continue
                try:
                    validator.validate(expression)
                    description = ExpressionDescriptor(expression, options).get_description()
                except (FormatError, MissingFieldError) as error:
                    print(f"{cronfile}:{line_number}: {expression} -> {error}")
                    continue
                print(f"{expression} -> {description}")

    def parse_cron_line(self, line: str) -> str | None:
        """Parses crontab line and returns only starting time string

        Args:
            line: crontab line
        Returns:
            Time part of cron line or None
        """
        stripped = line.strip()
        if stripped.startswith(("#", "@")) or re.match(r"\w+\s*=", stripped):
            return None
        # Leave the user and command out of the expression.
        fields = stripped.split(maxsplit=5)
        return " ".join(fields[:5]) if len(fields) == 6 else None


if __name__ == "__main__":
    CrontabReader(Path("/etc/crontab"))
