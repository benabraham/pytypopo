r"""
Mark shapes: which way a quote mark faces, read from the characters right before and after it.

Port of src/modules/punctuation/quotes/shapes.js from typopo.

Context
Several rules ask whether a mark looks like an opening or a closing quote, at different stages and with
different information:
- before pairing, as a guess: identify_contracted_ends and add_space_before_glued_single_quote (looks_opening,
  looks_closing), find_quoted_numbers (looks_opening), identify_double_primes (opening_before, OPENING_AFTER)
- inside pairing, only to break ties: pair_marks (engine_looks_opening, engine_looks_closing)
- after pairing, to sort the leftovers: pair_misread_primes, identify_unpaired_opening_double_quote and
  identify_unpaired_closing_double_quote
They all read a mark with the character groups below, so they agree on it. A rule that needs a different
reading has its own helper, with the reason: engine_looks_opening, single_opens_beside_prime,
double_opens_by_text and double_closes_by_text.
"""

import regex as re

from pytypopo.const import (
    CLOSING_BRACKETS,
    ELLIPSIS,
    EM_DASH,
    EN_DASH,
    HYPHEN,
    OPENING_BRACKETS,
    SENTENCE_PUNCTUATION,
)

_QUOTE_MARKS = '"„“”«»‹›'

# Regex class bodies, to compose into larger expressions.

# A mark opens after whitespace, an opening bracket, another quote mark or a dash, and at the start of the
# text. A line break is whitespace, so every paragraph start counts as a start.
_OPENS_AFTER = f"\\s{OPENING_BRACKETS}{_QUOTE_MARKS}{EN_DASH}{EM_DASH}"
# A hyphen or a comma glued to the word before. A mark after one opens only before a letter or a digit: a
# missing space, or the second half of a typed ,, mark. Before anything else the comma ends the quoted text, so
# the mark closes:
# Ona 'ano,' řekla -> Ona „ano“, řekla (cs)
_GLUED_OPENS_AFTER = f"\\{HYPHEN},"
# A letter or a digit. A mark between two of them is in-word (don't, O'Neill): it neither opens nor closes.
WORD_CHAR = "\\p{L}0-9"
# What a quoted text ends with before its closing double mark. Not a digit: after a number a double mark is
# more likely inches than a closing quote, see identify_double_primes.
ENDS_QUOTED_TEXT = f"\\p{{L}}{SENTENCE_PUNCTUATION}{ELLIPSIS}"

# A quote opens on its content: a word, a number, a sign, a bracket or an ellipsis. Before whitespace, sentence
# punctuation or a closing bracket a mark does not open, even after a dash:
# Řekl 'slovo –'. Pak -> Řekl „slovo –“. Pak (cs)
_NOT_STARTS_QUOTED_TEXT = f"\\s{SENTENCE_PUNCTUATION}{CLOSING_BRACKETS}"


def opening_before(mark_pattern):
    """
    looks_opening as a regex, the part before a mark matched by mark_pattern. Does not consume the mark.

    opening_before(mark_pattern) + mark_pattern + OPENING_AFTER
    """
    return f"(?:^|[{_OPENS_AFTER}]|[{_GLUED_OPENS_AFTER}](?=(?:{mark_pattern})[{WORD_CHAR}]))"


# looks_opening as a regex, the part after a mark. Does not consume the mark.
OPENING_AFTER = f"(?=[^{_NOT_STARTS_QUOTED_TEXT}])"

_SINGLE_OPENS_RESCUE = f"\\p{{L}}{ELLIPSIS}{OPENING_BRACKETS}"

_OPENS_AFTER_RE = re.compile(f"[{_OPENS_AFTER}]")
_GLUED_OPENS_AFTER_RE = re.compile(f"[{_GLUED_OPENS_AFTER}]")
_QUOTE_MARK_RE = re.compile(f"[{_QUOTE_MARKS}]")
_WORD_CHAR_RE = re.compile(f"[{WORD_CHAR}]")
_ENDS_QUOTED_TEXT_RE = re.compile(f"[{ENDS_QUOTED_TEXT}]")
_SINGLE_OPENS_RESCUE_RE = re.compile(f"[{_SINGLE_OPENS_RESCUE}]")
_SPACE_RE = re.compile(r"\s")
_NOT_STARTS_QUOTED_TEXT_RE = re.compile(f"[{_NOT_STARTS_QUOTED_TEXT}]")


# Predicates on the characters right before and after a mark. Either is "" or None at an edge of the text.
def is_word_char(char):
    return bool(char) and bool(_WORD_CHAR_RE.search(char))


def _is_non_space(char):
    return bool(char) and not _SPACE_RE.search(char)


def _can_open_between(before, after):
    return (
        not before
        or bool(_OPENS_AFTER_RE.search(before))
        or (bool(_GLUED_OPENS_AFTER_RE.search(before)) and is_word_char(after))
    )


def _starts_quoted_text(char):
    return bool(char) and not _NOT_STARTS_QUOTED_TEXT_RE.search(char)


def looks_opening(before, after):
    """
    A mark can be neither: in-word (don't) or alone between spaces. One that could read both ways, such as
    after a quote mark and before a bracket, opens.
    """
    return _starts_quoted_text(after) and _can_open_between(before, after)


def looks_closing(before, after):
    return not looks_opening(before, after) and _is_non_space(before) and not is_word_char(after)


def engine_looks_opening(before, after):
    """
    Opening as pair_marks reads it: a mark right after another quote mark does not open. The two readings
    differ only on doubled marks typed by mistake, where both go wrong:
    Pak""ahoj" -> Pak „“ ahoj“ (cs)
    """
    return not _QUOTE_MARK_RE.search(before or "") and looks_opening(before, after)


def engine_looks_closing(before, after):
    """Closing as pair_marks reads it, see engine_looks_opening."""
    return not engine_looks_opening(before, after) and _is_non_space(before) and not is_word_char(after)


def single_opens_beside_prime(before, after):
    """
    Whether a leftover single mark opens a pair with a misread prime, for pair_misread_primes. Not before a
    digit: there the mark is a contracted year, and the prime after the next number stays feet:
    In '89, he was 6' tall -> In ’89, he was 6′ tall
    """
    return bool(after) and bool(_SINGLE_OPENS_RESCUE_RE.search(after)) and _can_open_between(before, after)


def double_opens_by_text(after):
    """
    A leftover double mark read by the text next to it, as identify_unpaired_opening_double_quote and
    identify_unpaired_closing_double_quote read it. It opens before a letter or a digit wherever it stands,
    and closes after ENDS_QUOTED_TEXT. A stray double mark becomes a quote only when the text says so:
    Řekl "ahoj -> Řekl „ahoj (cs)
    ahoj" řekl -> ahoj“ řekl (cs)
    """
    return is_word_char(after)


def double_closes_by_text(before):
    """A leftover double mark closes after ENDS_QUOTED_TEXT, see double_opens_by_text."""
    return bool(before) and bool(_ENDS_QUOTED_TEXT_RE.search(before))
