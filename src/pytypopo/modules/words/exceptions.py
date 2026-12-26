"""
Exception handling for URLs, emails, and filenames.

These elements should be protected from typography modifications.

Port of src/modules/words/exceptions.js from typopo.
"""

import re

from pytypopo.markers import get_exception_marker

# Email pattern - matches standard email addresses
# Supports: local+tag@domain.co.uk format with various TLDs
EMAIL_PATTERN = r"[a-zA-Z0-9\+\.\_%\-]{1,256}@[a-zA-Z0-9][a-zA-Z0-9\-]{0,64}(?:\.[a-zA-Z0-9][a-zA-Z0-9\-]{0,25})+"

# URL pattern - matches HTTP/HTTPS URLs with optional paths, queries, and fragments
# Supports: protocols, authentication, domains, IPs, ports, paths, query strings, anchors
# TLD list covers common extensions plus country codes
_TLD_LIST = (
    r"(?:aero|arpa|asia|agency|a[cdefgilmnoqrstuwxz])|"
    r"(?:biz|b[abdefghijmnorstvwyz])|"
    r"(?:cat|cloud|com|company|coop|c[acdfghiklmnoruvxyz])|"
    r"(?:dev|d[ejkmoz])|"
    r"(?:edu|e[cegrstu])|"
    r"f[ijkmor]|"
    r"(?:gov|guide|g[abdefghilmnpqrstuwy])|"
    r"h[kmnrtu]|"
    r"(?:info|int|i[delmnoqrst])|"
    r"(?:jobs|j[emop])|"
    r"k[eghimnrwyz]|"
    r"l[abcikrstuvy]|"
    r"(?:mil|mobi|museum|m[acdghklmnopqrstuvwxyz])|"
    r"(?:name|net|n[acefgilopruz])|"
    r"(?:org|om|one)|"
    r"(?:pro|p[aefghklmnrstwy])|"
    r"qa|r[eouw]|"
    r"(?:shop|store|s[abcdeghijklmnortuvyz])|"
    r"(?:tel|travel|team|t[cdfghjklmnoprtvwz])|"
    r"u[agkmsyz]|"
    r"v[aceginu]|"
    r"(?:work|w[fs])|"
    r"(?:xyz)|"
    r"y[etu]|"
    r"z[amw]"
)

# IPv4 address pattern
_IPV4_PATTERN = (
    r"(?:25[0-5]|2[0-4][0-9]|[0-1][0-9]{2}|[1-9][0-9]|[1-9])\."
    r"(?:25[0-5]|2[0-4][0-9]|[0-1][0-9]{2}|[1-9][0-9]|[1-9]|0)\."
    r"(?:25[0-5]|2[0-4][0-9]|[0-1][0-9]{2}|[1-9][0-9]|[1-9]|0)\."
    r"(?:25[0-5]|2[0-4][0-9]|[0-1][0-9]{2}|[1-9][0-9]|[0-9])"
)

# What JavaScript's \s matches, spelled out since the patterns are compiled with re.ASCII
_SPACE = r"\t-\r \u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\ufeff"

# URL encoded char or allowed URL characters
_URL_CHAR = r"[a-zA-Z0-9\$\-\_\.\+\!\*\'\(\)\,\;\?\&\=]|(?:%[a-fA-F0-9]{2})"

# Full URL pattern
URL_PATTERN = (
    # Protocol (optional but commonly present)
    r"(?:(?:https?|rtsp)://"
    # Optional authentication (user:pass@)
    rf"(?:(?:{_URL_CHAR}){{1,64}}(?::(?:{_URL_CHAR}){{1,25}})?@)?)?"
    # Domain or IP address
    r"(?:"
    # Domain name with TLD
    rf"(?:[a-zA-Z0-9][a-zA-Z0-9\-]{{0,64}}\.)+(?:{_TLD_LIST})"
    r"|"
    # Or IPv4 address
    rf"{_IPV4_PATTERN}"
    r")"
    # Optional port
    r"(?::\d{1,5})?"
    # Then either a path, query or fragment, or the end of the host
    r"(?:[/?#](?:"
    # A quoted value may hold spaces: ?q="two words"
    rf'="(?![{_SPACE}])[^"\r\n]*(?<![{_SPACE}])"'
    rf"|='(?![{_SPACE}])[^'\r\n]*(?<![{_SPACE}])'"
    # Otherwise it runs to the next space
    rf"|[^{_SPACE}<>]"
    r")*|\b|$)"
)

# Filename pattern - matches common file extensions
# File extensions cover: source code, documents, images, archives, etc.
_FILE_EXTENSIONS = (
    r"ai|asm|bat|bmp|c|cpp|cs|css|csv|dart|doc|docx|exe|gif|go|html|ics|"
    r"java|jpeg|jpg|js|json|key|kt|less|lua|log|md|mp4|odp|ods|odt|pdf|php|pl|png|ppt|pptx|psd|"
    r"py|r|rar|rb|rs|scala|scss|sh|svg|sql|swift|tar\.gz|tar|tex|tiff|ts|txt|vbs|xml|xls|xlsx|"
    r"yaml|yml|zip"
)
FILENAME_PATTERN = rf"\b[a-zA-Z0-9_%\-]+\.(?:{_FILE_EXTENSIONS})\b"

# Whatever starts first in the text wins, and at the same position emails go before URLs, URLs before filenames.
# re.ASCII gives \b, \d and case folding the meaning they have in JavaScript.
_EXCEPTION_RE = re.compile(
    rf"(?P<email>{EMAIL_PATTERN})|(?P<url>{URL_PATTERN})|(?P<filename>{FILENAME_PATTERN})",
    re.IGNORECASE | re.ASCII,
)

_CLOSING_PUNCTUATION = ".,:;!?…“”„‘’‚‛«»‹›′″–—"
_STRAIGHT_QUOTES = "\"'`´"
_OPENING_BRACKETS = {")": "(", "]": "[", "}": "{"}


def _closes_value(url, quote):
    """Tell whether the trailing quote closes a quoted value, as in ?q="x"."""
    return re.search(f"={quote}[^{quote}]*{quote}$", url) is not None


def _is_outside_url(url, before):
    """Tell whether the last character of a URL match belongs to the sentence around the URL."""
    last = url[-1]

    if last in _CLOSING_PUNCTUATION:
        return True

    if last in _STRAIGHT_QUOTES:
        return url.count(last) % 2 == 1 or (before == last and not _closes_value(url, last))

    if last in _OPENING_BRACKETS:
        return url.count(last) > url.count(_OPENING_BRACKETS[last])

    return False


def _trim_url(url, before):
    """
    Leave outside a URL the trailing characters that belong to the sentence around it.

    Assumptions and Limitations
    A URL that really ends in punctuation loses it from the exception. A trailing straight quote is part of the
    URL when it has a partner there. It is left outside when the same quote stands right before the URL, unless
    it closes a quoted value.

    Example
    "https://a.com/?q="x"". → https://a.com/?q="x"

    Args:
        url: URL match, running up to the next space
        before: character preceding the URL, empty at the start of the text

    Returns:
        The URL itself
    """
    while _is_outside_url(url, before):
        url = url[:-1]
    return url


def exclude_exceptions(text):
    """
    Replace emails, URLs and filenames with markers, so that no fix changes them.

    The text is scanned once, left to right, and whatever starts first wins: an email or a filename inside a URL
    stays part of that URL.

    Args:
        text: Input text to process

    Returns:
        Dict with:
            - processed_text: Text with markers
            - exceptions: List of the original strings the markers stand for

    Raises:
        ValueError: If the text holds more exceptions than there are markers (see markers.MAX_EXCEPTIONS)
    """
    exceptions = []

    def replace(match):
        found = match.group()
        before = text[max(match.start() - 1, 0) : match.start()]
        exception = _trim_url(found, before) if match.lastgroup == "url" else found
        exceptions.append(exception)
        return get_exception_marker(len(exceptions) - 1) + found[len(exception) :]

    processed_text = _EXCEPTION_RE.sub(replace, text)

    return {
        "processed_text": processed_text,
        "exceptions": exceptions,
    }


def place_exceptions(text, exceptions):
    """
    Restore original exceptions in text by replacing their markers.

    Args:
        text: Text with markers
        exceptions: List of original exception strings

    Returns:
        Text with markers replaced by original exceptions
    """
    for i, exception in enumerate(exceptions):
        text = text.replace(get_exception_marker(i), exception)
    return text
