r"""
Identify quote pairs, single and double alike

Port of src/modules/punctuation/quotes/pairs.js from typopo.

Examples
"a 'quoted' word" -> „a ‚quoted‘ word“ (cs)
'a "quoted" word' -> „a ‚quoted‘ word“ (cs)

Context
Step [3] of fix_quotes. Apostrophes and primes are already markers: apostrophes are invisible to the scan,
primes are scanned so that a prime that was a quote can be taken back.

Algorithm
[1] Find quotes around a number, see find_quoted_numbers. They go to pair_quote_tokens as a known pair, so they
    nest like any other.
[2] Pair the rest, see pair_quote_tokens in pairing.py. Even depth takes the outer quote markers, odd depth the
    inner ones.
[3] Remove a double mark left unpaired inside a pair, a stray: 'He said "hello' and left -> „He said hello“
    and left (cs). With a space on both sides, one space goes with it, so no double space is left.
    Two commas are the exception: inside a pair, `,,` is a doubled comma rather than a low double quote, so it
    becomes one comma: 'Well,, I think so' -> „Well, I think so“ (cs).

Exceptions
A single mark left unpaired becomes an apostrophe in identify_residual_apostrophes. A double mark outside every
pair is left to identify_unpaired_opening_double_quote and identify_unpaired_closing_double_quote
(leftovers.py). A prime left unpaired stays a prime.
"""

import regex as re

from pytypopo.markers import m
from pytypopo.modules.punctuation.quotes.pairing import CLOSE, OPEN, pair_quote_tokens
from pytypopo.modules.punctuation.quotes.scanner import (
    DOUBLE,
    QUOTE_AND_PRIME_ADEPTS,
    replace_quote_tokens,
    scan_quote_tokens,
)
from pytypopo.modules.punctuation.quotes.shapes import looks_opening


def identify_quote_pairs(string):
    """
    Identify quote pairs, single and double alike

    Args:
        string: input text with apostrophe and prime markers

    Returns:
        output with identified quote pairs
    """
    tokens = scan_quote_tokens(string, QUOTE_AND_PRIME_ADEPTS)

    # [1]
    quoted_numbers = _find_quoted_numbers(string, tokens)

    # [2]
    roles = pair_quote_tokens(tokens, quoted_numbers)

    # Pairs never cross and never span a line, so a running count of open pairs tells whether a token sits
    # inside one.
    open_pairs = 0
    spans = list(tokens)
    replacements = []
    for i, result in enumerate(roles):
        role, depth = result["role"], result["depth"]
        if role == OPEN:
            open_pairs += 1
            replacements.append(m.ooq if depth % 2 == 0 else m.oiq)
            continue
        if role == CLOSE:
            open_pairs -= 1
            replacements.append(m.coq if depth % 2 == 0 else m.ciq)
            continue

        # [3]
        token = tokens[i]
        if open_pairs == 0 or token["kind"] != DOUBLE or token.get("prime"):
            replacements.append(None)
            continue
        if re.fullmatch(r",+", token["raw"]):
            replacements.append(",")
            continue
        if re.search(r"\s", token["before"]) and re.search(r"\s", token["after"]):
            spans[i] = {**token, "end": token["end"] + 1}
        replacements.append("")

    return replace_quote_tokens(string, spans, replacements)


_QUOTED_NUMBER = re.compile(r"[-+−±]?[0-9]+(?:[.,][0-9]+)?")
_ONE_WORD = re.compile(r"\S+")


def _encloses(open_token, content):
    """What a quoted number may look like, by the kind of mark, see find_quoted_numbers."""
    if open_token["kind"] == DOUBLE:
        return _QUOTED_NUMBER.fullmatch(content) is not None
    return _ONE_WORD.fullmatch(content) is not None and looks_opening(open_token["before"], open_token["after"])


def _find_quoted_numbers(string, tokens):
    """
    Find quotes around a number: a mark, the number, then a prime marker of the same kind.

    Context
    identify_single_primes and identify_double_primes read the closing mark as a prime after the number. Here it
    is taken back as the closing quote.

    Examples
    Číslo "202" tady -> Číslo „202“ tady (cs)
    Číslo '1/2' tady -> Číslo „1/2“ tady (cs)

    Assumptions and Limitations
    The two kinds accept different things:
    - double: any double mark, then a number with an optional sign (-, +, −, ±) and decimal part:
      "-5" -> „-5“, "5,5" -> „5,5“ (cs).
    - single: a mark that looks like an opening (looks_opening in shapes.py), then one word ending in a digit:
      '2.0', '12:30', ('12'). The word may hold inches: '5"5' -> „5″5“ (cs). A single mark glued to a word is
      more likely an apostrophe or a contracted year, so it is left alone: Rok x'27' -> Rok x’27′ (cs).

    Args:
        string: the string the tokens were scanned from
        tokens: tokens from scan_quote_tokens, primes included

    Returns:
        index pairs of opening mark and prime
    """
    pairs = []
    i = 0
    while i < len(tokens) - 1:
        opening = tokens[i]
        # A single-quoted word may hold inches: '5″5′
        j = i + 1
        if opening["kind"] != DOUBLE:
            while j < len(tokens) - 1 and tokens[j].get("prime") and tokens[j]["kind"] == DOUBLE:
                j += 1
        closing = tokens[j]
        if (
            opening["kind"] == closing["kind"]
            and not opening.get("prime")
            and closing.get("prime")
            and _encloses(opening, string[opening["end"] : closing["index"]])
        ):
            pairs.append([i, j])
            i = j
        i += 1
    return pairs
