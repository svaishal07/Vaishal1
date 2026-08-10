"""Offline, deterministic evaluation for the fictional local catalog.

These metrics validate ranking behavior against hand-labelled demo queries. They
are not a claim about listening satisfaction or production recommender quality.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .recommender import SONGS, recommend


@dataclass(frozen=True)
class EvaluationCase:
    intent: str
    mood: str | None
    activity: str | None
    language: str | None
    relevant_ids: frozenset[str]
    discovery: int = 60


EVALUATION_CASES = (
    EvaluationCase("calm acoustic music for reading", "calm", "reading", "English", frozenset({"s2", "s14", "s26", "s38", "s47"})),
    EvaluationCase("high energy workout music", "energetic", "workout", "English", frozenset({"s4", "s19", "s36", "s44", "s61", "s64"})),
    EvaluationCase("instrumental music for deep study", "focus", "study", "Instrumental", frozenset({"s5", "s8", "s11", "s17", "s31", "s45", "s55"})),
)


def precision_at_k(recommended_ids: Iterable[str], relevant_ids: set[str] | frozenset[str], k: int) -> float:
    selected = list(recommended_ids)[:k]
    return 0.0 if not selected else sum(song_id in relevant_ids for song_id in selected) / len(selected)


def recall_at_k(recommended_ids: Iterable[str], relevant_ids: set[str] | frozenset[str], k: int) -> float:
    return 0.0 if not relevant_ids else sum(song_id in relevant_ids for song_id in list(recommended_ids)[:k]) / len(relevant_ids)


def intra_list_diversity(songs: list[dict]) -> float:
    if len(songs) < 2:
        return 0.0
    pair_scores = []
    for index, left in enumerate(songs):
        for right in songs[index + 1:]:
            differences = sum(left[key] != right[key] for key in ("artist", "genre", "mood", "language"))
            pair_scores.append(differences / 4)
    return sum(pair_scores) / len(pair_scores)


def catalog_coverage(result_sets: Iterable[list[dict]]) -> float:
    ids = {song["id"] for songs in result_sets for song in songs}
    return len(ids) / len(SONGS)


def evaluate_local_catalog(k: int = 5) -> dict[str, float]:
    """Run hand-labelled offline cases through the same public ranking function."""
    result_sets = [recommend(case.intent, case.mood, case.activity, case.language, case.discovery, set(), set(), limit=k) for case in EVALUATION_CASES]
    precisions = [precision_at_k([song["id"] for song in songs], case.relevant_ids, k) for case, songs in zip(EVALUATION_CASES, result_sets)]
    recalls = [recall_at_k([song["id"] for song in songs], case.relevant_ids, k) for case, songs in zip(EVALUATION_CASES, result_sets)]
    return {
        "cases": float(len(EVALUATION_CASES)),
        f"precision_at_{k}": round(sum(precisions) / len(precisions), 3),
        f"recall_at_{k}": round(sum(recalls) / len(recalls), 3),
        "intra_list_diversity": round(sum(intra_list_diversity(songs) for songs in result_sets) / len(result_sets), 3),
        "catalog_coverage": round(catalog_coverage(result_sets), 3),
    }
