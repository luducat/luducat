# This file is part of luducat. License: GPL-3.0-or-later. Contact: luducat@trinity2k.net
# content_lists.py

"""Score lists of the content filter: `field:value:score` lines, the file name says which score.

Bundled lists load first, the user's after them, so a user rule replaces a bundled one. The lists
hold vocabulary that must never reach a log: a skipped line is named by file and number only.
"""

import logging
import os
import re
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, NamedTuple

from .config import get_config_dir

logger = logging.getLogger(__name__)

AXIS_SEXUAL = "sexual"
AXIS_VIOLENCE = "violence"
# Marks that name a level directly: hidden from that level on, whatever
# the reason
AXIS_MODERATE = "moderate"
AXIS_STRICT = "strict"
_AXES = (AXIS_SEXUAL, AXIS_VIOLENCE, AXIS_MODERATE, AXIS_STRICT)

MAX_LIST_SCORE = 99

# What publisher and developer rules add to one game, taken together
NAME_SCORE_MIN = -20
NAME_SCORE_MAX = 30
_NAME_KEYS = frozenset({"publishers", "developers"})

# A rule of -10 or lower for a maker or a single game vouches for the game;
# a smaller minus is a nudge.  A category (genre, theme, tag) never vouches,
# or one line for a genre would mark every game of that genre as known.
VOUCHING_SCORE = -10
_VOUCHING_KEYS = _NAME_KEYS | {"franchise", "series", "title"}

# Removed from the end of publisher and developer names before comparing
_LEGAL_SUFFIXES = frozenset({
    "inc", "incorporated", "llc", "ltd", "limited", "gmbh", "corp",
    "corporation", "co", "plc", "ag", "ab", "oy", "bv", "sa", "sl", "srl",
    "sas", "pty", "kg", "kk",
})
_COMPANY_PREFIX = "company:"
_APOSTROPHES = str.maketrans({"\u2019": "'", "\u2018": "'", "`": "'"})

_BUNDLED_DIR = Path(__file__).parent.parent / "assets" / "contentfilter"
_USER_DIR_NAME = "contentfilter"
_EXAMPLE_NAME = "sexual-example.txt"

_MAX_FILE_BYTES = 2 * 1024 * 1024
_MAX_LINE_CHARS = 300
# The score closes the rule; a note may follow it:  field:value:+10  # why
_RULE_END = re.compile(r":\s*([+-]?\d{1,2})\s*(?:#.*)?$")

_ELEMENT, _WORD, _EXACT = "element", "word", "exact"

# Field name in a list -> (metadata key, how the value is compared)
_FIELDS: dict[str, tuple[str, str]] = {
    "genre": ("genres", _ELEMENT), "genres": ("genres", _ELEMENT),
    "theme": ("themes", _ELEMENT), "themes": ("themes", _ELEMENT),
    "tag": ("tags", _ELEMENT), "tags": ("tags", _ELEMENT),
    "publisher": ("publishers", _ELEMENT), "publishers": ("publishers", _ELEMENT),
    "developer": ("developers", _ELEMENT), "developers": ("developers", _ELEMENT),
    "franchise": ("franchise", _ELEMENT), "franchises": ("franchise", _ELEMENT),
    "series": ("series", _ELEMENT),
    "title": ("title", _WORD),
    "game": ("title", _EXACT),
}

_EXAMPLE_TEXT = """\
# luducat content filter: your own score lists
#
# Every .txt file in this folder whose name starts with "sexual",
# "violence", "moderate" or "strict" is read when luducat starts. The file
# name says what its lines change:
#   sexual-...    the sexual-content score (every level looks at it)
#   violence-...  the violence score (only strict looks at it)
#   moderate-...  hidden from the moderate level on: +80 for a series
#                 keeps it off the screen there, whatever else is known
#   strict-...    the same for the strict level only
#
# One rule per line:   field:value:score
#   field   genre, theme, tag, publisher, developer, franchise, series,
#           title (whole words anywhere in the title),
#           game (the whole title)
#   value   upper and lower case do not matter
#   score   a whole number from -99 to +99; plus raises, minus lowers
#
# Publishers and developers are hints: together they add at most +30 to a
# game and take off at most 20, whatever the lines say. Write their names
# without "Inc.", "LLC", "GmbH" and the like; those are ignored anyway.
#
# A note may follow a rule on the same line:  publisher:example:+10  # why
#
# A game about which nothing is known is hidden from the moderate level on.
# A rule of -10 or lower for a publisher, developer, franchise or title
# tells luducat that the game is known and harmless; -5 is only a nudge.
#
# Examples (remove the # in front to use one):
# publisher:example games ltd:+25
# franchise:example quest:-40
# game:example quest 3: the return:+25
#
# A rule here replaces a bundled rule for the same field and value.
"""


class ListScores(NamedTuple):
    """What the lists say about one game."""

    sexual: int     # -99..+99
    violence: int   # -99..+99
    vouched: bool   # a rule for a maker or a single game says it is known
    strict: int     # 0..99, the "not at strict" mark
    moderate: int   # 0..99, the "not from moderate on" mark


@dataclass(slots=True)
class _AxisRules:
    """Rules of one score."""

    # metadata key -> value -> score
    element: dict[str, dict[str, int]] = field(default_factory=dict)
    # whole title -> score
    exact: dict[str, int] = field(default_factory=dict)
    # phrase -> (pattern, score)
    word: dict[str, tuple[re.Pattern, int]] = field(default_factory=dict)
    # All word patterns in one: most titles match none, and one search beats a hundred
    word_any: re.Pattern | None = None

    def keys(self) -> set[str]:
        used = set(self.element)
        if self.exact or self.word:
            used.add("title")
        return used


_rules: dict[str, _AxisRules] | None = None


def _user_dir() -> Path:
    return get_config_dir() / _USER_DIR_NAME


def reload_score_lists() -> None:
    global _rules
    _rules = _load()


def ensure_user_list_dir() -> Path:
    """Create the user's list folder with a commented example on first use, never touching an
    existing one: the example invites edits."""
    target = _user_dir()
    if target.exists():
        return target
    try:
        target.mkdir(parents=True, mode=0o700)
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=target, delete=False, suffix=".tmp"
        ) as tmp:
            tmp.write(_EXAMPLE_TEXT)
        os.replace(tmp.name, target / _EXAMPLE_NAME)
    except OSError as e:
        logger.error("Could not create the content list folder %s: %s", target, e)
    return target


def list_scores(sources: Any) -> ListScores:
    """Sum of the matching rules for one game, per list kind, within -99..+99."""
    rules = _get_rules()
    nothing = ListScores(0, 0, False, 0, 0)
    if not isinstance(sources, dict):
        return nothing

    wanted = set().union(*(rules[axis].keys() for axis in _AXES))
    values = _collect_values(sources, wanted) if wanted else {}
    if not values:
        return nothing

    sexual, sexual_vouched = _match(rules[AXIS_SEXUAL], values)
    violence, violence_vouched = _match(rules[AXIS_VIOLENCE], values)
    strict, strict_vouched = _match(rules[AXIS_STRICT], values)
    moderate, moderate_vouched = _match(rules[AXIS_MODERATE], values)
    return ListScores(
        _clamp(sexual), _clamp(violence),
        sexual_vouched or violence_vouched or strict_vouched or moderate_vouched,
        max(0, _clamp(strict)),
        max(0, _clamp(moderate)),
    )


def _clamp(total: int) -> int:
    return max(-MAX_LIST_SCORE, min(MAX_LIST_SCORE, total))


def _get_rules() -> dict[str, _AxisRules]:
    if _rules is None:
        reload_score_lists()
    return _rules


def _plain(value: str) -> str:
    return value.strip().lower().translate(_APOSTROPHES)


def _company_name(value: str) -> str:
    """A publisher or developer name without its legal form:
    "Example Games, Inc." and "example games LLC" both give "example games"."""
    name = _plain(value)
    if name.startswith(_COMPANY_PREFIX):
        name = name[len(_COMPANY_PREFIX):].strip()
    words = name.split()
    while len(words) > 1:
        last = words[-1].strip(",.&").replace(".", "")
        if last and last not in _LEGAL_SUFFIXES:
            break
        words.pop()
    if words:
        words[-1] = words[-1].rstrip(",&") or words[-1]
    return " ".join(words) or name


def _collect_values(sources: dict, wanted: set[str]) -> dict[str, set[str]]:
    values: dict[str, set[str]] = {}
    for metadata in sources.values():
        if not isinstance(metadata, dict):
            continue
        for key in wanted:
            raw = metadata.get(key)
            items = raw if isinstance(raw, list) else [raw]
            for item in items:
                if isinstance(item, str) and item.strip():
                    text = (_company_name(item) if key in _NAME_KEYS
                            else _plain(item))
                    values.setdefault(key, set()).add(text)
    return values


def _match(rules: _AxisRules, values: dict[str, set[str]]) -> tuple[int, bool]:
    """Sum of the matching rules, and whether one of them vouches for the
    game.  A rule that raises the score is suspicion, not a statement."""
    total = 0
    named = 0
    vouched = False
    for key, scores in rules.element.items():
        for value in values.get(key, ()):
            if value in scores:
                score = scores[value]
                if key in _NAME_KEYS:
                    named += score
                else:
                    total += score
                vouched = vouched or (score <= VOUCHING_SCORE and key in _VOUCHING_KEYS)
    titles = values.get("title", ())
    for title in titles:
        if title in rules.exact:
            total += rules.exact[title]
            vouched = vouched or rules.exact[title] <= VOUCHING_SCORE
    if rules.word_any is not None and any(rules.word_any.search(title) for title in titles):
        for pattern, score in rules.word.values():
            if any(pattern.search(title) for title in titles):
                total += score
                vouched = vouched or score <= VOUCHING_SCORE
    # A name is a hint about a game, not a verdict on it
    total += max(NAME_SCORE_MIN, min(NAME_SCORE_MAX, named))
    return total, vouched


def _load() -> dict[str, _AxisRules]:
    rules = {axis: _AxisRules() for axis in _AXES}
    for folder in (_BUNDLED_DIR, _user_dir()):
        try:
            files = sorted(p for p in folder.iterdir()
                           if p.is_file() and p.suffix.lower() == ".txt")
        except FileNotFoundError:
            if folder == _BUNDLED_DIR:
                logger.error("Bundled content lists missing: %s", folder)
            continue
        except OSError as e:
            logger.error("Content lists in %s not read: %s", folder, type(e).__name__)
            continue
        for path in files:
            axis = _axis_of(path.name)
            if axis is None:
                logger.warning(
                    "Content list %s ignored: the name must start with "
                    "\"sexual\", \"violence\", \"moderate\" or \"strict\"",
                    path.name,
                )
                continue
            _read_file(path, rules[axis])
    for axis_rules in rules.values():
        if axis_rules.word:
            axis_rules.word_any = re.compile(
                "|".join(f"(?:{p.pattern})" for p, _ in axis_rules.word.values()))
    return rules


def _axis_of(name: str) -> str | None:
    lowered = name.lower()
    for axis in _AXES:
        if lowered.startswith(axis):
            return axis
    return None


def _read_file(path: Path, rules: _AxisRules) -> None:
    try:
        if path.stat().st_size > _MAX_FILE_BYTES:
            logger.warning("Content list %s ignored: larger than %d bytes",
                           path.name, _MAX_FILE_BYTES)
            return
        # utf-8-sig: Windows editors save a byte order mark that would spoil the first rule
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as e:
        logger.warning("Content list %s ignored: %s", path.name, type(e).__name__)
        return

    for number, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        problem = _add_rule(line, rules)
        if problem:
            # Never the line itself: the lists hold explicit vocabulary
            logger.warning("Content list %s, line %d skipped: %s",
                           path.name, number, problem)


def _add_rule(line: str, rules: _AxisRules) -> str | None:
    """Parse one rule into `rules`; return what is wrong with it, if anything."""
    if len(line) > _MAX_LINE_CHARS:
        return "line too long"
    end = _RULE_END.search(line)
    if not end:
        return "expected field:value:score, the score a whole number from -99 to +99"
    score_text = end.group(1)
    name, _, value = line[:end.start()].partition(":")
    name = name.strip().lower()
    value = _plain(value)
    if name not in _FIELDS:
        return "unknown field"
    if not value:
        return "empty value"

    score = int(score_text)
    key, mode = _FIELDS[name]
    if key in _NAME_KEYS:
        value = _company_name(value)
    if mode == _ELEMENT:
        rules.element.setdefault(key, {})[value] = score
    elif mode == _EXACT:
        rules.exact[value] = score
    else:
        # Lookarounds instead of \\b: a value may start or end with punctuation
        pattern = re.compile(r"(?<!\w)" + re.escape(value) + r"(?!\w)")
        rules.word[value] = (pattern, score)
    return None
