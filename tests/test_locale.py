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

import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import polib
import pytest

from cron_descriptor import DescriptionTypeEnum, ExpressionDescriptor, Options


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("system_locale", "locale_code", "expected"),
    [
        ("de_DE", "en_US", "At 06:00 PM"),
        ("en_US", "de_DE", "Um 18:00"),
    ],
)
def test_locale_keyword_uses_locale_time_format(system_locale: str, locale_code: str, expected: str) -> None:
    with patch("locale.getlocale", return_value=(system_locale, "UTF-8")):
        descriptor = ExpressionDescriptor("0 18 * * *", locale_code=locale_code)
    assert descriptor.get_description() == expected


def test_locale_keyword_respects_explicit_time_format() -> None:
    with patch("locale.getlocale", return_value=("de_DE", "UTF-8")):
        descriptor = ExpressionDescriptor("0 18 * * *", locale_code="en_US", use_24hour_time_format=True)
    assert descriptor.get_description() == "At 18:00"


def test_locale_keyword_keeps_provided_options_time_format() -> None:
    options = Options(locale_code="en_US", use_24hour_time_format=False)
    descriptor = ExpressionDescriptor("0 18 * * *", options, locale_code="de_DE")
    assert descriptor.get_description() == "Um 06:00 PM"


def describe_in_c_locale(expression: str, locale_code: str) -> str:
    # A fresh interpreter starts with LC_TIME=C; never change pytest's process locale.
    script = """
import locale
import sys

assert locale.setlocale(locale.LC_TIME) == "C"
from cron_descriptor import ExpressionDescriptor

print(ExpressionDescriptor(
    sys.argv[1], locale_code=sys.argv[2], use_24hour_time_format=True,
).get_description())
"""
    result = subprocess.run(  # noqa: S603 - fixed script executed by the current Python interpreter
        [sys.executable, "-c", script, expression, locale_code],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "LC_ALL": "C", "PYTHONIOENCODING": "utf-8"},
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    return result.stdout.strip()


def test_calendar_names_use_explicit_locale() -> None:
    expression = "0 0 * 1 1"
    assert describe_in_c_locale(expression, "en_US") == "At 00:00, only on Monday, only in January"
    assert describe_in_c_locale(expression, "de_DE") == "Um 00:00, nur am Montag, nur im Januar"
    assert describe_in_c_locale("0 10 * * 1", "es_ES") == "A las 10:00, sólo el lunes"


def test_japanese_stepped_month_range_keeps_one_separator() -> None:
    # Babel 2.18 can leak Japanese month names into other locales in the same process.
    assert describe_in_c_locale("0 0 * 1-6/2 *", "ja_JP") == "次において実施 00:00、2 か月ごと、1月 から 6月 まで"


@pytest.mark.parametrize("locale_code", ["xx_XX", "invalid-locale", "de_AT"])  # type: ignore[untyped-decorator]
def test_description_generation_with_locale_unknown_to_babel(locale_code: str) -> None:
    assert describe_in_c_locale("0 0 * 1 1", locale_code) == "At 00:00, only on Monday, only in January"


def test_locale_de() -> None:
    options = Options(locale_code="de_DE")
    assert ExpressionDescriptor("* * * * *", options).get_description() == "Jede Minute"

@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("expression", "expected"),
    [
        ("* 0-7,19-23 * * *", "Ogni minuto, dalle 00:00 alle 07:59 e dalle 19:00 alle 23:59"),
        ("0 8,12-14 * * *", "Al 0 minuto passata l'ora, alle 08:00 e dalle 12:00 alle 14:59"),
        ("0 12-14,8 * * *", "Al 0 minuto passata l'ora, dalle 12:00 alle 14:59 e alle 08:00"),
        ("0 6-7,12,18 * * *", "Al 0 minuto passata l'ora, dalle 06:00 alle 07:59, alle 12:00, e alle 18:00"),
        ("0 6,12-14,18 * * *", "Al 0 minuto passata l'ora, alle 06:00, dalle 12:00 alle 14:59, e alle 18:00"),
        ("* 12-14,8 * * *", "Ogni minuto, dalle 12:00 alle 14:59 e alle 08:00"),
        ("*/5 8,12 * * *", "Ogni 5 minuti, alle 08:00 e 12:00"),
        ("0,30 6-17 * * *", "Al 0 e 30 minuto passata l'ora, tra le 06:00 e le 17:59"),
    ],
)
def test_locale_it_hours(expression: str, expected: str) -> None:
    options = Options(locale_code="it_IT", use_24hour_time_format=True)
    assert ExpressionDescriptor(expression, options).get_description() == expected

def test_locale_de_custom_location() -> None:
    logger = logging.getLogger("cron_descriptor.GetText")
    with patch.object(logger, "debug") as mock_logger:
        # Copy existing .mo file to temp directory:
        temp_dir = Path(tempfile.gettempdir())
        temp_path = temp_dir.joinpath( "de_DE.mo")

        source_path_file = Path(__file__).resolve().parent.joinpath("../cron_descriptor/locale/de_DE.mo")

        shutil.copyfile(source_path_file.absolute(), temp_path)

        options = Options(
            locale_code="de_DE",
            locale_location=str(temp_dir.absolute()),
        )

        assert ExpressionDescriptor("* * * * *", options).get_description() == "Jede Minute"
        mock_logger.assert_called_once_with("%s Loaded", temp_path)


def test_custom_catalog_with_unknown_calendar_locale(tmp_path: Path) -> None:
    source = Path(__file__).resolve().parents[1] / "cron_descriptor" / "locale" / "de_DE.mo"
    (tmp_path / "xx_XX.mo").write_bytes(source.read_bytes())
    descriptor = ExpressionDescriptor(
        "0 0 * 1 1", locale_code="xx_XX", locale_location=str(tmp_path), use_24hour_time_format=True,
    )
    assert str(descriptor) == "Um 00:00, nur am Monday, nur im January"


def test_missing_translation_keeps_optional_key_fallback() -> None:
    descriptor = ExpressionDescriptor("* * * * *", locale_code="en_US")
    assert descriptor.translate("at {0} [hourRanges]") == ""
    assert descriptor.translate("at {0}") == "at {0}"


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("locale_code", "minute", "second"),
    [
        ("es_ES", "Al 1 minuto de la hora", "Al 1 segundo del minuto"),
        ("es_MX", "A 1 minuto después de la hora", "A 1 segundo después del minuto"),
        ("fr_FR", "1 minute après l'heure", "1 seconde après la minute"),
        ("nl_NL", "Op 1 minuut na het uur", "Op 1 seconde na de minuut"),
        ("pt_PT", "Ao 1 minuto da hora", "Ao 1 segundo do minuto"),
    ],
)
def test_minute_one_and_second_one_are_singular(locale_code: str, minute: str, second: str) -> None:
    assert ExpressionDescriptor("1 * * * *", locale_code=locale_code).get_description() == minute
    assert ExpressionDescriptor("1 * * * * *", locale_code=locale_code).get_description() == second


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("locale_code", "value_first", "step_first"),
    [
        ("es_ES", "Al 1 minuto de la hora y cada 5 minutos", "Cada 5 minutos y al 1 minuto de la hora"),
        ("es_MX", "A 1 minuto después de la hora y cada 5 minutos", "Cada 5 minutos y a 1 minuto después de la hora"),
        ("fr_FR", "1 minute après l'heure et toutes les 5 minutes", "Toutes les 5 minutes et 1 minute après l'heure"),
        ("nl_NL", "Op 1 minuut na het uur en elke 5 minuten", "Elke 5 minuten en op 1 minuut na het uur"),
        ("pt_PT", "Ao 1 minuto da hora e a cada 5 minutos", "A cada 5 minutos e ao 1 minuto da hora"),
    ],
)
def test_minute_one_next_to_a_step_is_singular(locale_code: str, value_first: str, step_first: str) -> None:
    assert ExpressionDescriptor("1,*/5 * * * *", locale_code=locale_code).get_description() == value_first
    assert ExpressionDescriptor("*/5,1 * * * *", locale_code=locale_code).get_description() == step_first


def test_catalog_without_the_singular_keeps_its_message() -> None:
    descriptor = ExpressionDescriptor("1 * * * *", locale_code="de_DE")
    assert descriptor.translate("at {0} minutes past the hour [singular]") == ""
    assert descriptor.get_description() == "Bei Minute 1"


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("locale_code", "clause"),
    [
        ("en_US", "1 day before the last day of the month"),
        ("es_ES", "1 día antes del último día del mes"),
        ("es_MX", "1 día antes del último día del mes"),
        ("fr_FR", "1 jour avant le dernier jour du mois"),
        ("nl_NL", "1 dag vóór de laatste dag van de maand"),
        ("pt_PT", "1 dia antes do último dia do mês"),
        ("de_DE", "1 Tag vor dem letzten Tag des Monats"),
        ("it_IT", "1 giorno prima dell'ultimo giorno del mese"),
        ("ro_RO", "1 zi înainte de ultima zi a lunii"),
    ],
)
def test_one_day_before_the_last_day_of_the_month_is_singular(locale_code: str, clause: str) -> None:
    descriptor = ExpressionDescriptor("0 0 L-1 * *", locale_code=locale_code)
    assert descriptor.get_description().endswith(f", {clause}")

    msgid = ", {0} days before the last day of the month [singular]"
    po = polib.pofile(str(Path(__file__).resolve().parents[1] / "cron_descriptor" / "locale" / f"{locale_code}.po"))
    entry = po.find(msgid)
    assert entry is not None
    assert descriptor.translate(msgid) == entry.msgstr


def test_catalog_without_the_singular_day_keeps_its_message() -> None:
    descriptor = ExpressionDescriptor("0 0 L-1 * *", locale_code="sv_SE")
    assert descriptor.translate(", {0} days before the last day of the month [singular]") == ""
    assert descriptor.get_description() == "Vid 00:00, 1 dagar före den sista dagen i månaden"


def _catalogs() -> list[Path]:
    return sorted((Path(__file__).resolve().parents[1] / "cron_descriptor" / "locale").glob("*.mo"))


@pytest.mark.parametrize("catalog", _catalogs(), ids=lambda path: path.stem)  # type: ignore[untyped-decorator]
def test_translations_keep_the_placeholders_of_their_message(catalog: Path) -> None:
    for entry in polib.mofile(str(catalog)):
        placeholders = set(re.findall(r"\{\d+\}", entry.msgid))
        assert set(re.findall(r"\{\d+\}", entry.msgstr)) == placeholders, (entry.msgid, entry.msgstr)


@pytest.mark.parametrize("catalog", _catalogs(), ids=lambda catalog: catalog.stem)  # type: ignore[untyped-decorator]
def test_the_step_of_the_weekday_is_kept_without_verbose_in_every_locale(catalog: Path) -> None:
    # The non-verbose description leaves out ", every day", which must not cut a part of ", every 2 days of the week".
    brief = ExpressionDescriptor("0 9 * * */2", locale_code=catalog.stem, verbose=False)
    verbose = ExpressionDescriptor("0 9 * * */2", locale_code=catalog.stem, verbose=True)
    assert brief.get_description() == verbose.get_description()


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("expression", "expected"),
    [
        ("0 9 * * */2", "Tại 09:00, mỗi 2 ngày trong tuần"),
        ("30 8 * * 1-5/2", "Tại 08:30, mỗi 2 ngày trong tuần, từ Thứ Hai đến Thứ Sáu"),
        ("0 9 * * 1,*/3", "Tại 09:00, chỉ trên Thứ Hai và mỗi 3 ngày trong tuần"),
    ],
)
def test_vietnamese_weekday_step(expression: str, expected: str) -> None:
    assert ExpressionDescriptor(expression, locale_code="vi_VN").get_description() == expected


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("expression", "expected"),
    [
        ("5 * * * *", "Tại phút 5 mỗi giờ"),
        ("0 9 5-10 * *", "Tại 09:00, giữa ngày 5 và 10 của mỗi tháng"),
        ("0 0 7/3 * *", "Tại 00:00, mỗi 3 ngày, bắt đầu vào ngày 7 của mỗi tháng"),
        ("5/10 * * * *", "Mỗi 10 phút, bắt đầu tại phút 5 mỗi giờ"),
        ("0 3/4 * * *", "Mỗi 4 giờ, bắt đầu lúc 03:00"),
    ],
)
def test_vietnamese_wording(expression: str, expected: str) -> None:
    assert ExpressionDescriptor(expression, locale_code="vi_VN").get_description() == expected


@pytest.mark.parametrize("catalog", _catalogs(), ids=lambda path: path.stem)  # type: ignore[untyped-decorator]
def test_days_before_the_last_day_of_the_month_in_every_locale(catalog: Path) -> None:
    descriptor = ExpressionDescriptor("0 0 L-5 * *", locale_code=catalog.stem, use_24hour_time_format=True)
    assert "5" in descriptor.get_description()


@pytest.mark.parametrize("catalog", _catalogs(), ids=lambda path: path.stem)  # type: ignore[untyped-decorator]
@pytest.mark.parametrize("expression", ["7/10 * * * *", "0 0 7/3 * *"])  # type: ignore[untyped-decorator]
def test_the_start_of_a_step_in_every_locale(catalog: Path, expression: str) -> None:
    descriptor = ExpressionDescriptor(expression, locale_code=catalog.stem, use_24hour_time_format=True)
    assert "7" in descriptor.get_description()


@pytest.mark.parametrize("catalog", _catalogs(), ids=lambda path: path.stem)  # type: ignore[untyped-decorator]
def test_12_hour_times_tell_morning_from_evening_in_every_locale(catalog: Path) -> None:
    morning, evening = (
        ExpressionDescriptor(expression, locale_code=catalog.stem, use_24hour_time_format=False).get_description()
        for expression in ("30 9 * * *", "30 21 * * *")
    )
    assert "09:30 " in morning
    assert "09:30 " in evening
    assert morning != evening


@pytest.mark.parametrize(("locale_code", "expected"), [  # type: ignore[untyped-decorator]
    # The marker comes from Babel when the catalog does not translate it
    ("fr_FR", "À 12:30 AM et 12:30 PM"),
    ("sv_SE", "Vid 12:30 fm och 12:30 em"),
    ("ro_RO", "La 12:30 a.m. și 12:30 după amiază"),
    # and from the catalog when it does
    ("ko_KR", "시간 12:30 오전 및 12:30 오후"),
])
def test_12_hour_marker_of_midnight_and_noon(locale_code: str, expected: str) -> None:
    descriptor = ExpressionDescriptor("30 0,12 * * *", locale_code=locale_code, use_24hour_time_format=False)
    assert descriptor.get_description() == expected


def test_thai_every_minute_is_described_instead_of_raising() -> None:
    # The verbose ", every ..." messages must keep their leading comma in every
    # catalog, otherwise stripping them from the description leaves it empty.
    descriptor = ExpressionDescriptor("* * * * *", locale_code="th_TH")
    assert descriptor.get_description() == "ทุกนาที"


def test_thai_every_second_day_keeps_the_time_of_day() -> None:
    descriptor = ExpressionDescriptor("0 0 */2 * *", locale_code="th_TH", use_24hour_time_format=True)
    assert descriptor.get_description() == "ตอน00:00, ทุก 2 วัน"


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("expression", "expected"),
    [
        # These used to drop the field ("00:00"), describe another schedule ("every hour") or raise
        ("0 0 1 * *", "ตอน00:00ในวันที่ 1 ของเดือน"),
        ("0 0 * * 1", "ตอน00:00เฉพาะ วันจันทร์"),
        ("5 * * * *", "เวลา 5 นาทีผ่านไป"),
        ("0-30/5 * * * *", "ทุก 5 นาที, นาที 0 ถึง 30 ผ่านไป"),
        ("0 9-17 * * *", "เวลา 0 นาทีผ่านไป, ระหว่างเวลา 09:00 ถึง 17:59"),
        # ", only in {0}" names the month, so a year gets its own message
        ("0 0 1 1 * 2025", "ตอน00:00ในวันที่ 1 ของเดือนเฉพาะเดือนมกราคมเฉพาะปี 2025"),
    ],
)
def test_thai_catalog_has_no_fuzzy_entries_left_out_of_the_description(expression: str, expected: str) -> None:
    descriptor = ExpressionDescriptor(expression, locale_code="th_TH", use_24hour_time_format=True)
    assert descriptor.get_description() == expected


def test_no_catalog_has_fuzzy_entries() -> None:
    # Fuzzy entries are left out of the compiled .mo file, so their text would be missing from descriptions
    for catalog in _catalogs():
        assert not [entry.msgid for entry in polib.pofile(str(catalog.with_suffix(".po"))) if entry.fuzzy], catalog.stem


def test_no_catalog_defines_a_message_twice() -> None:
    # GNU msgfmt rejects a duplicate message definition, so the .po could not be compiled as the README describes
    for catalog in _catalogs():
        keys = [(entry.msgctxt, entry.msgid) for entry in polib.pofile(str(catalog.with_suffix(".po")))]
        assert not [key for key in set(keys) if keys.count(key) > 1], catalog.stem


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("locale_code", "expression", "expected"),
    [
        ("da_DK", "0 0 1 1 * 2025", "kun i januar, kun i 2025"),
        ("zh_TW", "0 0 1 1 * 2025", "僅在 1月, 僅在 2025"),
    ],
)
def test_year_is_still_described_with_its_own_message(locale_code: str, expression: str, expected: str) -> None:
    descriptor = ExpressionDescriptor(expression, locale_code=locale_code, use_24hour_time_format=True)
    assert descriptor.get_description().endswith(expected)


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("locale_code", "expression", "expected"),
    [
        ("ta_IN", "30 6,14,16 * * *", "14:30 மற்றும் 16:30"),
        ("ta_IN", "0 0 * * 1#2", "அதன் மேல் இரண்டாவது"),
        ("el_GR", "0 0 * * 1#2", "την δεύτερος"),
    ],
)
def test_separator_translations_keep_the_whitespace_of_the_msgid(locale_code: str, expression: str, expected: str) -> None:
    # " and" and ", on the " are concatenated with the neighbouring text, so a
    # msgstr that drops their whitespace glues two words together.
    descriptor = ExpressionDescriptor(expression, locale_code=locale_code, use_24hour_time_format=True)
    assert expected in descriptor.get_description()


def test_hungarian_hour_list_has_no_double_space() -> None:
    descriptor = ExpressionDescriptor("30 6,14,16 * * *", locale_code="hu_HU", use_24hour_time_format=True)
    assert "14:30 és 16:30" in descriptor.get_description()


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("expression", "full", "time_of_day"),
    [
        ("30 6,14,16 * * *", "06:30, 14:30 és 16:30", "06:30, 14:30 és 16:30"),
        ("0 6,14 * * 1", "06:00 és 14:00, csak hétfő", "06:00 és 14:00"),
    ],
)
def test_hungarian_hour_list_does_not_start_with_a_space(expression: str, full: str, time_of_day: str) -> None:
    descriptor = ExpressionDescriptor(expression, locale_code="hu_HU", use_24hour_time_format=True)
    assert descriptor.get_description() == full
    assert descriptor.get_description(DescriptionTypeEnum.TIMEOFDAY) == time_of_day


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("locale_code", "expected"),
    [
        ("en_US", "At 06:30, 14:30 and 16:30"),
        ("de_DE", "Um 06:30, 14:30 und 16:30"),
    ],
)
def test_hour_list_keeps_the_text_before_the_first_time(locale_code: str, expected: str) -> None:
    descriptor = ExpressionDescriptor("30 6,14,16 * * *", locale_code=locale_code, use_24hour_time_format=True)
    assert descriptor.get_description() == expected


@pytest.mark.parametrize("catalog", _catalogs(), ids=lambda path: path.stem)  # type: ignore[untyped-decorator]
@pytest.mark.parametrize("expression", ["30 6,14,16 * * *", "0 6,14 * * 1"])  # type: ignore[untyped-decorator]
@pytest.mark.parametrize("use_24hour_time_format", [True, False])  # type: ignore[untyped-decorator]
def test_hour_list_has_no_outer_space_in_every_locale(
    catalog: Path, expression: str, *, use_24hour_time_format: bool,
) -> None:
    descriptor = ExpressionDescriptor(
        expression, locale_code=catalog.stem, use_24hour_time_format=use_24hour_time_format,
    )
    for description_type in (DescriptionTypeEnum.FULL, DescriptionTypeEnum.TIMEOFDAY):
        description = descriptor.get_description(description_type)
        assert description == description.strip(" ")


def test_no_translation_adds_a_double_space() -> None:
    for catalog in _catalogs():
        doubled = [
            entry.msgid
            for entry in polib.pofile(str(catalog.with_suffix(".po")))
            if "  " in entry.msgstr and "  " not in entry.msgid
        ]
        assert not doubled, catalog.stem


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("locale_code", "expression", "expected"),
    [
        ("vi_VN", "0 30 8 * * MON,WED", "Thứ Hai và Thứ Tư"),
        ("cs_CZ", "10-20 * * * * *", "10 až 20 sekund"),
        ("fa_IR", "5 * * * *", "در 5 دقیقه از ساعت گذشته"),
        ("zh_CN", "0 0 15W 2 *", "最接近 15 号的平日, 仅在 二月"),
        ("zh_CN", "0 0 * 3 5L", "每月的最后一个 星期五, 仅在 三月"),
        ("zh_TW", "0 0 15W 2 *", "最接近 15 號的平日, 僅在 2月"),
        ("zh_TW", "0 0 * 3 5L", "每月的最後一個 星期五, 僅在 3月"),
    ],
)
def test_translations_add_no_stray_space(locale_code: str, expression: str, expected: str) -> None:
    descriptor = ExpressionDescriptor(expression, locale_code=locale_code, use_24hour_time_format=True)
    description = descriptor.get_description()
    assert expected in description
    assert description == description.strip()


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("locale_code", "expression", "expected"),
    [
        ("pt_PT", "0 9 LW * *", "no último dia útil do mês"),
        ("pt_PT", "0 9 1W * *", "no primeiro dia útil do mês"),
        ("pt_PT", "0 9 15W * *", "no dia útil mais próximo do dia 15 do mês"),
        ("fa_IR", "0 9 LW * *", "در آخرین روز کاری ماه"),
        ("fa_IR", "0 9 1W * *", "در اولین روز کاری ماه"),
        ("fa_IR", "0 9 15W * *", "در روز کاری نزدیک به روز 15 ماه"),
        ("he_IL", "0 9 1W * *", "ביום העבודה הראשון של החודש"),
        ("he_IL", "0 9 15W * *", "ביום העבודה הקרוב ל-15 של החודש"),
        ("cs_CZ", "0 9 1W * *", "v první všední den měsíce"),
        ("sk_SK", "0 9 1W * *", "prvý pracovný deň mesiaca"),
        ("vi_VN", "0 9 LW * *", "vào ngày làm việc cuối cùng của tháng"),
        ("vi_VN", "0 9 1W * *", "vào ngày làm việc đầu tiên của tháng"),
        ("vi_VN", "0 9 15W * *", "vào ngày làm việc gần ngày 15 nhất của tháng"),
    ],
)
def test_w_is_a_working_day(locale_code: str, expression: str, expected: str) -> None:
    # W is the nearest Monday to Friday, not a day of the week in general.
    descriptor = ExpressionDescriptor(expression, locale_code=locale_code, use_24hour_time_format=True)
    assert expected in descriptor.get_description()


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("locale_code", "expression", "expected"),
    [
        ("zh_CN", "5/10 * * * *", "每 10 分钟, 在每小时的 5 分 开始"),
        ("zh_CN", "0 5/3 * * *", "每 3 小时, 在 05:00 开始"),
        ("zh_CN", "0 0 5/7 * *", "每 7 天, 每月的 5 号 开始"),
        ("zh_CN", "0 0 * * 5#2", "在 00:00, 每月的第二个星期五"),
        ("zh_CN", "0 0 * */4 *", "在 00:00, 每 4 个月"),
        ("zh_TW", "5/10 * * * *", "每 10 分鐘, 在每小時的 5 分 開始"),
        ("zh_TW", "0 5/3 * * *", "每 3 小時, 在 05:00 開始"),
        ("zh_TW", "0 0 5/7 * *", "每 7 天, 每月的 5 號 開始"),
        ("zh_TW", "0 0 * * 5#2", "在 00:00, 每月的第二個星期五"),
        ("zh_TW", "0 0 * */4 *", "在 00:00, 每 4 個月"),
    ],
)
def test_chinese_word_order(locale_code: str, expression: str, expected: str) -> None:
    # "starting" and "of the month" come before what they modify in Chinese, and months take a measure word.
    descriptor = ExpressionDescriptor(expression, locale_code=locale_code, use_24hour_time_format=True)
    assert expected in descriptor.get_description()


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("expression", "expected"),
    [
        ("0 0 L * *", "次において実施 00:00、月の最終日に"),
        ("0 0 L 2 *", "次において実施 00:00、月の最終日に、2月 でのみ"),
        ("0 0 * * 5#2", "次において実施 00:00、月の第 2 金曜日"),
        ("0 0 * * 1#1,5#3", "次において実施 00:00、月の第 1 月曜日 と 第 3 金曜日"),
        ("0 0 * * 1#1,5L", "次において実施 00:00、月の第 1 月曜日 と 月の最後の 金曜日 に"),
    ],
)
def test_japanese_day_of_month_wording(expression: str, expected: str) -> None:
    # "on the" is not "next" (次), and the nth weekday reads as 月の第 N 曜日.
    descriptor = ExpressionDescriptor(expression, locale_code="ja_JP", use_24hour_time_format=True)
    assert descriptor.get_description() == expected


def test_pt_br_uses_the_portuguese_catalog() -> None:
    descriptor = ExpressionDescriptor("0 9 * * 1-5", locale_code="pt_BR", use_24hour_time_format=True)
    assert descriptor.get_description() == "Às 09:00, de segunda-feira a sexta-feira"
    assert str(descriptor.get_text.locale) == "pt_BR"


def test_custom_pt_br_catalog_takes_priority_over_pt_pt(tmp_path: Path) -> None:
    catalogs = Path(__file__).resolve().parents[1] / "cron_descriptor" / "locale"
    shutil.copyfile(catalogs / "pt_PT.mo", tmp_path / "pt_PT.mo")
    # Use a distinct translation to tell which catalog was loaded.
    shutil.copyfile(catalogs / "de_DE.mo", tmp_path / "pt_BR.mo")
    descriptor = ExpressionDescriptor("* * * * *", locale_code="pt_BR", locale_location=str(tmp_path))
    assert descriptor.get_description() == "Jede Minute"
