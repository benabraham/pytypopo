r"""
Primes after a number: feet and arcminutes (12′), inches and arcseconds (12″). Typed as ' and ", they look like
closing quotes, and only the text around them tells the two apart.

Port of src/modules/punctuation/quotes/primes.js from typopo.

Context
A mark after a number is decided in several places of fix_quotes, in this order:
- Not taken for a prime here when the punctuation of a double quote moves inside first
  (identify_double_primes [1]), or when a space comes before the mark and a word or a bracket after it, so it
  opens a quote:
  Tady je 30 'korun' -> Tady je 30 „korun“ (cs)
- Taken for a prime here otherwise:
  Je vysoký 6' 2" -> Je vysoký 6′ 2″
- Taken back before the other quotes are paired when it closes a quoted number, see find_quoted_numbers in
  pairs.py. It goes first, or two quoted numbers on a line ("5,5", potom "6,5") would pair across the gap
  between them:
  Číslo '1/2' -> Číslo „1/2“ (cs)
- Taken back after pairing when a quote mark of its kind is left over beside it on the line, see
  pair_misread_primes in pairing.py:
  Prodal 'Konference 2020' včera -> Prodal „Konference 2020“ včera (cs)
- Otherwise it stays a prime:
  In '89, he was 6' tall -> In ’89, he was 6′ tall
"""

import regex as re

from pytypopo.const import (
    DOT,
    DOUBLE_QUOTE_ADEPTS,
    ELLIPSIS,
    OPENING_BRACKETS,
    SINGLE_PRIME,
    SPACES,
    TERMINAL_PUNCTUATION,
)
from pytypopo.markers import m
from pytypopo.modules.punctuation.quotes.shapes import OPENING_AFTER, opening_before
from pytypopo.modules.punctuation.quotes.surroundings import remove_extra_space_before


def identify_double_primes(string):
    """
    Identify inches and arcseconds: a double mark after a number of one to three digits.

    Algorithm
    [1] Move the sentence punctuation inside a double quote of several words that ends in a number, so its
        closing mark no longer follows the number:
        "Je to velký monitor 27". -> „Je to velký monitor 27.“ (cs)
        The quoted text holds no other double mark, so the match cannot run from one quote into the next. Its
        opening mark must look like one (opening_before and OPENING_AFTER in shapes.py), so a closing mark does
        not pass for it:
        Je to "velký" monitor 27". -> Je to „velký“ monitor 27″. (cs)
        The quoted text must hold a space: a quoted word keeps its punctuation outside, where
        fix_quoted_word_punctuation puts it:
        Je to "2020"! -> Je to „2020“! (cs)
        A double mark right after the punctuation closes the quote, so the mark after the number is inches:
        "Měřil 6' 2"." -> „Měřil 6′ 2″.“ (cs)
    [2] Take a double mark after a number for inches, unless a letter follows it: 12′ 45" -> 12′ 45″
        A mark with a space before it and an opening bracket after it opens a quote, since inches stay with
        the number before them:
        Strana 5 "(viz níže)" -> Strana 5 „(viz níže)“ (cs)
        Glued to the number, it stays inches: Délka 12"(asi) -> Délka 12″(asi)

    Assumptions and Limitations
    A number of four or more digits takes no inches. A quoted year stays a quote,
    "Konference 2020" -> „Konference 2020“ (cs), but Monitor 1234" keeps its straight mark.
    A shorter number that closes a quote is read as inches. Pairing takes the mark back, see
    find_quoted_numbers in pairs.py and pair_misread_primes in pairing.py:
    "Monitor 27" je velký -> „Monitor 27“ je velký (cs)

    Args:
        string: input text for identification

    Returns:
        output with double primes as m.double_prime markers
    """
    # [1]
    string = re.sub(
        f"({opening_before(DOUBLE_QUOTE_ADEPTS)})"
        f"({DOUBLE_QUOTE_ADEPTS})"
        f"({OPENING_AFTER}(?:(?!{DOUBLE_QUOTE_ADEPTS}){DOT})*?[{SPACES}](?:(?!{DOUBLE_QUOTE_ADEPTS}){DOT})*?)"
        f"([0-9]+)"
        f"({DOUBLE_QUOTE_ADEPTS})"
        f"([{TERMINAL_PUNCTUATION}{ELLIPSIS}])"
        f"(?!{DOUBLE_QUOTE_ADEPTS})",
        r"\g<1>\g<2>\g<3>\g<4>\g<6>\g<5>",
        string,
    )

    # [2] \b and \B of JS are ASCII-only
    string = re.sub(
        f"((?a:\\b)[0-9]{{1,3}})"
        f"(?:([{SPACES}])(?!(?:{DOUBLE_QUOTE_ADEPTS})[{OPENING_BRACKETS}])|())"
        f"({DOUBLE_QUOTE_ADEPTS})"
        f"([^\\p{{L}}]|(?a:\\B))",
        rf"\g<1>\g<2>\g<3>{m.double_prime}\g<5>",
        string,
    )

    return string


# Narrower than SINGLE_QUOTE_ADEPTS: a low ‚, the modifier letter apostrophe, ´, ` and ‹ › after a number are
# not taken for a prime.
_PRIME_MARK = "['‘’‛′]"


def identify_single_primes(string):
    """
    Identify feet and arcminutes: a single mark after a number.

    Example
    12' 45″ -> 12′ 45″

    Exceptions
    A mark with a space before it and a letter or an opening bracket after it opens a quote, since a prime
    stays with the number before it. It is left for pairing:
    Tady je 30 'korun' -> Tady je 30 „korun“ (cs)

    Assumptions and Limitations
    Unlike inches, feet follow a number of any length, so a mark that closes a quote ending in a number is
    read as a prime. Pairing takes it back, see find_quoted_numbers in pairs.py and pair_misread_primes in
    pairing.py:
    Prodal 'Konference 2020' včera -> Prodal „Konference 2020“ včera (cs)

    Args:
        string: input text for identification

    Returns:
        output with single primes as m.single_prime markers
    """
    return re.sub(
        f"([0-9])(?:( )(?!{_PRIME_MARK}[\\p{{L}}{OPENING_BRACKETS}])|()){_PRIME_MARK}",
        rf"\g<1>\g<2>{m.single_prime}",
        string,
    )


def remove_extra_space_around_single_prime(string):
    """
    Remove a space before a single prime: 12 ' 45″ -> 12′ 45″

    Context
    identify_single_primes keeps the space before the mark, since pairing may still take the prime back as an
    opening quote: Tady je 30 '5 korun' -> Tady je 30 „5 korun“ (cs). This runs once the primes are final and
    placed as ′. remove_extra_spaces_around_quotes in surroundings.py does the same for inches.

    Args:
        string: input text

    Returns:
        output without a space before a single prime
    """
    return remove_extra_space_before(string, SINGLE_PRIME)
