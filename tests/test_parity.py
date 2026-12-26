"""Parity with the JavaScript implementation.

Every expected value in ``parity.json`` was produced by running the published
``@yossefelnggar/nahw`` package. If the Python port ever drifts, these fail.
"""

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from nahw import (
    count,
    format_date,
    format_number,
    numeral,
    ordinal,
    plural_category,
    relative_time,
)

CASES = json.loads((Path(__file__).parent / "parity.json").read_text(encoding="utf-8"))

FORMS = {"one": "تعليق", "two": "تعليقان", "few": "تعليقات", "many": "تعليقًا", "other": "تعليق"}
FEM = {"one": "دقيقة", "two": "دقيقتان", "few": "دقائق", "many": "دقيقة", "other": "دقيقة"}
KILO = {"one": "كيلو", "two": "كيلو", "few": "كيلو", "many": "كيلو", "other": "كيلو"}


@pytest.mark.parametrize("n,expected", CASES["pluralCategory"])
def test_plural_category(n, expected):
    assert plural_category(n) == expected


@pytest.mark.parametrize("case", CASES["count"])
def test_count(case):
    n, latin, arabic, masc, feminine, dual_digit, zero_digit = case
    assert count(n, FORMS) == latin
    assert count(n, FORMS, digits="arabic") == arabic
    assert count(n, FORMS, gender="f") == masc
    assert count(n, FEM, gender="f") == feminine
    assert count(n, KILO, dual="digit") == dual_digit
    assert count(n, FORMS, zero="digit") == zero_digit


@pytest.mark.parametrize("n,gender,expected", CASES["numeral"])
def test_numeral(n, gender, expected):
    assert numeral(n, gender=gender) == expected


@pytest.mark.parametrize("n,gender,expected", CASES["ordinal"])
def test_ordinal(n, gender, expected):
    assert ordinal(n, gender=gender) == expected


@pytest.mark.parametrize("value,options,expected", CASES["formatNumber"])
def test_format_number(value, options, expected):
    kwargs = {}
    if "digits" in options:
        kwargs["digits"] = options["digits"]
    if "grouping" in options:
        kwargs["grouping"] = options["grouping"]
    if "decimal" in options:
        kwargs["decimal"] = options["decimal"]
    if "maxFractionDigits" in options:
        kwargs["max_fraction_digits"] = options["maxFractionDigits"]
    assert format_number(value, **kwargs) == expected


DATE_CASES = json.loads((Path(__file__).parent / "parity_dates.json").read_text(encoding="utf-8"))
NOW = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)


@pytest.mark.parametrize("offset_ms,msa,egyptian,arabic", DATE_CASES["relativeTime"])
def test_relative_time(offset_ms, msa, egyptian, arabic):
    target = NOW + timedelta(milliseconds=offset_ms)
    assert relative_time(target, now=NOW) == msa
    assert relative_time(target, now=NOW, register="egyptian") == egyptian
    assert relative_time(target, now=NOW, digits="arabic") == arabic


@pytest.mark.parametrize("year,month,day,long,with_year,short,arabic", DATE_CASES["formatDate"])
def test_format_date(year, month, day, long, with_year, short, arabic):
    date = datetime(year, month, day)
    assert format_date(date) == long
    assert format_date(date, style="withYear") == with_year
    assert format_date(date, style="short") == short
    assert format_date(date, style="withYear", digits="arabic") == arabic
