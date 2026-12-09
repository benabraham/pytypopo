"""
Tests for quote pair identification.

Port of tests/punctuation/quotes/pairs.test.js from typopo.
"""

from pytypopo.locale import Locale
from pytypopo.markers import m
from pytypopo.modules.punctuation.quotes import fix_quotes
from pytypopo.modules.punctuation.quotes.pairs import identify_quote_pairs
from pytypopo.modules.punctuation.quotes.placement import place_locale_outer_quotes
from tests.conftest import parametrize_locales, q, t, transform_test_set
from tests.punctuation.quotes.helpers import expand_groups, transform_double_quote_set

DOUBLE_QUOTE_PAIRS_UNIT_SET = {
    '" quoted material "': f"{t.ooq} quoted material {t.coq}",
    '"quoted material "': f"{t.ooq}quoted material {t.coq}",
    '" quoted material"': f"{t.ooq} quoted material{t.coq}",
    # the pipeline runs these for every kind and nesting, see Identify quote pairs below
    '"quoted material"': f"{t.ooq}quoted material{t.coq}",
    'unquoted "quoted material" material': f"unquoted {t.ooq}quoted material{t.coq} material",
    '"quoted material" and "quoted material"': f"{t.ooq}quoted material{t.coq} and {t.ooq}quoted material{t.coq}",
    # a number before a double prime marker, with a sign or a decimal part
    f'"5{m.double_prime}': f"{t.ooq}5{t.coq}",
    f'"-5{m.double_prime}': f"{t.ooq}-5{t.coq}",
    f'"+5{m.double_prime}': f"{t.ooq}+5{t.coq}",
    f'"−5{m.double_prime}': f"{t.ooq}−5{t.coq}",
    f'"±5{m.double_prime}': f"{t.ooq}±5{t.coq}",
    f'"5,5{m.double_prime}': f"{t.ooq}5,5{t.coq}",
    f'"-5.5{m.double_prime}': f"{t.ooq}-5.5{t.coq}",
    f'"-5{m.double_prime}, "+3{m.double_prime}': f"{t.ooq}-5{t.coq}, {t.ooq}+3{t.coq}",
}

DOUBLE_QUOTE_PAIRS_MODULE_SET = {
    '„quoted material"': f"{t.ooq}quoted material{t.coq}",
    "«quoted material«": f"{t.ooq}quoted material{t.coq}",
    "’’quoted material''": f"{t.ooq}quoted material{t.coq}",
    "‹‹quoted material››": f"{t.ooq}quoted material{t.coq}",
    ",,quoted material,,": f"{t.ooq}quoted material{t.coq}",
    "‘‘quoted material‘‘": f"{t.ooq}quoted material{t.coq}",
    "‘‘‘quoted material‘‘‘": f"{t.ooq}quoted material{t.coq}",
    "´´quoted material´´": f"{t.ooq}quoted material{t.coq}",
    "``quoted material``": f"{t.ooq}quoted material{t.coq}",
    "“quoted material”": f"{t.ooq}quoted material{t.coq}",
    "„quoted material“": f"{t.ooq}quoted material{t.coq}",
    "«quoted material»": f"{t.ooq}quoted material{t.coq}",
    # primes × double quotes
    '"Conference 2020" and "something in quotes."': f"{t.ooq}Conference 2020{t.coq} and {t.ooq}something in quotes.{t.coq}",
    f'"Gone in 60{m.double_prime}"': f"{t.ooq}Gone in 60″{t.coq}",
    '"2020"': f"{t.ooq}2020{t.coq}",
    '"202"': f"{t.ooq}202{t.coq}",
    # a number with a sign or a decimal part
    'Teplota "-5" stupňů': f"Teplota {t.ooq}-5{t.coq} stupňů",
    'Teplota "+5" stupňů': f"Teplota {t.ooq}+5{t.coq} stupňů",
    'Teplota "−5" stupňů': f"Teplota {t.ooq}−5{t.coq} stupňů",
    'Teplota "±5" stupňů': f"Teplota {t.ooq}±5{t.coq} stupňů",
    'Teplota "-5,5" stupňů': f"Teplota {t.ooq}-5,5{t.coq} stupňů",
    'Teplota "-5.5" stupňů': f"Teplota {t.ooq}-5.5{t.coq} stupňů",
    '"-5" stupňů': f"{t.ooq}-5{t.coq} stupňů",
    'Nejdřív "-5", potom "+3" stupňů': f"Nejdřív {t.ooq}-5{t.coq}, potom {t.ooq}+3{t.coq} stupňů",
    'Nejdřív "5,5", potom "6,5" stupňů': f"Nejdřív {t.ooq}5,5{t.coq}, potom {t.ooq}6,5{t.coq} stupňů",
    # a word with a bracketed part stays one word, its punctuation outside
    'Roku 2020 "(ne)bezpečí" rostlo': f"Roku 2020 {t.ooq}(ne)bezpečí{t.coq} rostlo",
    'Bylo to "(ne)bezpečí".': f"Bylo to {t.ooq}(ne)bezpečí{t.coq}.",
    # false positive
    f'"starting quotes, primes 90{m.double_prime}, ending quotes"': f"{t.ooq}starting quotes, primes 90″, ending quotes{t.coq}",
    # jibberish inside quotes
    ",,idjsa; frilj f0d, if9,,": f"{t.ooq}idjsa; frilj f0d, if9{t.coq}",
}


# Identify double quote pairs
@parametrize_locales(
    lambda locale_name: transform_double_quote_set(
        {**DOUBLE_QUOTE_PAIRS_UNIT_SET, **DOUBLE_QUOTE_PAIRS_MODULE_SET}, locale_name
    )
)
def test_identify_double_quote_pairs_unit(locale_name, text, expected):
    assert place_locale_outer_quotes(identify_quote_pairs(text), Locale(locale_name)) == expected


@parametrize_locales(lambda locale_name: transform_double_quote_set(DOUBLE_QUOTE_PAIRS_MODULE_SET, locale_name))
def test_identify_double_quote_pairs_module(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


# a quoted number takes its glyphs from the depth, as any other pair
QUOTED_NUMBER_DEPTH_UNIT_SET = {
    f'"a "202{m.double_prime} b"': f"{m.ooq}a {m.oiq}202{m.ciq} b{m.coq}",
    f"'a \"202{m.double_prime} b'": f"{m.ooq}a {m.oiq}202{m.ciq} b{m.coq}",
    f'"a "-5,5{m.double_prime} b"': f"{m.ooq}a {m.oiq}-5,5{m.ciq} b{m.coq}",
    f'"a "202{m.double_prime} b': f'"a {m.oiq}202{m.ciq} b',
    f'"202{m.double_prime} a "b': f'{m.ooq}202{m.coq} a "b',
    # a single-quoted word ending in a number, before a single prime marker
    f"'2{m.single_prime}": f"{m.ooq}2{m.coq}",
    f"x '2.0{m.single_prime}": f"x {m.ooq}2.0{m.coq}",
    f"x '1/2{m.single_prime}": f"x {m.ooq}1/2{m.coq}",
    f"x ('12{m.single_prime})": f"x ({m.ooq}12{m.coq})",
    f"x '5{m.double_prime}5{m.single_prime}": f"x {m.ooq}5{m.double_prime}5{m.coq}",
    f'"a \'202{m.single_prime} b"': f"{m.ooq}a {m.oiq}202{m.ciq} b{m.coq}",
    # glued to a word, the mark does not open: it stays for the apostrophe rule
    f"x'27{m.single_prime}": f"x'27{m.single_prime}",
    f"x/'89{m.single_prime}": f"x/'89{m.single_prime}",
}

QUOTED_NUMBER_DEPTH_MODULE_SET = {
    'Řekl "slovo "202" tady" konec': f"Řekl {t.ooq}slovo {t.oiq}202{t.ciq} tady{t.coq} konec",
    'Řekl "slovo "202″ tady" konec': f"Řekl {t.ooq}slovo {t.oiq}202{t.ciq} tady{t.coq} konec",
    "Řekl 'slovo \"202\" tady' konec": f"Řekl {t.ooq}slovo {t.oiq}202{t.ciq} tady{t.coq} konec",
    'Řekl "cena "-5,5" tady" konec': f"Řekl {t.ooq}cena {t.oiq}-5,5{t.ciq} tady{t.coq} konec",
    '"Vyhrál "5" potom "6" bodů" řekl': f"{t.ooq}Vyhrál {t.oiq}5{t.ciq} potom {t.oiq}6{t.ciq} bodů{t.coq} řekl",
    '"Řekl "202" potom odešel': f"{t.ooq}Řekl {t.oiq}202{t.ciq} potom odešel",
}


# Nest a quoted number
@parametrize_locales(lambda locale_name: transform_test_set(QUOTED_NUMBER_DEPTH_UNIT_SET, locale_name))
def test_nest_a_quoted_number_unit(locale_name, text, expected):
    assert identify_quote_pairs(text) == expected


@parametrize_locales(lambda locale_name: transform_double_quote_set(QUOTED_NUMBER_DEPTH_MODULE_SET, locale_name))
def test_nest_a_quoted_number_module(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


# backticks are typed quotes, not code: code spans are the caller’s job (typopo-vscode skips them)
BACKTICK_QUOTES_MODULE_SET = {
    "Použij `kód` tady": f"Použij {t.ooq}kód{t.coq} tady",
    "Použij `kód' tady": f"Použij {t.ooq}kód{t.coq} tady",
    "`kód` nebo `test`": f"{t.ooq}kód{t.coq} nebo {t.ooq}test{t.coq}",
    'Řekl "slovo `kód` tady"': f"Řekl {t.ooq}slovo {t.oiq}kód{t.ciq} tady{t.coq}",
    "Použij ``kód'' tady": f"Použij {t.ooq}kód{t.coq} tady",
}


# Backticks become quotes
@parametrize_locales(lambda locale_name: transform_double_quote_set(BACKTICK_QUOTES_MODULE_SET, locale_name))
def test_backticks_become_quotes_unit(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


#

# raw marks around a prime marker, as identifyQuotePairs sees them
MISREAD_DOUBLE_PRIME_UNIT_SET = {
    f'"word{m.double_prime}': f"{m.ooq}word{m.coq}",
    f'{m.double_prime}word"': f"{m.ooq}word{m.coq}",
    # the rebuilt pair takes its glyphs from the depth, as any other pair
    f"'a \"word{m.double_prime} b'": f"{m.ooq}a {m.oiq}word{m.ciq} b{m.coq}",
    f"\"a 'b' 2020{m.double_prime}": f"{m.ooq}a {m.oiq}b{m.ciq} 2020{m.coq}",
}

MISREAD_DOUBLE_PRIME_MODULE_SET = {
    'It’s called "Localhost 3000" and it’s pretty fast.': f"It’s called {t.ooq}Localhost 3000{t.coq} and it’s pretty fast.",
    'Here are 30 "bucks"': f"Here are 30 {t.ooq}bucks{t.coq}",
}


# Pair a misread double prime with a double quote
@parametrize_locales(lambda locale_name: transform_test_set(MISREAD_DOUBLE_PRIME_UNIT_SET, locale_name))
def test_pair_a_misread_double_prime_with_a_double_quote_unit(locale_name, text, expected):
    assert identify_quote_pairs(text) == expected


@parametrize_locales(lambda locale_name: transform_double_quote_set(MISREAD_DOUBLE_PRIME_MODULE_SET, locale_name))
def test_pair_a_misread_double_prime_with_a_double_quote_module(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


#

MISREAD_SINGLE_PRIME_MODULE_SET = {
    f"He said{t.direct_speech_intro} {t.ooq}What about 'Localhost 3000', is that good?{t.coq}": f"He said{t.direct_speech_intro} {t.ooq}What about {t.oiq}Localhost 3000,{t.ciq} is that good?{t.coq}",
    f"He said{t.direct_speech_intro} {t.ooq}Here are 30 'bucks'{t.coq}": f"He said{t.direct_speech_intro} {t.ooq}Here are 30 {t.oiq}bucks{t.ciq}{t.coq}",
    # the rebuilt pair takes its glyphs from the depth, as any other pair
    "He sold 'Konference 2020' today": f"He sold {t.ooq}Konference 2020{t.coq} today",
    "Here are 30 'bucks'": f"Here are 30 {t.ooq}bucks{t.coq}",
    "Here are 30 'big bucks' and 5' rope": f"Here are 30 {t.ooq}big bucks{t.coq} and 5′ rope",
    "What about 'Localhost 3000', is that good?": f"What about {t.ooq}Localhost 3000,{t.coq} is that good?",
    f"{t.ooq}I sold 'Konference 2020' today{t.coq}": f"{t.ooq}I sold {t.oiq}Konference 2020{t.ciq} today{t.coq}",
    # a pair inside the rebuilt one goes one level deeper
    "He sold 'Konference \"Praha\" 2020' today": f"He sold {t.ooq}Konference {t.oiq}Praha{t.ciq} 2020{t.coq} today",
    f"{t.ooq}I sold 'Konference \"Praha\" 2020' today{t.coq}": f"{t.ooq}I sold {t.oiq}Konference {t.ooq}Praha{t.coq} 2020{t.ciq} today{t.coq}",
    # at the start of a later line, as at the start of the text: a line is a paragraph
    "'Konference 2020' is today": f"{t.ooq}Konference 2020{t.coq} is today",
    "Intro\n'Konference 2020' is today": f"Intro\n{t.ooq}Konference 2020{t.coq} is today",
    "Intro\n'Konference 2020'": f"Intro\n{t.ooq}Konference 2020{t.coq}",
    "Intro\n\"I sold 'Konference 2020' today\"": f"Intro\n{t.ooq}I sold {t.oiq}Konference 2020{t.ciq} today{t.coq}",
    # right after an opening double quote or a bracket
    "\"'Konference 2020' is today\"": f"{t.ooq}{t.oiq}Konference 2020{t.ciq} is today{t.coq}",
    "('Konference 2020')": f"({t.ooq}Konference 2020{t.coq})",
    "['Konference 2020']": f"[{t.ooq}Konference 2020{t.coq}]",
    "{'Konference 2020'}": f"{{{t.ooq}Konference 2020{t.coq}}}",
    "\"('Konference 2020')\"": f"{t.ooq}({t.oiq}Konference 2020{t.ciq}){t.coq}",
    # glued to the word before by a hyphen or a comma, as after a space
    "Řekl-'ahoj 2020' včera": f"Řekl{t.direct_speech_intro} {t.ooq}ahoj 2020{t.coq} včera",
    "Řekl,'ahoj 2020' včera": f"Řekl{t.direct_speech_intro} {t.ooq}ahoj 2020{t.coq} včera",
    # a comma or a dash before a mark that is followed by punctuation ends the quote
    "Řekl 'ano,') včera": f"Řekl {t.ooq}ano{t.coq},) včera",
    "Řekl 'slovo –'. včera": f"Řekl {t.ooq}slovo –{t.coq}. včera",
}

# raw marks around a prime marker, as identifyQuotePairs sees them
MISREAD_SINGLE_PRIME_UNIT_SET = {
    f"'word{m.single_prime}": f"{m.ooq}word{m.coq}",
    f"{m.single_prime}word'": f"{m.ooq}word{m.coq}",
    # depth: inside a pair, after a closed pair, after an unclosed double opening, on a new line
    f'"a \'word{m.single_prime} b"': f"{m.ooq}a {m.oiq}word{m.ciq} b{m.coq}",
    f'"a" \'word{m.single_prime}': f"{m.ooq}a{m.coq} {m.ooq}word{m.coq}",
    f"\"a 'word{m.single_prime}": f'"a {m.oiq}word{m.ciq}',
    f"\"a\nx 'word{m.single_prime}": f'"a\nx {m.ooq}word{m.coq}',
    # a mark at the start of a later line opens, as at the start of the text
    f"a\n'word{m.single_prime}": f"a\n{m.ooq}word{m.coq}",
    f"a\r\n'word{m.single_prime}": f"a\r\n{m.ooq}word{m.coq}",
    # a pair inside the rebuilt one goes one level deeper
    f'\'a "b" 2020{m.single_prime}': f"{m.ooq}a {m.oiq}b{m.ciq} 2020{m.coq}",
    # a rebuilt pair never crosses a pair: the prime stays a prime
    f'\'a "b 2020{m.single_prime} c"': f"'a {m.ooq}b 2020{m.single_prime} c{m.coq}",
    # no leftover mark beside it: a prime
    f"6{m.single_prime} tall": f"6{m.single_prime} tall",
}


# Pair a misread single prime with a single quote
@parametrize_locales(lambda locale_name: transform_test_set(MISREAD_SINGLE_PRIME_UNIT_SET, locale_name))
def test_pair_a_misread_single_prime_with_a_single_quote_unit(locale_name, text, expected):
    assert identify_quote_pairs(text) == expected


@parametrize_locales(lambda locale_name: transform_test_set(MISREAD_SINGLE_PRIME_MODULE_SET, locale_name))
def test_pair_a_misread_single_prime_with_a_single_quote_module(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


#

# Identify quote pairs
#
# Which marks pair up does not depend on the kind typed: a pair typed with
# double or single marks renders with the outer glyphs at the top level, and
# with the inner glyphs one level down. So 'a "b" c' gives the same as "a 'b' c"
# (the typedSwapped variant).

DIRECT_SPEECH = [f"He said{t.direct_speech_intro} {t.ooq}", t.coq]

# The same frame typed with single marks, for the swapped kinds
DIRECT_SPEECH_TYPED = {
    "input": [f"He said{t.direct_speech_intro} '", "'"],
    "expected": DIRECT_SPEECH,
}

# Ending the outer quote, the question mark stays outside the inner pair
ENDS_THE_OUTER_QUOTE = {
    f"What about {q.o}name{q.c} and {q.o}other name{q.c}?": f"He said{t.direct_speech_intro} {t.ooq}What about {t.oiq}name{t.ciq} and {t.oiq}other name{t.ciq}?{t.coq}",
}

IDENTIFY_QUOTE_PAIRS_GROUPS = {
    "standalone": {
        "cases": {
            f"{q.o}quoted material{q.c}": f"{q.o}quoted material{q.c}",
            f"unquoted {q.o}quoted material{q.c} material": f"unquoted {q.o}quoted material{q.c} material",
            f"{q.o}quoted material{q.c} and {q.o}quoted material{q.c}": f"{q.o}quoted material{q.c} and {q.o}quoted material{q.c}",
            f"double quotes {q.o}and single quotes{q.c} within": f"double quotes {q.o}and single quotes{q.c} within",
            # single word
            f"{q.o}word{q.c}": f"{q.o}word{q.c}",
            f"{q.o}word{q.c} {q.o}word{q.c}": f"{q.o}word{q.c} {q.o}word{q.c}",
            f"Press {q.o}N{q.c} to get started": f"Press {q.o}N{q.c} to get started",
        },
        "typed_swapped": {},
    },
    "in_direct_speech": {
        "cases": {
            f"What about {q.o}word{q.c}, is that good?": f"What about {q.o}word{q.c}, is that good?",
            f"What about {q.o}word{q.c} {q.o}word{q.c}, is that good?": f"What about {q.o}word{q.c} {q.o}word{q.c}, is that good?",
            f"What about {q.o}word word{q.c}, is that good?": f"What about {q.o}word word,{q.c} is that good?",
            f"What about {q.o}word word{q.c} {q.o}word word{q.c}, is that good?": f"What about {q.o}word word{q.c} {q.o}word word,{q.c} is that good?",
            f"What about {q.o}name{q.c} and {q.o}other name{q.c}?": f"What about {q.o}name{q.c} and {q.o}other name?{q.c}",
        },
        "nested": {"frame": DIRECT_SPEECH, "overrides": ENDS_THE_OUTER_QUOTE},
        "nested_typed": {"frame": DIRECT_SPEECH, "overrides": ENDS_THE_OUTER_QUOTE},
        "typed_swapped": {"frame": DIRECT_SPEECH_TYPED, "overrides": ENDS_THE_OUTER_QUOTE},
    },
    "in_asentence": {
        "cases": {
            f"there are single {q.o}quotes with mix’d punctuation,{q.c} you see.": f"there are single {q.o}quotes with mix’d punctuation,{q.c} you see.",
        },
        "nested": {"frame": [f"Within double quotes {t.ooq}", t.coq]},
        "nested_typed": {"frame": [f"Within double quotes {t.ooq}", t.coq]},
        "typed_swapped": {
            "frame": {
                "input": ["Within single quotes '", "'"],
                "expected": [f"Within single quotes {t.ooq}", t.coq],
            },
        },
    },
}

# Nested only: mixed marks, and a frame that is itself corrected
IDENTIFY_QUOTE_PAIRS_NESTED_SET = {
    f"{t.ooq}double quotes 'and single quotes’ within{t.coq}": f"{t.ooq}double quotes {t.oiq}and single quotes{t.ciq} within{t.coq}",
    f"{t.ooq}double quotes ‚and single quotes' within{t.coq}": f"{t.ooq}double quotes {t.oiq}and single quotes{t.ciq} within{t.coq}",
    f"Let's test this{t.direct_speech_intro} {t.ooq}however, 'quote this or nottin' rock 'n' roll this will be corrected for 69'ers,' he said{t.coq}": f"Let’s test this{t.direct_speech_intro} {t.ooq}however, {t.oiq}quote this or nottin’ rock ’n’ roll this will be corrected for 69’ers,{t.ciq} he said{t.coq}",
}

# Both kinds typed on purpose: depth, not kind, picks the glyphs
IDENTIFY_QUOTE_PAIRS_COMBINATION_SET = {
    # each kind outside in turn, in one text
    "'one \"two\" three' and \"four 'five' six\"": f"{t.ooq}one {t.oiq}two{t.ciq} three{t.coq} and {t.ooq}four {t.oiq}five{t.ciq} six{t.coq}",
    # three levels: the third takes the outer glyphs again, whichever kind starts
    "'one \"two 'three' four\" five'": f"{t.ooq}one {t.oiq}two {t.ooq}three{t.coq} four{t.ciq} five{t.coq}",
    '"one \'two "three" four\' five"': f"{t.ooq}one {t.oiq}two {t.ooq}three{t.coq} four{t.ciq} five{t.coq}",
    # the same kind nested, typed by someone who doesn't alternate the kinds
    '"He said "hello" to me"': f"{t.ooq}He said {t.oiq}hello{t.ciq} to me{t.coq}",
    "'He said 'hello' to me'": f"{t.ooq}He said {t.oiq}hello{t.ciq} to me{t.coq}",
    '"Read "Dune" and "Emma" today"': f"{t.ooq}Read {t.oiq}Dune{t.ciq} and {t.oiq}Emma{t.ciq} today{t.coq}",
}

# A double mark left unpaired inside a pair is a stray: it is removed, and two
# commas become one. A stray single mark stays, as it may be an apostrophe.
IDENTIFY_QUOTE_PAIRS_STRAY_SET = {
    "'He said \"hello' and left": f"{t.ooq}He said hello{t.coq} and left",
    "'He said hello\" and left'": f"{t.ooq}He said hello and left{t.coq}",
    "'He said \" hello' and left": f"{t.ooq}He said hello{t.coq} and left",
    '"She said \'Stop "now\' and left"': f"{t.ooq}She said {t.oiq}Stop now{t.ciq} and left{t.coq}",
    "'He said \"hello' and 'bye' then": f"{t.ooq}He said hello{t.coq} and {t.ooq}bye{t.coq} then",
    '\'The "best\' "one"': f"{t.ooq}The best{t.coq} {t.ooq}one{t.coq}",
    "'Well,, we think so' she said": f"{t.ooq}Well, we think so{t.coq} she said",
    # not a stray: a double prime, a single mark, a mark outside any pair
    "'It is 5\" long' she said": f"{t.ooq}It is 5″ long{t.coq} she said",
    '"He said \'hello" and left': f"{t.ooq}He said ’hello{t.coq} and left",
    'He said "hello and left': f"He said {t.ooq}hello and left",
}

# A double opening that is never closed encloses the rest of its line, so a
# pair after it takes the inner glyphs. An unclosed single mark does not: it
# may be an apostrophe.
IDENTIFY_QUOTE_PAIRS_UNCLOSED_SET = {
    '"He said "hello" and left': f"{t.ooq}He said {t.oiq}hello{t.ciq} and left",
    "\"He said 'hello' and left": f"{t.ooq}He said {t.oiq}hello{t.ciq} and left",
    'He said "hello "world" bye': f"He said {t.ooq}hello {t.oiq}world{t.ciq} bye",
    "He said \"look at 'this' and 'that' now": f"He said {t.ooq}look at {t.oiq}this{t.ciq} and {t.oiq}that{t.ciq} now",
    '"Unclosed, then "one" and "two" here': f"{t.ooq}Unclosed, then {t.oiq}one{t.ciq} and {t.oiq}two{t.ciq} here",
    '"Hey" he said "stop and \'go\'': f"{t.ooq}Hey{t.coq} he said {t.ooq}stop and {t.oiq}go{t.ciq}",
    # no level: a stray closing mark, an unclosed single mark
    'He said hello" and "world" here': f"He said hello{t.coq} and {t.ooq}world{t.coq} here",
    '\'He said "hello" and left': f"’He said {t.ooq}hello{t.coq} and left",
}

IDENTIFY_QUOTE_PAIRS_MODULE_SET = {
    **expand_groups(
        list(IDENTIFY_QUOTE_PAIRS_GROUPS.values()),
        [
            "outer",
            "typed_double",
            "typed_single",
            "nested",
            "nested_typed",
            "typed_swapped",
        ],
    ),
    **IDENTIFY_QUOTE_PAIRS_NESTED_SET,
    **IDENTIFY_QUOTE_PAIRS_COMBINATION_SET,
    **IDENTIFY_QUOTE_PAIRS_STRAY_SET,
    **IDENTIFY_QUOTE_PAIRS_UNCLOSED_SET,
}


@parametrize_locales(lambda locale_name: transform_test_set(IDENTIFY_QUOTE_PAIRS_MODULE_SET, locale_name))
def test_identify_quote_pairs_in_the_pipeline_module(locale_name, text, expected):
    assert fix_quotes(text, Locale(locale_name)) == expected


PAIRS_SET = {
    **DOUBLE_QUOTE_PAIRS_MODULE_SET,
    **QUOTED_NUMBER_DEPTH_MODULE_SET,
    **BACKTICK_QUOTES_MODULE_SET,
    **MISREAD_DOUBLE_PRIME_MODULE_SET,
    **MISREAD_SINGLE_PRIME_MODULE_SET,
    **IDENTIFY_QUOTE_PAIRS_MODULE_SET,
}
