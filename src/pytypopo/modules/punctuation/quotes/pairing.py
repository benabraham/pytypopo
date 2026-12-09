r"""
Quote pairing: decide which scanned tokens form pairs, and how deeply nested each pair is.

Port of src/modules/punctuation/quotes/pairing.js from typopo.

Context
Runs inside identify_quote_pairs (pairs.py), after apostrophes and primes were identified. A pair never spans a
line: a quotation belongs to one paragraph. The kind of mark, double or single, decides only which marks can
pair. Once paired, the depth picks the glyphs, so "a 'b' c" and 'a "b" c' both become „a ‚b‘ c“ (cs).
"""

from pytypopo.modules.punctuation.quotes.scanner import SINGLE
from pytypopo.modules.punctuation.quotes.shapes import (
    double_closes_by_text,
    double_opens_by_text,
    engine_looks_closing,
    engine_looks_opening,
    is_word_char,
    single_opens_beside_prime,
)
from pytypopo.modules.punctuation.quotes.shapes import looks_closing as looks_closing_mark

OPEN = "open"
CLOSE = "close"
UNPAIRED = "unpaired"


# Which way a mark faces, as pair_marks reads it: engine_looks_opening and engine_looks_closing in shapes.py.
def _looks_opening(token):
    return engine_looks_opening(token["before"], token["after"])


def _looks_closing(token):
    return engine_looks_closing(token["before"], token["after"])


def _opens_unclosed_level(token):
    """
    An unclosed double opening, which adds a level for the rest of its line, see assign_depth. A double mark
    that closes nothing always becomes a candidate, so an unpaired one was left open.
    """
    return token["kind"] != SINGLE and is_word_char(token["after"]) and not is_word_char(token["before"])


def _find_closing_double_ahead(tokens):
    """
    For each token, whether a double mark that looks like a closing follows it on the same line. One backward
    pass, so the lookahead stays linear.
    """
    ahead = [False for _ in tokens]

    for i in range(len(tokens) - 2, -1, -1):
        following = tokens[i + 1]
        if following["line"] != tokens[i]["line"]:
            continue
        ahead[i] = ahead[i + 1] or (following["kind"] != SINGLE and _looks_closing(following))

    return ahead


def pair_quote_tokens(tokens, known_pairs=()):
    r"""
    Assign a role and a nesting depth to every token.

    Algorithm
    [1] Pair the quote marks with a stack, see pair_marks
    [2] Pair a misread prime with a leftover mark of its kind, see pair_misread_primes
    [3] Assign the depth, see assign_depth

    Pairs the caller already knows, such as a quoted number (`"202″`, found by find_quoted_numbers in
    pairs.py), skip [1] and [2] but count in [3], so they nest like any other pair:
    Řekl "slovo "202″ tady" -> Řekl „slovo ‚202‘ tady“ (cs)

    Args:
        tokens: from scan_quote_tokens, in document order; prime marks a prime marker
        known_pairs: indexes of an opening and a closing token already paired, with no quote mark between them

    Returns:
        list parallel to tokens of dicts with role and depth: role is OPEN, CLOSE or UNPAIRED; depth is
        0-based, None when unpaired. A prime left UNPAIRED stays a prime.
    """
    known = {index for pair in known_pairs for index in pair}
    marks = [index for index, token in enumerate(tokens) if not token.get("prime") and index not in known]

    # [1]
    paired = _pair_marks([tokens[index] for index in marks])
    results = [{"role": UNPAIRED, "depth": None} for _ in tokens]
    for i, index in enumerate(marks):
        results[index] = paired["results"][i]
    for opening, closing in known_pairs:
        results[opening] = {"role": OPEN, "depth": None}
        results[closing] = {"role": CLOSE, "depth": None}
    abandoned = {marks[i] for i in paired["abandoned"]}

    # [2]
    _pair_misread_primes(tokens, results)
    # [3]
    _assign_depth(tokens, results, abandoned)

    return results


def _pair_marks(tokens):
    """
    Pair quote marks with a stack: a mark closes the innermost candidate of its own kind on its line, or
    becomes a candidate itself. Candidates left at the end stay unpaired.

    Context
    Kind matters only here. With one flat stack, the ' in "a 'b' c" would close the opening ".

    Context never stops a pair from forming, or sloppy spacing such as ` " quoted " ` could not be repaired.
    It only breaks ties between two possible pairings, in [2] and [3].

    Algorithm
    [1] Find the innermost candidate of the same kind. Stop at a candidate on an earlier line: candidates below
        it are on earlier lines too.
    [2] Decide whether the mark may open and may close.
        A single mark after a letter or a digit never opens. That is where a word-final apostrophe sits when
        no contraction rule caught it, and as a candidate it would shift every later pairing on the line:
        Mňa kedys’ zvádzal 'to' svet -> Mňa kedys’ zvádzal „to“ svet (cs)
        It can still close a pair, or stay unpaired and become an apostrophe.
        A single mark that looks like an opening (engine_looks_opening in shapes.py) never closes. It is an
        opening or a word-initial apostrophe, such as a contracted year:
        In '89 and '90 we moved -> In ’89 and ’90 we moved. The earlier mark stays unpaired and becomes an
        apostrophe.
        A double mark that looks like an opening does not close while a double mark that looks like a closing
        follows on its line. The line shows nesting, so it opens:
        "He said "hello" to me" -> „He said ‚hello‘ to me“ (cs)
        With none ahead it pairs freely, which repairs sloppy spacing:
        a" tight open and close "b -> a „tight open and close“ b (cs). A mark that faces no clear way
        (` " hello " `) never counts as one ahead.
    [3] Crossing or nesting. When the match sits below a candidate of the other kind, the mark either closes
        the outer pair, crossing the inner candidate, or opens a third level. Before a letter or a digit it
        opens:
        "He said 'the "best" one' yesterday" -> „He said ‚the „best“ one‘ yesterday“ (cs)
        Otherwise it closes, and the crossed candidate becomes an apostrophe:
        She said " a 'good deal " yesterday' -> She said „a ’good deal“ yesterday’ (cs)
    [4] Close the match. Candidates above it were crossed: they are abandoned and do not count in the depth.
    [5] Otherwise, if the mark may open, push it. A candidate on top from an earlier line can never close, so
        it is dropped first.

    Assumptions and Limitations
    A word-final apostrophe inside a single pair closes it early:
    'bol som tam kedys’ a vravím' -> „bol som tam kedys“ a vravím’ (cs)
    Nothing tells it from a closing quote. Typed as the modifier letter apostrophe (kedysʼ), it is caught
    before the scan by identify_modifier_apostrophe.

    Args:
        tokens: quote marks only, no primes, no known pairs

    Returns:
        dict with results, the roles parallel to tokens, and abandoned, the candidates abandoned in [4]
    """
    results = [{"role": UNPAIRED, "depth": None} for _ in tokens]
    open_candidates = []
    closing_double_ahead = _find_closing_double_ahead(tokens)
    abandoned = set()

    for index, token in enumerate(tokens):
        # [1]
        matched_at = -1
        for position in range(len(open_candidates) - 1, -1, -1):
            candidate = tokens[open_candidates[position]]
            if candidate["line"] != token["line"]:
                break
            if candidate["kind"] == token["kind"]:
                matched_at = position
                break

        # [2]
        can_open = token["kind"] != SINGLE or not is_word_char(token["before"])
        can_close = (
            not _looks_opening(token)
            if token["kind"] == SINGLE
            else not (_looks_opening(token) and closing_double_ahead[index])
        )
        if not can_close:
            matched_at = -1

        # [3]
        would_cross = matched_at >= 0 and matched_at < len(open_candidates) - 1
        if would_cross and can_open and is_word_char(token["after"]):
            matched_at = -1

        # [4]
        if matched_at >= 0:
            results[open_candidates[matched_at]] = {"role": OPEN, "depth": None}
            results[index] = {"role": CLOSE, "depth": None}
            abandoned.update(open_candidates[matched_at + 1 :])
            del open_candidates[matched_at:]
            continue

        # [5]
        if not can_open:
            continue
        if open_candidates and tokens[open_candidates[-1]]["line"] != token["line"]:
            open_candidates.pop()

        open_candidates.append(index)

    return {"results": results, "abandoned": abandoned}


def _left_open(token):
    """
    Which way a leftover mark faces, for pair_misread_primes.

    A double mark is read as identify_unpaired_opening_double_quote and identify_unpaired_closing_double_quote
    (leftovers.py) will read it, so it pairs with a prime only where it would have become an unpaired quote
    anyway.

    A single mark has no later rule to agree with, since a leftover one becomes an apostrophe whichever way it
    faces. It opens only before a letter, an ellipsis or a bracket (single_opens_beside_prime). A token knows
    only the character before it, so a single mark after sentence punctuation counts as closing.
    """
    if token["kind"] == SINGLE:
        return single_opens_beside_prime(token["before"], token["after"])
    return double_opens_by_text(token["after"])


def _left_closing(token):
    if token["kind"] == SINGLE:
        return looks_closing_mark(token["before"], token["after"])
    return not _left_open(token) and double_closes_by_text(token["before"])


def _pair_misread_primes(tokens, results):
    """
    Pair a misread prime with a leftover mark of its kind on the same line.

    Context
    identify_single_primes and identify_double_primes read a mark after a number as a prime, so pair_marks
    never saw it. When a leftover mark of its kind sits on the same line, the prime was a quote after all.

    Algorithm
    [1] A leftover opening mark pairs with the nearest prime after it:
        He sold 'Konference 2020' -> He sold „Konference 2020“ (cs)
    [2] A prime still left pairs with the nearest leftover closing mark after it:
        Here are 30 '5 bucks' -> Here are 30 „5 bucks“ (cs)
    The search resumes after each pair. A pair that would cross one already formed is not made: the prime stays
    a prime, and the mark is left to the unpaired-quote rules.

    Args:
        tokens: all tokens, primes included
        results: roles from pair_marks, updated in place
    """

    def leftover(index, kind, test):
        return (
            not tokens[index].get("prime")
            and results[index]["role"] == UNPAIRED
            and tokens[index]["kind"] == kind
            and test(tokens[index])
        )

    def prime(index, kind):
        return tokens[index].get("prime") and results[index]["role"] == UNPAIRED and tokens[index]["kind"] == kind

    def pair_forward(is_start, is_end):
        start = 0
        while start < len(tokens):
            if is_start(start):
                kind, line = tokens[start]["kind"], tokens[start]["line"]

                end = start + 1
                while end < len(tokens) and tokens[end]["line"] == line and not is_end(end, kind):
                    end += 1
                if end < len(tokens) and tokens[end]["line"] == line and _encloses_whole_pairs(results, start, end):
                    results[start] = {"role": OPEN, "depth": None}
                    results[end] = {"role": CLOSE, "depth": None}
                    start = end
            start += 1

    # [1]
    pair_forward(
        lambda i: leftover(i, tokens[i]["kind"], _left_open),
        lambda i, kind: prime(i, kind),
    )
    # [2]
    pair_forward(
        lambda i: prime(i, tokens[i]["kind"]),
        lambda i, kind: leftover(i, kind, _left_closing),
    )


def _encloses_whole_pairs(results, start, end):
    """Whether the tokens strictly between start and end hold only whole pairs."""
    open_pairs = 0
    for i in range(start + 1, end):
        if results[i]["role"] == OPEN:
            open_pairs += 1
        elif results[i]["role"] == CLOSE:
            open_pairs -= 1
            if open_pairs < 0:
                return False
    return open_pairs == 0


def _assign_depth(tokens, results, abandoned):
    """
    Pairs never cross and never span a line, so the depth is a running count of open pairs. It runs after both
    pairing passes, so a candidate abandoned by a crossing pair, which encloses nothing, does not count.

    A double mark that opens and is never closed encloses the rest of its line: the writer forgot to close it.
    A pair after it goes one level deeper:
    "He said "hello" and left -> „He said ‚hello‘ and left (cs)
    A stray closing mark (He said hello" and "world") encloses nothing, see _opens_unclosed_level.

    An unclosed single mark does not count: it may be an apostrophe no rule caught ('Bout time we said "yes"),
    and it becomes one. Revisit for a locale whose outer quotes are single, where it is more likely a quote.

    Only unclosed openings outside every pair count. pair_marks never leaves one inside a pair, but
    pair_misread_primes can ('a "b 2020'), and identify_quote_pairs then removes it as a stray.
    """
    open_pairs = 0
    unclosed_openings = 0
    line = None
    for index, result in enumerate(results):
        token = tokens[index]
        if token["line"] != line:
            line = token["line"]
            unclosed_openings = 0

        if result["role"] == OPEN:
            result["depth"] = unclosed_openings + open_pairs
            open_pairs += 1
        elif result["role"] == CLOSE:
            open_pairs -= 1
            result["depth"] = unclosed_openings + open_pairs
        elif open_pairs == 0 and not token.get("prime") and _opens_unclosed_level(token) and index not in abandoned:
            unclosed_openings += 1
