#!/usr/bin/env python3
"""
HTTP bridge for JS test suite to call pytypopo functions.

Exposes all pytypopo functions via HTTP POST for cross-testing
against the upstream typopo JavaScript test suite.

Usage: python python_bridge.py [port]
Default port: 9876
"""

import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

# Add src to path for development
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from pytypopo import fix_typos
from pytypopo.locale import get_locale

# Punctuation modules
from pytypopo.modules.punctuation.dash import (
    fix_dash,
    fix_dash_between_cardinal_numbers,
    fix_dash_between_ordinal_numbers,
    fix_dash_between_percentage_range,
    fix_dash_between_word_and_brackets,
    fix_dash_between_word_and_punctuation,
    fix_dashes_between_words,
)
from pytypopo.modules.punctuation.ellipsis import (
    fix_ellipsis,
    replace_three_chars_with_ellipsis,
)
from pytypopo.modules.punctuation.period import fix_period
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

# Symbol modules
from pytypopo.modules.symbols.copyrights import fix_copyrights
from pytypopo.modules.symbols.exponents import fix_exponents
from pytypopo.modules.symbols.marks import fix_marks
from pytypopo.modules.symbols.multiplication_sign import fix_multiplication_sign
from pytypopo.modules.symbols.number_sign import fix_number_sign
from pytypopo.modules.symbols.numero_sign import fix_numero_sign
from pytypopo.modules.symbols.plus_minus import fix_plus_minus
from pytypopo.modules.symbols.section_sign import fix_section_sign

# Whitespace modules
from pytypopo.modules.whitespace.lines import fix_lines
from pytypopo.modules.whitespace.nbsp import add_nbsp_after_preposition, add_nbsp_before_single_letter, fix_nbsp
from pytypopo.modules.whitespace.spaces import (
    add_space_after_closing_brackets,
    fix_spaces,
    remove_space_before_terminal_punctuation,
)

# Word modules
from pytypopo.modules.words.abbreviations import (
    fix_abbreviations,
    fix_initials,
    fix_multiple_word_abbreviations,
    fix_single_word_abbreviations,
)
from pytypopo.modules.words.case import fix_case
from pytypopo.modules.words.exceptions import exclude_exceptions, place_exceptions
from pytypopo.modules.words.pub_id import fix_pub_id

# Map JS function names (camelCase) to Python functions
# Format: 'jsFunctionName': (python_func, needs_locale)
FUNCTION_MAP = {
    # Main API
    "fixTypos": (fix_typos, True),
    # Punctuation - dash
    "fixDash": (fix_dash, True),
    "fixDashesBetweenWords": (fix_dashes_between_words, True),
    "fixDashBetweenWordAndPunctuation": (fix_dash_between_word_and_punctuation, True),
    "fixDashBetweenWordAndBrackets": (fix_dash_between_word_and_brackets, True),
    "fixDashBetweenCardinalNumbers": (fix_dash_between_cardinal_numbers, False),
    "fixDashBetweenPercentageRange": (fix_dash_between_percentage_range, False),
    "fixDashBetweenOrdinalNumbers": (fix_dash_between_ordinal_numbers, True),
    # Punctuation - other
    "fixQuotes": (fix_quotes, True),
    "fixEllipsis": (fix_ellipsis, True),
    "replaceThreeCharsWithEllipsis": (replace_three_chars_with_ellipsis, False),
    "fixPeriod": (fix_period, True),
    # Punctuation - quotes, internal helpers the upstream tests call as units
    "identifyQuotePairs": (identify_quote_pairs, False),
    "identifyDoublePrimes": (identify_double_primes, False),
    "identifySinglePrimes": (identify_single_primes, False),
    "removeExtraSpaceAroundSinglePrime": (remove_extra_space_around_single_prime, False),
    "identifyUnpairedOpeningDoubleQuote": (identify_unpaired_opening_double_quote, False),
    "identifyUnpairedClosingDoubleQuote": (identify_unpaired_closing_double_quote, False),
    "removeUnidentifiedDoubleQuote": (remove_unidentified_double_quote, False),
    "identifyContractedAnd": (identify_contracted_and, False),
    "identifyContractedBeginnings": (identify_contracted_beginnings, False),
    "identifyContractedEnds": (identify_contracted_ends, False),
    "identifyContractedYears": (identify_contracted_years, False),
    "identifyInWordContractions": (identify_in_word_contractions, False),
    "identifyModifierApostrophe": (identify_modifier_apostrophe, False),
    "identifyResidualApostrophes": (identify_residual_apostrophes, False),
    "addSpaceBeforeGluedSingleQuote": (add_space_before_glued_single_quote, False),
    "placeLocaleOuterQuotes": (place_locale_outer_quotes, True),
    "placeLocaleInnerQuotes": (place_locale_inner_quotes, True),
    "placeApostrophes": (place_apostrophes, False),
    "removeExtraPunctuationBeforeQuotes": (remove_extra_punctuation_before_quotes, False),
    "removeExtraPunctuationAfterQuotes": (remove_extra_punctuation_after_quotes, False),
    "removeExtraSpacesAroundQuotes": (remove_extra_spaces_around_quotes, True),
    "addSpaceBeforeOpeningOuterQuote": (add_space_before_opening_outer_quote, True),
    "addSpaceAfterClosingOuterQuote": (add_space_after_closing_outer_quote, True),
    "fixDirectSpeechIntro": (fix_direct_speech_intro, True),
    "fixQuotedWordPunctuation": (fix_quoted_word_punctuation, True),
    "fixQuotedSentencePunctuation": (fix_quoted_sentence_punctuation, True),
    # Symbols
    "fixCopyrights": (fix_copyrights, True),
    "fixExponents": (fix_exponents, True),
    "fixMarks": (fix_marks, True),
    "fixMultiplicationSign": (fix_multiplication_sign, True),
    "fixNumberSign": (fix_number_sign, True),
    "fixNumeroSign": (fix_numero_sign, True),
    "fixPlusMinus": (fix_plus_minus, True),
    "fixSectionSign": (fix_section_sign, True),
    # Whitespace
    "fixLines": (fix_lines, True),
    "fixNbsp": (fix_nbsp, True),
    "fixSpaces": (fix_spaces, True),
    "addNbspAfterPreposition": (add_nbsp_after_preposition, True),
    "addNbspBeforeSingleLetter": (add_nbsp_before_single_letter, True),
    "removeSpaceBeforeTerminalPunctuation": (remove_space_before_terminal_punctuation, True),
    "addSpaceAfterClosingBrackets": (add_space_after_closing_brackets, True),
    # Words
    "fixAbbreviations": (fix_abbreviations, True),
    "fixInitials": (fix_initials, True),
    "fixSingleWordAbbreviations": (fix_single_word_abbreviations, True),
    "fixMultipleWordAbbreviations": (fix_multiple_word_abbreviations, True),
    "fixCase": (fix_case, False),
    "fixPubId": (fix_pub_id, False),
    # Exceptions
    "excludeExceptions": (exclude_exceptions, False),
    "placeExceptions": (place_exceptions, False),
}


# Names a test calls only to build arguments: the locale, or a quote pair of it
IGNORED_CALLS = {"Locale", "default", "pairOf", "outerPair", "innerPair"}


def quote_pair(locale, name):
    """The outer or inner quote pair of a locale, as the surroundings functions take it."""
    return {"open": getattr(locale, f"opening_{name}_quote"), "close": getattr(locale, f"closing_{name}_quote")}


def call_pair_function(js_name, func, text, locale, calls):
    """
    Call a function that takes a quote pair, which the test builds in JS and the bridge cannot receive.

    The pair is read from the argument builders the test lambda calls (`calls`): outerPair, innerPair, or the
    pairOf loop variable that stands for both. Text of one pair holds no characters of the other pair in any
    locale, so applying both of them gives the same answer as applying the one under test.
    """
    if js_name == "fixQuotedSentencePunctuation" and "innerPair" in calls:
        return func(text, quote_pair(locale, "inner"), locale.closing_outer_quote)
    if "outerPair" in calls:
        return func(text, quote_pair(locale, "outer"))
    return func(func(text, quote_pair(locale, "inner")), quote_pair(locale, "outer"))


PAIR_FUNCTIONS = {"fixQuotedWordPunctuation", "fixQuotedSentencePunctuation"}


def run_calls(names, text, locale, calls):
    """
    Run the functions a test lambda calls, the innermost first: (text) => outer(inner(text)) is a chain, which
    the bridge cannot be given as one function name.
    """
    for name in reversed(names):
        func, needs_locale = FUNCTION_MAP[name]
        if name in PAIR_FUNCTIONS:
            text = call_pair_function(name, func, text, locale, calls)
        elif needs_locale:
            text = func(text, locale)
        else:
            text = func(text)
    return text


class BridgeHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # Suppress default logging for cleaner output
        pass

    def do_POST(self):
        try:
            content_length = int(self.headers["Content-Length"])
            body = json.loads(self.rfile.read(content_length))

            func_name = body["function"]
            text = body["text"]
            locale_str = body.get("locale", "en-us")
            config = body.get("config", {})
            calls = body.get("calls") or [func_name]

            names = [name for name in calls if name not in IGNORED_CALLS]
            if func_name not in FUNCTION_MAP or any(name not in FUNCTION_MAP for name in names):
                self.send_error(404, f"Unknown function: {func_name}")
                return

            if func_name == "fixTypos":
                # Main API has keyword arguments
                result = fix_typos(
                    text,
                    locale_str,
                    remove_lines=config.get("removeLines", True),
                )
            else:
                result = run_calls(names, text, get_locale(locale_str), calls)

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"result": result}).encode())

        except Exception as e:
            self.send_response(500)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(e)}).encode())


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 9876
    server = HTTPServer(("127.0.0.1", port), BridgeHandler)
    print(f"🐍 Python bridge listening on http://127.0.0.1:{port}")
    print(f"   Exposing {len(FUNCTION_MAP)} functions")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n👋 Shutting down")
        server.shutdown()


if __name__ == "__main__":
    main()
