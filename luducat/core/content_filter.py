# This file is part of luducat. License: GPL-3.0-or-later. Contact: luducat@trinity2k.net
# content_filter.py

"""Content filter: a sexual-content score and a violence score per game.

Age ratings are one fact, "rated 18", however many boards repeat it; only ESRB AO speaks about
sexual content.

Steam content descriptor IDs (from GetAppDetails API):
    1 = Some Nudity or Sexual Content
    2 = Frequent Violence or Gore
    3 = Adult Only Sexual Content
    4 = Frequent Nudity or Sexual Content
    5 = General Mature Content
"""

import logging
from dataclasses import dataclass
from typing import Any

from .content_lists import list_scores

logger = logging.getLogger(__name__)

# The single-number filter's threshold, on the 0..1 scale.
DEFAULT_ADULT_THRESHOLD: float = 0.60

# Each level hides what the one before hides: relaxed clear sexual content, moderate also
# suggestive titles and unknown games, strict also violence.
LEVEL_OFF = "off"
LEVEL_RELAXED = "relaxed"
LEVEL_MODERATE = "moderate"
LEVEL_STRICT = "strict"
_LEVELS = (LEVEL_OFF, LEVEL_RELAXED, LEVEL_MODERATE, LEVEL_STRICT)

RELAXED_SEXUAL_THRESHOLD = 75
MODERATE_SEXUAL_THRESHOLD = 40
MODERATE_MARK_THRESHOLD = 60
STRICT_VIOLENCE_THRESHOLD = 60
STRICT_MARK_THRESHOLD = 60

MAX_SCORE = 99

# Weights are whole numbers, hundredths of certainty.
_SEXUAL_DESCRIPTOR_WEIGHTS: dict[int, int] = {3: 95, 4: 75, 1: 15}
# Steam's one violence flag covers mainstream combat as well, so alone it
# stays under the strict threshold: any second sign of 10 or more (an 18
# rating, a listed maker, a listed franchise) carries it over.
_VIOLENCE_DESCRIPTOR_WEIGHTS: dict[int, int] = {2: 56}
_RATED_18_VIOLENCE_BOOST = 18
_ADULTS_ONLY_RATING_WEIGHTS: dict[str, int] = {"ESRB:AO": 90}

# One fact, "rated 18", in many spellings: counted once, at the highest
# weight present.
_AGE_FAMILY_RATING_WEIGHTS: dict[str, int] = {
    "PEGI:18": 30, "USK:18": 30, "CERO:Z": 30, "GRAC:18": 30,
    "Class_Ind:18": 30, "ACB:R18+": 30, "GOG:18": 30, "BR:18": 30,
    "ESRB:M": 10,
}
_REQUIRED_AGE_18_WEIGHT = 35

# Per-game adult flag from the store (JAST matureContent, MangaGamer r18)
_STORE_ADULT_FLAG_WEIGHT = 35


@dataclass(frozen=True, slots=True)
class ContentVerdict:
    """What the sources say about one game."""

    sexual: int       # 0..99, evidence of sexual content
    violence: int   # 0..99, evidence of violence as the point of the game
    known: bool     # a source said something about the content
    strict: int = 0  # 0..99, a list marks the game "not at strict"
    moderate: int = 0  # 0..99, a list marks it "not from moderate on"


def assess(
    metadata_by_store: Any,
    tags: list[dict] | None = None,
    game_nsfw_override: int = 0,
) -> ContentVerdict:
    """Score one game from its sources ({"steam": {...}, "igdb": {...}}).

    The user's override (-1 safe, +1 NSFW) wins over the tags' nsfw_override; a safe tag wins
    over an NSFW tag.
    """
    sources = metadata_by_store if isinstance(metadata_by_store, dict) else {}
    sexual_weights, violence_weights, family, known = _collect(sources)

    sexual_list, violence_list, listed, strict_mark, moderate_mark = list_scores(sources)
    if sexual_list > 0:
        sexual_weights.append(sexual_list)
    if violence_list > 0:
        violence_weights.append(violence_list)
    # A rule of -10 or lower for a maker or a single game vouches for it
    if listed:
        known = True

    if family:
        rated_18 = family >= min(_REQUIRED_AGE_18_WEIGHT, _AGE_FAMILY_RATING_WEIGHTS["PEGI:18"])
        violence_weights.append(_RATED_18_VIOLENCE_BOOST if rated_18 else family)
    violence = _combine(violence_weights)
    if violence_list < 0:
        violence = max(0, violence + violence_list)

    override = _user_override(tags, game_nsfw_override)
    if override < 0:
        return ContentVerdict(0, violence, True, strict_mark, moderate_mark)
    if override > 0:
        return ContentVerdict(MAX_SCORE, violence, True, strict_mark, moderate_mark)

    # The age family supports sexual-content evidence, it is none itself
    if family and sexual_weights:
        sexual_weights.append(family)
    sexual = _combine(sexual_weights)
    if sexual_list < 0:
        sexual = max(0, sexual + sexual_list)

    return ContentVerdict(sexual, violence, known, strict_mark, moderate_mark)


def is_hidden(verdict: ContentVerdict, level: str) -> bool:
    """Whether the filter hides a game at the given level."""
    if not isinstance(level, str) or level not in _LEVELS:
        raise ValueError(f"unknown content filter level: {level!r}")
    if level == LEVEL_OFF:
        return False
    if level == LEVEL_RELAXED:
        return verdict.sexual >= RELAXED_SEXUAL_THRESHOLD
    hidden_at_moderate = (
        verdict.sexual >= MODERATE_SEXUAL_THRESHOLD
        or verdict.moderate >= MODERATE_MARK_THRESHOLD
        or not verdict.known
    )
    if level == LEVEL_MODERATE:
        return hidden_at_moderate
    return (
        hidden_at_moderate
        or verdict.violence >= STRICT_VIOLENCE_THRESHOLD
        or verdict.strict >= STRICT_MARK_THRESHOLD
    )


def adult_confidence(metadata: dict) -> float:
    """Sexual-content score of one metadata dict, on the 0..1 scale."""
    sources = {"_": metadata} if isinstance(metadata, dict) else {}
    return assess(sources).sexual / 100


def adult_confidence_from_sources(
    metadata_by_store: dict[str, dict],
    tags: list[dict] | None = None,
    game_nsfw_override: int = 0,
) -> float:
    """Sexual-content score across all sources, on the 0..1 scale."""
    return assess(metadata_by_store, tags, game_nsfw_override).sexual / 100


def is_adult_content(metadata: dict, threshold: float = DEFAULT_ADULT_THRESHOLD) -> bool:
    """Whether one metadata dict reaches the single-number threshold."""
    return adult_confidence(metadata) >= threshold


def _user_override(tags: list[dict] | None, game_nsfw_override: int) -> int:
    """-1 safe, +1 NSFW, 0 no answer from the user."""
    if game_nsfw_override in (-1, 1):
        return game_nsfw_override
    marked_nsfw = False
    for tag in tags or ():
        if not isinstance(tag, dict):
            continue
        value = tag.get("nsfw_override", 0)
        if value == -1:
            return -1
        if value == 1:
            marked_nsfw = True
    return 1 if marked_nsfw else 0


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _descriptor_ids(metadata: dict) -> list | None:
    """Steam's descriptor list, or None when the source does not state one.
    An empty list is a statement: nothing to declare."""
    descriptors = metadata.get("content_descriptors")
    if isinstance(descriptors, dict):
        descriptors = descriptors.get("ids")
    return descriptors if isinstance(descriptors, list) else None


def _collect(sources: dict) -> tuple[list[float], list[float], int, bool]:
    """Gather the signals of all sources, each fact once: sexual and violence weights, the age
    family's weight, and whether anything was said."""
    descriptors: set = set()
    ratings: set = set()
    baseline = 0.0
    flagged = False
    family = 0
    known = False

    for metadata in sources.values():
        if not isinstance(metadata, dict):
            continue

        ids = _descriptor_ids(metadata)
        if ids is not None:
            known = True
            descriptors.update(
                i for i in ids if isinstance(i, int) and not isinstance(i, bool)
            )

        store_baseline = metadata.get("store_adult_baseline")
        if _is_number(store_baseline) and store_baseline > 0:
            baseline = max(baseline, min(float(store_baseline), 1.0))
            known = True

        if metadata.get("store_adult_flag"):
            flagged = True
            known = True

        required_age = metadata.get("required_age")
        if _is_number(required_age) and required_age >= 18:
            family = max(family, _REQUIRED_AGE_18_WEIGHT)

        age_ratings = metadata.get("age_ratings")
        if isinstance(age_ratings, list):
            for entry in age_ratings:
                if not isinstance(entry, dict):
                    continue
                system, value = entry.get("system"), entry.get("rating")
                if isinstance(system, str) and system and isinstance(value, str) and value:
                    ratings.add(f"{system}:{value}")
                    known = True

    sexual_weights: list[float] = [
        weight for desc_id, weight in _SEXUAL_DESCRIPTOR_WEIGHTS.items()
        if desc_id in descriptors
    ]
    violence_weights: list[float] = [
        weight for desc_id, weight in _VIOLENCE_DESCRIPTOR_WEIGHTS.items()
        if desc_id in descriptors
    ]
    for key in ratings:
        if key in _ADULTS_ONLY_RATING_WEIGHTS:
            sexual_weights.append(_ADULTS_ONLY_RATING_WEIGHTS[key])
        elif key in _AGE_FAMILY_RATING_WEIGHTS:
            family = max(family, _AGE_FAMILY_RATING_WEIGHTS[key])
    if baseline:
        sexual_weights.append(baseline * 100)
    if flagged:
        sexual_weights.append(_STORE_ADULT_FLAG_WEIGHT)

    return sexual_weights, violence_weights, family, known


def _combine(weights: list[float]) -> int:
    """Independent-probability formula on hundredths, as a whole number."""
    product = 1.0
    for weight in weights:
        product *= 1.0 - min(max(weight, 0), 100) / 100
    return min(MAX_SCORE, round((1.0 - product) * 100))
