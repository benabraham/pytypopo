"""
Tests for mark shapes: which way a quote mark faces.

Port of tests/punctuation/quotes/shapes.test.js from typopo.
"""

import pytest
import regex as re

from pytypopo.modules.punctuation.quotes.shapes import (
    OPENING_AFTER,
    double_closes_by_text,
    double_opens_by_text,
    engine_looks_opening,
    looks_closing,
    looks_opening,
    opening_before,
    single_opens_beside_prime,
)

# [before, after, expected]: the characters right before and after a mark,
# "" at an edge of the text. O opening, C closing, - neither.
SHAPES = [
    # opens after a space, a line break, a bracket, a quote mark, a dash, or at the start
    ["", "a", "O"],
    [" ", "a", "O"],
    ["\n", "a", "O"],
    ["(", "a", "O"],
    ["„", "a", "O"],
    ["–", "a", "O"],
    ["—", "a", "O"],
    [" ", "5", "O"],
    [" ", "-", "O"],
    [" ", "(", "O"],
    [" ", "…", "O"],
    # a hyphen or a comma opens only before a letter or a digit
    ["-", "a", "O"],
    [",", "5", "O"],
    ["-", "(", "C"],
    [",", ")", "C"],
    # nothing opens before whitespace, sentence punctuation or a closing bracket
    [" ", "", "-"],
    [" ", " ", "-"],
    ["–", ".", "C"],
    ["(", ")", "C"],
    # closes after a non-space, before anything but a letter or a digit
    ["a", "", "C"],
    ["a", " ", "C"],
    ["5", ".", "C"],
    [".", ")", "C"],
    # in-word marks are neither
    ["a", "a", "-"],
    ["5", "a", "-"],
]


def shape(before, after):
    if looks_opening(before, after):
        return "O"
    return "C" if looks_closing(before, after) else "-"


class TestMarkShapes:
    """Mark shapes"""

    @pytest.mark.parametrize(("before", "after", "expected"), SHAPES)
    def test_shape_of_a_mark(self, before, after, expected):
        """before and after a mark: O opening, C closing, - neither"""
        assert shape(before, after) == expected

    def test_an_edge_of_the_text_reads_as_undefined_or_an_empty_string_alike(self):
        """an edge of the text reads as undefined or an empty string alike"""
        assert shape(None, "a") == shape("", "a")
        assert shape("a", None) == shape("a", "")

    def test_the_regex_form_of_opening_agrees_with_looksopening(self):
        """the regex form of opening agrees with looksOpening"""
        opening = re.compile(f"{opening_before(re.escape(chr(39)))}'{OPENING_AFTER}")
        for before, after, _ in SHAPES:
            matches = opening.search(f"{before}'{after}") is not None
            assert [before, after, matches] == [before, after, looks_opening(before, after)]


class TestMarkShapeExceptions:
    """Mark shape exceptions"""

    def test_the_engine_does_not_count_a_quote_mark_before_a_mark(self):
        """the engine does not count a quote mark before a mark"""
        assert looks_opening("„", "a")
        assert not engine_looks_opening("„", "a")
        assert engine_looks_opening(" ", "a")

    def test_a_single_mark_opens_beside_a_misread_prime_only_before_a_letter_an_ellipsis_or_a_bracket(self):
        """a single mark opens beside a misread prime only before a letter, an ellipsis or a bracket"""
        assert single_opens_beside_prime(" ", "a")
        assert single_opens_beside_prime(" ", "…")
        assert single_opens_beside_prime(" ", "(")
        assert single_opens_beside_prime("-", "a")
        assert not single_opens_beside_prime(" ", "8")
        assert not single_opens_beside_prime(" ", "-")

    def test_a_stray_double_mark_is_read_by_the_text_next_to_it(self):
        """a stray double mark is read by the text next to it"""
        assert double_opens_by_text("a")
        assert double_opens_by_text("5")
        assert not double_opens_by_text("(")
        assert double_closes_by_text("a")
        assert double_closes_by_text(".")
        assert not double_closes_by_text("5")
        assert not double_closes_by_text("")
