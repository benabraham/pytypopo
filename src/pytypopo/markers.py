"""
Unicode Private Use Area markers for temporary replacements.

Port of src/markers.js from typopo (3.2.0).

Unicode allocation:
- U+E000 - U+E0FF: test tokens
- U+E100 - U+E1FF: processing marks (this file)
- U+E200 - U+F8FF: exception markers (emails, URLs, filenames)

These markers are used internally during text processing to temporarily
mark positions where specific characters should be placed.
"""

from types import SimpleNamespace

m = SimpleNamespace(
    # Quotes, primes, apostrophes - U+E100 range
    apos="",
    single_prime="",
    double_prime="",
    # Quote pairs by nesting level, the locale picks the glyphs: outer, inner
    oiq="",  # opening inner quote
    ciq="",  # closing inner quote
    # U+E105, U+E106: free (a leftover single mark is an apostrophe)
    ooq="",  # opening outer quote
    coq="",  # closing outer quote
    ooq_unpaired="",  # an unpaired double mark, placed as an outer quote
    coq_unpaired="",
    # Punctuation
    en_dash="",
    # U+E10C: free
    # Letters that must not be mistaken for punctuation
    mla="",  # U+02BC modifier letter apostrophe
)

# Exception marker constants and helpers
# Used for protecting emails, URLs, and filenames during processing
EXCEPTION_BASE = 0xE200
EXCEPTION_MAX = 0xF8FF
MAX_EXCEPTIONS = EXCEPTION_MAX - EXCEPTION_BASE + 1  # 5,888


def get_exception_marker(index):
    """
    Get a PUA marker character for a given exception index.

    Args:
        index: The exception index (0-based)

    Returns:
        A single PUA character marker

    Raises:
        ValueError: If index exceeds the PUA limit
    """
    code_point = EXCEPTION_BASE + index
    if code_point > EXCEPTION_MAX:
        raise ValueError(
            f"Exception index {index} exceeds PUA limit (max {MAX_EXCEPTIONS}). "
            "Text contains too many exceptions (emails/URLs/filenames). "
            "Consider processing the text in smaller chunks."
        )
    return chr(code_point)


def get_exception_index(marker):
    """
    Get the exception index from a PUA marker character.

    Args:
        marker: A single PUA character marker

    Returns:
        The exception index (0-based)
    """
    return ord(marker) - EXCEPTION_BASE
