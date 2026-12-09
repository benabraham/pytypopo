"""
Character constants for pytypopo.

Port of src/const.js from typopo.
"""

# Letters - for regex character classes
# Non-Latin characters commonly used in supported locales
NON_LATIN_LOWERCASE = "áäčďéěíĺľňóôöőŕřšťúüűůýŷžабвгґдезіийклмнопрстуфъыьцчжшїщёєюях"
NON_LATIN_UPPERCASE = "ÁÄČĎÉĚÍĹĽŇÓÔÖŐŔŘŠŤÚÜŰŮÝŶŽАБВГҐДЕЗІИЙКЛМНОПРСТУФЪЫЬЦЧЖШЇЩЁЄЮЯХ"
NON_LATIN_CHARS = NON_LATIN_LOWERCASE + NON_LATIN_UPPERCASE
LOWERCASE_CHARS = "a-z" + NON_LATIN_LOWERCASE
UPPERCASE_CHARS = "A-Z" + NON_LATIN_UPPERCASE
ALL_CHARS = "a-z" + NON_LATIN_LOWERCASE + "A-Z" + NON_LATIN_UPPERCASE

# Spaces
SPACE = " "
NBSP = "\u00a0"  # Non-breaking space
HAIR_SPACE = "\u200a"  # Hair space
NARROW_NBSP = "\u202f"  # Narrow non-breaking space
SPACES = SPACE + NBSP + HAIR_SPACE + NARROW_NBSP

# Punctuation
TERMINAL_PUNCTUATION = r"\.\!\?"
SENTENCE_PAUSE_PUNCTUATION = r"\,\:\;"
SENTENCE_PUNCTUATION = SENTENCE_PAUSE_PUNCTUATION + TERMINAL_PUNCTUATION
OPENING_BRACKETS = r"\(\[\{"
CLOSING_BRACKETS = r"\)\]\}"
ELLIPSIS = "\u2026"  # Horizontal ellipsis
HYPHEN = "-"
EN_DASH = "\u2013"  # En dash
EM_DASH = "\u2014"  # Em dash
SLASH = "/"

# Symbols
DEGREE = "\u00b0"  # Degree sign
MULTIPLICATION_SIGN = "\u00d7"  # Multiplication sign
AMPERSAND = "&"
SECTION_SIGN = "\u00a7"  # Section sign
PARAGRAPH_SIGN = "\u00b6"  # Paragraph/pilcrow sign
COPYRIGHT = "\u00a9"  # Copyright sign
SOUND_RECORDING_COPYRIGHT = "\u2117"  # Sound recording copyright
REGISTERED_TRADEMARK = "\u00ae"  # Registered trademark
SERVICE_MARK = "\u2120"  # Service mark
TRADEMARK = "\u2122"  # Trademark
PLUS = "+"
MINUS = "\u2212"  # Minus sign (not hyphen)
PLUS_MINUS = "\u00b1"  # Plus-minus sign
PERCENT = "%"
PERMILLE = "\u2030"  # Per mille sign
PERMYRIAD = "\u2031"  # Per ten thousand sign
NUMBER_SIGN = "#"
NUMERO_SIGN = "\u2116"  # Numero sign

# Numbers
ROMAN_NUMERALS = "IVXLCDM"

# Quotes
#
# Adepts: marks that may be a quote, an apostrophe or a prime. Written as regex alternations,
# as in typopo's const.js. The double adepts include runs of single marks (typed as a sloppy double quote).
#   single: ‚ ' ‘ ’ ʼ ‛ ´ ` ′ ‹ ›
#   double: „ “ ” " « » ″, a run of ,, or ‚‚, a run of two or more of ‘ ’ ʼ ' ‹ › ′ ´ `
SINGLE_QUOTE_ADEPTS = "\u201a|'|\u2018|\u2019|\u02bc|\u201b|\u00b4|`|\u2032|\u2039|\u203a"
DOUBLE_QUOTE_ADEPTS = (
    "\u201e|\u201c|\u201d|\"|\u00ab|\u00bb|\u2033|,{2,}|\u201a{2,}|[\u2018\u2019\u02bc'\u2039\u203a\u2032\u00b4`]{2,}"
)
APOSTROPHE = "\u2019"  # Right single quotation mark (typographic apostrophe)
MODIFIER_LETTER_APOSTROPHE = "\u02bc"  # Modifier letter apostrophe (U+02BC)
SINGLE_PRIME = "\u2032"  # Prime
DOUBLE_PRIME = "\u2033"  # Double prime
BACKTICK = "`"

# Regex
# JS `.` leaves out all four line terminators, Python's only \n. Use this where typopo uses `.`
DOT = "[^\\n\\r\\u2028\\u2029]"
