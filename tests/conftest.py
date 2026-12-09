"""
pytest configuration and shared fixtures for pytypopo tests.

Port of tests/test-utils.js from typopo.
"""

from types import SimpleNamespace

import pytest

from pytypopo.const import APOSTROPHE
from pytypopo.locale import Locale

# All supported locales
ALL_LOCALES = ["en-us", "de-de", "de-ch", "cs", "sk", "rue"]


@pytest.fixture(params=ALL_LOCALES)
def locale(request):
    """Fixture that parametrizes tests across all supported locales."""
    return request.param


# Space constants
NBSP = "\u00a0"  # Non-breaking space
SPACE = " "  # Regular space

# Locale-specific tokens for test data substitution
# These will be replaced with actual locale values at test time
# (quote characters use the `t` tokens below, see transform_test_set)
LOCALE_TOKENS = {
    "en-us": {
        "abbr_space": "",  # en-us: no space between abbreviated words
        "copyright_space": NBSP,  # en-us: nbsp after copyright symbols
    },
    "de-de": {
        "abbr_space": NBSP,  # de-de: nbsp between abbreviated words
        "copyright_space": NBSP,  # de-de: nbsp after copyright symbols
    },
    "de-ch": {
        "abbr_space": NBSP,  # de-ch: nbsp between abbreviated words
        "copyright_space": NBSP,  # de-ch: nbsp after copyright symbols
    },
    "cs": {
        "abbr_space": NBSP,  # cs: nbsp between abbreviated words
        "copyright_space": SPACE,  # cs: regular space after copyright symbols
    },
    "sk": {
        "abbr_space": NBSP,  # sk: nbsp between abbreviated words
        "copyright_space": NBSP,  # sk: nbsp after copyright symbols
    },
    "rue": {
        "abbr_space": NBSP,  # rue: nbsp between abbreviated words
        "copyright_space": NBSP,  # rue: nbsp after copyright symbols
    },
}


def transform_test_value(value, locale):
    """
    Replace locale-specific tokens in test values.

    Tokens like {double_open} are replaced with the actual
    quote characters for the given locale.
    """
    if not isinstance(value, str):
        return value

    tokens = LOCALE_TOKENS.get(locale, LOCALE_TOKENS["en-us"])
    result = value
    for token_name, token_value in tokens.items():
        result = result.replace(f"{{{token_name}}}", token_value)
    return result


def create_test_cases(test_data, locale=None):
    """
    Convert a test data dict to pytest parametrize format.

    Args:
        test_data: Dict of {input: expected_output}
        locale: Optional locale for token substitution

    Returns:
        List of (input, expected) tuples for parametrize
    """
    cases = []
    for input_text, expected in test_data.items():
        if locale:
            input_text = transform_test_value(input_text, locale)
            expected = transform_test_value(expected, locale)
        cases.append((input_text, expected))
    return cases


# -------------------------------------------------------------------
# Test tokens and test-set transforms for the quote tests
#
# Port of tests/test-utils.js from typopo. Cases are written once with
# locale-independent tokens (Unicode Private Use Area), and expanded for
# each locale by transform_test_set.
#
# U+E000 - U+E0FF: test tokens (this file)
# U+E100 - U+E1FF: processing markers (src/pytypopo/markers.py)
# -------------------------------------------------------------------
t = SimpleNamespace(
    # Quotes by nesting level: opening/closing outer, opening/closing inner
    ooq="\ue000",
    coq="\ue001",
    oiq="\ue002",
    ciq="\ue003",
    apos="\ue004",
    # Direct speech
    direct_speech_intro="\ue005",
    # Dashes
    space_before_dash="\ue010",
    dash="\ue011",
    space_after_dash="\ue012",
    # Abbreviations
    abbr_space="\ue030",
    # Ordinal dates
    ordinal_date_first_space="\ue040",
    ordinal_date_second_space="\ue041",
    roman_ordinal_indicator="\ue042",
    space_before_percent="\ue043",
)

# Placeholders for "the quote pair under test", in cases written once and
# expanded by expand_pair_variants into each kind and nesting position.
q = SimpleNamespace(o="\ue006", c="\ue007")

# How each variant renders q.o / q.c, in the input and in the expected output.
# `frame` wraps both sides of the case, e.g. inside an outer double quote pair.
PAIR_VARIANTS = {
    # the outer pair at the top level
    "outer": {"input": (t.ooq, t.coq), "expected": (t.ooq, t.coq)},
    # the inner pair, on its own; meant for pair-level unit tests
    "inner": {"input": (t.oiq, t.ciq), "expected": (t.oiq, t.ciq)},
    # the inner pair, nested one level inside the outer pair
    "nested": {"input": (t.oiq, t.ciq), "expected": (t.oiq, t.ciq), "frame": (t.ooq, t.coq)},
    # typed as plain marks at the top level; depth, not kind, picks the outer glyphs
    "typed_single": {"input": ("'", "'"), "expected": (t.ooq, t.coq)},
    "typed_double": {"input": ('"', '"'), "expected": (t.ooq, t.coq)},
    # typed as plain single marks, nested one level inside the outer pair
    "nested_typed": {"input": ("'", "'"), "expected": (t.oiq, t.ciq), "frame": (t.ooq, t.coq)},
    # kinds swapped: typed double marks nested inside typed single marks
    "typed_swapped": {
        "input": ('"', '"'),
        "expected": (t.oiq, t.ciq),
        "frame": {"input": ("'", "'"), "expected": (t.ooq, t.coq)},
    },
}


def expand_pair_variants(cases, variants):
    """
    Expand cases written with q.o / q.c into one or more pair variants.

    A case written once is run as several variants, e.g. as the outer pair, the inner pair, nested, or typed
    with plain marks. Where a variant legitimately gives a different answer, say so in `overrides` rather than
    in a second copy of the case.

    The result is in t.* tokens, ready for transform_test_set().

    Args:
        cases: input -> expected, written with q.o / q.c
        variants: {variant_name: {"frame": ..., "overrides": {case_key: expected | None}}}.
            `frame` replaces the variant's default frame, e.g. to nest a case mid-sentence in the outer quote;
            it may also be {"input": (before, after), "expected": (before, after)} when the frame itself is
            corrected; an override states that variant's exact expected output in t.* tokens, frame included,
            since a variant may move punctuation past its frame; None drops the case from that variant

    Returns:
        expanded test set
    """
    expanded = {}

    for name, options in variants.items():
        options = options or {}
        variant = PAIR_VARIANTS.get(name)
        if variant is None:
            raise ValueError(f"Unknown pair variant: {name}")

        overrides = options.get("overrides", {})
        for key in overrides:
            if key not in cases:
                raise ValueError(f"Override for an unknown case ({name}): {key}")

        frame = options.get("frame") or variant.get("frame") or ("", "")
        frames = frame if isinstance(frame, dict) else {"input": frame, "expected": frame}

        def render(text, pair, frame_pair):
            before, after = frame_pair
            return before + text.replace(q.o, pair[0]).replace(q.c, pair[1]) + after

        for key, value in cases.items():
            if key in overrides and overrides[key] is None:
                continue

            text = render(key, variant["input"], frames["input"])
            if text in expanded:
                raise ValueError(f"Two variants produce the same input: {text}")
            expanded[text] = (
                overrides[key] if key in overrides else render(value, variant["expected"], frames["expected"])
            )

    return expanded


def transform_test_set(test_set, locale_name, additional_sets=()):
    """
    Replace the test tokens (t.*) in a test set with the locale's characters.

    Args:
        test_set: input -> expected, in t.* tokens
        locale_name: locale identifier (e.g. "en-us", "cs", "sk")
        additional_sets: more test sets to merge in before the transformation

    Returns:
        test set with locale-specific replacements
    """
    locale = Locale(locale_name)
    merged = {**test_set}
    for additional in additional_sets:
        merged.update(additional)

    token_map = {
        t.ooq: locale.opening_outer_quote,
        t.coq: locale.closing_outer_quote,
        t.oiq: locale.opening_inner_quote,
        t.ciq: locale.closing_inner_quote,
        t.apos: APOSTROPHE,
        t.direct_speech_intro: locale.direct_speech_intro,
        t.space_before_dash: locale.dash_space_before,
        t.dash: locale.dash_char,
        t.space_after_dash: locale.dash_space_after,
        t.abbr_space: locale.space_after_abbreviation,
        t.ordinal_date_first_space: locale.ordinal_date_first_space,
        t.ordinal_date_second_space: locale.ordinal_date_second_space,
        t.roman_ordinal_indicator: locale.roman_ordinal_indicator,
        t.space_before_percent: locale.space_before_percent,
    }

    def replace_tokens(string):
        for token, value in token_map.items():
            string = string.replace(token, value)
        # escaped dots, after the token replacement
        return string.replace("\\.", ".")

    return {replace_tokens(key): replace_tokens(value) for key, value in merged.items()}


def parametrize_locales(build_test_set, locales=ALL_LOCALES):
    """
    Parametrize a test over (locale_name, text, expected), one case per entry of the test set of each locale.

    The test function takes locale_name, text and expected.

    Args:
        build_test_set: function of a locale name, returns the test set {input: expected} for that locale
        locales: locale names to run for
    """
    cases = [
        pytest.param(locale_name, text, expected, id=f"{locale_name}-{text[:30]!a}")
        for locale_name in locales
        for text, expected in build_test_set(locale_name).items()
    ]
    return pytest.mark.parametrize(("locale_name", "text", "expected"), cases)
