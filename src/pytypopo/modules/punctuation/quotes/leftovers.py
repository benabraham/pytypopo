r"""
Unpaired double marks: a double mark left outside every pair becomes a quote when the text beside it shows
which way it faces, and is removed when it stands alone between spaces. A leftover single mark becomes an
apostrophe instead, see identify_residual_apostrophes in apostrophes.py.

Port of src/modules/punctuation/quotes/leftovers.js from typopo.

Context
Runs in fix_quotes after identify_quote_pairs, which removes the stray double marks inside a pair. Every mark
that reaches this file sits outside every pair, so it takes the outer quotes.

The marks are read by text, as double_opens_by_text and double_closes_by_text in shapes.py read them.
pair_misread_primes in pairing.py relies on that: it pairs a leftover mark with a prime only where these rules
would have made it a quote anyway, so the two readings must agree.
"""

import regex as re

from pytypopo.const import DOUBLE_QUOTE_ADEPTS, SPACES
from pytypopo.markers import m
from pytypopo.modules.punctuation.quotes.shapes import ENDS_QUOTED_TEXT, WORD_CHAR


def identify_unpaired_opening_double_quote(string):
    """
    Identify an unpaired double mark before a letter or a digit as an opening quote.

    Example
    Řekl "ahoj a odešel. -> Řekl „ahoj a odešel. (cs)

    Context
    Runs before identify_unpaired_closing_double_quote, so a mark between two letters opens:
    slovo"slovo -> slovo „slovo (cs).

    Args:
        string: text with quote pairs identified

    Returns:
        with an unpaired opening mark as m.ooq_unpaired
    """
    return re.sub(
        f"({DOUBLE_QUOTE_ADEPTS})([{WORD_CHAR}])",
        rf"{m.ooq_unpaired}\g<2>",
        string,
    )


def identify_unpaired_closing_double_quote(string):
    """
    Identify an unpaired double mark after a letter, sentence punctuation or an ellipsis as a closing quote.

    Examples
    Řekl ahoj" a odešel. -> Řekl ahoj“ a odešel. (cs)
    Řekl ahoj." -> Řekl ahoj.“ (cs)

    Args:
        string: text with quote pairs identified

    Returns:
        with an unpaired closing mark as m.coq_unpaired
    """
    return re.sub(
        f"([{ENDS_QUOTED_TEXT}])({DOUBLE_QUOTE_ADEPTS})",
        rf"\g<1>{m.coq_unpaired}",
        string,
    )


def remove_unidentified_double_quote(string):
    """
    Remove a double mark that stands alone between spaces, with the space after it. It faces neither way, so it
    cannot be placed.

    Example
    Řekl " ahoj -> Řekl ahoj

    Assumptions and Limitations
    A mark that faces neither way and is not between spaces stays as typed: Řekl ahoj " -> Řekl ahoj "

    Args:
        string: text with unpaired double quotes identified

    Returns:
        with the lone marks removed
    """
    return re.sub(f"([{SPACES}])({DOUBLE_QUOTE_ADEPTS})([{SPACES}])", r"\g<1>", string)
