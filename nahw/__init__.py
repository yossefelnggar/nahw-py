"""نحو · nahw — Arabic number, plural and formatting utilities for Python.

A port of the JavaScript package ``@yossefelnggar/nahw`` that produces the same
strings for the same input. Zero runtime dependencies.

    >>> from nahw import count
    >>> comments = {"one": "تعليق", "two": "تعليقان", "few": "تعليقات", "many": "تعليقًا", "other": "تعليق"}
    >>> count(3, comments)
    '3 تعليقات'
    >>> count(11, comments)
    '11 تعليقًا'
"""

from __future__ import annotations

import math
from datetime import datetime
from typing import Literal, TypedDict, Union

__all__ = [
    "PluralForms",
    "apply_digits",
    "count",
    "format_date",
    "format_number",
    "numeral",
    "ordinal",
    "plural",
    "plural_category",
    "relative_time",
    "to_arabic_digits",
]
__version__ = "0.1.0"

PluralCategory = Literal["zero", "one", "two", "few", "many", "other"]
Gender = Literal["m", "f"]
Digits = Literal["latin", "arabic"]

ARABIC_INDIC = "٠١٢٣٤٥٦٧٨٩"
ARABIC_GROUP_SEPARATOR = "\u066c"


class PluralForms(TypedDict, total=False):
    """The counted-noun forms for each Arabic plural category.

    ``other`` is required at runtime; the rest fall back to it.
    """

    zero: str
    one: str
    two: str
    few: str
    many: str
    other: str


def _require_other(forms: object, caller: str) -> None:
    if not isinstance(forms, dict) or not isinstance(forms.get("other"), str):
        raise TypeError(f"nahw: {caller}() requires forms['other']")


def to_arabic_digits(text: str) -> str:
    """Replace every ASCII digit in ``text`` with its Arabic-Indic counterpart."""
    return "".join(ARABIC_INDIC[ord(ch) - 48] if "0" <= ch <= "9" else ch for ch in text)


def apply_digits(text: str, digits: Digits = "latin") -> str:
    """Render ``text`` in the requested digit set."""
    return to_arabic_digits(text) if digits == "arabic" else text


def plural_category(n: float) -> PluralCategory:
    """Map a number to its CLDR Arabic plural category.

    The rule is ``n % 100``: 0 -> ``zero``, 1 -> ``one``, 2 -> ``two``,
    3-10 -> ``few``, 11-99 -> ``many``, and the same rule again above 100
    (103 is ``few``, 111 is ``many``, 200 is ``other``). Decimals and
    non-finite values are ``other``.
    """
    if isinstance(n, bool) or not isinstance(n, (int, float)):
        return "other"
    if isinstance(n, float) and (
        n != n or n in (float("inf"), float("-inf")) or not n.is_integer()
    ):
        return "other"
    value = abs(int(n))
    if value == 0:
        return "zero"
    if value == 1:
        return "one"
    if value == 2:
        return "two"
    rest = value % 100
    if 3 <= rest <= 10:
        return "few"
    if 11 <= rest <= 99:
        return "many"
    return "other"


def plural(n: float, forms: PluralForms) -> str:
    """Pick the noun form for ``n``, with no number in the output."""
    _require_other(forms, "plural")
    return forms.get(plural_category(n), forms["other"])


def _round_decimal_string(text: str, places: int) -> str:
    dot = text.find(".")
    if dot == -1:
        return text
    integer, fraction = text[:dot], text[dot + 1 :]
    if len(fraction) <= places:
        return text
    kept = fraction[:places]
    nxt = ord(fraction[places]) - 48
    if nxt < 5:
        return integer if places == 0 else f"{integer}.{kept}"
    digits = list(integer + kept)
    i = len(digits) - 1
    while i >= 0:
        if digits[i] == "9":
            digits[i] = "0"
            i -= 1
        else:
            digits[i] = str(int(digits[i]) + 1)
            break
    carried = ("1" if i < 0 else "") + "".join(digits)
    if places == 0:
        return carried
    cut = len(carried) - places
    return f"{carried[:cut]}.{carried[cut:]}"


def _group(integer: str, separator: str) -> str:
    out = []
    for i, ch in enumerate(integer):
        out.append(ch)
        remaining = len(integer) - i - 1
        if remaining > 0 and remaining % 3 == 0:
            out.append(separator)
    return "".join(out)


def _plain_number(abs_value: float) -> str:
    """Render a non-negative number the way JavaScript's ``String`` does."""
    if abs_value == int(abs_value) and abs_value < 1e21:
        return str(int(abs_value))
    text = repr(abs_value)
    return text[:-2] if text.endswith(".0") else text


def format_number(
    value: float,
    *,
    digits: Digits = "latin",
    grouping: bool = True,
    decimal: str = ".",
    max_fraction_digits: int | None = None,
) -> str:
    """Format a number with Arabic-aware grouping and digits."""
    if isinstance(value, float) and value != value:
        return "NaN"
    if isinstance(value, float) and value in (float("inf"), float("-inf")):
        return "∞" if value > 0 else "-∞"

    sign = "-" if value < 0 else ""
    abs_value = abs(value)
    text = _plain_number(abs_value)

    if "e" in text or "E" in text:
        return sign + apply_digits(text, digits)

    if max_fraction_digits is not None:
        places = max(0, min(20, int(max_fraction_digits)))
        text = _round_decimal_string(text, places)
        if "." in text:
            text = text.rstrip("0").rstrip(".")

    dot = text.find(".")
    integer_part = text if dot == -1 else text[:dot]
    fraction_part = "" if dot == -1 else text[dot + 1 :]

    separator = ARABIC_GROUP_SEPARATOR if digits == "arabic" else ","
    integer_out = _group(integer_part, separator) if grouping else integer_part
    fraction_out = decimal + fraction_part if fraction_part else ""

    return apply_digits(sign + integer_out + fraction_out, digits)


def count(
    n: float,
    forms: PluralForms,
    *,
    digits: Digits = "latin",
    zero: Literal["none", "digit"] = "none",
    separator: str = " ",
    gender: Gender = "m",
    dual: Literal["word", "digit"] = "word",
) -> str:
    """The counted phrase: number plus the correctly agreed noun."""
    _require_other(forms, "count")
    category = plural_category(n)

    if category == "zero":
        if zero == "digit":
            noun = forms.get("zero") or forms.get("one") or forms["other"]
            return f"{format_number(0, digits=digits, grouping=False)}{separator}{noun}"
        return f"لا {forms.get('few') or forms['other']}"

    if category == "one":
        return f"{forms.get('one') or forms['other']} {'واحدة' if gender == 'f' else 'واحد'}"

    if category == "two":
        dual_form = forms.get("two") or forms["other"]
        if dual == "digit":
            return f"{format_number(2, digits=digits, grouping=False)}{separator}{dual_form}"
        return dual_form

    noun = forms.get(category) or forms["other"]
    number = format_number(n, digits=digits, grouping=False)
    return f"{number}{separator}{noun}"


_UNITS = {
    "m": ["", "واحد", "اثنان", "ثلاثة", "أربعة", "خمسة", "ستة", "سبعة", "ثمانية", "تسعة", "عشرة"],
    "f": ["", "واحدة", "اثنتان", "ثلاث", "أربع", "خمس", "ست", "سبع", "ثماني", "تسع", "عشر"],
}

_TEENS = {
    "m": ["", "أحد عشر", "اثنا عشر", "ثلاثة عشر", "أربعة عشر", "خمسة عشر", "ستة عشر", "سبعة عشر", "ثمانية عشر", "تسعة عشر"],
    "f": ["", "إحدى عشرة", "اثنتا عشرة", "ثلاث عشرة", "أربع عشرة", "خمس عشرة", "ست عشرة", "سبع عشرة", "ثماني عشرة", "تسع عشرة"],
}

_TENS = ["", "", "عشرون", "ثلاثون", "أربعون", "خمسون", "ستون", "سبعون", "ثمانون", "تسعون"]

_HUNDREDS = ["", "مئة", "مئتان", "ثلاثمئة", "أربعمئة", "خمسمئة", "ستمئة", "سبعمئة", "ثمانمئة", "تسعمئة"]

_HUNDREDS_CONSTRUCT = ["", "مئة", "مئتا", "ثلاثمئة", "أربعمئة", "خمسمئة", "ستمئة", "سبعمئة", "ثمانمئة", "تسعمئة"]

_COMPOUND_UNITS = {"m": ["", "واحد", "اثنان"], "f": ["", "إحدى", "اثنتان"]}

_SCALES = (
    (1_000_000_000, "مليار", "ملياران", "مليارات"),
    (1_000_000, "مليون", "مليونان", "ملايين"),
    (1_000, "ألف", "ألفان", "آلاف"),
)


def _sub_hundred(n: int, gender: Gender) -> str:
    if n <= 0:
        return ""
    if n <= 10:
        return _UNITS[gender][n]
    if n < 20:
        return _TEENS[gender][n - 10]
    tens, unit = divmod(n, 10)
    if unit == 0:
        return _TENS[tens]
    unit_word = _COMPOUND_UNITS[gender][unit] if unit <= 2 else _UNITS[gender][unit]
    return f"{unit_word} و{_TENS[tens]}"


def _sub_thousand(n: int, gender: Gender, construct: bool) -> str:
    hundreds, rest = divmod(n, 100)
    hundreds_word = (_HUNDREDS_CONSTRUCT if construct else _HUNDREDS)[hundreds]
    if rest == 0:
        return hundreds_word
    if hundreds == 0:
        return _sub_hundred(rest, gender)
    return f"{hundreds_word} و{_sub_hundred(rest, gender)}"


def _scale_group(group: int, scale: tuple[int, str, str, str], gender: Gender) -> str:
    _, one, two, few = scale
    if group == 1:
        return one
    if group == 2:
        return two
    if group <= 10:
        return f"{_UNITS[gender][group]} {few}"
    if group <= 99:
        return f"{_sub_hundred(group, gender)} {one}"
    return f"{_sub_thousand(group, gender, True)} {one}"


def _integer_words(n: int, gender: Gender) -> str:
    if n == 0:
        return "صفر"
    parts: list[str] = []
    rest = n
    for scale in _SCALES:
        value = scale[0]
        group = rest // value
        if group > 0:
            parts.append(_scale_group(group, scale, "m"))
            rest -= group * value
    if rest > 0:
        parts.append(_sub_thousand(rest, gender, False))
    return " و".join(parts)


def _fraction_words(fraction: str) -> str:
    return " ".join(_integer_words(int(ch), "m") for ch in fraction)


def numeral(n: float, *, gender: Gender = "m") -> str:
    """Spell a number in Arabic words with correct gender polarity."""
    if isinstance(n, float) and n != n:
        return "صفر"
    if isinstance(n, float) and n in (float("inf"), float("-inf")):
        return "لا نهاية" if n > 0 else "سالب لا نهاية"

    negative = n < 0
    abs_value = abs(n)
    whole = int(abs_value)
    fraction = abs_value - whole

    out = _integer_words(whole, gender)
    if fraction > 0:
        digits = f"{fraction:.10f}"[2:].rstrip("0")
        if digits:
            out = f"{out} فاصلة {_fraction_words(digits)}"
    return f"سالب {out}" if negative else out


_ORDINAL_UNITS = {
    "m": ["", "الأول", "الثاني", "الثالث", "الرابع", "الخامس", "السادس", "السابع", "الثامن", "التاسع", "العاشر"],
    "f": ["", "الأولى", "الثانية", "الثالثة", "الرابعة", "الخامسة", "السادسة", "السابعة", "الثامنة", "التاسعة", "العاشرة"],
}

_ORDINAL_TEENS = {
    "m": ["", "الحادي عشر", "الثاني عشر", "الثالث عشر", "الرابع عشر", "الخامس عشر", "السادس عشر", "السابع عشر", "الثامن عشر", "التاسع عشر"],
    "f": ["", "الحادية عشرة", "الثانية عشرة", "الثالثة عشرة", "الرابعة عشرة", "الخامسة عشرة", "السادسة عشرة", "السابعة عشرة", "الثامنة عشرة", "التاسعة عشرة"],
}

_ORDINAL_TENS = ["", "", "العشرون", "الثلاثون", "الأربعون", "الخمسون", "الستون", "السبعون", "الثمانون", "التسعون"]

_ORDINAL_HUNDREDS = ["", "المئة", "المئتان", "الثلاثمئة", "الأربعمئة", "الخمسمئة", "الستمئة", "السبعمئة", "الثمانمئة", "التسعمئة"]

_ORDINAL_COMPOUND_UNITS = {"m": ["", "الحادي", "الثاني"], "f": ["", "الحادية", "الثانية"]}

_SCALE_ORDINALS = {
    1000: "الألف",
    2000: "الألفان",
    1_000_000: "المليون",
    2_000_000: "المليونان",
    1_000_000_000: "المليار",
    2_000_000_000: "الملياران",
}


def _ordinal_sub_hundred(n: int, gender: Gender) -> str:
    if n <= 10:
        return _ORDINAL_UNITS[gender][n]
    if n < 20:
        return _ORDINAL_TEENS[gender][n - 10]
    tens, unit = divmod(n, 10)
    if unit == 0:
        return _ORDINAL_TENS[tens]
    unit_word = _ORDINAL_COMPOUND_UNITS[gender][unit] if unit <= 2 else _ORDINAL_UNITS[gender][unit]
    return f"{unit_word} و{_ORDINAL_TENS[tens]}"


def _ordinal_sub_thousand(n: int, gender: Gender) -> str:
    hundreds, rest = divmod(n, 100)
    head = _ORDINAL_HUNDREDS[hundreds]
    return head if rest == 0 else f"{head} و{_ordinal_sub_hundred(rest, gender)}"


def ordinal(n: float, *, gender: Gender = "m") -> str:
    """Arabic ordinals with gender agreement: «الأول» / «الأولى»."""
    if isinstance(n, float) and n in (float("inf"), float("-inf")):
        return ""

    rounded = int(abs(n))
    negative = n < 0

    if rounded == 0:
        out = "الصفر"
    elif rounded <= 99:
        out = _ordinal_sub_hundred(rounded, gender)
    elif rounded <= 999:
        out = _ordinal_sub_thousand(rounded, gender)
    elif rounded in _SCALE_ORDINALS:
        out = _SCALE_ORDINALS[rounded]
    else:
        out = "ال" + numeral(rounded, gender=gender)

    return f"سالب {out}" if negative else out


# --- dates and relative time -------------------------------------------------

DateInput = Union[datetime, int, float]

_MONTHS = (
    "يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
    "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر",
)

# Sunday first, matching JavaScript's Date#getDay.
_WEEKDAYS = ("الأحد", "الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت")

_SECOND_MS = 1000
_SECONDS_PER_MINUTE = 60
_SECONDS_PER_HOUR = 3600
_SECONDS_PER_DAY = 86400


def _to_datetime(value: DateInput) -> datetime | None:
    """Turn the input into a ``datetime``, or ``None`` when it is not valid."""
    if isinstance(value, datetime):
        return value
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            return datetime.fromtimestamp(value / 1000)
        except (OverflowError, OSError, ValueError):
            return None
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            return None
    return None


def format_date(
    value: DateInput,
    *,
    style: Literal["long", "withYear", "short"] = "long",
    digits: Digits = "latin",
) -> str:
    """Format a date in Arabic: month and weekday names, never an ISO string."""
    date = _to_datetime(value)
    if date is None:
        return ""

    day = str(date.day)
    month = _MONTHS[date.month - 1]
    year = str(date.year)
    weekday = _WEEKDAYS[(date.weekday() + 1) % 7]

    if style == "short":
        out = f"{day} {month}"
    elif style == "withYear":
        out = f"{weekday}، {day} {month} {year}"
    else:
        out = f"{weekday}، {day} {month}"

    return apply_digits(out, digits)


def _js_round(value: float) -> int:
    """JavaScript's ``Math.round``: halves go up, not to even."""
    return math.floor(value + 0.5)


class _UnitForms(TypedDict):
    one: str
    two: str
    few: str
    many: str
    other: str


_UNIT_NAMES = {
    "msa": {
        "second": {"one": "ثانية", "two": "ثانيتين", "few": "ثوانٍ", "many": "ثانية", "other": "ثانية"},
        "minute": {"one": "دقيقة", "two": "دقيقتين", "few": "دقائق", "many": "دقيقة", "other": "دقيقة"},
        "hour": {"one": "ساعة", "two": "ساعتين", "few": "ساعات", "many": "ساعة", "other": "ساعة"},
        "day": {"one": "يوم", "two": "يومين", "few": "أيام", "many": "يومًا", "other": "يوم"},
        "month": {"one": "شهر", "two": "شهرين", "few": "أشهر", "many": "شهرًا", "other": "شهر"},
        "year": {"one": "سنة", "two": "سنتين", "few": "سنوات", "many": "سنة", "other": "سنة"},
    },
    "egyptian": {
        "second": {"one": "ثانية", "two": "ثانيتين", "few": "ثواني", "many": "ثانية", "other": "ثانية"},
        "minute": {"one": "دقيقة", "two": "دقيقتين", "few": "دقايق", "many": "دقيقة", "other": "دقيقة"},
        "hour": {"one": "ساعة", "two": "ساعتين", "few": "ساعات", "many": "ساعة", "other": "ساعة"},
        "day": {"one": "يوم", "two": "يومين", "few": "أيام", "many": "يوم", "other": "يوم"},
        "month": {"one": "شهر", "two": "شهرين", "few": "شهور", "many": "شهر", "other": "شهر"},
        "year": {"one": "سنة", "two": "سنتين", "few": "سنين", "many": "سنة", "other": "سنة"},
    },
}


def _unit_phrase(value: int, unit: _UnitForms, digits: Digits) -> str:
    if value == 1:
        return unit["one"]
    if value == 2:
        return unit["two"]
    category = plural_category(value)
    noun = unit["few"] if category == "few" else unit["many"] if category == "many" else unit["other"]
    return f"{apply_digits(str(value), digits)} {noun}"


def relative_time(
    value: DateInput,
    *,
    now: DateInput | None = None,
    register: Literal["msa", "egyptian"] = "msa",
    digits: Digits = "latin",
) -> str:
    """Arabic relative time: «قبل 3 أيام», «بعد ساعتين»."""
    target = _to_datetime(value)
    if target is None:
        return ""

    reference = _to_datetime(now) if now is not None else datetime.now()
    if reference is None:
        return ""

    units = _UNIT_NAMES.get(register, _UNIT_NAMES["msa"])

    delta_ms = (target - reference).total_seconds() * 1000
    past = delta_ms < 0
    abs_ms = abs(delta_ms)

    if abs_ms < _SECOND_MS:
        return "الآن"

    total_seconds = _js_round(abs_ms / _SECOND_MS)
    days = total_seconds // _SECONDS_PER_DAY

    if total_seconds < _SECONDS_PER_MINUTE:
        body = _unit_phrase(total_seconds, units["second"], digits)
    elif total_seconds < _SECONDS_PER_HOUR:
        body = _unit_phrase(total_seconds // _SECONDS_PER_MINUTE, units["minute"], digits)
    elif total_seconds < _SECONDS_PER_DAY:
        body = _unit_phrase(total_seconds // _SECONDS_PER_HOUR, units["hour"], digits)
    elif days < 30:
        body = _unit_phrase(days, units["day"], digits)
    elif days < 360:
        body = _unit_phrase(max(1, _js_round(days / 30)), units["month"], digits)
    else:
        years = max(1, _js_round(days / 365))
        if years >= 100:
            return format_date(target, style="withYear", digits=digits)
        body = _unit_phrase(years, units["year"], digits)

    return f"{'قبل' if past else 'بعد'} {body}"
