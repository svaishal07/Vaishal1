from __future__ import annotations

from collections import Counter
from typing import Iterable

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .catalog import local_catalog


# This is intentionally a small, local content-based baseline. The feature
# matrix is built once at import time; request-time work is only one query
# vectorization plus lightweight, explainable reranking.
SONGS = list(local_catalog())
vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
documents = [
    " ".join((song["genre"], song["genre"], song["mood"], song["language"], song["tags"], song["description"]))
    for song in SONGS
]
matrix = vectorizer.fit_transform(documents)

_MOOD_ENERGY = {"calm": 0.30, "focus": 0.35, "energetic": 0.86, "hopeful": 0.54, "nostalgic": 0.42, "happy": 0.70}
_ACTIVITY_ENERGY = {"study": 0.30, "reading": 0.28, "sleep": 0.18, "workout": 0.90, "run": 0.88, "running": 0.88, "commute": 0.62, "driving": 0.70}


def get_song(song_id: str) -> dict | None:
    return next((song for song in SONGS if song["id"] == song_id), None)


def _normalise_words(values: Iterable[str]) -> set[str]:
    return {value.casefold().strip() for value in values if value and value.strip()}


def _genre_similarity(left: str, right: str) -> float:
    """A compact genre-family similarity used only as an explicit reranking signal."""
    left_words, right_words = set(left.casefold().split()), set(right.casefold().split())
    if left_words == right_words:
        return 1.0
    return len(left_words & right_words) / max(len(left_words | right_words), 1)


def _target_energy(mood: str | None, activity: str | None, refinements: set[str]) -> float | None:
    targets: list[float] = []
    if mood and mood.casefold() in _MOOD_ENERGY:
        targets.append(_MOOD_ENERGY[mood.casefold()])
    if activity:
        targets.extend(value for word, value in _ACTIVITY_ENERGY.items() if word in activity.casefold())
    if not targets and not refinements:
        return None
    target = sum(targets) / len(targets) if targets else 0.55
    if "more energetic" in refinements:
        target = min(1.0, target + 0.22)
    if "calmer" in refinements:
        target = max(0.0, target - 0.22)
    return target


def _diversity_adjustment(song: dict, selected: list[dict]) -> tuple[float, str | None]:
    """Greedy set-level diversity nudge, reported in each selected result."""
    if not selected:
        return 0.0, None
    genre_matches = sum(previous["genre"].casefold() == song["genre"].casefold() for previous in selected)
    mood_matches = sum(previous["mood"].casefold() == song["mood"].casefold() for previous in selected)
    language_matches = sum(previous["language"].casefold() == song["language"].casefold() for previous in selected)
    artist_matches = sum(previous["artist"].casefold() == song["artist"].casefold() for previous in selected)
    adjustment = (0.055 if genre_matches == 0 else -min(0.075, genre_matches * 0.035))
    adjustment += 0.018 if mood_matches == 0 else -min(0.036, mood_matches * 0.018)
    adjustment += 0.008 if language_matches == 0 else 0.0
    if artist_matches:
        adjustment -= 0.14
    return adjustment, "widens the mix of genres and moods in this path" if adjustment >= 0.04 else None


def _select_diverse(candidates: list[dict], limit: int) -> list[dict]:
    remaining, selected = candidates[:], []
    while remaining and len(selected) < limit:
        best, adjustment, diversity_reason = max(
            ((song, *_diversity_adjustment(song, selected)) for song in remaining),
            key=lambda item: item[0]["score"] + item[1],
        )
        remaining.remove(best)
        best["score"] = round(best["score"] + adjustment, 3)
        best["explanation"]["score_components"]["set_diversity"] = round(adjustment, 3)
        if diversity_reason:
            best["reason"] = f"{best['reason']} and {diversity_reason}"
            best["explanation"]["summary"] = f"{best['explanation']['summary']} · {diversity_reason}"
        selected.append(best)
    return selected


def recommend(
    intent: str,
    mood: str | None,
    activity: str | None,
    language: str | None,
    discovery: int,
    liked_ids: set[str],
    disliked_ids: set[str],
    limit: int = 8,
    *,
    favorite_genres: Iterable[str] = (),
    favorite_artists: Iterable[str] = (),
    excluded_artists: Iterable[str] = (),
    recent_song_ids: Iterable[str] = (),
    refinements: Iterable[str] = (),
    build_path: bool = False,
) -> list[dict]:
    """TF-IDF retrieval plus transparent metadata/feedback reranking for demo data."""
    query = " ".join(value for value in (intent, mood or "", activity or "", language or "") if value)
    intent_scores = cosine_similarity(vectorizer.transform([query]), matrix).flatten()
    refinement_set = _normalise_words(refinements)
    excluded, recently_seen = _normalise_words(excluded_artists), set(recent_song_ids)
    preferred_artists = _normalise_words(favorite_artists)
    liked_songs = [song for song in SONGS if song["id"] in liked_ids]
    liked_genres = _normalise_words(song["genre"] for song in liked_songs) | _normalise_words(favorite_genres)
    liked_moods = _normalise_words(song["mood"] for song in liked_songs)
    target_energy = _target_energy(mood, activity, refinement_set)
    results: list[dict] = []

    for song, relevance in zip(SONGS, intent_scores):
        if song["id"] in disliked_ids or song["artist"].casefold() in excluded:
            continue
        popularity = song["popularity"] / 100
        intent_relevance = float(relevance)
        mood_context_fit = 0.16 if mood and song["mood"].casefold() == mood.casefold() else 0.0
        if language and song["language"].casefold() == language.casefold():
            mood_context_fit += 0.12
        if activity and any(word in song["tags"].casefold() for word in activity.casefold().split()):
            mood_context_fit += 0.07

        genre_similarity = max((_genre_similarity(song["genre"], genre) for genre in liked_genres), default=0.0) * 0.10
        feedback_affinity = (0.06 if song["mood"].casefold() in liked_moods else 0.0) + (0.04 if song["id"] in liked_ids else 0.0)
        artist_preference = 0.12 if song["artist"].casefold() in preferred_artists else 0.0
        energy_alignment = 0.0 if target_energy is None else max(0.0, 1 - abs(song["energy"] - target_energy)) * 0.10
        popularity_familiarity = popularity * ((100 - discovery) / 100) * 0.12
        novelty = (1 - popularity) * (discovery / 100) * 0.16
        diversity = 0.035 if liked_genres and genre_similarity == 0 else 0.0
        # Strong enough to rotate a recent top choice when the local catalog has
        # a reasonable alternative, while remaining visible in the explanation.
        recent_exposure = -0.18 if song["id"] in recently_seen else 0.0

        if "more adventurous" in refinement_set:
            novelty += (1 - popularity) * 0.08
        if "more familiar" in refinement_set:
            popularity_familiarity += popularity * 0.08
        if "less mainstream" in refinement_set:
            novelty += (1 - popularity) * 0.10

        components = {
            "intent_relevance": round(intent_relevance, 3), "mood_context_fit": round(mood_context_fit, 3),
            "genre_similarity": round(genre_similarity, 3), "energy_alignment": round(energy_alignment, 3),
            "artist_preference": round(artist_preference, 3), "feedback_affinity": round(feedback_affinity, 3),
            "popularity_familiarity": round(popularity_familiarity, 3), "novelty": round(novelty, 3),
            "diversity": round(diversity, 3), "recent_exposure": round(recent_exposure, 3),
        }
        score = round(sum(components.values()), 3)
        reasons: list[str] = []
        if intent_relevance > 0.05: reasons.append("connects with your listening intent")
        if mood_context_fit >= 0.16: reasons.append(f"matches your {song['mood']} mood")
        if genre_similarity > 0: reasons.append("shares genre traits with your preferences")
        if energy_alignment >= 0.07: reasons.append("fits the energy of this moment")
        if artist_preference: reasons.append("is by an artist in your preferences")
        if feedback_affinity >= 0.06: reasons.append("reflects music you have liked")
        if novelty > popularity_familiarity and song["popularity"] < 45: reasons.append("adds a less-mainstream discovery")
        if recent_exposure: reasons.append("is gently rotated down after recent exposure")
        if not reasons: reasons.append("balances your request with a fresh catalog perspective")
        results.append({**song, "score": score, "reason": " and ".join(reasons), "explanation": {
            "summary": " · ".join(reasons), "score_components": components,
            "note": "Scores are transparent content-ranking signals, not a claim of machine learning personalization.",
        }})

    ranked = _select_diverse(sorted(results, key=lambda item: item["score"], reverse=True), limit)
    if build_path:
        ranked.sort(key=lambda item: item["popularity"], reverse=True)
        for index, song in enumerate(ranked, start=1):
            song["path_step"] = index
            song["path_label"] = "Familiar start" if index == 1 else "Discovery step" if index < len(ranked) else "Bold finish"
    return ranked


def taste_summary(liked_ids: set[str]) -> dict:
    liked = [song for song in SONGS if song["id"] in liked_ids]
    if not liked:
        return {"message": "Like a few recommendations to build your taste profile.", "genres": [], "moods": [], "languages": [], "artists": []}
    return {
        "message": "Your profile is based on music you actively liked.",
        "genres": Counter(song["genre"] for song in liked).most_common(),
        "moods": Counter(song["mood"] for song in liked).most_common(),
        "languages": Counter(song["language"] for song in liked).most_common(),
        "artists": Counter(song["artist"] for song in liked).most_common(),
    }
