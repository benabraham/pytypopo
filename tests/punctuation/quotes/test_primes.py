"""
Tests for primes: inches, arcseconds, feet and arcminutes after a number.

Port of tests/punctuation/quotes/primes.test.js from typopo.
"""

from pytypopo.locale import Locale
from pytypopo.modules.punctuation.quotes import fix_quotes
from pytypopo.modules.punctuation.quotes.placement import place_locale_inner_quotes, place_locale_outer_quotes
from pytypopo.modules.punctuation.quotes.primes import (
    identify_double_primes,
    identify_single_primes,
    remove_extra_space_around_single_prime,
)
from tests.conftest import parametrize_locales, t, transform_test_set
from tests.punctuation.quotes.helpers import transform_double_quote_set

IDENTIFY_DOUBLE_PRIMES_UNIT_SET = {
    # tbd later inches only as double digits
    '12′ 45 "': "12′ 45 ″",
    "12′ 45 “": "12′ 45 ″",
    "12′ 45 ”": "12′ 45 ″",
    "12′ 45 ″": "12′ 45 ″",
    "12′ 45 ‘‘": "12′ 45 ″",
    "12′ 45 ’’": "12′ 45 ″",
    "12′ 45 ''": "12′ 45 ″",
    "12′ 45 ′′": "12′ 45 ″",
    "12 ''": "12 ″",
    # false positive to exclude long numbers (temporary)
    '“Conference 2020" and “something in quotes.”': '“Conference 2020" and “something in quotes.”',
    # identify swapped inches with terminal punctuation
    '"He was 12".': '"He was 12."',
    # a closing mark after the punctuation: the mark after the number is inches
    '"Měřil 6′ 2"."': '"Měřil 6′ 2″."',
    '"Měřil 2"!" a odešel.': '"Měřil 2″!" a odešel.',
    # false positive, punctuation is not swapped across another quote
    '"2", not "3".': '"2″, not "3″.',
    # a closing mark is not an opening, so inches after a quote stay inches
    'Je to "velký" monitor 27".': 'Je to "velký" monitor 27″.',
    'Je to "aha", má 12".': 'Je to "aha", má 12″.',
    # a single quoted word keeps its punctuation outside
    'Je to "2020"!': 'Je to "2020"!',
    'Je to "Windows11"?': 'Je to "Windows11"?',
    # a space before the mark and an opening bracket after it: it opens a quote, not inches
    'Strana 5 "(viz níže)" chybí': 'Strana 5 "(viz níže)" chybí',
    'Bod 3 "[sic]" platí': 'Bod 3 "[sic]" platí',
    'Délka 12 "(asi)': 'Délka 12 "(asi)',
    'Délka 12"(asi)': "Délka 12″(asi)",
    # an opening mark after a bracket
    '("He was 12".)': '("He was 12.")',
    # an opening mark at the start of a later line, or after a dash
    'Intro\n"(Je to) monitor 27".': 'Intro\n"(Je to) monitor 27."',
    'Pak –"(Je to) monitor 27".': 'Pak –"(Je to) monitor 27."',
    # false positive, not a double prime
    # tbd better identification of spaces
    'Level 3 "with" word': 'Level 3 "with" word',
    # false positive
    'He was 12".': "He was 12″.",
    '"He was 12."': '"He was 12."',
    'It’s 12" x 12".': "It’s 12″ x 12″.",
    'It’s 12" × 12".': "It’s 12″ × 12″.",
}

IDENTIFY_DOUBLE_PRIMES_MODULE_SET = {
    '12′ 45"': "12′ 45″",
    "12′ 45“": "12′ 45″",
    "12′ 45”": "12′ 45″",
    "12′ 45″": "12′ 45″",
    "12′ 45‘‘": "12′ 45″",
    "12′ 45’’": "12′ 45″",
    "12′ 45''": "12′ 45″",
    "12′ 45′′": "12′ 45″",
    "12′ 45′’": "12′ 45″",
    "12''": "12″",
    "12′′": "12″",
    '3° 5′ 30"': "3° 5′ 30″",
    '12"3′00°': "12″3′00°",
    f'So it{t.apos}s 12" × 12", right?': f"So it{t.apos}s 12″ × 12″, right?",
    f'She said{t.direct_speech_intro} “It{t.apos}s a 12" inch!”': f"She said{t.direct_speech_intro} {t.ooq}It{t.apos}s a 12″ inch!{t.coq}",
    f'It{t.apos}s 12" × 12".': f"It{t.apos}s 12″ × 12″.",
    # identify swapped inches with terminal punctuation
    '"He was 12".': f"{t.ooq}He was 12.{t.coq}",
    'He was 12".': "He was 12″.",  # failing on singleQuotes
    '("He was 12".)': f"({t.ooq}He was 12.{t.coq})",
    # a closing mark after the punctuation: the mark after the number is inches
    "\"Řekl 'ahoj' v '89, měřil 6' 2\".\"": f"{t.ooq}Řekl {t.oiq}ahoj{t.ciq} v {t.apos}89, měřil 6′ 2″.{t.coq}",
    '"Měřil 2"!" a odešel.': f"{t.ooq}Měřil 2″!{t.coq} a odešel.",
    '"Řekl, měřil 6\' 2"…"': f"{t.ooq}Řekl, měřil 6′ 2″…{t.coq}",
    # an opening mark at the start of a later line, or after a dash
    'Intro\n"(Je to) monitor 27".': f"Intro\n{t.ooq}(Je to) monitor 27.{t.coq}",
    'Pak –"(Je to) monitor 27".': f"Pak{t.direct_speech_intro} {t.ooq}(Je to) monitor 27.{t.coq}",
    # a closing mark is not an opening, so inches after a quote stay inches
    'Je to "velký" monitor 27".': f"Je to {t.ooq}velký{t.coq} monitor 27″.",
    'Je to "aha", má 12".': f"Je to {t.ooq}aha{t.coq}, má 12″.",
    # a space before the mark and an opening bracket after it: it opens a quote, not inches
    'Strana 5 "(viz níže)" chybí': f"Strana 5 {t.ooq}(viz níže){t.coq} chybí",
    'Bod 3 "[sic]" platí': f"Bod 3 {t.ooq}[sic]{t.coq} platí",
    'Sada 2 "{a, b}" stačí': f"Sada 2 {t.ooq}{{a, b}}{t.coq} stačí",
    f"Tady je 30 {t.ooq}(korun){t.coq}": f"Tady je 30 {t.ooq}(korun){t.coq}",
    'Délka 12"(asi)': "Délka 12″(asi)",
    'Monitor 27" (velký)': "Monitor 27″ (velký)",
    # a single quoted word keeps its punctuation outside
    'Je to "2020"!': f"Je to {t.ooq}2020{t.coq}!",
    'Je to "Windows11"?': f"Je to {t.ooq}Windows11{t.coq}?",
    # false positive
    'Level 3 "with" multiple': f"Level 3 {t.ooq}with{t.coq} multiple",
    # a sign or a range between inches is not a quoted number
    'Rozsah 12"-15" je dost': "Rozsah 12″-15″ je dost",
    'Rám 5"+3" navíc': "Rám 5″+3″ navíc",
    'Posun -5" vlevo': "Posun -5″ vlevo",
}


# Identify inches, arcseconds, seconds following a 1–3 numbers
@parametrize_locales(lambda locale_name: transform_double_quote_set(IDENTIFY_DOUBLE_PRIMES_UNIT_SET, locale_name))
def test_identify_inches_arcseconds_seconds_following_a_1_3_numbers_unit(locale_name, text, expected):
    assert place_locale_outer_quotes(identify_double_primes(text), Locale(locale_name)) == expected


@parametrize_locales(lambda locale_name: transform_double_quote_set(IDENTIFY_DOUBLE_PRIMES_MODULE_SET, locale_name))
def test_identify_inches_arcseconds_seconds_following_a_1_3_numbers_module(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


#

IDENTIFY_SINGLE_PRIMES_MODULE_SET = {
    "12 ' 45″": "12′ 45″",
    "12 ‘ 45″": "12′ 45″",
    "12 ’ 45″": "12′ 45″",
    "12 ‛ 45″": "12′ 45″",
    "12 ′ 45″": "12′ 45″",
    "12 ‛45″": "12′45″",
    # this is identified wrongly as 8217, right quotation mark in module tests
    "12 '45″": "12′45″",
    # a mark closing a one-word quote is a quote, not a prime
    "Press '2' to continue": f"Press {t.ooq}2{t.coq} to continue",
    "Room '12' is free": f"Room {t.ooq}12{t.coq} is free",
    "Version '2.0' is out": f"Version {t.ooq}2.0{t.coq} is out",
    "Pi is '3,14' or so": f"Pi is {t.ooq}3,14{t.coq} or so",
    "Teplota '-5' stupňů": f"Teplota {t.ooq}-5{t.coq} stupňů",
    "Teplota '+5' stupňů": f"Teplota {t.ooq}+5{t.coq} stupňů",
    "Measure '12' and '14'": f"Measure {t.ooq}12{t.coq} and {t.ooq}14{t.coq}",
    "Je to '1/2' tady": f"Je to {t.ooq}1/2{t.coq} tady",
    "Začátek '12:30' dnes": f"Začátek {t.ooq}12:30{t.coq} dnes",
    # closed with two marks: one closes the quote, the other is an apostrophe
    "Je to '2020'' dnes.": f"Je to {t.ooq}2020{t.coq}{t.apos} dnes.",
    # in a quote typed with two commas, a mark after a number is feet
    "Je to ,,12'\" dnes.": f"Je to {t.ooq}12′{t.coq} dnes.",
    "(Press '2')": f"(Press {t.ooq}2{t.coq})",
    # glued to the word before by a hyphen or a comma, as after a space
    "Řekl-'89' včera": f"Řekl{t.direct_speech_intro} {t.ooq}89{t.coq} včera",
    "Řekl,'89' včera": f"Řekl{t.direct_speech_intro} {t.ooq}89{t.coq} včera",
    f"{t.ooq}Press '2' to continue{t.coq}": f"{t.ooq}Press {t.oiq}2{t.ciq} to continue{t.coq}",
    f"{t.ooq}Measure '12' and '14'{t.coq}": f"{t.ooq}Measure {t.oiq}12{t.ciq} and {t.oiq}14{t.ciq}{t.coq}",
    # the quoted part has more than one word, so these stay primes
    "In '89, he was 6' tall": f"In {t.apos}89, he was 6′ tall",
    "Boards '6' and 8' long": f"Boards {t.ooq}6{t.coq} and 8′ long",
    # a space before the mark and a letter after it: it opens a quote, not a prime
    "It was 6 'tall": f"It was 6 {t.apos}tall",
    "He said 'here are 30 'bucks'": f"He said {t.apos}here are 30 {t.ooq}bucks{t.coq}",
    "\"He said 'here are 30 'bucks'": f"{t.ooq}He said {t.apos}here are 30 {t.oiq}bucks{t.ciq}",
    "\"He said 'here are 30 'bucks": f"{t.ooq}He said {t.apos}here are 30 {t.apos}bucks",
    "Tady je 30 '(korun)'": f"Tady je 30 {t.ooq}(korun){t.coq}",
    "Tady je 30 '[korun]'": f"Tady je 30 {t.ooq}[korun]{t.coq}",
    "\"Tady je 30 '(korun)' navíc\"": f"{t.ooq}Tady je 30 {t.oiq}(korun){t.ciq} navíc{t.coq}",
    # a prime with the space after it stays a prime
    "\"He said 'here are 30' bucks'": f"{t.ooq}He said {t.oiq}here are 30′ bucks{t.ciq}",
}

IDENTIFY_SINGLE_PRIMES_UNIT_SET = {
    "12' 45″": "12′ 45″",
    "12‘ 45″": "12′ 45″",
    "12’ 45″": "12′ 45″",
    "12‛ 45″": "12′ 45″",
    "12′ 45″": "12′ 45″",
    "12 ′ 45″": "12 ′ 45″",
    "12'45″": "12′45″",
    "12 '45″": "12 ′45″",
    # a mark closing a one-word quote is a prime here; pairing takes it back
    "'2'": "'2′",
    "x '12'": "x '12′",
    "x '2.0'": "x '2.0′",
    "x '3,14'": "x '3,14′",
    "x ‚12‘": "x ‚12′",
    "x (‘12’)": "x (‘12′)",
    "x-'12'": "x-'12′",
    "x,'12'": "x,'12′",
    "x „‚12‘“": "x „‚12′“",
    # not one word, or glued to a word: still a prime
    "'1 and 2'": "'1 and 2′",
    "'89 or 6'": "'89 or 6′",
    "a'2'": "a'2′",
    "x 6'": "x 6′",
    # a space before the mark and a letter after it: left for pairing
    "x 30 'bucks'": "x 30 'bucks'",
    "x 6 ‘tall": "x 6 ‘tall",
    "x 6 ′tall": "x 6 ′tall",
    # or an opening bracket after it
    "x 30 '(bucks)'": "x 30 '(bucks)'",
    "x 30 '[bucks]'": "x 30 '[bucks]'",
    "x 6'(tall)": "x 6′(tall)",
}


# Identify feet and arcminutes following a 1–3 numbers
@parametrize_locales(lambda locale_name: transform_test_set(IDENTIFY_SINGLE_PRIMES_UNIT_SET, locale_name))
def test_identify_feet_and_arcminutes_following_a_1_3_numbers_unit(locale_name, text, expected):
    assert place_locale_inner_quotes(identify_single_primes(text), Locale(locale_name)) == expected


@parametrize_locales(lambda locale_name: transform_test_set(IDENTIFY_SINGLE_PRIMES_MODULE_SET, locale_name))
def test_identify_feet_and_arcminutes_following_a_1_3_numbers_module(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


#

REMOVE_EXTRA_SPACE_AROUND_SINGLE_PRIME_SET = {
    "12 ′ 45″": "12′ 45″",
    "12 ′45″": "12′45″",
}


# Remove extra space around a single prime
@parametrize_locales(lambda locale_name: transform_test_set(REMOVE_EXTRA_SPACE_AROUND_SINGLE_PRIME_SET, locale_name))
def test_remove_extra_space_around_a_single_prime_unit(locale_name, text, expected):
    assert remove_extra_space_around_single_prime(text) == expected


@parametrize_locales(lambda locale_name: transform_test_set(REMOVE_EXTRA_SPACE_AROUND_SINGLE_PRIME_SET, locale_name))
def test_remove_extra_space_around_a_single_prime_module(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


PRIMES_SET = {
    **IDENTIFY_DOUBLE_PRIMES_MODULE_SET,
    **IDENTIFY_SINGLE_PRIMES_MODULE_SET,
    **REMOVE_EXTRA_SPACE_AROUND_SINGLE_PRIME_SET,
}
