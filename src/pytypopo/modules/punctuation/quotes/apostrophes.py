r"""
Apostrophes: the single marks that are not quotes.

Port of src/modules/punctuation/quotes/apostrophes.js from typopo.

Context
Before pairing, in step [2] of fix_quotes, the contractions and the modifier letter apostrophe are identified,
so pairing never sees them. After pairing, in step [5], every single mark still left becomes an apostrophe.
They stay markers (m.apos, m.mla) until place_locale_inner_quotes and place_apostrophes in placement.py.
"""

import regex as re

from pytypopo.const import MODIFIER_LETTER_APOSTROPHE, NBSP, SINGLE_QUOTE_ADEPTS, SPACES
from pytypopo.markers import m
from pytypopo.modules.punctuation.quotes.shapes import looks_closing, looks_opening


def identify_contracted_and(string):
    """
    Identify ’n’ contractions as apostrophes. Both marks stand for letters left out of “and”, so neither is a
    quote. The spaces around ’n’ become non-breaking, so the phrase stays on one line.

    Examples
    rock 'n' roll -> rock ’n’ roll
    rock'n'roll -> rock ’n’ roll

    Exceptions
    Only the listed word pairs are identified. Any other 'n' is left to pairing:
    Press 'N' to continue -> Press „N“ to continue (cs)

    Args:
        string: input text for identification

    Returns:
        output with identified contractions as apostrophes
    """
    common_contractions = [
        ["dead", "buried"],
        ["drill", "bass"],
        ["drum", "bass"],
        ["rock", "roll"],
        ["pick", "mix"],
        ["fish", "chips"],
        ["salt", "shake"],
        ["mac", "cheese"],
        ["pork", "beans"],
        ["drag", "drop"],
        ["rake", "scrape"],
        ["hook", "kill"],
    ]

    for item in common_contractions:
        string = re.sub(
            f"({item[0]})([{SPACES}]?)({SINGLE_QUOTE_ADEPTS})(n)({SINGLE_QUOTE_ADEPTS})([{SPACES}]?)({item[1]})",
            rf"\g<1>{NBSP}{m.apos}\g<4>{m.apos}{NBSP}\g<7>",
            string,
            flags=re.IGNORECASE,
        )

    return string


def identify_contracted_beginnings(string):
    """
    Identify common contractions at the beginning of the word as apostrophes, for the words in contracted_words

    Examples
    Find 'em all -> Find ’em all
    'Tis the season -> ’Tis the season

    Exceptions
    The listed word has to end there. A longer word that starts with one is left to pairing:
    'Email me' she said -> „Email me“ she said (cs)

    Args:
        string: input text for identification

    Returns:
        output with identified contractions as apostrophes
    """
    contracted_words = (
        "cause|em|mid|midst|mongst|prentice|round|sblood|ssdeath|sfoot|sheart|shun|slid|slife|slight|snails"
        "|strewth|til|tis|twas|tween|twere|twill|twixt|twould"
    )

    return re.sub(
        f"({SINGLE_QUOTE_ADEPTS})({contracted_words})(?!\\p{{L}})",
        rf"{m.apos}\g<2>",
        string,
        flags=re.IGNORECASE,
    )


def identify_contracted_ends(string):
    """
    Identify the dropped g of an -ing form as an apostrophe: nothin’, sittin’

    A mark after a word ending in -in is either a dropped g or the closing quote of a text that ends in such a
    word ('he lives in Berlin'). Walking the single marks of a paragraph in order, it closes the quote only
    when a single quote is open before it and no closing mark follows before the next opening; otherwise it is
    an apostrophe. Which way a mark faces is read by looks_opening and looks_closing (shapes.py).

    Examples
    He was nothin' but trouble -> He was nothin’ but trouble
    'Do it again' she said -> „Do it again“ she said (cs)
    'Just sittin' here,' she said -> „Just sittin’ here,“ she said (cs)

    Context
    Runs last of the contraction identifiers, so in-word marks (it's) are already apostrophes and do not count.

    Assumptions and Limitations
    A quote that ends in -in loses its closing mark when another closing mark follows later on the line:
    'Berlin' was nothin' to him -> „Berlin’ was nothin“ to him (cs)

    Args:
        string: input text for identification

    Returns:
        output with identified contractions as apostrophes
    """
    return "\n".join(_identify_contracted_ends_in_paragraph(paragraph) for paragraph in string.split("\n"))


_SINGLE_QUOTE_MARKS = SINGLE_QUOTE_ADEPTS.split("|")


def _classify_single_mark(paragraph, index):
    """
    Which way a single mark faces, and whether it is a closing mark after a word ending in -in, where a
    dropped g sits.
    """
    before = paragraph[index - 1] if index > 0 else ""
    after = paragraph[index + 1] if index + 1 < len(paragraph) else ""

    opening = looks_opening(before, after)
    closing = looks_closing(before, after)
    after_in = closing and re.search(r"\p{L}in$", paragraph[:index], flags=re.IGNORECASE) is not None

    return {"index": index, "opening": opening, "closing": closing, "after_in": after_in}


def _identify_contracted_ends_in_paragraph(paragraph):
    marks = [
        _classify_single_mark(paragraph, i) for i, character in enumerate(paragraph) if character in _SINGLE_QUOTE_MARKS
    ]

    apostrophes = set()
    quote_open = False

    for k, mark in enumerate(marks):
        if mark["opening"]:
            quote_open = True
        elif mark["closing"] and not mark["after_in"]:
            quote_open = False
        elif mark["after_in"]:
            next_mark = next((later for later in marks[k + 1 :] if later["opening"] or later["closing"]), None)
            closes_the_quote = quote_open and not (next_mark and next_mark["closing"])

            if closes_the_quote:
                quote_open = False
            else:
                apostrophes.add(mark["index"])

    return "".join(m.apos if i in apostrophes else character for i, character in enumerate(paragraph))


_CONTRACTION_TAIL = re.compile(r"(?:t|s|d|m|ll|re|ve)", flags=re.IGNORECASE)


def add_space_before_glued_single_quote(string):
    """
    Add the missing space before a single quote glued to the previous word

    Example
    It’s a'nice' saying. -> It’s a „nice“ saying. (cs)

    Context
    Runs before identify_in_word_contractions, which would take a mark between two letters for an in-word
    apostrophe (don’t, O’Neill, c’est). The mark is read as a glued opening quote only when all of these hold:
    - the word after it ends in a single mark that is not followed by a letter or a digit, so it opens a
      one-word quote
    - that word is not a contraction tail (t, s, d, m, ll, re, ve), so can't' and it's' are never split
    - no single quote is open before it on the line, so 'I met O'Neill' and 'I don't' keep their apostrophes

    Assumptions and Limitations
    Only a one-word quote is caught: reaching further would read He's in the boys' room as a quote. A glued
    closing mark is left alone, since it looks exactly like don't or O'Neill:
    a 'nice'saying -> a ’nice’saying

    Args:
        string: input text for identification

    Returns:
        output with the missing space added
    """
    glued_quoted_word = re.compile(
        f"(?<=\\p{{L}})({SINGLE_QUOTE_ADEPTS})(\\p{{L}}+)({SINGLE_QUOTE_ADEPTS})(?![0-9\\p{{L}}])",
    )

    def replace_in(line):
        def replace(match):
            opening, word, closing = match.groups()
            if _CONTRACTION_TAIL.fullmatch(word) or _is_single_quote_open_at(line, match.start()):
                return match.group(0)
            return f" {opening}{word}{closing}"

        return glued_quoted_word.sub(replace, line)

    return "\n".join(replace_in(line) for line in string.split("\n"))


def _is_single_quote_open_at(line, offset):
    """Whether a single quote opened before `offset` on the line is still open, judged by the marks' shapes."""
    is_open = False

    for i in range(offset):
        if line[i] not in _SINGLE_QUOTE_MARKS:
            continue

        mark = _classify_single_mark(line, i)
        if mark["opening"]:
            is_open = True
        elif mark["closing"]:
            is_open = False

    return is_open


def identify_in_word_contractions(string):
    r"""
    Identify in-word contractions as apostrophes. A run of marks inside a word is one apostrophe typed twice.

    Examples
    don't, O'Doole, 69'ers -> don’t, O’Doole, 69’ers
    don''t -> don’t

    Exceptions
    The modifier letter apostrophe (U+02BC) is a letter to \p{L}, so it is kept out of both neighbours: in
    wordʼʼ, one U+02BC must not pass for the letter beside the other, since the run is a double quote. A
    single U+02BC after a letter never gets here, identify_modifier_apostrophe marked it.

    Args:
        string: input text for identification

    Returns:
        output with identified contractions as apostrophes
    """
    return re.sub(
        f"((?!{MODIFIER_LETTER_APOSTROPHE})[0-9\\p{{L}}])"
        f"({SINGLE_QUOTE_ADEPTS})+"
        f"((?!{MODIFIER_LETTER_APOSTROPHE})[\\p{{L}}])",
        rf"\g<1>{m.apos}\g<3>",
        string,
    )


def identify_contracted_years(string):
    """
    Identify contracted years

    Examples
    in '70s -> in ’70s
    Q1 '23 -> Q1 ’23

    Algorithm
    Only the two shapes that cannot be a quote are identified here:
    [1] A decade ('90s) at the start of a line or after a space or a parenthesis, which takes precedence over
        any quote reading
    [2] A year after a quarter or a similar code (a capital letter and a digit). identify_single_primes would
        otherwise read it as a wrongly spaced prime: 12 '45″ -> 12′45″

    Exceptions
    Any other contracted year is left to pairing (pair_marks in pairing.py). If a mark later on the line closes
    it, it is a quote; if not, it stays unpaired and becomes an apostrophe:
    '90 bottles' sold -> „90 bottles“ sold (cs)
    INCHEBA '89 -> INCHEBA ’89

    Args:
        string: input text for identification

    Returns:
        output with identified contractions as apostrophes
    """
    # [1]
    string = re.sub(
        f"(?<![^\\s(])({SINGLE_QUOTE_ADEPTS})([0-9]0s)",
        rf"{m.apos}\g<2>",
        string,
    )

    # [2]
    return re.sub(
        f"([A-Z][0-9])([{SPACES}])({SINGLE_QUOTE_ADEPTS})([0-9]{{2}})",
        rf"\g<1>\g<2>{m.apos}\g<4>",
        string,
    )


def identify_modifier_apostrophe(string):
    r"""
    Identify the modifier letter apostrophe (U+02BC) after a letter as itself. It is on no keyboard layout, so
    it is typed on purpose, almost only in transliteration, where it follows a letter: inside a word (kincʼa)
    or at its end (jesʼ, kedysʼ). Anywhere else, e.g. at the start of a word, it is far more likely a mistyped
    quote and is left to the other rules.

    Examples
    kincʼa -> kincʼa
    'ta de jesʼ take vidil' -> „ta de jesʼ take vidil“ (cs)

    Context
    Runs right after identify_contracted_and, which claims the mark in rock ’nʼ roll for an apostrophe, and
    before the other contraction identifiers, which would turn an in-word or word-final U+02BC into ’ (Paulʼs,
    nottinʼ). Marked here, it never reaches pairing, so a word-final one cannot close a quote early
    (pair_marks in pairing.py).

    Exceptions
    A run of two or more is left alone: DOUBLE_QUOTE_ADEPTS reads a run of single marks as a sloppy double
    quote, wordʼʼ -> word“ (cs). \p{L} matches U+02BC itself (category Lm), so the run is excluded on both
    sides explicitly.

    Args:
        string: input text for identification

    Returns:
        output with a modifier letter apostrophe after a letter identified
    """
    return re.sub(r"(?<!ʼ)(?<=\p{L})ʼ(?!ʼ)", m.mla, string)


def identify_residual_apostrophes(string):
    """
    Identify residual apostrophes: every single mark still left becomes one

    Examples
    Hers' -> Hers’
    He said 'word and left -> He said ’word and left

    Context
    Step [5] of fix_quotes, after pairing and the unpaired double quote rules. A single mark that pairing left
    unpaired ends up here whichever way it faces, so an unpaired opening and an unpaired closing need not be
    told apart.

    Args:
        string: input text for identification

    Returns:
        output with identified apostrophes
    """
    return re.sub(f"({SINGLE_QUOTE_ADEPTS})", m.apos, string)
