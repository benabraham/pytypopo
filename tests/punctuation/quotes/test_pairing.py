"""
Tests for quote pairing.

Port of tests/punctuation/quotes/pairing.test.js from typopo.
"""

from pytypopo.const import DOUBLE_QUOTE_ADEPTS
from pytypopo.markers import m
from pytypopo.modules.punctuation.quotes.pairing import CLOSE, OPEN, UNPAIRED, pair_quote_tokens
from pytypopo.modules.punctuation.quotes.scanner import QUOTE_ADEPTS, QUOTE_AND_PRIME_ADEPTS, scan_quote_tokens


def roles_for(string):
    return pair_quote_tokens(scan_quote_tokens(string, DOUBLE_QUOTE_ADEPTS))


def roles_for_both(string):
    return pair_quote_tokens(scan_quote_tokens(string, QUOTE_ADEPTS))


def roles_with_primes(string):
    return pair_quote_tokens(scan_quote_tokens(string, QUOTE_AND_PRIME_ADEPTS))


P = m.single_prime


def opening(depth):
    return {"role": OPEN, "depth": depth}


def closing(depth):
    return {"role": CLOSE, "depth": depth}


unpaired = {"role": UNPAIRED, "depth": None}


class TestPairquotetokensMatchingQuotesWithAStack:
    """pairQuoteTokens: matching quotes with a stack"""

    def test_pairs_nothing_when_there_is_nothing_to_pair(self):
        """pairs nothing when there is nothing to pair"""
        assert roles_for("plain text") == []

    def test_leaves_a_lone_quote_unpaired(self):
        """leaves a lone quote unpaired"""
        assert roles_for('an "unpaired quote') == [unpaired]

    def test_pairs_two_quotes(self):
        """pairs two quotes"""
        assert roles_for('a "quoted" word') == [opening(0), closing(0)]

    def test_pairs_quotes_sequentially_not_by_nesting_them(self):
        """pairs quotes sequentially, not by nesting them"""
        # Two consecutive pairs, the same reading the previous lazy regex produced.
        # A nesting interpretation would make this OPEN, OPEN, CLOSE, CLOSE.
        assert roles_for('"one" and "two"') == [opening(0), closing(0), opening(0), closing(0)]

    def test_leaves_the_odd_one_out_unpaired(self):
        """leaves the odd one out unpaired"""
        assert roles_for('Three "quotes "in a "row') == [opening(0), closing(0), unpaired]

    def test_pairs_regardless_of_the_spacing_around_the_quotes(self):
        """pairs regardless of the spacing around the quotes"""
        # Sloppy spacing must still pair — this is the ` " quoted material " ` case
        # the module is explicitly built to repair, and the reason the pairing pass
        # does not gate on whether a quote looks like it can open or close.
        assert roles_for('" quoted material "') == [opening(0), closing(0)]

    class TestLineBoundaries:
        """line boundaries"""

        def test_refuses_to_pair_across_a_line_break(self):
            """refuses to pair across a line break"""
            # A quotation belongs to one paragraph. Both quotes are left to the
            # unpaired-quote rules, which is how hard-wrapped prose still renders
            # correctly without pairing.
            assert roles_for('"opened\nclosed"') == [unpaired, unpaired]

        def test_still_pairs_quotes_that_share_a_line(self):
            """still pairs quotes that share a line"""
            assert roles_for('"a"\n"b"') == [opening(0), closing(0), opening(0), closing(0)]

        def test_abandons_an_unclosable_candidate_and_restarts_on_the_next_line(self):
            """abandons an unclosable candidate and restarts on the next line"""
            # The first quote can never be closed, since everything after it is on a
            # later line. It is dropped, and pairing resumes from the second line.
            assert roles_for('"dangling\n"a" b') == [unpaired, opening(0), closing(0)]

    class TestNestingSingleAndDoubleQuotesInOneStream:
        """nesting single and double quotes in one stream"""

        # The depth, not the kind, is what the rendering reads afterwards — which
        # is why these two inputs produce the same depths from opposite kinds.

        def test_nests_a_single_pair_inside_a_double_pair(self):
            """nests a single pair inside a double pair"""
            assert roles_for_both("\"quoted sentence 'inner sequence' sentence\"") == [
                opening(0),
                opening(1),
                closing(1),
                closing(0),
            ]

        def test_nests_a_double_pair_inside_a_single_pair(self):
            """nests a double pair inside a single pair"""
            assert roles_for_both("'quoted sentence \"inner sequence\" sentence'") == [
                opening(0),
                opening(1),
                closing(1),
                closing(0),
            ]

        def test_nests_a_third_level(self):
            """nests a third level"""
            assert roles_for_both('"He said \'the "best" one\' yesterday"') == [
                opening(0),
                opening(1),
                opening(2),
                closing(2),
                closing(1),
                closing(0),
            ]

        def test_nests_two_pairs_of_the_same_kind_when_the_marks_show_it(self):
            """nests two pairs of the same kind when the marks show it"""
            # The second mark opens (before a word) and a closing mark follows, so it nests.
            assert roles_for_both('"a "b" c"') == [opening(0), opening(1), closing(1), closing(0)]

    class TestDoubleMarksNestWhenTheLineShowsIt:
        """double marks nest when the line shows it"""

        def test_nests_one_or_more_inner_pairs(self):
            """nests one or more inner pairs"""
            assert roles_for('"He said "hello" to me"') == [opening(0), opening(1), closing(1), closing(0)]
            assert roles_for('"Read "Dune" and "Emma" today"') == [
                opening(0),
                opening(1),
                closing(1),
                opening(1),
                closing(1),
                closing(0),
            ]

        def test_nests_inside_an_outer_pair_with_spaces_inside_it(self):
            """nests inside an outer pair with spaces inside it"""
            assert roles_for('" He said "hello" to me "') == [opening(0), opening(1), closing(1), closing(0)]

        def test_still_pairs_consecutive_quotes_side_by_side(self):
            """still pairs consecutive quotes side by side"""
            assert roles_for('"Stop" "now" "please"') == [
                opening(0),
                closing(0),
                opening(0),
                closing(0),
                opening(0),
                closing(0),
            ]

        def test_pairs_flat_when_the_marks_face_no_clear_way(self):
            """pairs flat when the marks face no clear way"""
            # The inner marks have spaces on both sides, so they are no evidence of nesting.
            assert roles_for('"He said " hello " to me"') == [opening(0), closing(0), opening(0), closing(0)]

        def test_leaves_the_odd_mark_out_the_outer_opening_when_the_inner_pair_is_complete(self):
            """leaves the odd mark out: the outer opening, when the inner pair is complete"""
            # The unclosed opening still encloses the pair, see "unclosed double openings" below.
            assert roles_for('"He said "hello" and left') == [unpaired, opening(1), closing(1)]

    class TestCrossing:
        """crossing"""

        def test_keeps_the_same_kind_pair_and_abandons_what_it_crossed(self):
            """keeps the same-kind pair and abandons what it crossed"""
            # The author closed the outer quote before the inner one. The third mark
            # is followed by a space, so it does not read as an opening: it closes
            # the double pair, and the two singles fall to the unpaired-quote rules.
            # Giving up on both pairs instead would leave the double quotes spaced on
            # either side, where removeUnidentifiedDoubleQuote deletes them outright.
            assert roles_for_both("She said \" a 'good deal \" yesterday'") == [
                opening(0),
                unpaired,
                closing(0),
                unpaired,
            ]

        def test_prefers_a_deeper_level_when_the_mark_reads_as_an_opening(self):
            """prefers a deeper level when the mark reads as an opening"""
            # The tie-break: `"b` opens, `" y` closes. Same token positions.
            assert roles_for_both('"a \'b "c" d\' e"') == [
                opening(0),
                opening(1),
                opening(2),
                closing(2),
                closing(1),
                closing(0),
            ]

    class TestSingleMarksNeedEvidenceToOpen:
        """single marks need evidence to open"""

        # A word-final apostrophe that no contraction rule caught sits after a
        # letter, so it may close a pair but never opens one. The four orderings
        # of such an apostrophe next to a pair, from the behaviour corpus.

        def test_does_not_let_a_word_final_apostrophe_shift_a_pair_after_it(self):
            """does not let a word-final apostrophe shift a pair after it"""
            assert roles_for_both("Mňa kedys’ zvádzal 'to' svet") == [unpaired, opening(0), closing(0)]
            assert roles_for_both("kedys’ a 'quoted bit' here") == [unpaired, opening(0), closing(0)]

        def test_leaves_a_word_final_apostrophe_after_a_pair_unpaired(self):
            """leaves a word-final apostrophe after a pair unpaired"""
            assert roles_for_both("Mňa 'to' zvádzal kedys’ svet") == [opening(0), closing(0), unpaired]
            assert roles_for_both("a 'quoted bit' and kedys’ here") == [opening(0), closing(0), unpaired]

        def test_closes_early_on_a_word_final_apostrophe_inside_the_pair(self):
            """closes early on a word-final apostrophe inside the pair"""
            # The known limitation: this apostrophe and a closing quote look the same.
            assert roles_for_both("'bol som tam kedys’ a vravím'") == [opening(0), closing(0), unpaired]

        def test_does_not_hold_double_marks_to_it(self):
            """does not hold double marks to it"""
            assert roles_for_both('a" tight open and close "b') == [opening(0), closing(0)]

    class TestSingleMarksNeedEvidenceToClose:
        """single marks need evidence to close"""

        # A single mark after a space and before a letter or a digit reads as an
        # opening or a word-initial apostrophe, such as a contracted year, so it
        # never closes.

        def test_does_not_pair_two_word_initial_marks(self):
            """does not pair two word-initial marks"""
            assert roles_for_both("In '89 and '90 we moved") == [unpaired, unpaired]

        def test_leaves_the_odd_mark_out_unpaired_rather_than_the_last_one(self):
            """leaves the odd mark out unpaired rather than the last one"""
            assert roles_for_both("INCHEBA '89 was the 'year'") == [unpaired, opening(0), closing(0)]

        def test_still_closes_on_a_mark_after_a_letter(self):
            """still closes on a mark after a letter"""
            assert roles_for_both("INCHEBA '89 was' the 'year'") == [
                opening(0),
                closing(0),
                opening(0),
                closing(0),
            ]

        def test_does_not_hold_double_marks_to_it_when_no_closing_mark_follows(self):
            """does not hold double marks to it when no closing mark follows"""
            # The second mark is after a space and before a letter, yet it closes:
            # nothing later on the line shows a nesting.
            assert roles_for_both('"a "b c') == [opening(0), closing(0)]

    class TestDepth:
        """depth"""

        def test_gives_an_unpaired_token_no_depth(self):
            """gives an unpaired token no depth"""
            assert roles_for('"') == [unpaired]

        def test_does_not_count_an_abandoned_candidate_towards_the_depth_of_a_later_pair(self):
            """does not count an abandoned candidate towards the depth of a later pair"""
            # '89 stays on the stack, unpaired; 'year' encloses nothing and sits at depth 0.
            assert roles_for_both("'89 then 'year'") == [unpaired, opening(0), closing(0)]

        class TestUnclosedDoubleOpenings:
            """unclosed double openings"""

            def test_count_as_a_level_for_the_pairs_after_them(self):
                """count as a level for the pairs after them"""
                assert roles_for_both("\"He said 'hello' and left") == [unpaired, opening(1), closing(1)]
                assert roles_for_both("He said \"look at 'this' and 'that' now") == [
                    unpaired,
                    opening(1),
                    closing(1),
                    opening(1),
                    closing(1),
                ]

            def test_do_not_count_for_a_pair_before_them(self):
                """do not count for a pair before them"""
                assert roles_for_both("'Hey' he said \"stop and 'go'") == [
                    opening(0),
                    closing(0),
                    unpaired,
                    opening(1),
                    closing(1),
                ]

            def test_end_with_the_line(self):
                """end with the line"""
                assert roles_for('"First line\nand "second" line') == [unpaired, opening(0), closing(0)]

            def test_do_not_include_a_stray_closing_mark(self):
                """do not include a stray closing mark"""
                assert roles_for('He said hello" and "world" here') == [unpaired, opening(0), closing(0)]

            def test_do_not_include_an_unclosed_single_mark_which_may_be_an_apostrophe(self):
                """do not include an unclosed single mark, which may be an apostrophe"""
                assert roles_for_both('\'He said "hello" and left') == [unpaired, opening(0), closing(0)]

        def test_still_counts_a_real_enclosing_pair(self):
            """still counts a real enclosing pair"""
            assert roles_for_both("\"'89 then 'year'\"") == [
                opening(0),
                unpaired,
                opening(1),
                closing(1),
                closing(0),
            ]


class TestPairquotetokensMisreadPrimes:
    """pairQuoteTokens: misread primes"""

    def test_pairs_a_prime_with_a_mark_after_a_bracket_a_double_mark_or_a_comma(self):
        """pairs a prime with a mark after a bracket, a double mark or a comma"""
        for before in ["(", "[", "{", '"', "„", "“", "”", "«", "»", ","]:
            roles = roles_with_primes(f"{before}'Konference 2020{P}")
            assert [role["role"] for role in roles[-2:]] == ["open", "close"]

    def test_pairs_a_leftover_opening_mark_with_the_prime_after_it(self):
        """pairs a leftover opening mark with the prime after it"""
        assert roles_with_primes(f"He sold 'Konference 2020{P} today") == [opening(0), closing(0)]

    def test_pairs_a_prime_with_the_leftover_closing_mark_after_it(self):
        """pairs a prime with the leftover closing mark after it"""
        assert roles_with_primes(f"Here are 30{P}bucks' today") == [opening(0), closing(0)]

    def test_nests_the_rebuilt_pair_by_depth_and_what_it_encloses_one_level_deeper(self):
        """nests the rebuilt pair by depth, and what it encloses one level deeper"""
        assert roles_with_primes(f'"I sold \'Konference 2020{P} today"') == [
            opening(0),
            opening(1),
            closing(1),
            closing(0),
        ]
        assert roles_with_primes(f'\'Konference "Praha" 2020{P} today') == [
            opening(0),
            opening(1),
            closing(1),
            closing(0),
        ]

    def test_leaves_a_prime_with_no_leftover_mark_beside_it_a_prime(self):
        """leaves a prime with no leftover mark beside it a prime"""
        assert roles_with_primes(f"He was 6{P} tall") == [unpaired]

    def test_does_not_let_a_rebuilt_pair_cross_a_pair(self):
        """does not let a rebuilt pair cross a pair"""
        assert roles_with_primes(f'\'a "b 2020{P} c"') == [unpaired, opening(0), unpaired, closing(0)]

    def test_does_not_pair_across_a_line_break(self):
        """does not pair across a line break"""
        assert roles_with_primes(f"'Konference\n2020{P}") == [unpaired, unpaired]
