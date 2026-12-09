r"""
Correct improper use of quotes, primes and apostrophes

Port of src/modules/punctuation/quotes.js from typopo.

Example
Řekl: "It's 'nice'" a měřil 6' 2". ->
Řekl: „It’s ‚nice‘“ a měřil 6′ 2″. (cs)

Assumptions and Limitations
A quotation belongs to one paragraph, so quotes are paired within a line. A single mark right after a letter is
taken for an apostrophe unless it closes a pair, see _pair_marks in pairing.py.

Algorithm
[1] Remove extra punctuation around quotes, on the text as typed
[2] Identify what is not a quote: apostrophes, a modifier letter apostrophe after a letter, primes
[3] Identify quote pairs, both kinds in one pass, taking back a prime that was a quote
[4] Identify unpaired double quotes
[5] Identify residual apostrophes: every single mark still left, an unpaired single quote too, becomes an
    apostrophe
[6] Place the locale's quotes and primes, apostrophes excepted
[7] Fix punctuation placement for the inner pair, remove a space before a single prime
[8] Fix spaces around outer quotes and double primes
[9] Fix the direct speech intro
[10] Fix punctuation placement for the outer pair
[11] Place apostrophes

Steps [7] to [10] work on the locale's quote characters, so apostrophes stay markers until [11]: in en-us the
apostrophe and the closing inner quote are both ’, and an apostrophe would read as the end of a quote.
"""

from pytypopo.modules.punctuation.quotes.apostrophes import (
    add_space_before_glued_single_quote,
    identify_contracted_and,
    identify_contracted_beginnings,
    identify_contracted_ends,
    identify_contracted_years,
    identify_in_word_contractions,
    identify_modifier_apostrophe,
    identify_residual_apostrophes,
)
from pytypopo.modules.punctuation.quotes.leftovers import (
    identify_unpaired_closing_double_quote,
    identify_unpaired_opening_double_quote,
    remove_unidentified_double_quote,
)
from pytypopo.modules.punctuation.quotes.pairs import identify_quote_pairs
from pytypopo.modules.punctuation.quotes.placement import (
    place_apostrophes,
    place_locale_inner_quotes,
    place_locale_outer_quotes,
)
from pytypopo.modules.punctuation.quotes.primes import (
    identify_double_primes,
    identify_single_primes,
    remove_extra_space_around_single_prime,
)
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


def fix_quotes(string, locale):
    """
    Correct improper use of quotes, primes and apostrophes, see the module docstring for the algorithm.

    Args:
        string: input text for identification
        locale: locale option

    Returns:
        corrected output
    """
    outer_pair = {"open": locale.opening_outer_quote, "close": locale.closing_outer_quote}
    inner_pair = {"open": locale.opening_inner_quote, "close": locale.closing_inner_quote}

    # [1]
    string = remove_extra_punctuation_before_quotes(string)
    string = remove_extra_punctuation_after_quotes(string)

    # [2]
    string = identify_contracted_and(string)
    # Before the other contraction identifiers, or they would turn U+02BC into ’
    string = identify_modifier_apostrophe(string)
    string = identify_contracted_beginnings(string)
    # Before in-word contractions, or a glued quote mark would read as an apostrophe
    string = add_space_before_glued_single_quote(string)
    string = identify_in_word_contractions(string)
    string = identify_contracted_years(string)
    string = identify_contracted_ends(string)
    # Double primes before single ones: a run such as `12''` is a double prime, and a single prime marker
    # would split it before the run could be read.
    string = identify_double_primes(string)
    string = identify_single_primes(string)

    # [3]
    string = identify_quote_pairs(string)

    # [4]
    string = identify_unpaired_opening_double_quote(string)
    string = identify_unpaired_closing_double_quote(string)
    string = remove_unidentified_double_quote(string)

    # [5]
    string = identify_residual_apostrophes(string)

    # [6]
    string = place_locale_outer_quotes(string, locale)
    string = place_locale_inner_quotes(string, locale)

    # [7]
    string = fix_quoted_word_punctuation(string, inner_pair)
    string = fix_quoted_sentence_punctuation(string, inner_pair, outer_pair["close"])
    string = remove_extra_space_around_single_prime(string)

    # [8]
    string = remove_extra_spaces_around_quotes(string, locale)
    string = add_space_before_opening_outer_quote(string, locale)
    string = add_space_after_closing_outer_quote(string, locale)

    # [9]
    string = fix_direct_speech_intro(string, locale)

    # [10]
    string = fix_quoted_word_punctuation(string, outer_pair)
    string = fix_quoted_sentence_punctuation(string, outer_pair)

    # [11]
    string = place_apostrophes(string)

    return string


__all__ = ["fix_quotes"]
