from unittest.mock import patch

import pytest

from cron_descriptor.__main__ import main


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("system_locale", "flags", "expected"),
    [
        ("de_DE", [], "Um 15:00"),
        ("en_GB", [], "At 15:00"),
        ("en_US", [], "At 03:00 PM"),
        ("de_DE", ["-H"], "Um 15:00"),
        ("en_US", ["-H"], "At 15:00"),
        ("en_US", ["--use-24-hour-time-format"], "At 15:00"),
    ],
)
def test_cli_time_format_follows_the_locale_unless_h_is_given(
    system_locale: str, flags: list[str], expected: str, capsys: pytest.CaptureFixture[str],
) -> None:
    with (
        patch("sys.argv", ["cron-descriptor", *flags, "0 15 * * *"]),
        patch("locale.getlocale", return_value=(system_locale, "UTF-8")),
    ):
        main()
    assert capsys.readouterr().out == f"{expected}\n"
