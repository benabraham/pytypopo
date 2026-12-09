"""
Helpers shared by the quote test files.

Port of tests/punctuation/quotes/helpers.js from typopo. Kept out of the test_*.py files: importing a test
file registers its tests again.
"""

from pytypopo.const import NBSP
from tests.conftest import expand_pair_variants, t, transform_test_set

DOUBLE_QUOTES_FALSE_POSITIVES = {
    "č., s., fol., str.,": "č., s., fol., str.,",
    f"Byl to {t.ooq}Karel{NBSP}IV.{t.coq}, ktery": f"Byl to {t.ooq}Karel{NBSP}IV.{t.coq}, ktery",
    f"Hey.{t.coq}": f"Hey.{t.coq}",
}


def transform_double_quote_set(test_set, locale_name):
    """Add the outer quote false positives to a unit set, then transform it for the locale."""
    return transform_test_set(test_set, locale_name, additional_sets=[DOUBLE_QUOTES_FALSE_POSITIVES])


def expand_groups(groups, variant_names):
    """
    Expand each group into the given variants, with the group's own options for each;
    a group leaves a variant out with `variant_name: None`.
    """
    expanded = {}
    for group in groups:
        variants = {
            name: group.get(name) or {} for name in variant_names if not (name in group and group[name] is None)
        }
        expanded.update(expand_pair_variants(group["cases"], variants))
    return expanded
