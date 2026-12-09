"""
Tests for punctuation and spaces around quotes, and the direct speech intro.

Port of tests/punctuation/quotes/surroundings.test.js from typopo.
"""

from pytypopo.locale import Locale
from pytypopo.modules.punctuation.quotes import fix_quotes
from pytypopo.modules.punctuation.quotes.surroundings import (
    add_space_after_closing_outer_quote,
    add_space_before_opening_outer_quote,
    fix_direct_speech_intro,
    fix_quoted_sentence_punctuation,
    fix_quoted_word_punctuation,
    remove_extra_punctuation_after_quotes,
    remove_extra_punctuation_before_quotes,
    remove_extra_spaces_around_quotes,
)
from tests.conftest import expand_pair_variants, parametrize_locales, q, t, transform_test_set
from tests.punctuation.quotes.helpers import expand_groups, transform_double_quote_set

# Cases here are written once, with q.o / q.c for the quote pair under test, and
# expanded into variants by expand_pair_variants():
# - unit tests run each function with the outer pair and with the inner pair
# - module tests run fix_quotes with the pair at the top level, nested inside the
# outer pair, and typed with plain marks
# See PAIR_VARIANTS in tests/conftest.py for the full list.


# The quote pairs for a locale, as pytypopo.modules.punctuation.quotes.surroundings expects them
def outer_pair(locale_name):
    """The outer quote pair of a locale, as the surroundings functions expect it."""
    locale = Locale(locale_name)
    return {"open": locale.opening_outer_quote, "close": locale.closing_outer_quote}


def inner_pair(locale_name):
    """The inner quote pair of a locale, as the surroundings functions expect it."""
    locale = Locale(locale_name)
    return {"open": locale.opening_inner_quote, "close": locale.closing_inner_quote}


PAIRS = {"outer": outer_pair, "inner": inner_pair}


# The typedSwapped options that mirror a nested variant's: the same frame and
# overrides, with the outer pair of the frame typed as plain single marks, so
# 'a "b" c' is held to the same answer as “a ‘b’ c”
def swapped_from(nested=None):
    nested = nested or {}
    before, after = nested.get("frame") or (t.ooq, t.coq)
    return {
        **nested,
        "frame": {
            "input": (before.replace(t.ooq, "'"), after.replace(t.coq, "'")),
            "expected": (before, after),
        },
    }


#

FIX_QUOTED_WORD_PUNCTUATION_MODULE_SET = {
    # Related source: https://cmosshoptalk.com/2020/10/20/commas-and-periods-with-quotation-marks/
    #
    # Fix the punctuation around a quoted word accordingly:
    # - move periods `.`, commas `,`, semicolons `;`, colons `:` outside the quoted word (e.g., “word.” → “word”.)
    # - keep the position of `!`, `?`, and `…` as is (ambiguous context; we would need contextual information for proper placement: “Wow!” vs. Have you heard about the “bird”?)
    #
    # Single word with period
    f"{q.o}word.{q.c}": f"{q.o}word{q.c}.",
    f"Look for {q.o}word.{q.c} In the text.": f"Look for {q.o}word{q.c}. In the text.",
    f"Look for {q.o}Ian.{q.c} In the text.": f"Look for {q.o}Ian{q.c}. In the text.",
    # Single word with comma
    f"{q.o}word,{q.c}": f"{q.o}word{q.c},",
    f"He said {q.o}hello,{q.c} then left.": f"He said {q.o}hello{q.c}, then left.",
    # Single word with semicolon
    f"{q.o}word;{q.c}": f"{q.o}word{q.c};",
    f"He used {q.o}code;{q.c} it worked.": f"He used {q.o}code{q.c}; it worked.",
    # Single word with colon
    f"{q.o}word:{q.c}": f"{q.o}word{q.c}:",
    f"Consider {q.o}refactoring:{q.c} it helps.": f"Consider {q.o}refactoring{q.c}: it helps.",
    # Numbers
    f"Version {q.o}2.0.{q.c} is out.": f"Version {q.o}2.0{q.c}. is out.",
    f"In {q.o}2020,{q.c} things changed.": f"In {q.o}2020{q.c}, things changed.",
    f"Number {q.o}42;{q.c} the answer.": f"Number {q.o}42{q.c}; the answer.",
    # Hyphenated words
    f"Use {q.o}well-known.{q.c} for clarity.": f"Use {q.o}well-known{q.c}. for clarity.",
    f"The {q.o}state-of-the-art,{q.c} approach.": f"The {q.o}state-of-the-art{q.c}, approach.",
    f"Try {q.o}open-source;{q.c} it{t.apos}s free.": f"Try {q.o}open-source{q.c}; it{t.apos}s free.",
}

# An apostrophe inside the quoted word. Pipeline only: fixQuotes places
# apostrophes after this rule (placeApostrophes), so the rule never sees one.
# Given a placed apostrophe, as a unit test would, en-us inner quotes could
# not tell it from the closing quote (both ’).
FIX_QUOTED_WORD_PUNCTUATION_APOSTROPHE_SET = {
    # Contracted words
    f"Say {q.o}don{t.apos}t;{q.c} be firm.": f"Say {q.o}don{t.apos}t{q.c}; be firm.",
    # Combinations with numbers and contractions (e.g., 69'ers)
    f"The {q.o}69{t.apos}ers.{q.c} were famous.": f"The {q.o}69{t.apos}ers{q.c}. were famous.",
    f"Those {q.o}90{t.apos}s,{q.c} good times.": f"Those {q.o}90{t.apos}s{q.c}, good times.",
}

FIX_QUOTED_WORD_PUNCTUATION_PIPELINE_SET = {
    **FIX_QUOTED_WORD_PUNCTUATION_MODULE_SET,
    **FIX_QUOTED_WORD_PUNCTUATION_APOSTROPHE_SET,
}

FIX_QUOTED_WORD_PUNCTUATION_UNIT_SET = {
    # False positives - multiple words (should NOT be fixed in this function)
    f"She said {q.o}hello world.{q.c} and left.": f"She said {q.o}hello world.{q.c} and left.",
    f"I heard {q.o}good morning,{q.c} from her.": f"I heard {q.o}good morning,{q.c} from her.",
    # the same, with a non-breaking space
    f"I heard {q.o}good morning,{q.c} from her.": f"I heard {q.o}good morning,{q.c} from her.",
    f"The {q.o}quick brown fox;{q.c} jumps.": f"The {q.o}quick brown fox;{q.c} jumps.",
    f"The {q.o}quick brown fox{q.c}; jumps.": f"The {q.o}quick brown fox{q.c}; jumps.",
    f"Note {q.o}some important thing:{q.c} here.": f"Note {q.o}some important thing:{q.c} here.",
    # False positives - exclamation and question marks (should NOT be fixed)
    f"The {q.o}Wow!{q.c} was loud.": f"The {q.o}Wow!{q.c} was loud.",
    f"The {q.o}Wow{q.c}! was loud.": f"The {q.o}Wow{q.c}! was loud.",
    f"She asked {q.o}Why?{q.c} repeatedly.": f"She asked {q.o}Why?{q.c} repeatedly.",
    f"She asked {q.o}Why{q.c}? repeatedly.": f"She asked {q.o}Why{q.c}? repeatedly.",
    # False positives - regnal numbers
    f"Byl to Karel {q.o}IV.{q.c}, ktery": f"Byl to Karel {q.o}IV.{q.c}, ktery",
    # the same, with a non-breaking space before the quote
    f"Byl to Karel {q.o}IV.{q.c}, ktery": f"Byl to Karel {q.o}IV.{q.c}, ktery",
    # False positives - already correct
    f"The {q.o}word{q.c}. is correct.": f"The {q.o}word{q.c}. is correct.",
    f"He said {q.o}hello{q.c}, then left.": f"He said {q.o}hello{q.c}, then left.",
}

FIX_QUOTED_WORD_PUNCTUATION_VARIANTS = {
    "outer": {},
    "nested": {
        # A quoted word that fills the whole outer quote: the inner pass moves the
        # punctuation out of the inner pair, then the outer pass reads the inner
        # pair as one quoted word and moves it out of the outer pair too.
        #
        "overrides": {
            f"{q.o}word.{q.c}": f"{t.ooq}{t.oiq}word{t.ciq}{t.coq}.",
            f"{q.o}word,{q.c}": f"{t.ooq}{t.oiq}word{t.ciq}{t.coq},",
            f"{q.o}word;{q.c}": f"{t.ooq}{t.oiq}word{t.ciq}{t.coq};",
            f"{q.o}word:{q.c}": f"{t.ooq}{t.oiq}word{t.ciq}{t.coq}:",
        },
    },
    "typed_single": {},
}

FIX_QUOTED_WORD_PUNCTUATION_MODULE_VARIANTS = {
    **FIX_QUOTED_WORD_PUNCTUATION_VARIANTS,
    "typed_swapped": swapped_from(FIX_QUOTED_WORD_PUNCTUATION_VARIANTS["nested"]),
}


def _word_punctuation_set(pair_name):
    return lambda locale_name: transform_test_set(
        expand_pair_variants(
            {**FIX_QUOTED_WORD_PUNCTUATION_UNIT_SET, **FIX_QUOTED_WORD_PUNCTUATION_MODULE_SET}, {pair_name: {}}
        ),
        locale_name,
    )


# Fix punctuation placement for single-word quoted content (outer pair)
@parametrize_locales(_word_punctuation_set("outer"))
def test_fix_punctuation_placement_for_single_word_quoted_content_outer_pair(locale_name, text, expected):
    assert fix_quoted_word_punctuation(text, outer_pair(locale_name)) == expected


# Fix punctuation placement for single-word quoted content (inner pair)
@parametrize_locales(_word_punctuation_set("inner"))
def test_fix_punctuation_placement_for_single_word_quoted_content_inner_pair(locale_name, text, expected):
    assert fix_quoted_word_punctuation(text, inner_pair(locale_name)) == expected


@parametrize_locales(
    lambda locale_name: transform_test_set(
        expand_pair_variants(FIX_QUOTED_WORD_PUNCTUATION_PIPELINE_SET, FIX_QUOTED_WORD_PUNCTUATION_MODULE_VARIANTS),
        locale_name,
    )
)
def test_fix_punctuation_placement_for_single_word_quoted_content_in_the_pipeline_module(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


#

# Related source: https://cmosshoptalk.com/2020/10/20/commas-and-periods-with-quotation-marks/
#
# Fix the punctuation around a quoted sentence or fragment accordingly:
# - move periods `.`, commas `,`, ellipses `…`, exclamation `!` and question marks `?` inside the quoted part
# - move colons `:` and semicolons `;` outside the quoted part
#
# Nested inside the outer quote, a quoted part that ends the outer quote keeps
# its terminal punctuation outside: “It can be a ‘quoted fragment’.”
#
# Each group says how its cases nest: `frame` places them mid-sentence in the
# outer quote, otherwise they end it.


# Frame a case inside the outer quote, with text before and after it
def inside_outer(before, after):
    return (f"{t.ooq}{before}", f"{after}{t.coq}")


FIX_QUOTED_SENTENCE_PUNCTUATION_GROUPS = {
    "fragment_at_the_end_of_sentence": {
        "cases": {
            f"It can be a {q.o}quoted fragment{q.c}.": f"It can be a {q.o}quoted fragment.{q.c}",
            f"It can be a {q.o}quoted fragment{q.c},": f"It can be a {q.o}quoted fragment,{q.c}",
            f"It can be a {q.o}quoted fragment{q.c}!": f"It can be a {q.o}quoted fragment!{q.c}",
            f"It can be a {q.o}quoted fragment{q.c}?": f"It can be a {q.o}quoted fragment?{q.c}",
            f"It can be a {q.o}quoted fragment{q.c}…": f"It can be a {q.o}quoted fragment…{q.c}",
            # nbsp
            f"It can be {q.o}a banana{q.c}.": f"It can be {q.o}a banana.{q.c}",
        },
        "nested": {"frame": inside_outer("", " fill")},
    },
    "quoted_sentence": {
        "cases": {
            f"{q.o}Fully quoted sentence{q.c}.": f"{q.o}Fully quoted sentence.{q.c}",
            f"{q.o}Fully quoted sentence{q.c},": f"{q.o}Fully quoted sentence,{q.c}",
            f"{q.o}Fully quoted sentence{q.c}!": f"{q.o}Fully quoted sentence!{q.c}",
            f"{q.o}Fully quoted sentence{q.c}?": f"{q.o}Fully quoted sentence?{q.c}",
            f"{q.o}Fully quoted sentence{q.c}…": f"{q.o}Fully quoted sentence…{q.c}",
        },
        "nested": {"frame": inside_outer("fill ", " fill")},
    },
    "less_common_boundaries": {
        "cases": {
            f"{q.o}(Fully) quoted sentence{q.c}.": f"{q.o}(Fully) quoted sentence.{q.c}",
            f"{q.o}Fully quoted (sentence){q.c}.": f"{q.o}Fully quoted (sentence).{q.c}",
        },
        "nested": {
            # ending the outer quote, the period stays outside the inner pair
            "overrides": {
                f"{q.o}(Fully) quoted sentence{q.c}.": f"{t.ooq}{t.oiq}(Fully) quoted sentence{t.ciq}.{t.coq}",
                f"{q.o}Fully quoted (sentence){q.c}.": f"{t.ooq}{t.oiq}Fully quoted (sentence){t.ciq}.{t.coq}",
            },
        },
    },
    "consecutive_quotes": {
        # false positive
        "cases": {
            f"{q.o}word{q.c} {q.o}word{q.c},": f"{q.o}word{q.c} {q.o}word{q.c},",
        },
        "nested": {"frame": inside_outer("fill ", " fill.")},
    },
    "colon_and_semicolon": {
        # placed outside the quotes
        "cases": {
            f"{q.o}quoted fragment:{q.c} sentence continues": f"{q.o}quoted fragment{q.c}: sentence continues",
            f"{q.o}quoted fragment;{q.c} sentence continues": f"{q.o}quoted fragment{q.c}; sentence continues",
            f"{q.o}(quoted) fragment:{q.c} sentence continues": f"{q.o}(quoted) fragment{q.c}: sentence continues",
            f"{q.o}quoted (fragment);{q.c} sentence continues": f"{q.o}quoted (fragment){q.c}; sentence continues",
        },
    },
    "correct_placement": {
        "cases": {
            f"It can be a {q.o}quoted fragment.{q.c}": f"It can be a {q.o}quoted fragment.{q.c}",
            f"It can be a {q.o}quoted fragment,{q.c}": f"It can be a {q.o}quoted fragment,{q.c}",
            f"It can be a {q.o}quoted fragment!{q.c}": f"It can be a {q.o}quoted fragment!{q.c}",
            f"It can be a {q.o}quoted fragment?{q.c}": f"It can be a {q.o}quoted fragment?{q.c}",
            f"It can be a {q.o}quoted fragment…{q.c}": f"It can be a {q.o}quoted fragment…{q.c}",
        },
        "nested": {
            # ending the outer quote, terminal punctuation moves outside the inner pair; a comma stays
            "overrides": {
                f"It can be a {q.o}quoted fragment.{q.c}": f"{t.ooq}It can be a {t.oiq}quoted fragment{t.ciq}.{t.coq}",
                f"It can be a {q.o}quoted fragment!{q.c}": f"{t.ooq}It can be a {t.oiq}quoted fragment{t.ciq}!{t.coq}",
                f"It can be a {q.o}quoted fragment?{q.c}": f"{t.ooq}It can be a {t.oiq}quoted fragment{t.ciq}?{t.coq}",
                f"It can be a {q.o}quoted fragment…{q.c}": f"{t.ooq}It can be a {t.oiq}quoted fragment{t.ciq}…{t.coq}",
            },
        },
    },
}

# Unit tests only: what fixQuotedSentencePunctuation leaves to fixQuotedWordPunctuation or skips
FIX_QUOTED_SENTENCE_PUNCTUATION_UNIT_GROUP = {
    "cases": {
        # Exception. skip fixing name with regnal number
        f"It was {q.o}Charles IV{q.c},": f"It was {q.o}Charles IV{q.c},",
        f"It was {q.o}Charles IV{q.c},": f"It was {q.o}Charles IV{q.c},",
        # False positives - single word (should NOT be fixed in this function)
        f"Look for {q.o}word.{q.c} In the text.": f"Look for {q.o}word.{q.c} In the text.",
        f"{q.o}word.{q.c}": f"{q.o}word.{q.c}",
    },
    "nested": {
        # ending the outer quote, the period moves outside the inner pair, even for a single word
        "overrides": {
            f"{q.o}word.{q.c}": f"{t.ooq}{t.oiq}word{t.ciq}.{t.coq}",
        },
    },
}

# Punctuation after the later of two quotes is placed by that quote alone: a
# single word keeps it outside, whatever comes before
LATER_QUOTE_PUNCTUATION_SET = {
    'Is it "yes", or "no".': f"Is it {t.ooq}yes{t.coq}, or {t.ooq}no{t.coq}.",
    "Is it 'yes', or 'no'.": f"Is it {t.ooq}yes{t.coq}, or {t.ooq}no{t.coq}.",
    'Is it "yes", or "no", then?': f"Is it {t.ooq}yes{t.coq}, or {t.ooq}no{t.coq}, then?",
    'Is it "2", or "3".': f"Is it {t.ooq}2{t.coq}, or {t.ooq}3{t.coq}.",
    "Is it '2', or '3'.": f"Is it {t.ooq}2{t.coq}, or {t.ooq}3{t.coq}.",
    'Is it "yes", or "3".': f"Is it {t.ooq}yes{t.coq}, or {t.ooq}3{t.coq}.",
    'Is it "big dog", or "cat".': f"Is it {t.ooq}big dog,{t.coq} or {t.ooq}cat{t.coq}.",
    '"Been there". Then "left".': f"{t.ooq}Been there.{t.coq} Then {t.ooq}left{t.coq}.",
    'Is it "yes" or\nonly "no".': f"Is it {t.ooq}yes{t.coq} or\nonly {t.ooq}no{t.coq}.",
}

# Nested only: no counterpart at the top level
FIX_QUOTED_SENTENCE_PUNCTUATION_NESTED_SET = {
    # terminal punctuation moves outside when the quoted fragment ends the outer quote
    f"{t.ooq}Sentence {t.oiq}quoted fragment.{t.ciq}{t.coq}": f"{t.ooq}Sentence {t.oiq}quoted fragment{t.ciq}.{t.coq}",
    f"{t.ooq}Sentence {t.oiq}quoted fragment!{t.ciq}{t.coq}": f"{t.ooq}Sentence {t.oiq}quoted fragment{t.ciq}!{t.coq}",
    # a fragment's own !, ? or … stays inside, the sentence's period outside
    f"{t.ooq}It can be a {t.oiq}quoted fragment!{t.ciq}.{t.coq}": f"{t.ooq}It can be a {t.oiq}quoted fragment!{t.ciq}.{t.coq}",
    f"{t.ooq}It can be a {t.oiq}quoted fragment?{t.ciq}.{t.coq}": f"{t.ooq}It can be a {t.oiq}quoted fragment?{t.ciq}.{t.coq}",
    f"{t.ooq}It can be a {t.oiq}quoted fragment…{t.ciq}.{t.coq}": f"{t.ooq}It can be a {t.oiq}quoted fragment…{t.ciq}.{t.coq}",
    # nbsp
    f"{t.ooq}It can be {t.oiq}a banana{t.ciq}, right.{t.coq}": f"{t.ooq}It can be {t.oiq}a banana,{t.ciq} right.{t.coq}",
}

# An apostrophe before punctuation, after an inner pair: the punctuation stays
# after the apostrophe. In en-us the apostrophe and the closing inner quote
# are both ’, so the inner pair's rule must not see a placed apostrophe.
APOSTROPHE_AFTER_INNER_PAIR_SET = {
    "\"She read 'Hamlet' at the Joneses'. Then she left.\"": f"{t.ooq}She read {t.oiq}Hamlet{t.ciq} at the Joneses{t.apos}. Then she left.{t.coq}",
    "\"She read 'Hamlet' at the Joneses', then left.\"": f"{t.ooq}She read {t.oiq}Hamlet{t.ciq} at the Joneses{t.apos}, then left.{t.coq}",
    "\"She read 'Hamlet' at the Joneses'! Then she left.\"": f"{t.ooq}She read {t.oiq}Hamlet{t.ciq} at the Joneses{t.apos}! Then she left.{t.coq}",
}

# Both kinds typed: the outer pair's rule, with an inner pair inside
FIX_QUOTED_SENTENCE_PUNCTUATION_COMBINATION_SET = {
    f"{t.ooq}Sentence {t.oiq}quoted fragment{t.ciq}{t.coq}.": f"{t.ooq}Sentence {t.oiq}quoted fragment{t.ciq}.{t.coq}",
}

SENTENCE_GROUPS = list(FIX_QUOTED_SENTENCE_PUNCTUATION_GROUPS.values())

FIX_QUOTED_SENTENCE_PUNCTUATION_MODULE_SET = {
    **expand_groups(
        [{**group, "typed_swapped": swapped_from(group.get("nested"))} for group in SENTENCE_GROUPS],
        ["outer", "nested", "typed_single", "typed_swapped"],
    ),
    **FIX_QUOTED_SENTENCE_PUNCTUATION_NESTED_SET,
    **FIX_QUOTED_SENTENCE_PUNCTUATION_COMBINATION_SET,
    **APOSTROPHE_AFTER_INNER_PAIR_SET,
}


# Fix punctuation placement for quoted sentence or fragment (outer pair)
@parametrize_locales(
    lambda locale_name: transform_test_set(
        {
            **expand_groups([*SENTENCE_GROUPS, FIX_QUOTED_SENTENCE_PUNCTUATION_UNIT_GROUP], ["outer"]),
            **FIX_QUOTED_SENTENCE_PUNCTUATION_COMBINATION_SET,
        },
        locale_name,
    )
)
def test_fix_punctuation_placement_for_quoted_sentence_or_fragment_outer_pair_unit(locale_name, text, expected):
    assert fix_quoted_sentence_punctuation(text, outer_pair(locale_name)) == expected


# Fix punctuation placement for quoted sentence or fragment (inner pair, nested)
@parametrize_locales(
    lambda locale_name: transform_test_set(
        {
            **expand_groups([*SENTENCE_GROUPS, FIX_QUOTED_SENTENCE_PUNCTUATION_UNIT_GROUP], ["nested"]),
            **FIX_QUOTED_SENTENCE_PUNCTUATION_NESTED_SET,
        },
        locale_name,
    )
)
def test_fix_punctuation_placement_for_quoted_sentence_or_fragment_inner_pair_nested_unit(locale_name, text, expected):
    assert (
        fix_quoted_sentence_punctuation(text, inner_pair(locale_name), Locale(locale_name).closing_outer_quote)
        == expected
    )


@parametrize_locales(lambda locale_name: transform_test_set(FIX_QUOTED_SENTENCE_PUNCTUATION_MODULE_SET, locale_name))
def test_fix_punctuation_placement_for_quoted_sentence_or_fragment_in_the_pipeline_module(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


#

# Unit tests only; the pipeline runs these for every kind, see the pipeline cases below
FIX_DIRECT_SPEECH_INTRO_SET = {
    # Problem Type 1: Using hyphen, en dash, or em dash instead of proper introduction
    # Hyphen with spaces
    f"She said - {t.ooq}Hello{t.coq} - and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said - {t.ooq}Hello{t.coq} and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said -{t.ooq}Hello{t.coq} - and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said-{t.ooq}Hello{t.coq} - and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    # En dash with spaces
    f"She said – {t.ooq}Hello{t.coq} – and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said – {t.ooq}Hello{t.coq} and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said –{t.ooq}Hello{t.coq} – and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said–{t.ooq}Hello{t.coq} – and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    # Em dash with spaces
    f"She said — {t.ooq}Hello{t.coq} — and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said — {t.ooq}Hello{t.coq} and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said —{t.ooq}Hello{t.coq} — and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said—{t.ooq}Hello{t.coq} — and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    # Problem Type 2: Combination of proper and wrong direct speech introduction
    # Colon/comma + hyphen
    f"She said: - {t.ooq}Hello{t.coq} - and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said: -{t.ooq}Hello{t.coq} - and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said:- {t.ooq}Hello{t.coq} - and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said:-{t.ooq}Hello{t.coq} - and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said{t.direct_speech_intro} - {t.ooq}Hello{t.coq} - and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    # Colon/comma + en dash
    f"She said: – {t.ooq}Hello{t.coq} – and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said: –{t.ooq}Hello{t.coq} – and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said:– {t.ooq}Hello{t.coq} – and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said:–{t.ooq}Hello{t.coq} – and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    # Colon/comma + em dash
    f"She said: — {t.ooq}Hello{t.coq} — and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said: —{t.ooq}Hello{t.coq} — and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said:— {t.ooq}Hello{t.coq} — and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said:—{t.ooq}Hello{t.coq} — and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    # Problem Type 3: Extra spaces between introduction and quote
    f"She said:{t.ooq}Hello{t.coq} and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said,{t.ooq}Hello{t.coq} and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said:  {t.ooq}Hello{t.coq} and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said:   {t.ooq}Hello{t.coq} and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said:    {t.ooq}Hello{t.coq} and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said:     {t.ooq}Hello{t.coq} and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said,     {t.ooq}Hello{t.coq} and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    # Combination: wrong intro + extra spaces
    f"She said: -  {t.ooq}Hello{t.coq} - and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said: –   {t.ooq}Hello{t.coq} – and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said: —    {t.ooq}Hello{t.coq} — and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    # Multiple spaces around dashes
    f"She said  -  {t.ooq}Hello{t.coq}  -  and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said  –  {t.ooq}Hello{t.coq}  –  and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    f"She said  —  {t.ooq}Hello{t.coq}  —  and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
    # Edge cases: No ending sentence (quote at end)
    f"She said - {t.ooq}Hello{t.coq}": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq}",
    f"She said – {t.ooq}Hello{t.coq}": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq}",
    f"She said — {t.ooq}Hello{t.coq}": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq}",
    # // Varied content between quotes: punctuation, numbers, special chars, etc.
    f"She said - {t.ooq}Hello, world!{t.coq} - and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello, world!{t.coq} and left.",
    f"She said - {t.ooq}Hello! How are you?{t.coq} - and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello! How are you?{t.coq} and left.",
    # [`She said – ${t.ooq}It${t.apos}s 12″ × 12″.${t.coq} – and left.`]: `She said${t.directSpeechIntro} ${t.ooq}It${t.apos}s 12″ × 12″.${t.coq} and left.`,
    f"She said — {t.ooq}Numbers: 123, 456.78…{t.coq} — and left.": f"She said{t.direct_speech_intro} {t.ooq}Numbers: 123, 456.78…{t.coq} and left.",
    f"She said — {t.ooq}URL: http://example.com/path{t.coq} — and left.": f"She said{t.direct_speech_intro} {t.ooq}URL: http://example.com/path{t.coq} and left.",
    f"She said - {t.ooq}Email: test@example.com{t.coq} - and left.": f"She said{t.direct_speech_intro} {t.ooq}Email: test@example.com{t.coq} and left.",
    f"She said – {t.ooq}Quote with: colon, semicolon; comma, dot.{t.coq} – and left.": f"She said{t.direct_speech_intro} {t.ooq}Quote with: colon, semicolon; comma, dot.{t.coq} and left.",
    f"She said — {t.ooq}A very long sentence with many words and punctuation marks, including commas, periods, and other symbols!{t.coq} — and left.": f"She said{t.direct_speech_intro} {t.ooq}A very long sentence with many words and punctuation marks, including commas, periods, and other symbols!{t.coq} and left.",
    # Edge cases: Paragraph starts with a quote introduced with a dash
    f"- {t.ooq}Hello{t.coq} - she said.": f"{t.ooq}Hello{t.coq} she said.",
    f"-{t.ooq}Hello{t.coq} - she said.": f"{t.ooq}Hello{t.coq} she said.",
    f" - {t.ooq}Hello{t.coq} - she said.": f"{t.ooq}Hello{t.coq} she said.",
    f"-   {t.ooq}Hello{t.coq} - she said.": f"{t.ooq}Hello{t.coq} she said.",
    f"– {t.ooq}Hello{t.coq} – she said.": f"{t.ooq}Hello{t.coq} she said.",
    f"— {t.ooq}Hello{t.coq} — she said.": f"{t.ooq}Hello{t.coq} she said.",
    # Edge cases: The following quoted sentence is introduced with a dash
    f"ends. - {t.ooq}Hello{t.coq} - she said.": f"ends. {t.ooq}Hello{t.coq} she said.",
    f"ends. -{t.ooq}Hello{t.coq} - she said.": f"ends. {t.ooq}Hello{t.coq} she said.",
    f"ends.  - {t.ooq}Hello{t.coq} - she said.": f"ends. {t.ooq}Hello{t.coq} she said.",
    f"ends. -   {t.ooq}Hello{t.coq} - she said.": f"ends. {t.ooq}Hello{t.coq} she said.",
    f"ends. – {t.ooq}Hello{t.coq} – she said.": f"ends. {t.ooq}Hello{t.coq} she said.",
    f"ends. — {t.ooq}Hello{t.coq} — she said.": f"ends. {t.ooq}Hello{t.coq} she said.",
    f"ends? - {t.ooq}Hello{t.coq} - she said.": f"ends? {t.ooq}Hello{t.coq} she said.",
    f"ends? -{t.ooq}Hello{t.coq} - she said.": f"ends? {t.ooq}Hello{t.coq} she said.",
    f"ends?  - {t.ooq}Hello{t.coq} - she said.": f"ends? {t.ooq}Hello{t.coq} she said.",
    f"ends? -   {t.ooq}Hello{t.coq} - she said.": f"ends? {t.ooq}Hello{t.coq} she said.",
    f"ends? – {t.ooq}Hello{t.coq} – she said.": f"ends? {t.ooq}Hello{t.coq} she said.",
    f"ends? — {t.ooq}Hello{t.coq} — she said.": f"ends? {t.ooq}Hello{t.coq} she said.",
    f"ends! - {t.ooq}Hello{t.coq} - she said.": f"ends! {t.ooq}Hello{t.coq} she said.",
    f"ends! -{t.ooq}Hello{t.coq} - she said.": f"ends! {t.ooq}Hello{t.coq} she said.",
    f"ends!  - {t.ooq}Hello{t.coq} - she said.": f"ends! {t.ooq}Hello{t.coq} she said.",
    f"ends! -   {t.ooq}Hello{t.coq} - she said.": f"ends! {t.ooq}Hello{t.coq} she said.",
    f"ends! – {t.ooq}Hello{t.coq} – she said.": f"ends! {t.ooq}Hello{t.coq} she said.",
    f"ends! — {t.ooq}Hello{t.coq} — she said.": f"ends! {t.ooq}Hello{t.coq} she said.",
    f"ends… - {t.ooq}Hello{t.coq} - she said.": f"ends… {t.ooq}Hello{t.coq} she said.",
    f"ends… -{t.ooq}Hello{t.coq} - she said.": f"ends… {t.ooq}Hello{t.coq} she said.",
    f"ends…  - {t.ooq}Hello{t.coq} - she said.": f"ends… {t.ooq}Hello{t.coq} she said.",
    f"ends… -   {t.ooq}Hello{t.coq} - she said.": f"ends… {t.ooq}Hello{t.coq} she said.",
    f"ends… – {t.ooq}Hello{t.coq} – she said.": f"ends… {t.ooq}Hello{t.coq} she said.",
    f"ends… — {t.ooq}Hello{t.coq} — she said.": f"ends… {t.ooq}Hello{t.coq} she said.",
    # Problem Type 4: the dash before a quote at the start of a paragraph is
    # removed on any line, as at the start of the text (see Edge cases above)
    f"Intro\n- {t.ooq}Hello{t.coq} - she said.": f"Intro\n{t.ooq}Hello{t.coq} she said.",
    f"Intro\r\n– {t.ooq}Hello{t.coq} – she said.": f"Intro\r\n{t.ooq}Hello{t.coq} she said.",
    # False positives: Already correct (should not change)
    f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.": f"She said{t.direct_speech_intro} {t.ooq}Hello{t.coq} and left.",
}


# Fix direct speech introduction
@parametrize_locales(lambda locale_name: transform_double_quote_set(FIX_DIRECT_SPEECH_INTRO_SET, locale_name))
def test_fix_direct_speech_introduction_unit(locale_name, text, expected):
    assert fix_direct_speech_intro(text, Locale(locale_name)) == expected


#

# Fix direct speech introduction
#
# Direct speech is a top-level quote, so these run for the outer pair and for
# both kinds typed with plain marks, not nested. The unit tests for
# fixDirectSpeechIntro are above.

FIX_DIRECT_SPEECH_INTRO_CASES = {
    # Problem Type 1: Using hyphen, en dash, or em dash instead of proper introduction
    # Hyphen with spaces
    f"She said - {q.o}Hello{q.c} - and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said - {q.o}Hello{q.c} and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said -{q.o}Hello{q.c} - and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said-{q.o}Hello{q.c} - and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    # En dash with spaces
    f"She said – {q.o}Hello{q.c} – and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said – {q.o}Hello{q.c} and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said –{q.o}Hello{q.c} – and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said–{q.o}Hello{q.c} – and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    # Em dash with spaces
    f"She said — {q.o}Hello{q.c} — and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said — {q.o}Hello{q.c} and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said —{q.o}Hello{q.c} — and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said—{q.o}Hello{q.c} — and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    # Problem Type 2: Combination of proper and wrong direct speech introduction
    # Colon/comma + hyphen
    f"She said: - {q.o}Hello{q.c} - and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said: -{q.o}Hello{q.c} - and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said:- {q.o}Hello{q.c} - and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said:-{q.o}Hello{q.c} - and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said{t.direct_speech_intro} - {q.o}Hello{q.c} - and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    # Colon/comma + en dash
    f"She said: – {q.o}Hello{q.c} – and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said: –{q.o}Hello{q.c} – and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said:– {q.o}Hello{q.c} – and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said:–{q.o}Hello{q.c} – and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    # Colon/comma + em dash
    f"She said: — {q.o}Hello{q.c} — and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said: —{q.o}Hello{q.c} — and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said:— {q.o}Hello{q.c} — and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said:—{q.o}Hello{q.c} — and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    # Problem Type 3: Extra spaces between introduction and quote
    f"She said:{q.o}Hello{q.c} and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said,{q.o}Hello{q.c} and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said:  {q.o}Hello{q.c} and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said:   {q.o}Hello{q.c} and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said:    {q.o}Hello{q.c} and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said:     {q.o}Hello{q.c} and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said,     {q.o}Hello{q.c} and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    # Combination: wrong intro + extra spaces
    f"She said: -  {q.o}Hello{q.c} - and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said: –   {q.o}Hello{q.c} – and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said: —    {q.o}Hello{q.c} — and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    # Multiple spaces around dashes
    f"She said  -  {q.o}Hello{q.c}  -  and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said  –  {q.o}Hello{q.c}  –  and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    f"She said  —  {q.o}Hello{q.c}  —  and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
    # Edge cases: No ending sentence (quote at end)
    f"She said - {q.o}Hello{q.c}": f"She said{t.direct_speech_intro} {q.o}Hello{q.c}",
    f"She said – {q.o}Hello{q.c}": f"She said{t.direct_speech_intro} {q.o}Hello{q.c}",
    f"She said — {q.o}Hello{q.c}": f"She said{t.direct_speech_intro} {q.o}Hello{q.c}",
    # // Varied content between quotes: punctuation, numbers, special chars, etc.
    f"She said - {q.o}Hello, world!{q.c} - and left.": f"She said{t.direct_speech_intro} {q.o}Hello, world!{q.c} and left.",
    f"She said - {q.o}Hello! How are you?{q.c} - and left.": f"She said{t.direct_speech_intro} {q.o}Hello! How are you?{q.c} and left.",
    # [`She said – ${q.o}It${t.apos}s 12″ × 12″.${q.c} – and left.`]: `She said${t.directSpeechIntro} ${q.o}It${t.apos}s 12″ × 12″.${q.c} and left.`,
    f"She said — {q.o}Numbers: 123, 456.78…{q.c} — and left.": f"She said{t.direct_speech_intro} {q.o}Numbers: 123, 456.78…{q.c} and left.",
    f"She said — {q.o}URL: http://example.com/path{q.c} — and left.": f"She said{t.direct_speech_intro} {q.o}URL: http://example.com/path{q.c} and left.",
    f"She said - {q.o}Email: test@example.com{q.c} - and left.": f"She said{t.direct_speech_intro} {q.o}Email: test@example.com{q.c} and left.",
    f"She said – {q.o}Quote with: colon, semicolon; comma, dot.{q.c} – and left.": f"She said{t.direct_speech_intro} {q.o}Quote with: colon, semicolon; comma, dot.{q.c} and left.",
    f"She said — {q.o}A very long sentence with many words and punctuation marks, including commas, periods, and other symbols!{q.c} — and left.": f"She said{t.direct_speech_intro} {q.o}A very long sentence with many words and punctuation marks, including commas, periods, and other symbols!{q.c} and left.",
    # Edge cases: Paragraph starts with a quote introduced with a dash
    f"- {q.o}Hello{q.c} - she said.": f"{q.o}Hello{q.c} she said.",
    f"-{q.o}Hello{q.c} - she said.": f"{q.o}Hello{q.c} she said.",
    f" - {q.o}Hello{q.c} - she said.": f"{q.o}Hello{q.c} she said.",
    f"-   {q.o}Hello{q.c} - she said.": f"{q.o}Hello{q.c} she said.",
    f"– {q.o}Hello{q.c} – she said.": f"{q.o}Hello{q.c} she said.",
    f"— {q.o}Hello{q.c} — she said.": f"{q.o}Hello{q.c} she said.",
    # on a later line too: a line is a paragraph
    f"Intro\n- {q.o}Hello{q.c} - she said.": f"Intro\n{q.o}Hello{q.c} she said.",
    f"Intro\n— {q.o}Hello{q.c} — she said.": f"Intro\n{q.o}Hello{q.c} she said.",
    # Edge cases: The following quoted sentence is introduced with a dash
    f"ends. - {q.o}Hello{q.c} - she said.": f"ends. {q.o}Hello{q.c} she said.",
    f"ends. -{q.o}Hello{q.c} - she said.": f"ends. {q.o}Hello{q.c} she said.",
    f"ends.  - {q.o}Hello{q.c} - she said.": f"ends. {q.o}Hello{q.c} she said.",
    f"ends. -   {q.o}Hello{q.c} - she said.": f"ends. {q.o}Hello{q.c} she said.",
    f"ends. – {q.o}Hello{q.c} – she said.": f"ends. {q.o}Hello{q.c} she said.",
    f"ends. — {q.o}Hello{q.c} — she said.": f"ends. {q.o}Hello{q.c} she said.",
    f"ends? - {q.o}Hello{q.c} - she said.": f"ends? {q.o}Hello{q.c} she said.",
    f"ends? -{q.o}Hello{q.c} - she said.": f"ends? {q.o}Hello{q.c} she said.",
    f"ends?  - {q.o}Hello{q.c} - she said.": f"ends? {q.o}Hello{q.c} she said.",
    f"ends? -   {q.o}Hello{q.c} - she said.": f"ends? {q.o}Hello{q.c} she said.",
    f"ends? – {q.o}Hello{q.c} – she said.": f"ends? {q.o}Hello{q.c} she said.",
    f"ends? — {q.o}Hello{q.c} — she said.": f"ends? {q.o}Hello{q.c} she said.",
    f"ends! - {q.o}Hello{q.c} - she said.": f"ends! {q.o}Hello{q.c} she said.",
    f"ends! -{q.o}Hello{q.c} - she said.": f"ends! {q.o}Hello{q.c} she said.",
    f"ends!  - {q.o}Hello{q.c} - she said.": f"ends! {q.o}Hello{q.c} she said.",
    f"ends! -   {q.o}Hello{q.c} - she said.": f"ends! {q.o}Hello{q.c} she said.",
    f"ends! – {q.o}Hello{q.c} – she said.": f"ends! {q.o}Hello{q.c} she said.",
    f"ends! — {q.o}Hello{q.c} — she said.": f"ends! {q.o}Hello{q.c} she said.",
    f"ends… - {q.o}Hello{q.c} - she said.": f"ends… {q.o}Hello{q.c} she said.",
    f"ends… -{q.o}Hello{q.c} - she said.": f"ends… {q.o}Hello{q.c} she said.",
    f"ends…  - {q.o}Hello{q.c} - she said.": f"ends… {q.o}Hello{q.c} she said.",
    f"ends… -   {q.o}Hello{q.c} - she said.": f"ends… {q.o}Hello{q.c} she said.",
    f"ends… – {q.o}Hello{q.c} – she said.": f"ends… {q.o}Hello{q.c} she said.",
    f"ends… — {q.o}Hello{q.c} — she said.": f"ends… {q.o}Hello{q.c} she said.",
    # False positives: Already correct (should not change)
    f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.": f"She said{t.direct_speech_intro} {q.o}Hello{q.c} and left.",
}

FIX_DIRECT_SPEECH_INTRO_VARIANTS = {
    "outer": {},
    "typed_double": {},
    "typed_single": {},
}

FIX_DIRECT_SPEECH_INTRO_MODULE_SET = expand_pair_variants(
    FIX_DIRECT_SPEECH_INTRO_CASES, FIX_DIRECT_SPEECH_INTRO_VARIANTS
)


@parametrize_locales(lambda locale_name: transform_test_set(FIX_DIRECT_SPEECH_INTRO_MODULE_SET, locale_name))
def test_fix_direct_speech_introduction_in_the_pipeline_module(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


#

REMOVE_EXTRA_SPACES_AROUND_DOUBLE_PRIMES_SET = {
    "12′ 45 ″": "12′ 45″",
    "3° 5′ 30 ″": "3° 5′ 30″",
    "3° 5′ 30 ″ and": "3° 5′ 30″ and",
}

# The quote cases run in the pipeline for every kind, see Spacing around quotes below
REMOVE_EXTRA_SPACES_AROUND_QUOTES_SET = {
    f"{t.ooq} extra space at the beginning{t.coq}": f"{t.ooq}extra space at the beginning{t.coq}",
    f"{t.ooq}extra space at the end {t.coq}": f"{t.ooq}extra space at the end{t.coq}",
    f"{t.ooq}Sentence and… {t.coq}": f"{t.ooq}Sentence and…{t.coq}",
    **REMOVE_EXTRA_SPACES_AROUND_DOUBLE_PRIMES_SET,
}


# Remove extra spaces around quotes and primes
@parametrize_locales(lambda locale_name: transform_double_quote_set(REMOVE_EXTRA_SPACES_AROUND_QUOTES_SET, locale_name))
def test_remove_extra_spaces_around_quotes_and_primes_unit(locale_name, text, expected):
    assert remove_extra_spaces_around_quotes(text, Locale(locale_name)) == expected


@parametrize_locales(
    lambda locale_name: transform_double_quote_set(REMOVE_EXTRA_SPACES_AROUND_DOUBLE_PRIMES_SET, locale_name)
)
def test_remove_extra_spaces_around_quotes_and_primes_module(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


# Unit tests only; the pipeline runs these for every kind, see Spacing around quotes below
ADD_SPACE_BEFORE_OPENING_OUTER_QUOTE_SET = {
    f"It’s a very {t.ooq}nice{t.coq} saying.": f"It’s a very {t.ooq}nice{t.coq} saying.",
    f"It’s a{t.ooq}nice{t.coq} saying.": f"It’s a {t.ooq}nice{t.coq} saying.",  # add nbsp;
    f"An unquoted sentence.{t.ooq}And a quoted one.{t.coq}": f"An unquoted sentence. {t.ooq}And a quoted one.{t.coq}",
}


# Add a missing space before a left double quote
@parametrize_locales(
    lambda locale_name: transform_double_quote_set(ADD_SPACE_BEFORE_OPENING_OUTER_QUOTE_SET, locale_name)
)
def test_add_a_missing_space_before_a_left_double_quote_unit(locale_name, text, expected):
    assert add_space_before_opening_outer_quote(text, Locale(locale_name)) == expected


# Unit tests only; the pipeline runs these for every kind, see Spacing around quotes below
ADD_SPACE_AFTER_CLOSING_OUTER_QUOTE_SET = {
    f"It’s a {t.ooq}nice{t.coq}saying.": f"It’s a {t.ooq}nice{t.coq} saying.",
    f"{t.ooq}A quoted sentence.{t.coq}And an unquoted one.": f"{t.ooq}A quoted sentence.{t.coq} And an unquoted one.",
    f"{t.ooq}A quoted sentence!{t.coq}And an unquoted one.": f"{t.ooq}A quoted sentence!{t.coq} And an unquoted one.",
}


# Add a missing space after a right double quote
@parametrize_locales(
    lambda locale_name: transform_double_quote_set(ADD_SPACE_AFTER_CLOSING_OUTER_QUOTE_SET, locale_name)
)
def test_add_a_missing_space_after_a_right_double_quote_unit(locale_name, text, expected):
    assert add_space_after_closing_outer_quote(text, Locale(locale_name)) == expected


#

# Spacing around quotes
#
# Remove extra spaces inside the pair, add a missing space before the opening
# and after the closing mark. Top-level variants only. The unit tests, and the
# double prime cases, are above.

QUOTE_SPACING_CASES = {
    # extra spaces inside the pair
    f"{q.o} extra space at the beginning{q.c}": f"{q.o}extra space at the beginning{q.c}",
    f"{q.o}extra space at the end {q.c}": f"{q.o}extra space at the end{q.c}",
    f"{q.o}Sentence and… {q.c}": f"{q.o}Sentence and…{q.c}",
    # a missing space before the opening mark
    f"It’s a very {q.o}nice{q.c} saying.": f"It’s a very {q.o}nice{q.c} saying.",
    f"It’s a{q.o}nice{q.c} saying.": f"It’s a {q.o}nice{q.c} saying.",
    f"An unquoted sentence.{q.o}And a quoted one.{q.c}": f"An unquoted sentence. {q.o}And a quoted one.{q.c}",
    # a missing space after the closing mark
    f"It’s a {q.o}nice{q.c}saying.": f"It’s a {q.o}nice{q.c} saying.",
    f"{q.o}A quoted sentence.{q.c}And an unquoted one.": f"{q.o}A quoted sentence.{q.c} And an unquoted one.",
    f"{q.o}A quoted sentence!{q.c}And an unquoted one.": f"{q.o}A quoted sentence!{q.c} And an unquoted one.",
}

QUOTE_SPACING_VARIANTS = {
    "outer": {},
    "typed_double": {},
    "typed_single": {
        "overrides": {
            # Won't fix: a glued closing mark (e's) looks exactly like an in-word
            # apostrophe (don't, cat's, O'Neill), see addSpaceBeforeGluedSingleQuote
            #
            f"It’s a {q.o}nice{q.c}saying.": None,
        },
    },
}

QUOTE_SPACING_MODULE_SET = expand_pair_variants(QUOTE_SPACING_CASES, QUOTE_SPACING_VARIANTS)


@parametrize_locales(lambda locale_name: transform_test_set(QUOTE_SPACING_MODULE_SET, locale_name))
def test_fix_spacing_around_quotes_in_the_pipeline_module(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


#

# Unit tests only; the pipeline cases follow below
REMOVE_PUNCTUATION_BEFORE_QUOTES_UNIT_SET = {
    # extra comma after terminal punctuation,
    # as it it happens in direct speech
    f"{t.ooq}Hey!,{t.coq} she said": f"{t.ooq}Hey!{t.coq} she said",
    f"{t.ooq}Hey?,{t.coq} she said": f"{t.ooq}Hey?{t.coq} she said",
    f"{t.ooq}Hey.,{t.coq} she said": f"{t.ooq}Hey.{t.coq} she said",
    f"{t.ooq}Hey:,{t.coq} she said": f"{t.ooq}Hey:{t.coq} she said",
    f"{t.ooq}Hey;,{t.coq} she said": f"{t.ooq}Hey;{t.coq} she said",
    f"{t.ooq}Hey,,{t.coq} she said": f"{t.ooq}Hey,{t.coq} she said",
    f"{t.ooq}Hey!:{t.coq} she said": f"{t.ooq}Hey!{t.coq} she said",
    f"{t.ooq}Hey?:{t.coq} she said": f"{t.ooq}Hey?{t.coq} she said",
    f"{t.ooq}Hey.:{t.coq} she said": f"{t.ooq}Hey.{t.coq} she said",
    f"{t.ooq}Hey::{t.coq} she said": f"{t.ooq}Hey:{t.coq} she said",
    f"{t.ooq}Hey;:{t.coq} she said": f"{t.ooq}Hey;{t.coq} she said",
    f"{t.ooq}Hey,:{t.coq} she said": f"{t.ooq}Hey,{t.coq} she said",
    f"{t.ooq}Hey!;{t.coq} she said": f"{t.ooq}Hey!{t.coq} she said",
    f"{t.ooq}Hey?;{t.coq} she said": f"{t.ooq}Hey?{t.coq} she said",
    f"{t.ooq}Hey.;{t.coq} she said": f"{t.ooq}Hey.{t.coq} she said",
    f"{t.ooq}Hey:;{t.coq} she said": f"{t.ooq}Hey:{t.coq} she said",
    f"{t.ooq}Hey;;{t.coq} she said": f"{t.ooq}Hey;{t.coq} she said",
    f"{t.ooq}Hey,;{t.coq} she said": f"{t.ooq}Hey,{t.coq} she said",
    # false positive
    f"{t.ooq}Hey!!{t.coq} she said": f"{t.ooq}Hey!!{t.coq} she said",
    f"{t.ooq}Hey?!{t.coq} she said": f"{t.ooq}Hey?!{t.coq} she said",
    f"{t.ooq}Hey.!{t.coq} she said": f"{t.ooq}Hey.!{t.coq} she said",
    f"{t.ooq}Hey:!{t.coq} she said": f"{t.ooq}Hey:!{t.coq} she said",
    f"{t.ooq}Hey;!{t.coq} she said": f"{t.ooq}Hey;!{t.coq} she said",
    f"{t.ooq}Hey,!{t.coq} she said": f"{t.ooq}Hey,!{t.coq} she said",
    f"{t.ooq}Hey!?{t.coq} she said": f"{t.ooq}Hey!?{t.coq} she said",
    f"{t.ooq}Hey??{t.coq} she said": f"{t.ooq}Hey??{t.coq} she said",
    f"{t.ooq}Hey.?{t.coq} she said": f"{t.ooq}Hey.?{t.coq} she said",
    f"{t.ooq}Hey:?{t.coq} she said": f"{t.ooq}Hey:?{t.coq} she said",
    f"{t.ooq}Hey;?{t.coq} she said": f"{t.ooq}Hey;?{t.coq} she said",
    f"{t.ooq}Hey,?{t.coq} she said": f"{t.ooq}Hey,?{t.coq} she said",
    f"{t.ooq}Hey!.{t.coq} she said": f"{t.ooq}Hey!.{t.coq} she said",
    f"{t.ooq}Hey?.{t.coq} she said": f"{t.ooq}Hey?.{t.coq} she said",
    f"{t.ooq}Hey:.{t.coq} she said": f"{t.ooq}Hey:.{t.coq} she said",
    f"{t.ooq}Hey;.{t.coq} she said": f"{t.ooq}Hey;.{t.coq} she said",
    f"{t.ooq}Hey,.{t.coq} she said": f"{t.ooq}Hey,.{t.coq} she said",
    # single quotes, typed or in locale glyphs
    "'Hey!,' she said": "'Hey!' she said",
    "'Hey,,' she said": "'Hey,' she said",
    f"{t.ooq}{t.oiq}Hey!,{t.ciq} she said{t.coq}": f"{t.ooq}{t.oiq}Hey!{t.ciq} she said{t.coq}",
}


# Remove an extra punctuation before a closing quote
@parametrize_locales(
    lambda locale_name: transform_double_quote_set(REMOVE_PUNCTUATION_BEFORE_QUOTES_UNIT_SET, locale_name)
)
def test_remove_an_extra_punctuation_before_a_closing_quote_unit(locale_name, text, expected):
    assert remove_extra_punctuation_before_quotes(text) == expected


# Unit tests only; the pipeline cases follow below
REMOVE_PUNCTUATION_AFTER_QUOTES_UNIT_SET = {
    f"{t.ooq}Hey!{t.coq}, she said": f"{t.ooq}Hey!{t.coq} she said",
    f"{t.ooq}Hey?{t.coq}, she said": f"{t.ooq}Hey?{t.coq} she said",
    f"{t.ooq}Hey.{t.coq}, she said": f"{t.ooq}Hey.{t.coq} she said",
    f"{t.ooq}Hey:{t.coq}, she said": f"{t.ooq}Hey:{t.coq} she said",
    f"{t.ooq}Hey;{t.coq}, she said": f"{t.ooq}Hey;{t.coq} she said",
    f"{t.ooq}Hey,{t.coq}, she said": f"{t.ooq}Hey,{t.coq} she said",
    f"{t.ooq}Hey!{t.coq}: she said": f"{t.ooq}Hey!{t.coq} she said",
    f"{t.ooq}Hey?{t.coq}: she said": f"{t.ooq}Hey?{t.coq} she said",
    f"{t.ooq}Hey.{t.coq}: she said": f"{t.ooq}Hey.{t.coq} she said",
    f"{t.ooq}Hey:{t.coq}: she said": f"{t.ooq}Hey:{t.coq} she said",
    f"{t.ooq}Hey;{t.coq}: she said": f"{t.ooq}Hey;{t.coq} she said",
    f"{t.ooq}Hey,{t.coq}: she said": f"{t.ooq}Hey,{t.coq} she said",
    f"{t.ooq}Hey!{t.coq}; she said": f"{t.ooq}Hey!{t.coq} she said",
    f"{t.ooq}Hey?{t.coq}; she said": f"{t.ooq}Hey?{t.coq} she said",
    f"{t.ooq}Hey.{t.coq}; she said": f"{t.ooq}Hey.{t.coq} she said",
    f"{t.ooq}Hey:{t.coq}; she said": f"{t.ooq}Hey:{t.coq} she said",
    f"{t.ooq}Hey;{t.coq}; she said": f"{t.ooq}Hey;{t.coq} she said",
    f"{t.ooq}Hey,{t.coq}; she said": f"{t.ooq}Hey,{t.coq} she said",
    f"{t.ooq}Hey!{t.coq}. she said": f"{t.ooq}Hey!{t.coq} she said",
    f"{t.ooq}Hey?{t.coq}. she said": f"{t.ooq}Hey?{t.coq} she said",
    f"{t.ooq}Hey.{t.coq}. she said": f"{t.ooq}Hey.{t.coq} she said",
    f"{t.ooq}Hey:{t.coq}. she said": f"{t.ooq}Hey:{t.coq} she said",
    f"{t.ooq}Hey;{t.coq}. she said": f"{t.ooq}Hey;{t.coq} she said",
    f"{t.ooq}Hey,{t.coq}. she said": f"{t.ooq}Hey,{t.coq} she said",
    f"{t.ooq}Hey!{t.coq}? she said": f"{t.ooq}Hey!{t.coq} she said",
    f"{t.ooq}Hey?{t.coq}? she said": f"{t.ooq}Hey?{t.coq} she said",
    f"{t.ooq}Hey.{t.coq}? she said": f"{t.ooq}Hey.{t.coq} she said",
    f"{t.ooq}Hey:{t.coq}? she said": f"{t.ooq}Hey:{t.coq} she said",
    f"{t.ooq}Hey;{t.coq}? she said": f"{t.ooq}Hey;{t.coq} she said",
    f"{t.ooq}Hey,{t.coq}? she said": f"{t.ooq}Hey,{t.coq} she said",
    f"{t.ooq}Hey!{t.coq}! she said": f"{t.ooq}Hey!{t.coq} she said",
    f"{t.ooq}Hey?{t.coq}! she said": f"{t.ooq}Hey?{t.coq} she said",
    f"{t.ooq}Hey.{t.coq}! she said": f"{t.ooq}Hey.{t.coq} she said",
    f"{t.ooq}Hey:{t.coq}! she said": f"{t.ooq}Hey:{t.coq} she said",
    f"{t.ooq}Hey;{t.coq}! she said": f"{t.ooq}Hey;{t.coq} she said",
    f"{t.ooq}Hey,{t.coq}! she said": f"{t.ooq}Hey,{t.coq} she said",
    # single quotes, typed or in locale glyphs
    "'Hey!', she said": "'Hey!' she said",
    "'Hey.'. she said": "'Hey.' she said",
    f"{t.ooq}She said {t.oiq}Hey!{t.ciq}, and left.{t.coq}": f"{t.ooq}She said {t.oiq}Hey!{t.ciq} and left.{t.coq}",
    # a fragment's own ! or ? stays when the punctuation after it ends the outer quote
    f"{t.ooq}It can be a {t.oiq}quoted fragment!{t.ciq}.{t.coq}": f"{t.ooq}It can be a {t.oiq}quoted fragment!{t.ciq}.{t.coq}",
    f"{t.ooq}It can be a {t.oiq}quoted fragment?{t.ciq}.{t.coq}": f"{t.ooq}It can be a {t.oiq}quoted fragment?{t.ciq}.{t.coq}",
    "\"She said 'Stop!'.\"": "\"She said 'Stop!'.\"",
    "'He said \"Stop!\".'": "'He said \"Stop!\".'",
    # but a doubled period goes
    "\"She said 'Stop.'.\"": "\"She said 'Stop.'\"",
    # false positive
    f"Byl to {t.ooq}Karel IV.{t.coq}, ktery": f"Byl to {t.ooq}Karel IV.{t.coq}, ktery",
}


# Remove extra punctuation after a closing quote
@parametrize_locales(
    lambda locale_name: transform_double_quote_set(REMOVE_PUNCTUATION_AFTER_QUOTES_UNIT_SET, locale_name)
)
def test_remove_extra_punctuation_after_a_closing_quote_unit(locale_name, text, expected):
    assert remove_extra_punctuation_after_quotes(text) == expected


#

# Remove extra punctuation at a quote
#
# Punctuation doubled at the closing mark, as it happens in direct speech:
# “Hey!,” she said → “Hey!” she said; “Hey!”, she said → “Hey!” she said.
# A period, colon, semicolon or comma left after that moves out of the quoted
# word (see fixQuotedWordPunctuation above): “Hey.,” → “Hey”.
# The unit tests are above.

EXTRA_PUNCTUATION_GROUPS = {
    "before_the_closing_mark": {
        "cases": {
            f"{q.o}Hey!,{q.c} she said": f"{q.o}Hey!{q.c} she said",
            f"{q.o}Hey?,{q.c} she said": f"{q.o}Hey?{q.c} she said",
            f"{q.o}Hey.,{q.c} she said": f"{q.o}Hey{q.c}. she said",
            f"{q.o}Hey:,{q.c} she said": f"{q.o}Hey{q.c}: she said",
            f"{q.o}Hey;,{q.c} she said": f"{q.o}Hey{q.c}; she said",
            f"{q.o}Hey,,{q.c} she said": f"{q.o}Hey{q.c}, she said",
            f"{q.o}Hey!:{q.c} she said": f"{q.o}Hey!{q.c} she said",
            f"{q.o}Hey?:{q.c} she said": f"{q.o}Hey?{q.c} she said",
            f"{q.o}Hey.:{q.c} she said": f"{q.o}Hey{q.c}. she said",
            f"{q.o}Hey::{q.c} she said": f"{q.o}Hey{q.c}: she said",
            f"{q.o}Hey;:{q.c} she said": f"{q.o}Hey{q.c}; she said",
            f"{q.o}Hey,:{q.c} she said": f"{q.o}Hey{q.c}, she said",
            f"{q.o}Hey!;{q.c} she said": f"{q.o}Hey!{q.c} she said",
            f"{q.o}Hey?;{q.c} she said": f"{q.o}Hey?{q.c} she said",
            f"{q.o}Hey.;{q.c} she said": f"{q.o}Hey{q.c}. she said",
            f"{q.o}Hey:;{q.c} she said": f"{q.o}Hey{q.c}: she said",
            f"{q.o}Hey;;{q.c} she said": f"{q.o}Hey{q.c}; she said",
            f"{q.o}Hey,;{q.c} she said": f"{q.o}Hey{q.c}, she said",
        },
    },
    "after_the_closing_mark": {
        "cases": {
            f"{q.o}Hey!{q.c}, she said": f"{q.o}Hey!{q.c} she said",
            f"{q.o}Hey?{q.c}, she said": f"{q.o}Hey?{q.c} she said",
            f"{q.o}Hey.{q.c}, she said": f"{q.o}Hey{q.c}. she said",
            f"{q.o}Hey:{q.c}, she said": f"{q.o}Hey{q.c}: she said",
            f"{q.o}Hey;{q.c}, she said": f"{q.o}Hey{q.c}; she said",
            f"{q.o}Hey,{q.c}, she said": f"{q.o}Hey{q.c}, she said",
            f"{q.o}Hey!{q.c}: she said": f"{q.o}Hey!{q.c} she said",
            f"{q.o}Hey?{q.c}: she said": f"{q.o}Hey?{q.c} she said",
            f"{q.o}Hey.{q.c}: she said": f"{q.o}Hey{q.c}. she said",
            f"{q.o}Hey:{q.c}: she said": f"{q.o}Hey{q.c}: she said",
            f"{q.o}Hey;{q.c}: she said": f"{q.o}Hey{q.c}; she said",
            f"{q.o}Hey,{q.c}: she said": f"{q.o}Hey{q.c}, she said",
            f"{q.o}Hey!{q.c}; she said": f"{q.o}Hey!{q.c} she said",
            f"{q.o}Hey?{q.c}; she said": f"{q.o}Hey?{q.c} she said",
            f"{q.o}Hey.{q.c}; she said": f"{q.o}Hey{q.c}. she said",
            f"{q.o}Hey:{q.c}; she said": f"{q.o}Hey{q.c}: she said",
            f"{q.o}Hey;{q.c}; she said": f"{q.o}Hey{q.c}; she said",
            f"{q.o}Hey,{q.c}; she said": f"{q.o}Hey{q.c}, she said",
            f"{q.o}Hey!{q.c}. she said": f"{q.o}Hey!{q.c} she said",
            f"{q.o}Hey?{q.c}. she said": f"{q.o}Hey?{q.c} she said",
            f"{q.o}Hey.{q.c}. she said": f"{q.o}Hey{q.c}. she said",
            f"{q.o}Hey:{q.c}. she said": f"{q.o}Hey{q.c}: she said",
            f"{q.o}Hey;{q.c}. she said": f"{q.o}Hey{q.c}; she said",
            f"{q.o}Hey,{q.c}. she said": f"{q.o}Hey{q.c}, she said",
            f"{q.o}Hey!{q.c}? she said": f"{q.o}Hey!{q.c} she said",
            f"{q.o}Hey?{q.c}? she said": f"{q.o}Hey?{q.c} she said",
            f"{q.o}Hey.{q.c}? she said": f"{q.o}Hey{q.c}. she said",
            f"{q.o}Hey:{q.c}? she said": f"{q.o}Hey{q.c}: she said",
            f"{q.o}Hey;{q.c}? she said": f"{q.o}Hey{q.c}; she said",
            f"{q.o}Hey,{q.c}? she said": f"{q.o}Hey{q.c}, she said",
            f"{q.o}Hey!{q.c}! she said": f"{q.o}Hey!{q.c} she said",
            f"{q.o}Hey?{q.c}! she said": f"{q.o}Hey?{q.c} she said",
            f"{q.o}Hey.{q.c}! she said": f"{q.o}Hey{q.c}. she said",
            f"{q.o}Hey:{q.c}! she said": f"{q.o}Hey{q.c}: she said",
            f"{q.o}Hey;{q.c}! she said": f"{q.o}Hey{q.c}; she said",
            f"{q.o}Hey,{q.c}! she said": f"{q.o}Hey{q.c}, she said",
        },
    },
    # false positives: nothing to remove
    "false_positives": {
        "cases": {
            f"{q.o}Hey!!{q.c} she said": f"{q.o}Hey!!{q.c} she said",
            f"{q.o}Hey?!{q.c} she said": f"{q.o}Hey?!{q.c} she said",
            f"{q.o}Hey.!{q.c} she said": f"{q.o}Hey.!{q.c} she said",
            f"{q.o}Hey:!{q.c} she said": f"{q.o}Hey:!{q.c} she said",
            f"{q.o}Hey;!{q.c} she said": f"{q.o}Hey;!{q.c} she said",
            f"{q.o}Hey,!{q.c} she said": f"{q.o}Hey,!{q.c} she said",
            f"{q.o}Hey!?{q.c} she said": f"{q.o}Hey!?{q.c} she said",
            f"{q.o}Hey??{q.c} she said": f"{q.o}Hey??{q.c} she said",
            f"{q.o}Hey.?{q.c} she said": f"{q.o}Hey.?{q.c} she said",
            f"{q.o}Hey:?{q.c} she said": f"{q.o}Hey:?{q.c} she said",
            f"{q.o}Hey;?{q.c} she said": f"{q.o}Hey;?{q.c} she said",
            f"{q.o}Hey,?{q.c} she said": f"{q.o}Hey,?{q.c} she said",
            f"{q.o}Hey!.{q.c} she said": f"{q.o}Hey!.{q.c} she said",
            f"{q.o}Hey?.{q.c} she said": f"{q.o}Hey?.{q.c} she said",
            f"{q.o}Hey:.{q.c} she said": f"{q.o}Hey:.{q.c} she said",
            f"{q.o}Hey;.{q.c} she said": f"{q.o}Hey;.{q.c} she said",
            f"{q.o}Hey,.{q.c} she said": f"{q.o}Hey,.{q.c} she said",
            f"Byl to {q.o}Karel IV.{q.c}, ktery": f"Byl to {q.o}Karel IV.{q.c}, ktery",
        },
    },
}

EXTRA_PUNCTUATION_MODULE_SET = expand_groups(
    list(EXTRA_PUNCTUATION_GROUPS.values()),
    [
        "outer",
        "typed_double",
        "typed_single",
        "nested",
        "nested_typed",
    ],
)

# Punctuation after a closing mark that ends the outer quote: a fragment's own
# ! or ? stays, with the sentence's period after it; a doubled period goes.
# At the top level, a period after ! or ? goes, for either kind.
EXTRA_PUNCTUATION_AT_THE_OUTER_CLOSE_SET = {
    "\"She said 'Stop!'.\"": f"{t.ooq}She said {t.oiq}Stop!{t.ciq}.{t.coq}",
    "\"She said 'Stop?'.\"": f"{t.ooq}She said {t.oiq}Stop?{t.ciq}.{t.coq}",
    "'He said \"Stop!\".'": f"{t.ooq}He said {t.oiq}Stop!{t.ciq}.{t.coq}",
    "\"She said 'Stop.'.\"": f"{t.ooq}She said {t.oiq}Stop{t.ciq}.{t.coq}",
    '"Hey!". She left.': f"{t.ooq}Hey!{t.coq} She left.",
    "'Hey!'. She left.": f"{t.ooq}Hey!{t.coq} She left.",
}

EXTRA_PUNCTUATION_PIPELINE_SET = {
    **EXTRA_PUNCTUATION_MODULE_SET,
    **EXTRA_PUNCTUATION_AT_THE_OUTER_CLOSE_SET,
}


@parametrize_locales(lambda locale_name: transform_test_set(EXTRA_PUNCTUATION_PIPELINE_SET, locale_name))
def test_remove_extra_punctuation_at_a_quote_in_the_pipeline_module(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


@parametrize_locales(lambda locale_name: transform_test_set(LATER_QUOTE_PUNCTUATION_SET, locale_name))
def test_place_punctuation_after_the_later_of_two_quotes_in_the_pipeline_module(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


# Module cases, in t.* tokens, for the integration and idempotency suites
SURROUNDINGS_SET = {
    **REMOVE_EXTRA_SPACES_AROUND_DOUBLE_PRIMES_SET,
    **expand_pair_variants(FIX_QUOTED_WORD_PUNCTUATION_PIPELINE_SET, FIX_QUOTED_WORD_PUNCTUATION_MODULE_VARIANTS),
    **FIX_QUOTED_SENTENCE_PUNCTUATION_MODULE_SET,
    **FIX_DIRECT_SPEECH_INTRO_MODULE_SET,
    **QUOTE_SPACING_MODULE_SET,
    **EXTRA_PUNCTUATION_PIPELINE_SET,
    **LATER_QUOTE_PUNCTUATION_SET,
}
