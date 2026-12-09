"""
Tests for unpaired double marks.

Port of tests/punctuation/quotes/leftovers.test.js from typopo.
"""

from pytypopo.locale import Locale
from pytypopo.modules.punctuation.quotes import fix_quotes
from pytypopo.modules.punctuation.quotes.leftovers import (
    identify_unpaired_closing_double_quote,
    identify_unpaired_opening_double_quote,
    remove_unidentified_double_quote,
)
from pytypopo.modules.punctuation.quotes.placement import place_locale_outer_quotes
from tests.conftest import parametrize_locales, t
from tests.punctuation.quotes.helpers import transform_double_quote_set

IDENTIFY_UNPAIRED_OPENING_DOUBLE_QUOTE_SET = {
    '"unpaired left quote.': f"{t.ooq}unpaired left quote.",
    "«unpaired left quote.": f"{t.ooq}unpaired left quote.",
    "„unpaired left quote.": f"{t.ooq}unpaired left quote.",
    ",,unpaired left quote.": f"{t.ooq}unpaired left quote.",
    "‹‹unpaired left quote.": f"{t.ooq}unpaired left quote.",
    "‘‘unpaired left quote.": f"{t.ooq}unpaired left quote.",
    '"Unpaired left quote.': f"{t.ooq}Unpaired left quote.",
    "“Unpaired left quote.": f"{t.ooq}Unpaired left quote.",
    "«Unpaired left quote.": f"{t.ooq}Unpaired left quote.",
    "„Unpaired left quote.": f"{t.ooq}Unpaired left quote.",
    ",,Unpaired left quote.": f"{t.ooq}Unpaired left quote.",
    "‹‹Unpaired left quote.": f"{t.ooq}Unpaired left quote.",
    "‘‘Unpaired left quote.": f"{t.ooq}Unpaired left quote.",
    "‘‘1 unpaired left quote.": f"{t.ooq}1 unpaired left quote.",
}


# Identify unpaired left double quote
@parametrize_locales(
    lambda locale_name: transform_double_quote_set(IDENTIFY_UNPAIRED_OPENING_DOUBLE_QUOTE_SET, locale_name)
)
def test_identify_unpaired_left_double_quote_unit(locale_name, text, expected):
    assert place_locale_outer_quotes(identify_unpaired_opening_double_quote(text), Locale(locale_name)) == expected


@parametrize_locales(
    lambda locale_name: transform_double_quote_set(IDENTIFY_UNPAIRED_OPENING_DOUBLE_QUOTE_SET, locale_name)
)
def test_identify_unpaired_left_double_quote_module(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


IDENTIFY_UNPAIRED_CLOSING_DOUBLE_QUOTE_SET = {
    'unpaired" right quote.': f"unpaired{t.coq} right quote.",
    "unpaired« right quote.": f"unpaired{t.coq} right quote.",
    "unpaired„ right quote.": f"unpaired{t.coq} right quote.",
    "unpaired” right quote.": f"unpaired{t.coq} right quote.",
    "unpaired“ right quote.": f"unpaired{t.coq} right quote.",
    "unpaired,, right quote.": f"unpaired{t.coq} right quote.",
    "unpaired›› right quote.": f"unpaired{t.coq} right quote.",
    "unpaired‘‘ right quote.": f"unpaired{t.coq} right quote.",
    'UNPAIRED" right quote.': f"UNPAIRED{t.coq} right quote.",
    'unpaired right quote."': f"unpaired right quote.{t.coq}",
    'unpaired right quote…"': f"unpaired right quote…{t.coq}",
}


# Identify unpaired right double quote
@parametrize_locales(
    lambda locale_name: transform_double_quote_set(IDENTIFY_UNPAIRED_CLOSING_DOUBLE_QUOTE_SET, locale_name)
)
def test_identify_unpaired_right_double_quote_unit(locale_name, text, expected):
    assert place_locale_outer_quotes(identify_unpaired_closing_double_quote(text), Locale(locale_name)) == expected


@parametrize_locales(
    lambda locale_name: transform_double_quote_set(IDENTIFY_UNPAIRED_CLOSING_DOUBLE_QUOTE_SET, locale_name)
)
def test_identify_unpaired_right_double_quote_module(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


REMOVE_UNIDENTIFIED_DOUBLE_QUOTE_SET = {
    "word „ word": "word word",
    "word “ word": "word word",
    "word ” word": "word word",
    'word " word': "word word",
    "word « word": "word word",
    "word » word": "word word",
    "word ″ word": "word word",
    "word ‘‘ word": "word word",
    "word ‚‚ word": "word word",
    "word ’’ word": "word word",
    "word '' word": "word word",
    "word ‹‹ word": "word word",
    "word ›› word": "word word",
    "word ′′ word": "word word",
    "word ´´ word": "word word",
    "word `` word": "word word",
}


# Remove unidentified double quotes
@parametrize_locales(lambda locale_name: transform_double_quote_set(REMOVE_UNIDENTIFIED_DOUBLE_QUOTE_SET, locale_name))
def test_remove_unidentified_double_quotes_unit(locale_name, text, expected):
    assert remove_unidentified_double_quote(text) == expected


@parametrize_locales(lambda locale_name: transform_double_quote_set(REMOVE_UNIDENTIFIED_DOUBLE_QUOTE_SET, locale_name))
def test_remove_unidentified_double_quotes_module(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


LEFTOVERS_SET = {
    **IDENTIFY_UNPAIRED_OPENING_DOUBLE_QUOTE_SET,
    **IDENTIFY_UNPAIRED_CLOSING_DOUBLE_QUOTE_SET,
    **REMOVE_UNIDENTIFIED_DOUBLE_QUOTE_SET,
}
