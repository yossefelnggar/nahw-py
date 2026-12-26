"""Behaviour of the public API, independent of the JavaScript fixtures."""

import pytest

from nahw import count, plural, plural_category, to_arabic_digits

FORMS = {"one": "تعليق", "two": "تعليقان", "few": "تعليقات", "many": "تعليقًا", "other": "تعليق"}


def test_count_requires_other():
    with pytest.raises(TypeError, match=r"forms\['other'\]"):
        count(3, {"few": "تعليقات"})


def test_plural_requires_other():
    with pytest.raises(TypeError, match=r"forms\['other'\]"):
        plural(3, {})


def test_missing_category_falls_back_to_other():
    assert plural(3, {"other": "عنصر"}) == "عنصر"


def test_zero_uses_few_when_present():
    assert count(0, FORMS) == "لا تعليقات"
    assert count(0, {"other": "عنصر"}) == "لا عنصر"


def test_single_agrees_with_the_noun_gender():
    assert count(1, FORMS) == "تعليق واحد"
    assert count(1, FORMS, gender="f") == "تعليق واحدة"


def test_decimal_is_other():
    assert plural_category(1.5) == "other"


def test_to_arabic_digits_leaves_letters_alone():
    assert to_arabic_digits("12 تعليق") == "١٢ تعليق"
