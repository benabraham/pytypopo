r"""
Turn the quote, prime and apostrophe markers into the locale's characters: step [6] and step [11] of
fix_quotes.

Port of src/modules/punctuation/quotes/placement.js from typopo.

Context
By step [6] of fix_quotes every quote mark, prime and apostrophe is a marker. Outer and inner stand for the
nesting depth pair_quote_tokens assigned, not for the mark that was typed, so a lone single pair takes the
outer quotes: Řekl 'ahoj' svět -> Řekl „ahoj“ svět (cs)

Example
"Řekl 'ahoj' 12" kabel" -> „Řekl ‚ahoj‘ 12″ kabel“ (cs)
"""

import regex as re

from pytypopo.const import APOSTROPHE, DOUBLE_PRIME, MODIFIER_LETTER_APOSTROPHE, SINGLE_PRIME
from pytypopo.markers import m


def place_locale_quotes(string, replacements):
    """
    Replace each marker pattern with its character

    Args:
        string: text holding markers
        replacements: list of dicts with a pattern and a replacement: a regex pattern of markers -> the
            character it becomes, applied in order

    Returns:
        the text with those markers replaced
    """
    for item in replacements:
        replacement = item["replacement"]
        string = re.sub(item["pattern"], lambda _, replacement=replacement: replacement, string)
    return string


def place_locale_outer_quotes(string, locale):
    """
    Place the outer quotes and double primes

    Context
    An unpaired double mark, left by identify_unpaired_opening_double_quote or
    identify_unpaired_closing_double_quote, takes the outer quote of the way it faces:
    Řekl "ahoj -> Řekl „ahoj (cs)

    Args:
        string: text holding markers
        locale: locale option, for its outer quotes

    Returns:
        output with outer quotes and double primes
    """
    return place_locale_quotes(
        string,
        [
            {"pattern": m.double_prime, "replacement": DOUBLE_PRIME},
            {"pattern": f"[{m.ooq}{m.ooq_unpaired}]", "replacement": locale.opening_outer_quote},
            {"pattern": f"[{m.coq}{m.coq_unpaired}]", "replacement": locale.closing_outer_quote},
        ],
    )


def place_locale_inner_quotes(string, locale):
    """
    Place the inner quotes, single primes and the modifier letter apostrophe

    Context
    There is no unpaired inner quote: identify_residual_apostrophes made every leftover single mark an
    apostrophe, and place_apostrophes places those.

    The modifier letter apostrophe (ʼ, U+02BC) was typed as such and comes back unchanged:
    kedysʼ 'to' svet -> kedysʼ „to“ svet (cs). It is not ’, so unlike the apostrophe it cannot be taken for a
    closing quote, and it is placed here.

    Args:
        string: text holding markers
        locale: locale option, for its inner quotes

    Returns:
        output with inner quotes, single primes and modifier letter apostrophes
    """
    return place_locale_quotes(
        string,
        [
            {"pattern": m.single_prime, "replacement": SINGLE_PRIME},
            {"pattern": m.mla, "replacement": MODIFIER_LETTER_APOSTROPHE},
            {"pattern": m.oiq, "replacement": locale.opening_inner_quote},
            {"pattern": m.ciq, "replacement": locale.closing_inner_quote},
        ],
    )


def place_apostrophes(string):
    """
    Place the apostrophes

    Context
    Step [11] of fix_quotes, after steps [7] to [10], which work on the locale's quote characters. In en-us the
    apostrophe and the closing inner quote are the same glyph (’). Placed any earlier, an apostrophe would read
    as the end of a quote, and fix_quoted_sentence_punctuation would move the period in front of it (en-us):
    "She read 'Hamlet' at the Joneses'. Then…" -> “She read ‘Hamlet’ at the Joneses’. Then…”,
    not “…Joneses.’ Then…”

    Args:
        string: text holding apostrophe markers

    Returns:
        output with apostrophes
    """
    return place_locale_quotes(string, [{"pattern": m.apos, "replacement": APOSTROPHE}])
