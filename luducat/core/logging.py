# This file is part of luducat. License: GPL-3.0-or-later. Contact: luducat@trinity2k.net
# logging.py

"""Log formatting, secret redaction and the in-app memory handler."""

import logging
import re
from collections import deque
from collections.abc import Callable

# ANSI color codes
_RESET = "\033[0m"
_DIM = "\033[2m"
_YELLOW = "\033[93m"
_RED = "\033[91m"


class ColoredFormatter(logging.Formatter):
    """Formatter that colors log output by level.

    DEBUG is dimmed, WARNING is yellow, ERROR/CRITICAL is red.
    INFO is uncolored.
    """

    def format(self, record: logging.LogRecord) -> str:
        message = super().format(record)

        if record.levelno >= logging.ERROR:
            return f"{_RED}{message}{_RESET}"
        elif record.levelno >= logging.WARNING:
            return f"{_YELLOW}{message}{_RESET}"
        elif record.levelno <= logging.DEBUG:
            return f"{_DIM}{message}{_RESET}"
        return message


# Names, not a secret; the prefixed form covers oauth_token, user_secret and similar.
_SECRET_NAMES = (  # nosec B105
    r"key|api_?key|access_token|webapi_token|refresh_token|id_token|token|"
    r"client_secret|password|passwd|sessionid|steamLoginSecure|authorization|"
    r"signature|x-amz-signature|x-amz-credential|awsaccesskeyid|sig|hmac|hdnts|__gda__|__token__|vanityurl|"
    r"[\w-]{0,64}[_-](?:token|secret)"
)
# A JWT needs no name to be caught: its header is base64 of '{"' (Epic, eyJ) or '{ "'
# (Steam, eyA). Bounded runs keep a long unbroken string from costing seconds.
_SECRET_PARAM_RE = re.compile(rf"(?i)(\b(?:{_SECRET_NAMES})=[\"']?)[^&\s\"'<>#]+")
_SECRET_FIELD_RE = re.compile(rf"(?i)([\"'](?:{_SECRET_NAMES})[\"']\s*:\s*[\"'])[^\"']*")
_AUTH_SCHEME_RE = re.compile(r"(?i)(\bbearer\s+|\bauthorization[\"']?\s*[:=]\s*[\"']?basic\s+)[\w.~+/=-]+")
_JWT_RE = re.compile(r"ey[JA][\w-]{8,2048}\.[\w-]{10,16384}\.[\w-]{0,4096}")
_SECRET_HINTS = ("key", "token", "secret", "passw", "sessionid", "steamloginsecure", "authoriz", "bearer",
                 "credential", "sig", "hmac", "hdnts", "__gda__", "vanityurl")
# A SteamID64 names a person; the last four digits stay so log lines can be told apart. Individual
# ids run up to 765612022...; a %XX escape before one (URL-encoded JSON) is no digit run.
_STEAM_ID_RE = re.compile(r"(?:(?<!\d)|(?<=%[0-9A-Fa-f]{2}))(76561(?:19|2[0-2]))\d{6}(\d{4})(?!\d)")
# The account's folder in the Steam client: its name is the 32-bit form of the same id
_STEAM_USERDATA_RE = re.compile(r"(?i)(userdata[\\/]+)\d+")


def redact_secrets(text: str) -> str:
    """Replace secret values in URLs, JSON and dict reprs with [REDACTED], mask Steam IDs."""
    text = _JWT_RE.sub("[REDACTED]", text)
    text = _STEAM_ID_RE.sub(r"\1******\2", text)
    text = _STEAM_USERDATA_RE.sub(r"\1<id>", text)
    lowered = text.lower()
    if not any(hint in lowered for hint in _SECRET_HINTS):
        return text
    text = _SECRET_PARAM_RE.sub(r"\1[REDACTED]", text)
    text = _SECRET_FIELD_RE.sub(r"\1[REDACTED]", text)
    return _AUTH_SCHEME_RE.sub(r"\1[REDACTED]", text)


_TB_FRAME_RE = re.compile(r'^[ |]*File ".*", line \d+')
_TB_MARKER_RE = re.compile(r"^[ |]*[~^]+\s*$")


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" |"))


def _redact_traceback(text: str) -> str:
    # The line quoted under a File line is source code (sorted(..., key=lambda ...)) and
    # stays readable; it is told apart by position and deeper indent, since exception
    # messages and ExceptionGroup members can be indented too.
    out, frame_indent = [], None
    for line in text.split("\n"):
        if frame_indent is not None and _indent(line) > frame_indent and not _TB_FRAME_RE.match(line):
            out.append(line)
        elif _TB_MARKER_RE.match(line):
            out.append(line)
        else:
            out.append(redact_secrets(line))
        frame_indent = _indent(line) if _TB_FRAME_RE.match(line) else None
    return "\n".join(out)


def _safe_str(value: object) -> str:
    try:
        return str(value)
    except Exception:  # an object whose __str__ fails must not take the log line with it
        return f"<unprintable {type(value).__name__}>"


class SecretRedactingFilter(logging.Filter):
    """Redacts the rendered message as a whole, since a secret can be split
    between format string and arguments (``key=%s``), and the exception text,
    where requests puts the full URL."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            rendered = record.getMessage()
        except Exception as e:
            # Filters run outside Handler.emit's error guard, so an escape here would reach the logging call.
            record.msg = redact_secrets(f"{_safe_str(record.msg)} [log arguments dropped: {type(e).__name__}]")
            record.args = None
        else:
            redacted = redact_secrets(rendered)
            if redacted != rendered:
                record.msg, record.args = redacted, None
        if record.exc_info and not record.exc_text:
            record.exc_text = _redact_traceback(logging.Formatter().formatException(record.exc_info))
        elif record.exc_text:
            record.exc_text = _redact_traceback(record.exc_text)
        return True


# ── Memory-backed handler for in-app log viewer ─────────────────────

class MemoryLogHandler(logging.Handler):
    """Buffered handler that stores log records in a capped deque.

    Installed at module level in main.py alongside StreamHandler.
    The UI log viewer reads from .records when opened.
    """

    def __init__(self, capacity: int = 5000):
        super().__init__()
        self.records: deque[logging.LogRecord] = deque(maxlen=capacity)
        self._callback: Callable | None = None

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)
        if self._callback:
            try:
                self._callback(record)
            # Never let callback errors break logging; logging them here would recurse.
            except Exception:  # nosec B110
                pass

    def set_callback(self, cb: Callable | None) -> None:
        self._callback = cb


_memory_handler: MemoryLogHandler | None = None


def get_memory_handler() -> MemoryLogHandler | None:
    """Return the global MemoryLogHandler instance, or None if not installed."""
    return _memory_handler


def install_memory_handler(capacity: int = 5000) -> MemoryLogHandler:
    """Create and return a MemoryLogHandler (singleton)."""
    global _memory_handler
    _memory_handler = MemoryLogHandler(capacity)
    return _memory_handler
