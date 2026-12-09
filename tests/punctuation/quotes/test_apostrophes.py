"""
Tests for apostrophes: the single marks that are not quotes.

Port of tests/punctuation/quotes/apostrophes.test.js from typopo.
"""

from pytypopo.locale import Locale
from pytypopo.markers import m
from pytypopo.modules.punctuation.quotes import fix_quotes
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
from pytypopo.modules.punctuation.quotes.placement import place_apostrophes, place_locale_inner_quotes
from tests.conftest import parametrize_locales, t, transform_test_set

IDENTIFY_CONTRACTED_AND_MODULE_SET = {
    "rock 'n' roll": "rock ’n’ roll",
    "rock'n'roll": "rock ’n’ roll",
    "rock 'n'roll": "rock ’n’ roll",
    "rock'n' roll": "rock ’n’ roll",
    "rock ‚n‘ roll": "rock ’n’ roll",
    "rock ’nʼ roll": "rock ’n’ roll",
    "rock ‛n′ roll": "rock ’n’ roll",
    "rock ‹n› roll": "rock ’n’ roll",
    "rock ´n` roll": "rock ’n’ roll",
    "ROCK 'N' ROLL": "ROCK ’N’ ROLL",
    "dead 'n' buried": "dead ’n’ buried",
    "drill 'n' bass": "drill ’n’ bass",
    "drum 'n' bass": "drum ’n’ bass",
    "pick 'n' mix": "pick ’n’ mix",
    "fish 'n' chips": "fish ’n’ chips",
    "salt 'n' shake": "salt ’n’ shake",
    "mac 'n' cheese": "mac ’n’ cheese",
    "pork 'n' beans": "pork ’n’ beans",
    "drag 'n' drop": "drag ’n’ drop",
    "rake 'n' scrape": "rake ’n’ scrape",
    "hook 'n' kill": "hook ’n’ kill",
}

IDENTIFY_CONTRACTED_AND_UNIT_SET = {
    **IDENTIFY_CONTRACTED_AND_MODULE_SET,
    # false positives
    "Press ‘n’ button": "Press ‘n’ button",
}


# Identify contracted and (’n’) as apostrophes
@parametrize_locales(lambda locale_name: transform_test_set(IDENTIFY_CONTRACTED_AND_UNIT_SET, locale_name))
def test_identify_contracted_and_n_as_apostrophes_unit(locale_name, text, expected):
    assert place_apostrophes(place_locale_inner_quotes(identify_contracted_and(text), Locale(locale_name))) == expected


@parametrize_locales(lambda locale_name: transform_test_set(IDENTIFY_CONTRACTED_AND_MODULE_SET, locale_name))
def test_identify_contracted_and_n_as_apostrophes_module(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


IDENTIFY_CONTRACTED_BEGINNINGS_SET = {
    "Just 'cause we wanna.": "Just ’cause we wanna.",
    "'Tis the season": "’Tis the season",
    "'sblood": "’sblood",
    "'mongst": "’mongst",
    "'prentice": "’prentice",
    "'slight": "’slight",
    "'Strewth": "’Strewth",
    "'Twixt": "’Twixt",
    "'shun": "’shun",
    "'slid": "’slid",
    "Find 'em!": "Find ’em!",
    "Find 'em all.": "Find ’em all.",
    "Wait 'til then.": "Wait ’til then.",
    "'Twas the Night Before Christmas": "’Twas the Night Before Christmas",
    "'Til The Season Comes 'Round Again": "’Til The Season Comes ’Round Again",
}

# A listed word only counts when it ends there, so a word that merely starts
# with one is left for quote pairing: 'Email, not ’em + ail
IDENTIFY_CONTRACTED_BEGINNINGS_FALSE_POSITIVES_UNIT_SET = {
    "'Email": "'Email",
    "'Emma": "'Emma",
    "'Emília": "'Emília",
    "'Middle": "'Middle",
    "'Midnight": "'Midnight",
    "'Tilt": "'Tilt",
    "'Tisket": "'Tisket",
    "'Roundabout": "'Roundabout",
    "'Causeway": "'Causeway",
}

IDENTIFY_CONTRACTED_BEGINNINGS_FALSE_POSITIVES_MODULE_SET = {
    "'Email me' she said": f"{t.ooq}Email me{t.coq} she said",
    "'Emma came' she said": f"{t.ooq}Emma came{t.coq} she said",
    "'Emília' she said": f"{t.ooq}Emília{t.coq} she said",
    "'Middle ground' it is": f"{t.ooq}Middle ground{t.coq} it is",
    "'Tilt it' she said": f"{t.ooq}Tilt it{t.coq} she said",
}


# Identify common contractions at the beginning of the word, false positives
@parametrize_locales(lambda locale_name: IDENTIFY_CONTRACTED_BEGINNINGS_FALSE_POSITIVES_UNIT_SET)
def test_identify_common_contractions_at_the_beginning_of_the_word_false_positives_unit(locale_name, text, expected):
    assert identify_contracted_beginnings(text) == expected


@parametrize_locales(
    lambda locale_name: transform_test_set(IDENTIFY_CONTRACTED_BEGINNINGS_FALSE_POSITIVES_MODULE_SET, locale_name)
)
def test_identify_common_contractions_at_the_beginning_of_the_word_false_positives_module(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


# Identify common contractions at the beginning of the word as apostrophes
@parametrize_locales(lambda locale_name: transform_test_set(IDENTIFY_CONTRACTED_BEGINNINGS_SET, locale_name))
def test_identify_common_contractions_at_the_beginning_of_the_word_as_apostrophes_unit(locale_name, text, expected):
    assert (
        place_apostrophes(place_locale_inner_quotes(identify_contracted_beginnings(text), Locale(locale_name)))
        == expected
    )


@parametrize_locales(lambda locale_name: transform_test_set(IDENTIFY_CONTRACTED_BEGINNINGS_SET, locale_name))
def test_identify_common_contractions_at_the_beginning_of_the_word_as_apostrophes_module(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


# Dropped g, with no single quote open: always an apostrophe
IDENTIFY_CONTRACTED_ENDS_APOSTROPHE_SET = {
    "nottin'": "nottin’",
    "gettin'": "gettin’",
    "NOTTIN'": "NOTTIN’",
    "GETTIN'": "GETTIN’",
    "He was nothin' but trouble.": "He was nothin’ but trouble.",
    "Just sittin' and talkin'.": "Just sittin’ and talkin’.",
}

# A mark after -in inside a single quote: it closes the quote when it is the
# last closing mark, otherwise it is an apostrophe. The unit tests leave the
# quote marks as typed; the module tests pair them.
IDENTIFY_CONTRACTED_ENDS_UNIT_SET = {
    **IDENTIFY_CONTRACTED_ENDS_APOSTROPHE_SET,
    # false positive, when it’s not a contracted word
    "'something in'": "'something in'",
    # the closing quote after a word ending in -in
    "'he lives in Berlin' she said": "'he lives in Berlin' she said",
    "'Do it again' she said": "'Do it again' she said",
    "'Berlin' and 'Turin' are cities.": "'Berlin' and 'Turin' are cities.",
    "He said: 'I was in Turin', then.": "He said: 'I was in Turin', then.",
    "I'm sittin' in 'the cabin' now.": "I'm sittin’ in 'the cabin' now.",
    "'He's goin' to Berlin' she said": "'He's goin’ to Berlin' she said",
    # dropped g inside the quote, which another mark closes
    "'We were sittin' and talkin' all day,' she said": "'We were sittin’ and talkin’ all day,' she said",
    # ambiguous: a dropped g at the end of the quote is read as the closing quote
    "'I was nothin' she said": "'I was nothin' she said",
    # known limit: the last mark closes the quote, so Berlin' becomes an apostrophe
    "'Berlin' was nothin' to him": "'Berlin’ was nothin' to him",
}

IDENTIFY_CONTRACTED_ENDS_MODULE_SET = {
    **IDENTIFY_CONTRACTED_ENDS_APOSTROPHE_SET,
    "'he lives in Berlin' she said": f"{t.ooq}he lives in Berlin{t.coq} she said",
    "'Do it again' she said": f"{t.ooq}Do it again{t.coq} she said",
    "'Berlin' and 'Turin' are cities.": f"{t.ooq}Berlin{t.coq} and {t.ooq}Turin{t.coq} are cities.",
    "I'm sittin' in 'the cabin' now.": f"I’m sittin’ in {t.ooq}the cabin{t.coq} now.",
    "'He's goin' to Berlin' she said": f"{t.ooq}He’s goin’ to Berlin{t.coq} she said",
    "'We were sittin' and talkin' all day,' she said": f"{t.ooq}We were sittin’ and talkin’ all day,{t.coq} she said",
    "'I was nothin' she said": f"{t.ooq}I was nothin{t.coq} she said",
    # known limit, see the unit set
    "'Berlin' was nothin' to him": f"{t.ooq}Berlin’ was nothin{t.coq} to him",
}


# Identify common contractions at the end of the word as apostrophes
@parametrize_locales(lambda locale_name: transform_test_set(IDENTIFY_CONTRACTED_ENDS_UNIT_SET, locale_name))
def test_identify_common_contractions_at_the_end_of_the_word_as_apostrophes_unit(locale_name, text, expected):
    assert place_apostrophes(place_locale_inner_quotes(identify_contracted_ends(text), Locale(locale_name))) == expected


@parametrize_locales(lambda locale_name: transform_test_set(IDENTIFY_CONTRACTED_ENDS_MODULE_SET, locale_name))
def test_identify_common_contractions_at_the_end_of_the_word_as_apostrophes_module(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


# A single quote glued to the previous word: the missing space is added when
# the mark opens a one-word quote, no contraction tail follows, and no single
# quote is open before it on the line
ADD_SPACE_BEFORE_GLUED_SINGLE_QUOTE_UNIT_SET = {
    "It’s a'nice' saying.": "It’s a 'nice' saying.",
    "He said'nice' and left.": "He said 'nice' and left.",
    "It’s a'nice', right?": "It’s a 'nice', right?",
    # false positives: apostrophes, and what is left alone on purpose
    "I can't' she said": "I can't' she said",
    "'I met O'Neill' she said": "'I met O'Neill' she said",
    "'I don't' she said": "'I don't' she said",
    "She said 'c'est la vie' then": "She said 'c'est la vie' then",
    "He's in the boys' room": "He's in the boys' room",
    "fo'c's'le": "fo'c's'le",
    "It’s a'very nice' saying.": "It’s a'very nice' saying.",
    "It’s a 'nice'saying.": "It’s a 'nice'saying.",
    "first line\n'I met O'Neill' x": "first line\n'I met O'Neill' x",
}

ADD_SPACE_BEFORE_GLUED_SINGLE_QUOTE_MODULE_SET = {
    "He said'nice' and left.": f"He said {t.ooq}nice{t.coq} and left.",
    "'I met O'Neill' she said": f"{t.ooq}I met O’Neill{t.coq} she said",
    "He's in the boys' room": "He’s in the boys’ room",
    f"{t.ooq}She called it'nice' at once{t.coq}": f"{t.ooq}She called it {t.oiq}nice{t.ciq} at once{t.coq}",
}


# Add the missing space before a single quote glued to the previous word
@parametrize_locales(lambda locale_name: ADD_SPACE_BEFORE_GLUED_SINGLE_QUOTE_UNIT_SET)
def test_add_the_missing_space_before_a_single_quote_glued_to_the_previous_word_unit(locale_name, text, expected):
    assert add_space_before_glued_single_quote(text) == expected


@parametrize_locales(
    lambda locale_name: transform_test_set(ADD_SPACE_BEFORE_GLUED_SINGLE_QUOTE_MODULE_SET, locale_name)
)
def test_add_the_missing_space_before_a_single_quote_glued_to_the_previous_word_module(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


IDENTIFY_IN_WORD_CONTRACTIONS_SET = {
    "69'ers": "69’ers",
    "iPhone6's": "iPhone6’s",
    "1990's": "1990’s",
    "don't": "don’t",
    "don''t": "don’t",
    "don''’t": "don’t",
    "Paul‘s Diner": "Paul’s Diner",
    "Paul’s Diner": "Paul’s Diner",
    "Paul‛s Diner": "Paul’s Diner",
    "Paul`s Diner": "Paul’s Diner",
    "Paul‚s Diner": "Paul’s Diner",
    "Paul´s Diner": "Paul’s Diner",
    "I''''m": "I’m",
}


# Identify in-word contractions as apostrophes
@parametrize_locales(lambda locale_name: transform_test_set(IDENTIFY_IN_WORD_CONTRACTIONS_SET, locale_name))
def test_identify_in_word_contractions_as_apostrophes_unit(locale_name, text, expected):
    assert (
        place_apostrophes(place_locale_inner_quotes(identify_in_word_contractions(text), Locale(locale_name)))
        == expected
    )


@parametrize_locales(lambda locale_name: transform_test_set(IDENTIFY_IN_WORD_CONTRACTIONS_SET, locale_name))
def test_identify_in_word_contractions_as_apostrophes_module(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


IDENTIFY_CONTRACTED_YEARS_MODULE_SET = {
    "INCHEBA '89": "INCHEBA ’89",
    "in '70s": "in ’70s",
    "the '90s were 'great'": f"the ’90s were {t.ooq}great{t.coq}",
    "Q1 '23": "Q1 ’23",
    # any other year is left to pairing; an odd mark out degrades to an apostrophe
    "INCHEBA '89, the 'year'": f"INCHEBA ’89, the {t.ooq}year{t.coq}",
    "In '89, '90, we moved": "In ’89, ’90, we moved",
}

IDENTIFY_CONTRACTED_YEARS_UNIT_SET = {
    **IDENTIFY_CONTRACTED_YEARS_MODULE_SET,
    # false positive, when there is a wrongly spaced feet
    "12 '45″": "12 '45″",
    # false positives, these are left to pairing, see the module sets
    "INCHEBA '89": "INCHEBA '89",
    "INCHEBA '89, the 'year'": "INCHEBA '89, the 'year'",
    "In '89, '90, we moved": "In '89, '90, we moved",
    "the '90s were 'great'": "the ’90s were 'great'",
}


# Identify contracted years as apostrophes
@parametrize_locales(lambda locale_name: transform_test_set(IDENTIFY_CONTRACTED_YEARS_UNIT_SET, locale_name))
def test_identify_contracted_years_as_apostrophes_unit(locale_name, text, expected):
    assert (
        place_apostrophes(place_locale_inner_quotes(identify_contracted_years(text), Locale(locale_name))) == expected
    )


@parametrize_locales(lambda locale_name: transform_test_set(IDENTIFY_CONTRACTED_YEARS_MODULE_SET, locale_name))
def test_identify_contracted_years_as_apostrophes_module(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


# Module only, not part of apostrophesSet: fixTypos adds a non-breaking space
# after a two-digit number (between 90 and bottles), so the integration run
# would not match.
CONTRACTED_YEAR_OR_QUOTE_PAIR_MODULE_SET = {
    "He sold '90 bottles' today": f"He sold {t.ooq}90 bottles{t.coq} today",
    "'90 bottles' were sold": f"{t.ooq}90 bottles{t.coq} were sold",
    "INCHEBA '89 was the year": "INCHEBA ’89 was the year",
    "INCHEBA '89 was the 'year'": f"INCHEBA ’89 was the {t.ooq}year{t.coq}",
    # the second mark sits after a letter, so it closes; nothing in the text says otherwise
    "INCHEBA '89 was' the 'year'": f"INCHEBA {t.ooq}89 was{t.coq} the {t.ooq}year{t.coq}",
    "In '89 and '90 we moved": "In ’89 and ’90 we moved",
    f"He said{t.direct_speech_intro} {t.ooq}We sold '90 bottles' today{t.coq}": f"He said{t.direct_speech_intro} {t.ooq}We sold {t.oiq}90 bottles{t.ciq} today{t.coq}",
}


@parametrize_locales(lambda locale_name: transform_test_set(CONTRACTED_YEAR_OR_QUOTE_PAIR_MODULE_SET, locale_name))
def test_tell_a_contracted_year_from_an_opening_single_quote_module(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


IDENTIFY_MODIFIER_APOSTROPHE_MODULE_SET = {
    # preserved: a character you have to go out of your way to type is not a typo
    "ta de jesʼ take": "ta de jesʼ take",
    "kincʼa": "kincʼa",
    "Paulʼs Diner": "Paulʼs Diner",
}

IDENTIFY_MODIFIER_APOSTROPHE_UNIT_SET = {
    # a modifier letter apostrophe after a letter, word-final or in-word, is marked as itself
    "jesʼ": f"jes{m.mla}",
    "jesʼ, kedysʼ": f"jes{m.mla}, kedys{m.mla}",
    "aʼb": f"a{m.mla}b",
    # false positives, anywhere else it is taken for a mistyped single quote adept
    "ʼword": "ʼword",
    " ʼword": " ʼword",
    # false positives, a run of two or more is left for base.doubleQuoteAdepts to read as a double quote, so it must come through here untouched
    "wordʼʼ": "wordʼʼ",
    "ʼʼword": "ʼʼword",
    "ʼʼʼ": "ʼʼʼ",
    # false positives, every other single quote adept will be handled by other functions
    "word'": "word'",
    "word’": "word’",
}


# Identify the modifier letter apostrophe as itself
@parametrize_locales(lambda locale_name: transform_test_set(IDENTIFY_MODIFIER_APOSTROPHE_UNIT_SET, locale_name))
def test_identify_the_modifier_letter_apostrophe_as_itself_unit(locale_name, text, expected):
    assert identify_modifier_apostrophe(text) == expected


@parametrize_locales(lambda locale_name: transform_test_set(IDENTIFY_MODIFIER_APOSTROPHE_MODULE_SET, locale_name))
def test_identify_the_modifier_letter_apostrophe_as_itself_module(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


#

LEFTOVER_OPENING_SINGLE_MARK_MODULE_SET = {
    # a single mark left unpaired becomes an apostrophe, whichever way it faces
    f"{t.ooq}‘word{t.coq}": f"{t.ooq}’word{t.coq}",
    f"{t.ooq}–‘word{t.coq}": f"{t.ooq}–’word{t.coq}",
    f"{t.ooq}—‘word{t.coq}": f"{t.ooq}—’word{t.coq}",
    f"{t.ooq}ʼword{t.coq}": f"{t.ooq}’word{t.coq}",
    f"{t.ooq}‛word{t.coq}": f"{t.ooq}’word{t.coq}",
    f"{t.ooq}´word{t.coq}": f"{t.ooq}’word{t.coq}",
    f"{t.ooq}`word{t.coq}": f"{t.ooq}’word{t.coq}",
    f"{t.ooq}′word{t.coq}": f"{t.ooq}’word{t.coq}",
    f"{t.ooq}‹word{t.coq}": f"{t.ooq}’word{t.coq}",
    f"{t.ooq}›word{t.coq}": f"{t.ooq}’word{t.coq}",
}

LEFTOVER_OPENING_SINGLE_MARK_UNIT_SET = {
    '" \'word"': '" ’word"',
    '" ‚word"': '" ’word"',
    " ‘word": " ’word",
    "–‘word": "–’word",
    "—‘word": "—’word",
    " ʼword": " ’word",
    " ‛word": " ’word",
    " ´word": " ’word",
    " `word": " ’word",
    " ′word": " ’word",
    " ‹word": " ’word",
    " ›word": " ’word",
    # the start of a later line counts as the start of the text: a line is a paragraph
    "‘word": "’word",
    "a\n‘word": "a\n’word",
    "a\r\n‘word": "a\r\n’word",
}

LEFTOVER_CLOSING_SINGLE_MARK_MODULE_SET = {
    # a single mark left unpaired becomes an apostrophe, whichever way it faces
    # except a word-final U+02BC: a modifier letter is kept as itself, see identifyModifierApostrophe
    f"{t.ooq}word'{t.coq}": f"{t.ooq}word’{t.coq}",
    f"{t.ooq}word‚{t.coq}": f"{t.ooq}word’{t.coq}",
    f"{t.ooq}word‘{t.coq}": f"{t.ooq}word’{t.coq}",
    f"{t.ooq}wordʼ{t.coq}": f"{t.ooq}wordʼ{t.coq}",
    f"{t.ooq}word‛{t.coq}": f"{t.ooq}word’{t.coq}",
    f"{t.ooq}word´{t.coq}": f"{t.ooq}word’{t.coq}",
    f"{t.ooq}word`{t.coq}": f"{t.ooq}word’{t.coq}",
    f"{t.ooq}word′{t.coq}": f"{t.ooq}word’{t.coq}",
    f"{t.ooq}word‹{t.coq}": f"{t.ooq}word’{t.coq}",
    f"{t.ooq}word›{t.coq}": f"{t.ooq}word’{t.coq}",
}

LEFTOVER_CLOSING_SINGLE_MARK_UNIT_SET = {
    f"{t.ooq}word!'{t.coq}": f"{t.ooq}word!’{t.coq}",
    f"{t.ooq}word.'{t.coq}": f"{t.ooq}word.’{t.coq}",
    f"{t.ooq}word':{t.coq}": f"{t.ooq}word’:{t.coq}",
    f"{t.ooq}word',{t.coq}": f"{t.ooq}word’,{t.coq}",
    '"word\'"': '"word’"',
    '"word‚"': '"word’"',
    "word‘": "word’",
    "wordʼ": "word’",
    "word‛": "word’",
    "word´": "word’",
    "word`": "word’",
    "word′": "word’",
    "word‹": "word’",
    "word›": "word’",
    "word.'": "word.’",
    "word!'": "word!’",
    "word':": "word’:",
    "word',": "word’,",
    "word' ": "word’ ",
    "3000› ": "3000’ ",
}

#

IDENTIFY_RESIDUAL_APOSTROPHES_SET = {
    "Hers'": "Hers’",
}


# a single mark left unpaired is an apostrophe too, whichever way it faces
# Identify residual apostrophes
@parametrize_locales(
    lambda locale_name: transform_test_set(
        {
            **IDENTIFY_RESIDUAL_APOSTROPHES_SET,
            **LEFTOVER_OPENING_SINGLE_MARK_UNIT_SET,
            **LEFTOVER_CLOSING_SINGLE_MARK_UNIT_SET,
        },
        locale_name,
    )
)
def test_identify_residual_apostrophes_unit(locale_name, text, expected):
    assert (
        place_apostrophes(place_locale_inner_quotes(identify_residual_apostrophes(text), Locale(locale_name)))
        == expected
    )


@parametrize_locales(
    lambda locale_name: transform_test_set(
        {
            **IDENTIFY_RESIDUAL_APOSTROPHES_SET,
            **LEFTOVER_OPENING_SINGLE_MARK_MODULE_SET,
            **LEFTOVER_CLOSING_SINGLE_MARK_MODULE_SET,
        },
        locale_name,
    )
)
def test_identify_residual_apostrophes_module(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


APOSTROPHES_SET = {
    **IDENTIFY_CONTRACTED_AND_MODULE_SET,
    **IDENTIFY_CONTRACTED_BEGINNINGS_SET,
    **IDENTIFY_CONTRACTED_BEGINNINGS_FALSE_POSITIVES_MODULE_SET,
    **IDENTIFY_CONTRACTED_ENDS_MODULE_SET,
    **ADD_SPACE_BEFORE_GLUED_SINGLE_QUOTE_MODULE_SET,
    **IDENTIFY_IN_WORD_CONTRACTIONS_SET,
    **IDENTIFY_CONTRACTED_YEARS_MODULE_SET,
    **IDENTIFY_MODIFIER_APOSTROPHE_MODULE_SET,
    **LEFTOVER_OPENING_SINGLE_MARK_MODULE_SET,
    **LEFTOVER_CLOSING_SINGLE_MARK_MODULE_SET,
    **IDENTIFY_RESIDUAL_APOSTROPHES_SET,
    # a word-final modifier letter apostrophe (jesʼ) is kept out of pairing, see identifyModifierApostrophe.
    # typed as a plain ' instead, nothing tells it from a closing quote and it closes the pair early
    # (accepted limitation, pinned in test_pairing.py)
    f"Hej{t.direct_speech_intro} {t.ooq}Vin mu povil, 'ta de jesʼ take vidil' i neviril{t.coq}": f"Hej{t.direct_speech_intro} {t.ooq}Vin mu povil, {t.oiq}ta de jesʼ take vidil{t.ciq} i neviril{t.coq}",
}
