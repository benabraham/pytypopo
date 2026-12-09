r"""
Quote scanning: turn a string into a list of quote adept tokens, and rebuild it once the tokens are decided.

Port of src/modules/punctuation/quotes/scanner.js from typopo.

An adept is a mark that may be a quote, as listed in DOUBLE_QUOTE_ADEPTS and SINGLE_QUOTE_ADEPTS
(src/pytypopo/const.py).

Context
identify_quote_pairs (pairs.py) scans with QUOTE_AND_PRIME_ADEPTS after apostrophes and primes were
identified. The markers they left are not adepts, so the scan skips them, except the prime markers, which it
scans on purpose. pair_quote_tokens (pairing.py) decides the pairs from the tokens alone, and
replace_quote_tokens writes them back.
"""

import regex as re

from pytypopo.const import DOUBLE_QUOTE_ADEPTS, SINGLE_QUOTE_ADEPTS
from pytypopo.markers import m

DOUBLE = "double"
SINGLE = "single"

# Double and single adepts in one pattern, so both kinds scan as one stream.
#
# The double alternatives come first on purpose. Regex alternation tries its alternatives in order at every
# position, so a run such as `''`, `,,` or ``` `` ``` is one double token, and only a lone mark falls through
# to the single alternative. With the single adepts first, every run would split into separate single marks.
QUOTE_ADEPTS = f"(?:{DOUBLE_QUOTE_ADEPTS})|(?:{SINGLE_QUOTE_ADEPTS})"

# A token is double when its whole raw text is a double adept. The kind comes from the matched text, not from
# which alternative matched, so scan_quote_tokens works with any adept pattern, including one kind alone.
_DOUBLE_ADEPT = re.compile(f"(?:{DOUBLE_QUOTE_ADEPTS})")

_PRIME_KINDS = {m.single_prime: SINGLE, m.double_prime: DOUBLE}

# QUOTE_ADEPTS and the prime markers, the pattern identify_quote_pairs scans with.
#
# identify_single_primes and identify_double_primes read a mark after a number as a prime, and some of them
# were closing quotes. Scanning the prime markers lets find_quoted_numbers (pairs.py) and
# pair_misread_primes (pairing.py) take such a mark back:
# Here are 30 '5 bucks' -> Here are 30 „5 bucks“ (cs)
QUOTE_AND_PRIME_ADEPTS = f"{QUOTE_ADEPTS}|[{m.single_prime}{m.double_prime}]"

_LINE_BREAKS = "\n  "


def scan_quote_tokens(string, adept_pattern):
    """
    Find every quote adept in a string, as a token.

    Example
    ''a'' 'b' -> '' double, '' double, ' single, ' single

    A token is all that pairing knows of a mark:
    - kind: DOUBLE or SINGLE
    - line: 0-based, since a pair never spans a line
    - before, after: the characters next to the mark, "" at the string edges, a line break included. They are
      the only context shapes.py reads to tell which way a mark faces.
    - prime: True for a prime marker, whose kind is the kind of its prime

    Args:
        string: text to scan
        adept_pattern: alternation of adepts, such as QUOTE_AND_PRIME_ADEPTS, or DOUBLE_QUOTE_ADEPTS for
            doubles alone

    Returns:
        tokens in document order, as dicts with index, raw, end, kind, line, before, after and, for a prime,
        prime; index and end delimit raw in string
    """
    tokens = []

    line = 0
    scanned_up_to = 0

    for match in re.finditer(adept_pattern, string):
        index = match.start()
        raw = match.group(0)

        i = scanned_up_to
        while i < index:
            character = string[i]
            if character == "\r":
                line += 1
                if string[i + 1 : i + 2] == "\n":
                    i += 1
            elif character in _LINE_BREAKS:
                line += 1
            i += 1

        end = index + len(raw)
        prime_kind = _PRIME_KINDS.get(raw)
        tokens.append(
            {
                "index": index,
                "raw": raw,
                "end": end,
                "kind": prime_kind or (DOUBLE if _DOUBLE_ADEPT.fullmatch(raw) else SINGLE),
                "line": line,
                "before": string[index - 1] if index > 0 else "",
                "after": string[end] if end < len(string) else "",
                **({"prime": True} if prime_kind else {}),
            }
        )

        scanned_up_to = end

    return tokens


def replace_quote_tokens(string, tokens, replacements):
    """
    Rebuild a string with tokens replaced. Indexes refer to the original string, so a replacement of any length
    never shifts a later token.

    Args:
        string: the string the tokens were scanned from
        tokens: in document order, never overlapping. A caller may widen a span, as identify_quote_pairs does
            to remove a space along with a stray mark.
        replacements: parallel to tokens; a string replaces the token, "" removes it, None leaves it as it is

    Returns:
        the rewritten string
    """
    out = ""
    copied_up_to = 0

    for i, token in enumerate(tokens):
        replacement = replacements[i] if i < len(replacements) else None
        if replacement is None:
            continue

        out += string[copied_up_to : token["index"]] + replacement
        copied_up_to = token["end"]

    return out + string[copied_up_to:]
