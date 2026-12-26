# This file is part of the luducat Project.
# License: GPL-3.0-or-later. Contact: luducat-project@trinity2k.net
#
"""Which way a game starts, one answer for the launch and the launch button (F1 of Ada's review,
2026-12-09). Pure: the caller passes in what is registered and detected.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

KIND_RUNNER = "runner"
KIND_PLATFORM = "platform"
KIND_NONE = "none"

SOURCE_PER_GAME = "per_game"
SOURCE_STORE_RUNNER = "store_runner"
SOURCE_COMPATIBLE_PLATFORM = "compatible_platform"
SOURCE_NONE = "none"

_RUNNER_IN_PLATFORM = "runner/"


@dataclass(frozen=True, slots=True)
class RunnerCandidate:
    """A registered runner plugin, as the caller found it."""

    name: str
    display: str
    stores: frozenset[str]
    available: bool          # detected on this system
    can_launch: bool         # runner.can_launch_game(store, app_id)
    priority: int


@dataclass(frozen=True, slots=True)
class PlatformCandidate:
    """A known platform (Wine, DOSBox, ScummVM install)."""

    platform_id: str
    display: str
    is_default: bool
    compatible: bool         # among RuntimeManager.get_compatible_platforms(game)


@dataclass(frozen=True, slots=True)
class LaunchRoute:
    kind: str                # KIND_*
    name: str                # runner name or platform id; "" for none
    display: str
    source: str              # SOURCE_*
    usable: bool             # False: chosen, but nothing of that name is there
    executable: str | None   # native: the program saved for the game


def _runner_route(name: str, runners: Mapping[str, RunnerCandidate], config: Mapping[str, Any]) -> LaunchRoute:
    runner = runners.get(name)
    executable = config.get("executable") if name == "native" else None
    return LaunchRoute(
        kind=KIND_RUNNER, name=name,
        # A damaged "runner/" has no name; show what was stored, so the button says it is not found
        display=runner.display if runner else (name.capitalize() or _RUNNER_IN_PLATFORM),
        source=SOURCE_PER_GAME, usable=runner is not None,
        executable=executable or None,
    )


def resolve_route(
    config: Mapping[str, Any] | None,
    store_name: str,
    app_id: str,
    runners: Iterable[RunnerCandidate],
    platforms: Iterable[PlatformCandidate],
) -> LaunchRoute:
    """The route a game takes: its own runner or platform ("runner/<name>" names a runner; a
    registered per-game runner counts even undetected), else the detected store runner of highest
    priority that can launch it, else the default compatible platform, else the first."""
    config = config or {}
    by_runner = {runner.name: runner for runner in runners}
    known_platforms = list(platforms)

    runner_name = config.get("runner")
    platform_id = config.get("platform")
    if runner_name:
        return _runner_route(runner_name, by_runner, config)
    if platform_id:
        if platform_id.startswith(_RUNNER_IN_PLATFORM):
            return _runner_route(platform_id[len(_RUNNER_IN_PLATFORM):], by_runner, config)
        platform = next((p for p in known_platforms if p.platform_id == platform_id), None)
        return LaunchRoute(
            kind=KIND_PLATFORM, name=platform_id,
            display=platform.display if platform else platform_id,
            source=SOURCE_PER_GAME, usable=platform is not None, executable=None,
        )

    if store_name and app_id:
        able = [
            r for r in by_runner.values()
            if r.available and store_name in r.stores and r.can_launch
        ]
        if able:
            best = min(able, key=lambda r: (-r.priority, r.name))
            return LaunchRoute(
                kind=KIND_RUNNER, name=best.name, display=best.display,
                source=SOURCE_STORE_RUNNER, usable=True, executable=None,
            )

    compatible = [p for p in known_platforms if p.compatible]
    if compatible:
        platform = next((p for p in compatible if p.is_default), compatible[0])
        return LaunchRoute(
            kind=KIND_PLATFORM, name=platform.platform_id, display=platform.display,
            source=SOURCE_COMPATIBLE_PLATFORM, usable=True, executable=None,
        )
    return LaunchRoute(kind=KIND_NONE, name="", display="", source=SOURCE_NONE,
                       usable=False, executable=None)
