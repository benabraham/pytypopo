"""
Tests for processing and exception markers.

Port of the marker constants and helpers in src/markers.js from typopo.
"""

import pytest

from pytypopo.markers import MAX_EXCEPTIONS, get_exception_index, get_exception_marker, m

# Codepoints must stay identical to typopo: cross-tests feed raw markers into Python functions
MARKER_CODEPOINTS = {
    "apos": 0xE100,
    "single_prime": 0xE101,
    "double_prime": 0xE102,
    "oiq": 0xE103,
    "ciq": 0xE104,
    "ooq": 0xE107,
    "coq": 0xE108,
    "ooq_unpaired": 0xE109,
    "coq_unpaired": 0xE10A,
    "en_dash": 0xE10B,
    "mla": 0xE10D,
}


@pytest.mark.parametrize(("name", "codepoint"), MARKER_CODEPOINTS.items())
def test_marker_codepoint(name, codepoint):
    """Each processing marker keeps its typopo codepoint."""
    assert getattr(m, name) == chr(codepoint)


def test_max_exceptions():
    """The exception range U+E200 - U+F8FF holds 5,888 markers."""
    assert MAX_EXCEPTIONS == 5888


def test_exception_marker_starts_at_base():
    """Index 0 maps to U+E200."""
    assert get_exception_marker(0) == ""


def test_exception_marker_round_trip():
    """An index survives marker and back conversion."""
    assert get_exception_index(get_exception_marker(42)) == 42


def test_exception_marker_last_in_range():
    """The last index maps to U+F8FF."""
    assert get_exception_marker(MAX_EXCEPTIONS - 1) == ""


def test_exception_marker_past_limit_raises():
    """An index past the PUA range is refused."""
    with pytest.raises(ValueError, match="exceeds PUA limit"):
        get_exception_marker(MAX_EXCEPTIONS)
