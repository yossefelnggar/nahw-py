"""Parity with the JavaScript implementation.

Every expected value in ``parity.json`` was produced by running the published
``@yossefelnggar/nahw`` package. If the Python port ever drifts, these fail.
"""

import json
from pathlib import Path

import pytest

from nahw import count, format_number, numeral, ordinal, plural_category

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
