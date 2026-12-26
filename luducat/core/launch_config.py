# This file is part of the luducat Project.
# License: GPL-3.0-or-later. Contact: luducat-project@trinity2k.net
#
"""One merge for a game's launch config: every writer sets and clears only its own keys (F3 of
Ada's review, 2026-12-09; key owners in plans/2026-12-09-launch-route-and-config.md).
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

# A game has one route: setting one of these drops the other.
ROUTE_KEYS = ("runner", "platform")
_SETTINGS_KEYS = frozenset({
    *ROUTE_KEYS, "launch_args", "working_dir", "environment",
})
# Set when a program is picked at launch, never by the settings tab.
PICKER_KEYS = frozenset({"executable", "wine_exe", "wine_binary"})


def settings_owns(key: str) -> bool:
    """Whether the settings tab writes this key; its Wine options are all wine_*."""
    return key in _SETTINGS_KEYS or (key.startswith("wine_") and key not in PICKER_KEYS)


def merge_launch_config(
    old: Mapping[str, Any] | None,
    changes: Mapping[str, Any],
    removed: Iterable[str] = (),
    *,
    by_settings: bool = False,
) -> dict[str, Any]:
    """The old config with `changes` set and `removed` dropped, as a new dict; ValueError when the
    settings tab clears a key it does not own."""
    merged = dict(old or {})
    for key in removed:
        if by_settings and not settings_owns(key):
            raise ValueError(f"the settings tab does not own {key!r}")
        merged.pop(key, None)
    if any(key in changes for key in ROUTE_KEYS):
        for key in ROUTE_KEYS:
            merged.pop(key, None)
    merged.update(changes)
    return merged
