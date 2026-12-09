r"""
Punctuation and spaces around quotes, and the direct speech intro.

Port of src/modules/punctuation/quotes/surroundings.js from typopo.

Context
remove_extra_punctuation_before_quotes and remove_extra_punctuation_after_quotes run at step [1] of
fix_quotes, on the text as typed. Everything else runs at steps [7] to [10], on the locale's quote characters.
Apostrophes are still markers then, placed last by place_apostrophes, so a closing quote here is never an
apostrophe, even in en-us where both are ’.

A quote pair throughout this file is a dict `{"open": ..., "close": ...}` holding the locale's characters, e.g.
`{"open": "„", "close": "“"}` for cs outer quotes, `{"open": "‚", "close": "‘"}` for cs inner quotes.
"""

import regex as re

from pytypopo.const import (
    DOT,
    DOUBLE_PRIME,
    DOUBLE_QUOTE_ADEPTS,
    ELLIPSIS,
    EM_DASH,
    EN_DASH,
    HYPHEN,
    ROMAN_NUMERALS,
    SENTENCE_PAUSE_PUNCTUATION,
    SENTENCE_PUNCTUATION,
    SINGLE_QUOTE_ADEPTS,
    SPACES,
    TERMINAL_PUNCTUATION,
)
from pytypopo.modules.whitespace.nbsp import add_nbsp_after_preposition


def remove_extra_punctuation_before_quotes(string):
    """
    Remove a comma, colon or semicolon between sentence punctuation and a closing quote, double or single

    Example
    "Ahoj!," řekla -> „Ahoj!“ řekla (cs)

    Context
    Runs at step [1] of fix_quotes, before quotes are identified, so it matches any quote mark. A single mark
    right after punctuation can only be a quote: an apostrophe or a prime follows a letter or a digit, never
    punctuation.

    Exceptions
    A period after a roman numeral is part of the numeral, so the comma after it stays:
    Byl to "Karel IV.," který -> Byl to „Karel IV.,“ který (cs)

    Assumptions and Limitations
    The period of any other abbreviation reads as sentence punctuation, so the comma after it goes:
    Viz "str.," řekl -> Viz „str“. řekl (cs)

    Args:
        string: input text for identification

    Returns:
        output with removed extra punctuation
    """
    return re.sub(
        f"([^{ROMAN_NUMERALS}])"
        f"([{SENTENCE_PUNCTUATION}])"
        f"([{SENTENCE_PAUSE_PUNCTUATION}])"
        f"({DOUBLE_QUOTE_ADEPTS}|{SINGLE_QUOTE_ADEPTS})",
        r"\g<1>\g<2>\g<4>",
        string,
    )


def remove_extra_punctuation_after_quotes(string):
    """
    Remove extra punctuation after a closing quote, double or single, when sentence punctuation already
    precedes the quote

    Examples
    "Zítra pokračujeme.". -> „Zítra pokračujeme.“ (cs)
    "Řekla 'Ahoj!', a odešla." -> „Řekla ‚Ahoj!‘ a odešla.“ (cs)

    Context
    Runs at step [1] of fix_quotes with remove_extra_punctuation_before_quotes, which explains why a single
    mark here is a quote.

    Exceptions
    A period after a roman numeral is part of the numeral, so the punctuation after the quote stays:
    Byl to "Karel IV.", který -> Byl to „Karel IV.“, který (cs)

    A fragment's own ! or ? stays when the punctuation after it ends the outer quote, since the two belong to
    different sentences:
    "To je 'fragment!'." -> „To je ‚fragment!‘.“ (cs)
    A doubled period still goes:
    "Řekla 'Stop.'." -> „Řekla ‚Stop‘.“ (cs)

    Args:
        string: input text for identification

    Returns:
        output with removed extra punctuation
    """
    quote_mark = f"{DOUBLE_QUOTE_ADEPTS}|{SINGLE_QUOTE_ADEPTS}"
    starts_with_quote_mark = re.compile(f"(?:{quote_mark})")

    def replace(match):
        before, punctuation, closing_mark, extra = match.groups()
        ends_the_outer_quote = starts_with_quote_mark.match(match.string, match.end()) is not None
        keeps_the_fragments_own = re.search(r"[!?]", punctuation) is not None and ends_the_outer_quote

        return before + punctuation + closing_mark + (extra if keeps_the_fragments_own else "")

    return re.sub(
        f"([^{ROMAN_NUMERALS}])([{SENTENCE_PUNCTUATION}])({quote_mark})([{SENTENCE_PUNCTUATION}])",
        replace,
        string,
    )


def fix_quoted_word_punctuation(string, pair):
    """
    Move a period, comma, semicolon or colon out of a quoted single word

    A quoted word is not a sentence, so the punctuation after it belongs to the surrounding sentence. A single
    word has no space inside: a contraction, a hyphenated word and a number count. A single !, ? or … stays
    where it is, since it can belong to the word itself.

    Examples
    "slovo." -> „slovo“. (cs)
    "2020:" -> „2020“: (cs)
    "Wort." -> «Wort». (de-ch)
    "Wow!" -> „Wow!“ (cs)

    Context
    Runs at step [7] of fix_quotes for the inner pair and at step [10] for the outer pair.

    Exceptions
    A period after a roman numeral is part of the numeral: "IV." -> „IV.“ (cs)

    Args:
        string: input text for identification
        pair: quote pair to operate on, a dict with open and close

    Returns:
        output with corrected punctuation placement
    """

    def replace(match):
        left_quote, content, not_roman, punct, right_quote = match.groups()
        if len(punct) == 1 and re.search(r"[.,;:]", punct):
            return left_quote + content + not_roman + right_quote + punct
        return match.group(0)

    return re.sub(
        f"({pair['open']})"
        f"([^{SPACES}{pair['close']}]+?)"
        f"([^{ROMAN_NUMERALS}{SENTENCE_PUNCTUATION}])"
        f"([{SENTENCE_PUNCTUATION}]{{1,}})"
        f"({pair['close']})",
        replace,
        string,
    )


def fix_quoted_sentence_punctuation(string, pair, outer_close=None):
    """
    Fix punctuation placement for a quoted sentence or a fragment of several words

    Context
    Runs at step [7] of fix_quotes for the inner pair, with outer_close, and at step [10] for the outer pair,
    without it. A quoted single word is left to fix_quoted_word_punctuation, which runs just before.

    Algorithm
    [1] Move a period, comma, ellipsis, ! or ? after the closing quote inside it, as the quoted sentence ends
        with it:
        Řekl "to je ono". A -> Řekl „to je ono.“ A (cs)
        The match never runs over another opening quote of the same pair. Otherwise it would start at an
        earlier quote and move the period after a quoted single word:
        Řekl "ano" a "ne". -> Řekl „ano“ a „ne“. (cs)
        With outer_close, nothing moves when the outer closing quote follows: the punctuation ends the outer
        sentence and stays after the inner quote, see [3].
    [2] Move a colon or a semicolon outside: it never ends the quoted part.
        Řekl "to je ono:" a -> Řekl „to je ono“: a (cs)
    [3] With outer_close, move terminal punctuation out of an inner quote that ends the outer one: it ends
        the outer sentence, not the fragment.
        "Řekl 'to je ono.'" -> „Řekl ‚to je ono‘.“ (cs)

    Assumptions and Limitations
    [1] needs a last word of two or more characters with none of I, V, X, L, C, D, M, meant to skip a roman
    numeral. A capitalised last word with one of those letters keeps the punctuation outside:
    Řekl "to je Mirek". A -> Řekl „to je Mirek“. A (cs)

    Args:
        string: input text for identification
        pair: quote pair to operate on, a dict with open and close
        outer_close: closing quote of the enclosing pair, if any

    Returns:
        output with corrected punctuation placement
    """
    is_nested = outer_close is not None

    # [1]
    string = re.sub(
        f"({pair['open']})"
        f"((?:(?!{pair['open']}){DOT})+)"
        f"([{SPACES}])"
        f"([^{ROMAN_NUMERALS}{pair['open']}]{{2,}})"
        f"({pair['close']})"
        f"([{SENTENCE_PUNCTUATION}{ELLIPSIS}])" + (f"([^{outer_close}])" if is_nested else ""),
        r"\g<1>\g<2>\g<3>\g<4>\g<6>\g<5>" + (r"\g<7>" if is_nested else ""),
        string,
    )

    # [2]
    string = re.sub(f"([:;])({pair['close']})", r"\g<2>\g<1>", string)

    # [3]
    if is_nested:
        string = re.sub(
            f"([{TERMINAL_PUNCTUATION}{ELLIPSIS}])({pair['close']})({outer_close})",
            r"\g<2>\g<1>\g<3>",
            string,
        )

    return string


def remove_extra_spaces_around_quotes(string, locale):
    """
    Remove a space inside outer quotes and before a double prime

    Examples
    " Ahoj " -> „Ahoj“ (cs)
    12' 45 " -> 12′ 45″

    Context
    Runs at step [8] of fix_quotes, after the locale's outer quotes and the double primes are placed, so which
    way each mark faces is known.

    Args:
        string: input text for identification
        locale: locale option

    Returns:
        output with adjusted spacing around outer quotes and double primes
    """
    string = remove_extra_space_after(string, locale.opening_outer_quote)
    string = remove_extra_space_before(string, locale.closing_outer_quote)
    string = remove_extra_space_before(string, DOUBLE_PRIME)

    return string


def add_space_before_opening_outer_quote(string, locale):
    """
    Add a missing space before an opening outer quote, after a letter or sentence punctuation

    Example
    Je to"pěkné" rčení. -> Je to „pěkné“ rčení. (cs)

    A space added after a one-letter word must be a nbsp, so the line cannot break after the word.
    add_nbsp_after_preposition turns it into one: Je to a"pěkné" -> Je to a „pěkné“ (cs), with a nbsp after a.

    Args:
        string: input text for identification
        locale: locale option

    Returns:
        output with added space before an opening outer quote
    """
    string = re.sub(
        f"([{SENTENCE_PUNCTUATION}\\p{{L}}])([{locale.opening_outer_quote}])",
        r"\g<1> \g<2>",
        string,
    )

    string = add_nbsp_after_preposition(string, locale)

    return string


def add_space_after_closing_outer_quote(string, locale):
    """
    Add a missing space between a closing outer quote and a letter

    Example
    Je to "pěkné"rčení. -> Je to „pěkné“ rčení. (cs)

    Punctuation after the quote stays where it is: Je to "pěkné",rčení. -> Je to „pěkné“,rčení. (cs)

    Args:
        string: input text for identification
        locale: locale option

    Returns:
        output with added space after a closing outer quote
    """
    return re.sub(
        f"([{locale.closing_outer_quote}])([\\p{{L}}])",
        r"\g<1> \g<2>",
        string,
    )


def remove_extra_space_before(string, character):
    """
    Remove a space before a given character

    Assumptions and Limitations
    The character goes into the regex as it is, so it must not be a regex metacharacter.

    Args:
        string: input text for identification
        character: the character a preceding space is removed from

    Returns:
        output with adjusted spacing
    """
    return re.sub(f"([{SPACES}])({character})", r"\g<2>", string)


def remove_extra_space_after(string, character):
    """
    Remove a space after a given character

    Assumptions and Limitations
    The character goes into the regex as it is, so it must not be a regex metacharacter.

    Args:
        string: input text for identification
        character: the character a following space is removed from

    Returns:
        output with adjusted spacing
    """
    return re.sub(f"({character})([{SPACES}])", r"\g<1>", string)


def fix_direct_speech_intro(string, locale):
    """
    Fix the direct speech intro: the mark between the speaker and the quoted speech

    Direct speech is marked by quotes or by dashes, not both, so a dash beside quoted speech goes. The speech
    is introduced by the locale's direct_speech_intro: a colon in cs, sk, rue, de-de and de-ch, a comma in
    en-us.

    Example
    Řekla - "Ahoj" - a odešla. -> Řekla: „Ahoj“ a odešla. (cs)

    Context
    Runs at step [9] of fix_quotes, after step [8] fixed the spaces around the outer quotes.

    Algorithm
    [1] A dash between a word and an opening quote becomes the intro, an intro typed before the dash included:
        Řekla -"Ahoj" -> Řekla: „Ahoj“ (cs)
    [2] An intro of any locale between a word and an opening quote becomes the locale's, followed by one space:
        Řekla,"Ahoj" -> Řekla: „Ahoj“ (cs)
    [3] A dash between a closing quote and a word goes: "Ahoj" - řekla. -> „Ahoj“ řekla. (cs)
    [4] A dash before an opening quote at the start of a line goes: - "Ahoj" řekla. -> „Ahoj“ řekla. (cs)
    [5] A dash before an opening quote after terminal punctuation goes: Odešla. - "Ahoj" -> Odešla. „Ahoj“ (cs)

    Assumptions and Limitations
    Every comma or colon between a word and an opening quote reads as a direct speech intro, so [2] changes one
    that is not:
    Jak řekl Novák, "to je ono" -> Jak řekl Novák: „to je ono“ (cs)

    Args:
        string: input text for identification
        locale: locale option

    Returns:
        output with fixed direct speech introduction
    """
    dashes = f"{HYPHEN}{EN_DASH}{EM_DASH}"
    quoted = f"([{locale.opening_outer_quote}]{DOT}+?[{locale.closing_outer_quote}])"

    # [1]
    string = re.sub(
        f"([\\p{{L}}])[{locale.direct_speech_intro_adepts}]?[{SPACES}]*[{dashes}][{SPACES}]*" + quoted,
        rf"\g<1>{locale.direct_speech_intro} \g<2>",
        string,
    )

    # [2]
    string = re.sub(
        f"([\\p{{L}}])[{locale.direct_speech_intro_adepts}][{SPACES}]*" + quoted,
        rf"\g<1>{locale.direct_speech_intro} \g<2>",
        string,
    )

    # [3]
    string = re.sub(
        quoted + f"[{SPACES}]*[{dashes}][{SPACES}]*([\\p{{L}}])",
        r"\g<1> \g<2>",
        string,
    )

    # [4] `^` of a JS `m` regex: the start of the text, or right after any line terminator
    string = re.sub(
        f"(?<![^\\n\\r\\u2028\\u2029])[{SPACES}]*[{dashes}][{SPACES}]*" + quoted,
        r"\g<1>",
        string,
    )

    # [5]
    string = re.sub(
        f"([{TERMINAL_PUNCTUATION}{ELLIPSIS}])[{SPACES}]+[{dashes}][{SPACES}]*" + quoted,
        r"\g<1> \g<2>",
        string,
    )

    return string
