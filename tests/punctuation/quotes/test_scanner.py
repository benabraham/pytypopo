"""
Tests for quote scanning.

Port of tests/punctuation/quotes/scanner.test.js from typopo.

Unlike the other quote suites, these are structural rather than input -> output text: the scanner's job is to
produce a token list, and the things worth pinning are the tokenization quirks that the pairing pass and the old
regexes both depend on.
"""

from pytypopo.const import DOUBLE_QUOTE_ADEPTS
from pytypopo.modules.punctuation.quotes.scanner import (
    DOUBLE,
    QUOTE_ADEPTS,
    SINGLE,
    replace_quote_tokens,
    scan_quote_tokens,
)


def scan_double(string):
    return scan_quote_tokens(string, DOUBLE_QUOTE_ADEPTS)


def scan_both(string):
    return scan_quote_tokens(string, QUOTE_ADEPTS)


def raws_of(tokens):
    return [token["raw"] for token in tokens]


def kinds_of(tokens):
    return [token["kind"] for token in tokens]


class TestScanquotetokensFindingDoubleQuoteAdepts:
    """scanQuoteTokens: finding double quote adepts"""

    def test_finds_nothing_in_text_without_quotes(self):
        """finds nothing in text without quotes"""
        assert scan_double("plain text") == []

    def test_records_position_and_adjacent_characters(self):
        """records position and adjacent characters"""
        (token,) = scan_double('a"b')
        assert token == {
            "index": 1,
            "raw": '"',
            "end": 2,
            "kind": DOUBLE,
            "line": 0,
            "before": "a",
            "after": "b",
        }

    def test_reports_empty_context_at_the_string_edges(self):
        """reports empty context at the string edges"""
        (token,) = scan_double('"')
        assert token["before"] == ""
        assert token["after"] == ""

    def test_treats_a_run_of_repeated_adepts_as_one_token(self):
        """treats a run of repeated adepts as one token"""
        # base.doubleQuoteAdepts matches runs greedily, which is how ‘‘‘ or ,, are
        # read as a single dumb double quote rather than several single ones.
        assert raws_of(scan_double("‘‘‘quoted‘‘‘")) == ["‘‘‘", "‘‘‘"]
        assert raws_of(scan_double(",,quoted,,")) == [",,", ",,"]
        assert raws_of(scan_double("``quoted''")) == ["``", "''"]

    def test_treats_adjacent_straight_quotes_as_separate_tokens(self):
        """treats adjacent straight quotes as separate tokens"""
        # `"` is its own alternative in the pattern, not part of a run class.
        assert raws_of(scan_double('""')) == ['"', '"']

    def test_finds_mixed_adept_characters_in_document_order(self):
        """finds mixed adept characters in document order"""
        assert raws_of(scan_double('„one“ and "two" and «three»')) == [
            "„",
            "“",
            '"',
            '"',
            "«",
            "»",
        ]

    def test_tracks_which_line_each_token_starts_on(self):
        """tracks which line each token starts on"""
        tokens = scan_double('"a"\n"b"\n\n"c"')
        assert [token["line"] for token in tokens] == [0, 0, 1, 1, 3, 3]

    def test_counts_every_line_terminator(self):
        """counts every line terminator"""

        def line_of(separator):
            return [token["line"] for token in scan_double(f'"a"{separator}"b"')]

        assert line_of("\n") == [0, 0, 1, 1]
        assert line_of("\r") == [0, 0, 1, 1]
        assert line_of("\u2028") == [0, 0, 1, 1]
        assert line_of("\u2029") == [0, 0, 1, 1]

    def test_counts_crlf_as_a_single_line_break(self):
        """counts CRLF as a single line break"""
        assert [token["line"] for token in scan_double('"a"\r\n"b"')] == [0, 0, 1, 1]

    def test_reports_a_line_terminator_as_adjacent_context(self):
        """reports a line terminator as adjacent context"""
        closing = scan_double('"a"\n"b"')[1]
        assert closing["after"] == "\n"

    def test_requires_at_least_two_characters_to_read_a_run_as_one_adept(self):
        """requires at least two characters to read a run as one adept"""
        # `,{2,}` and friends: a single comma is not a double quote adept.
        assert raws_of(scan_double(",,,quoted,,")) == [",,,", ",,"]
        assert raws_of(scan_double("a, b")) == []


class TestScanquotetokensFindingBothKindsInOneStream:
    """scanQuoteTokens: finding both kinds in one stream"""

    def test_tells_a_double_adept_from_a_single_one(self):
        """tells a double adept from a single one"""
        tokens = scan_both("\"a 'b' c\"")
        assert raws_of(tokens) == ['"', "'", "'", '"']
        assert kinds_of(tokens) == [DOUBLE, SINGLE, SINGLE, DOUBLE]

    def test_reads_a_run_of_single_marks_as_one_double_adept(self):
        """reads a run of single marks as one double adept"""
        # The double alternatives come first in the combined pattern, so a run is
        # claimed by the run class before the single alternative can take the first
        # mark of it. This is what stops `''` being scanned as two single quotes.
        assert raws_of(scan_both("''double apostrophes as quotes''")) == ["''", "''"]
        assert kinds_of(scan_both("''quoted''")) == [DOUBLE, DOUBLE]
        assert raws_of(scan_both("``backtick quotes''")) == ["``", "''"]

    def test_reads_a_lone_mark_of_the_same_character_as_a_single_adept(self):
        """reads a lone mark of the same character as a single adept"""
        assert kinds_of(scan_both("'quoted'")) == [SINGLE, SINGLE]
        assert kinds_of(scan_both("a `tick` b")) == [SINGLE, SINGLE]

    def test_splits_a_run_that_ends_where_a_lone_mark_begins(self):
        """splits a run that ends where a lone mark begins"""
        # `The ''90s were great'` — a double run, then a single.
        assert raws_of(scan_both("The ''90s were great'")) == ["''", "'"]
        assert kinds_of(scan_both("The ''90s were great'")) == [DOUBLE, SINGLE]


class TestReplacequotetokensRewritingAScannedString:
    """replaceQuoteTokens: rewriting a scanned string"""

    def test_replaces_only_the_tokens_given_a_replacement(self):
        """replaces only the tokens given a replacement"""
        string = '"quoted"'
        tokens = scan_double(string)
        assert replace_quote_tokens(string, tokens, ["<", ">"]) == "<quoted>"

    def test_leaves_a_token_untouched_when_its_replacement_is_null(self):
        """leaves a token untouched when its replacement is null"""
        string = '"a" "b"'
        tokens = scan_double(string)
        assert replace_quote_tokens(string, tokens, ["<", ">", None, None]) == '<a> "b"'

    def test_is_a_no_op_when_nothing_is_replaced(self):
        """is a no-op when nothing is replaced"""
        string = 'a "b" c'
        tokens = scan_double(string)
        assert replace_quote_tokens(string, tokens, [None, None]) == string

    def test_handles_multi_character_tokens_shrinking_to_one_marker(self):
        """handles multi-character tokens shrinking to one marker"""
        string = ",,quoted,,"
        tokens = scan_double(string)
        assert replace_quote_tokens(string, tokens, ["<", ">"]) == "<quoted>"

    def test_skips_tokens_the_replacement_list_does_not_reach(self):
        """skips tokens the replacement list does not reach"""
        # A short replacements array leaves the trailing tokens as they were.
        string = '"a" "b"'
        tokens = scan_double(string)
        assert replace_quote_tokens(string, tokens, ["<", ">"]) == '<a> "b"'
