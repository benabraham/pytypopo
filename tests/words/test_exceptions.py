"""
Tests for exception handling: URL, email, and filename protection.

Port of tests/words/exceptions.test.js from typopo.
"""

import pytest

from pytypopo.markers import get_exception_marker
from pytypopo.modules.words.exceptions import exclude_exceptions, place_exceptions
from tests.conftest import t

# Test email addresses - should be excluded from processing
# From JS: emails array
EMAILS = [
    "john.doe@example.com",
    "jane_doe123@example.co.uk",
    "user.name+tag+sorting@example.com",
    "customer_service@sub.example.com",
    "no-reply@company.travel",
    "support@helpdesk.example.org",
    "admin@mailserver1.example.museum",
    "contact@company.example",
    "someone@host.com",
    "devs+info@example.com",
    "marketing@business.biz",
    "sales@company.jobs",
    "feedback@website.co.in",
    "info@example.aero",
    "newsletter@media.company",
    "user@subdomain.example.edu",
    "hr@recruitment.example",
    "legal@lawfirm.example",
    "inquiry@inbox.example.us",
    "webmaster@company.com",
    "service@example.co.in",
    "owner@domain.com",
    "registrar@domain.biz",
    "client@example.tel",
    "admin@127.0.0.1",
    "postmaster@example.net",
    "alerts@sub.example.info",
    "user1@example.com",
    "firstname.lastname@example.com",
    "anonymous@company.qa",
    "firstname+lastname@domain.name",
    "bot123@host.mobi",
    "events@community.travel",
    "staff@support.example",
    "qa@example.test",
    "notifications@example.org",
    "abuse@provider.com",
    "info@charity.co",
    "order@example.shop",
    "management@corporate.us",
    "user-service@domain.pro",
    "admin@domain.tel",
    "system@example.global",
    "user.name@organization.ai",
    "developer@example.code",
    "dev@example.dev",
    "owner@platform.biz",
    "contact@api.net",
    "sales@website.co",
    "test.account@domain.com",
    "billing@company.travel",
]

# Test URLs - should be excluded from processing
# From JS: urls array
URLS = [
    "http://example.com",
    "https://example.com",
    "http://www.example.com",
    "https://subdomain.example.co.uk",
    "https://example.com:8080/path/to/resource",
    "https://example.com/#fragment",
    "https://192.168.1.1",
    "https://www.example.com/path/to/resource?query=string#fragment",
    "https://example.com/long/path/with/many/segments",
    "http://example.co.in",
    "http://example.travel",
    "http://example.travel:80",
    "https://127.0.0.1",
    "http://255.255.255.255",
    "https://example.museum",
    "http://sub.domain.example.com",
    "https://shop.example.com",
    "http://example.org/resource",
    "https://example.biz",
    "http://example.jobs",
    "https://www.example.edu",
    "http://subdomain.example.mobi",
    "https://example.info/resource?param=value",
    "http://123.45.67.89:8080",
    "http://example.com/~user",
    "http://example.com:3000/path/to/resource",
    "http://sub.example.com/resource?query=string",
    "https://shop.example.travel",
    "https://media.example.co.uk",
    "https://intranet.example.org",
    "http://api.example.net/v1/resources",
    "https://subnet.example.om",
    "http://cdn.example.aero",
    "http://example.tel",
    "https://example.tel",
    "http://example.qa/resource",
    "https://example.xyz/path/to/file",
    "http://123.123.123.123:9999",
    "https://example.com/path/with/many_segments",
    "https://store.example.dev",
    "http://example.dev/path/to/somewhere",
    "https://example.com:1234/complex/path?query=value&another=thing",
    "http://example.com:9090/resource",
    "http://test.example.net/resource/1",
    "https://www.example.com/resource/1?query=example",
    "https://blog.example.com/path/to/article",
    "http://example.com/resource_with_underscores",
    "http://longdomainname.example.info",
    "https://123.123.123.123",
    "http://www.example.net/resource/endpoint",
    "https://example.tv",
    "http://media.example.net",
    "https://example.work",
    "http://example.one",
    "https://cloud.example.ai",
    "https://example.company",
    "https://example.store",
    "http://shop.example.us",
    "https://sub.example.uk",
    "http://api.example.biz",
    "https://cdn.example.cloud",
    "https://support.example.com",
    "http://test.example.om/path",
    "https://mail.example.co",
    "https://www.example.travel/resource?query=string",
    "http://web.example.dev/file",
    "https://store.example.shop",
    "http://media.example.agency",
    "https://sub.example.team",
    "http://example.guide",
    "http://example.com/with/slashes",
    "http://example.com/with/slashes/",
    "http://example.com?query=string",
    "http://example.com/path/file.jpg",
    "http://www.example.org/file.zip",
    "https://sub.example.com/resource.php",
    "https://example.com?param1=value1&param2=value2",
]

# URLs that are one exception from start to end
URLS_WITH_QUOTES = [
    'https://tota.sk/?q="x"',
    "https://a.com/?q='x'",
    'www.tota.sk/?q="x"',
    'https://a.com?q="x"',
    'https://a.com/#"x"',
    'https://a.com/a"b"c',
    'https://a.com/?q=""',
    "https://a.com/?q=\"x\"&r='y'",
    'https://a.com/?q="two words"',
    "https://a.com/?q='two words'&r=1",
    'https://a.com/?m=john@example.com&q="x"',
    'https://a.com/?p=$&q="x"',
    "https://a.com/wiki/A_(b)",
]

# input -> the exceptions found in it
URL_BOUNDARIES = {
    'See https://a.com/?q="two words" here': ['https://a.com/?q="two words"'],
    "See https://a.com/x, then": ["https://a.com/x"],
    "See https://a.com/x...": ["https://a.com/x"],
    "(https://a.com/x).": ["https://a.com/x"],
    "[link](https://a.com/x)": ["https://a.com/x"],
    "<https://a.com/x>": ["https://a.com/x"],
    '"https://a.com/x"': ["https://a.com/x"],
    "'https://a.com/x'": ["https://a.com/x"],
    "'https://a.com/o'neil'": ["https://a.com/o'neil"],
    "`https://a.com/x`": ["https://a.com/x"],
    "“https://a.com/x”": ["https://a.com/x"],
    '"See https://a.com/?q="': ["https://a.com/?q="],
    '"https://a.com/?q="x" works"': ['https://a.com/?q="x"'],
    '"See https://a.com/?q="x""': ['https://a.com/?q="x"'],
    # a quoted value neither starts nor ends with a space
    "https://a.com/?q=' add 'word'": ["https://a.com/?q="],
    'https://a.com/?q="a and click "Find"': ['https://a.com/?q="a'],
}

# input -> output of the whole pipeline, in t.* tokens (run in tests/test_integration.py)
URL_SET = {
    **{url: url for url in URLS_WITH_QUOTES},
    **{f"See {url} here": f"See {url} here" for url in URLS_WITH_QUOTES},
    '"https://a.com/x"': f"{t.ooq}https://a.com/x{t.coq}",
    "'https://a.com/x'": f"{t.ooq}https://a.com/x{t.coq}",
    '"https://a.com/?q="x""': f'{t.ooq}https://a.com/?q="x"{t.coq}',
    'See (https://a.com/?q="x").': 'See (https://a.com/?q="x").',
}

# Test filenames - should be excluded from processing
# From JS: filenames array
FILENAMES = [
    "analysis.py",
    "analysis.r",
    "app.js",
    "archive.tar.gz",
    "archive.tar",
    "archive.zip",
    "avatar.png",
    "backup.rar",
    "book.pdf",
    "bootstrap.css",
    "calendar.ics",
    "chapter.odt",
    "chart.xls",
    "code.cpp",
    "code.java",
    "code.kt",
    "code.py",
    "code.rs",
    "code.scala",
    "codebase.ts",
    "codefile.cpp",
    "config.xml",
    "config.yaml",
    "configuration.yaml",
    "contract.docx",
    "data.cpp",
    "data.csv",
    "data.json",
    "data.sql",
    "data.yml",
    "database.sql",
    "database.yml",
    "dataset.csv",
    "design.ai",
    "design.psd",
    "diagram.xml",
    "diary.txt",
    "dockerfile.yml",
    "document.odt",
    "example.gif",
    "experiment.py",
    "file.asm",
    "file.doc",
    "function.cs",
    "function.kt",
    "guide.docx",
    "guide.pdf",
    "home.html",
    "homepage.html",
    "image.bmp",
    "image.gif",
    "image.jpg",
    "index.html",
    "index.php",
    "invoice.pdf",
    "lambda.js",
    "lambda.py",
    "layout.css",
    "log.txt",
    "logfile.log",
    "logo.svg",
    "manual.doc",
    "markdown.md",
    "maths.xls",
    "module.swift",
    "notes.txt",
    "notes.yaml",
    "package.json",
    "package.xml",
    "photo.jpeg",
    "photo.tiff",
    "picture.jpeg",
    "presentation.key",
    "presentation.odp",
    "presentation.pdf",
    "presentation.ppt",
    "presentation.pptx",
    "process.sh",
    "program.c",
    "program.py",
    "program.vbs",
    "project.asm",
    "project.swift",
    "python.py",
    "readme.md",
    "report.md",
    "report.odp",
    "report.pdf",
    "research.odt",
    "results.txt",
    "resume.doc",
    "screenshot.png",
    "script.js",
    "script.pl",
    "server.go",
    "setup.exe",
    "shell.sh",
    "solution.java",
    "spreadsheet.ods",
    "spreadsheet.xlsx",
    "style.css",
    "style.less",
    "style.scss",
    "stylesheet.css",
    "task.go",
    "test.asm",
    "test.sh",
    "test.swift",
    "testcase.rb",
    "textfile.txt",
    "thesis.pdf",
    "thesis.tex",
    "tutorial.py",
    "url_to_image_5.jpg",
    "url-to-image-5.jpg",
    "url%to%image%5.jpg",
    "video.mp4",
    "webapp.ts",
    "webapp.zip",
    "website.html",
    "website.php",
    "windows.bat",
]

# Text that should NOT be excluded (not URLs, emails, or filenames)
NON_EXCEPTIONS = [
    "Hello world",
    "This is a test.",
    "Price: $100",
    "Temperature: 25C",
    "Meeting at 3pm",
]


class TestExcludeExceptions:
    """Tests for excluding URLs, emails, and filenames from text."""

    @pytest.mark.parametrize("email", EMAILS)
    def test_exclude_email(self, email):
        """Email addresses should be replaced with placeholders."""
        text = f"Contact: {email} for info."
        result = exclude_exceptions(text)
        assert email not in result["processed_text"]
        assert email in result["exceptions"]
        assert get_exception_marker(0) in result["processed_text"]

    @pytest.mark.parametrize("url", URLS)
    def test_exclude_url(self, url):
        """URLs should be replaced with placeholders."""
        text = f"Visit {url} for more."
        result = exclude_exceptions(text)
        assert url not in result["processed_text"]
        assert url in result["exceptions"]
        assert get_exception_marker(0) in result["processed_text"]

    @pytest.mark.parametrize("filename", FILENAMES)
    def test_exclude_filename(self, filename):
        """Filenames should be replaced with placeholders."""
        text = f"Open {filename} to edit."
        result = exclude_exceptions(text)
        assert filename not in result["processed_text"]
        assert filename in result["exceptions"]
        assert get_exception_marker(0) in result["processed_text"]

    def test_exclude_multiple_exceptions(self):
        """Multiple exceptions should get unique placeholders."""
        text = "Email john@test.com or visit http://example.com and download file.pdf"
        result = exclude_exceptions(text)

        # All exceptions should be collected
        assert len(result["exceptions"]) == 3

        # Text should have placeholders instead of exceptions
        assert "john@test.com" not in result["processed_text"]
        assert "http://example.com" not in result["processed_text"]
        assert "file.pdf" not in result["processed_text"]

        # Placeholders should be present
        assert get_exception_marker(0) in result["processed_text"]
        assert get_exception_marker(1) in result["processed_text"]
        assert get_exception_marker(2) in result["processed_text"]

    def test_no_exceptions(self):
        """Text without exceptions should remain unchanged."""
        text = "This is plain text without any URLs or emails."
        result = exclude_exceptions(text)
        assert result["processed_text"] == text
        assert result["exceptions"] == []

    @pytest.mark.parametrize("non_exception", NON_EXCEPTIONS)
    def test_non_exception_preserved(self, non_exception):
        """Regular text should not be mistaken for exceptions."""
        result = exclude_exceptions(non_exception)
        assert result["processed_text"] == non_exception
        assert result["exceptions"] == []


class TestUrlBoundaries:
    """Tests for where a URL ends."""

    @pytest.mark.parametrize(("text", "expected"), URL_BOUNDARIES.items())
    def test_finds_url(self, text, expected):
        result = exclude_exceptions(text)
        assert result["exceptions"] == expected
        assert place_exceptions(result["processed_text"], result["exceptions"]) == text

    @pytest.mark.parametrize("url", URLS_WITH_QUOTES)
    def test_keeps_url_whole(self, url):
        assert exclude_exceptions(url)["exceptions"] == [url]


class TestPlaceExceptions:
    """Tests for restoring exceptions back into text."""

    @pytest.mark.parametrize("email", EMAILS)
    def test_restore_email(self, email):
        """Placeholders should be replaced with original emails."""
        placeholder_text = f"Contact: {get_exception_marker(0)} for info."
        exceptions = [email]
        result = place_exceptions(placeholder_text, exceptions)
        assert result == f"Contact: {email} for info."

    @pytest.mark.parametrize("url", URLS)
    def test_restore_url(self, url):
        """Placeholders should be replaced with original URLs."""
        placeholder_text = f"Visit {get_exception_marker(0)} for more."
        exceptions = [url]
        result = place_exceptions(placeholder_text, exceptions)
        assert result == f"Visit {url} for more."

    @pytest.mark.parametrize("filename", FILENAMES)
    def test_restore_filename(self, filename):
        """Placeholders should be replaced with original filenames."""
        placeholder_text = f"Open {get_exception_marker(0)} to edit."
        exceptions = [filename]
        result = place_exceptions(placeholder_text, exceptions)
        assert result == f"Open {filename} to edit."

    def test_restore_multiple_exceptions(self):
        """Multiple placeholders should be restored correctly."""
        placeholder_text = (
            f"Email {get_exception_marker(0)} or visit {get_exception_marker(1)} and download {get_exception_marker(2)}"
        )
        exceptions = ["john@test.com", "http://example.com", "file.pdf"]
        result = place_exceptions(placeholder_text, exceptions)
        assert result == "Email john@test.com or visit http://example.com and download file.pdf"

    def test_empty_exceptions(self):
        """Text without placeholders should remain unchanged."""
        text = "No placeholders here."
        result = place_exceptions(text, [])
        assert result == text


class TestExcludeAndRestoreRoundTrip:
    """Tests for exclude -> process -> restore workflow."""

    def test_roundtrip_single_email(self):
        """Excluding and restoring should return original text."""
        original = "Contact john@example.com today."
        excluded = exclude_exceptions(original)
        restored = place_exceptions(excluded["processed_text"], excluded["exceptions"])
        assert restored == original

    def test_roundtrip_single_url(self):
        """Excluding and restoring should return original text."""
        original = "Visit https://example.com for more."
        excluded = exclude_exceptions(original)
        restored = place_exceptions(excluded["processed_text"], excluded["exceptions"])
        assert restored == original

    def test_roundtrip_complex_text(self):
        """Complex text with multiple exception types should roundtrip correctly."""
        original = "Send email to user@mail.org, download report.pdf from https://files.example.com/docs"
        excluded = exclude_exceptions(original)
        restored = place_exceptions(excluded["processed_text"], excluded["exceptions"])
        assert restored == original

    def test_roundtrip_repeated_exception(self):
        """Same exception appearing multiple times should be handled."""
        original = "Visit http://example.com and http://example.com again."
        excluded = exclude_exceptions(original)
        restored = place_exceptions(excluded["processed_text"], excluded["exceptions"])
        assert restored == original

    def test_uppercase_variants(self):
        """Uppercase versions should also be handled."""
        original = "Visit HTTP://EXAMPLE.COM or email USER@DOMAIN.COM"
        excluded = exclude_exceptions(original)
        # Just check that exceptions are extracted
        assert len(excluded["exceptions"]) >= 1


class TestExceptionsComprehensive:
    """Comprehensive tests following JS test patterns."""

    @pytest.mark.parametrize("email", EMAILS[:10])  # Sample of emails
    def test_email_roundtrip(self, email):
        """Email should survive exclude/place roundtrip."""
        text = f"Contact {email} for details."
        excluded = exclude_exceptions(text)
        restored = place_exceptions(excluded["processed_text"], excluded["exceptions"])
        assert restored == text

    @pytest.mark.parametrize("url", URLS[:10])  # Sample of URLs
    def test_url_roundtrip(self, url):
        """URL should survive exclude/place roundtrip."""
        text = f"Visit {url} for more info."
        excluded = exclude_exceptions(text)
        restored = place_exceptions(excluded["processed_text"], excluded["exceptions"])
        assert restored == text

    @pytest.mark.parametrize("filename", FILENAMES[:10])  # Sample of filenames
    def test_filename_roundtrip(self, filename):
        """Filename should survive exclude/place roundtrip."""
        text = f"Open {filename} to edit."
        excluded = exclude_exceptions(text)
        restored = place_exceptions(excluded["processed_text"], excluded["exceptions"])
        assert restored == text

    def test_mixed_exceptions_roundtrip(self):
        """Mixed exception types should all survive roundtrip."""
        text = "Send to user@example.com, visit http://example.com, and read doc.pdf"
        excluded = exclude_exceptions(text)
        restored = place_exceptions(excluded["processed_text"], excluded["exceptions"])
        assert restored == text

    def test_test_string_not_excluded(self):
        """Plain text strings should not be excluded as exceptions."""
        # From JS: testExcludeExceptions - "just the string" should remain
        test_string = "just the string"
        text = f"{test_string} john@example.com {test_string} http://test.com {test_string}"
        excluded = exclude_exceptions(text)
        # Count occurrences of test_string in processed text
        assert excluded["processed_text"].count(test_string) == 3
