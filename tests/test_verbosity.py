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

from cron_descriptor import ExpressionDescriptor, Options, get_description

"""
Tests verbosity
"""

def test_simple_expression(options: Options) -> None:
    options.verbose = True
    assert get_description("30 4 1 * *", options) == "At 04:30 AM, on day 1 of the month"


def test_every_minute_simple_expression(options: Options) -> None:
    options.verbose = True
    assert get_description("* * * * *", options) == "Every minute, every hour, every day"

def test_single_day_of_the_week(options: Options) -> None:
    options.verbose = True
    assert get_description("0 9 * * 2", options) == "At 09:00 AM, only on Tuesday"


def test_repeated_descriptions_do_not_accumulate_step_items(options: Options) -> None:
    descriptor = ExpressionDescriptor("0 0 5/1,10/2 * *", options)
    expected = descriptor.get_description()
    assert "every day, starting on day 5" in expected
    assert descriptor.get_description() == expected
    assert len(descriptor._kept_verbose_items) == 1  # noqa: SLF001 - duplicate entries do not affect the output

    single_descriptor = ExpressionDescriptor("0 0 5/1 * *", options)
    single_expected = single_descriptor.get_description()
    assert single_expected == "At 12:00 AM, every day, starting on day 5 of the month"
    assert single_descriptor.get_description() == single_expected
    assert len(single_descriptor._kept_verbose_items) == 1  # noqa: SLF001 - duplicate entries do not affect the output
