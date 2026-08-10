from __future__ import annotations

from collections import Counter
from typing import Iterable

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .catalog import SONGS


vectorizer = TfidfVectorizer(stop_words="english")
documents = [f"{song['genre']} {song['mood']} {song['language']} {song['tags']}" for song in SONGS]
matrix = vectorizer.fit_transform(documents)


def get_song(song_id: str) -> dict | None:
    return next((song for song in SONGS if song["id"] == song_id), None)


def _normalise_words(values: Iterable[str]) -> set[str]:
    return {value.lower().strip() for value in values if value}


def _diversity_adjustment(song: dict, selected: list[dict]) -> tuple[float, str | None]:
    """Give a small, explainable nudge toward varied genres and moods in one result set."""
    if not selected:
        return 0.0, None
    genre_matches = sum(previous["genre"].lower() == song["genre"].lower() for previous in selected)
    mood_matches = sum(previous["mood"].lower() == song["mood"].lower() for previous in selected)
    language_matches = sum(previous["language"].lower() == song["language"].lower() for previous in selected)
    artist_matches = sum(previous["artist"].lower() == song["artist"].lower() for previous in selected)
    adjustment = 0.0
    if genre_matches == 0:
        adjustment += 0.055
    else:
        adjustment -= min(0.075, genre_matches * 0.035)
    if mood_matches == 0:
        adjustment += 0.018
    else:
        adjustment -= min(0.036, mood_matches * 0.018)
    if language_matches == 0:
        adjustment += 0.008
    if artist_matches:
        adjustment -= 0.14
    if adjustment >= 0.04:
        return adjustment, "widens the mix of genres and moods in this path"
    return adjustment, None


def _select_diverse(candidates: list[dict], limit: int) -> list[dict]:
    """Greedily re-rank a small candidate set without hiding the underlying score factors."""
    remaining = candidates[:]
    selected: list[dict] = []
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
    excluded_artists: Iterable[str] = (),
    recent_song_ids: Iterable[str] = (),
    refinements: Iterable[str] = (),
    build_path: bool = False,
):
    """Rank the demo catalog with interpretable, deliberately non-ML score components."""
    query = " ".join(value for value in [intent, mood or "", activity or "", language or ""] if value)
    intent_scores = cosine_similarity(vectorizer.transform([query]), matrix).flatten()
    genres_you_like = _normalise_words(favorite_genres)
    excluded = _normalise_words(excluded_artists)
    recently_seen = set(recent_song_ids)
    refinement_set = _normalise_words(refinements)
    liked_songs = [song for song in SONGS if song["id"] in liked_ids]
    liked_genres = _normalise_words(song["genre"] for song in liked_songs) | genres_you_like
    liked_moods = _normalise_words(song["mood"] for song in liked_songs)
    results: list[dict] = []

    for song, relevance in zip(SONGS, intent_scores):
        if song["id"] in disliked_ids or song["artist"].lower() in excluded:
            continue

        intent_relevance = float(relevance)
        mood_context_fit = 0.0
        if mood and song["mood"].lower() == mood.lower():
            mood_context_fit += 0.16
        if language and song["language"].lower() == language.lower():
            mood_context_fit += 0.12
        if activity and any(word in song["tags"].lower() for word in activity.lower().split()):
            mood_context_fit += 0.07

        feedback_affinity = 0.0
        if song["genre"].lower() in liked_genres:
            feedback_affinity += 0.12
        if song["mood"].lower() in liked_moods:
            feedback_affinity += 0.06
        if song["id"] in liked_ids:
            feedback_affinity += 0.04

        popularity = song["popularity"] / 100
        popularity_familiarity = popularity * ((100 - discovery) / 100) * 0.18
        novelty = (1 - popularity) * (discovery / 100) * 0.20
        diversity = 0.045 if song["genre"].lower() not in liked_genres else 0.0
        recent_exposure = -0.11 if song["id"] in recently_seen else 0.0

        if "more energetic" in refinement_set:
            mood_context_fit += song["energy"] * 0.12
        if "calmer" in refinement_set:
            mood_context_fit += (1 - song["energy"]) * 0.12
        if "more adventurous" in refinement_set:
            novelty += (1 - popularity) * 0.10
        if "more familiar" in refinement_set:
            popularity_familiarity += popularity * 0.10
        if "less mainstream" in refinement_set:
            novelty += (1 - popularity) * 0.13

        score = intent_relevance + mood_context_fit + feedback_affinity + popularity_familiarity + novelty + diversity + recent_exposure
        components = {
            "intent_relevance": round(intent_relevance, 3),
            "mood_context_fit": round(mood_context_fit, 3),
            "feedback_affinity": round(feedback_affinity, 3),
            "popularity_familiarity": round(popularity_familiarity, 3),
            "novelty": round(novelty, 3),
            "diversity": round(diversity, 3),
            "recent_exposure": round(recent_exposure, 3),
        }
        reasons: list[str] = []
        if intent_relevance > 0.05:
            reasons.append("connects with the words in your listening intent")
        if mood and song["mood"].lower() == mood.lower():
            reasons.append(f"matches your {mood} mood")
        if language and song["language"].lower() == language.lower():
            reasons.append(f"is in {song['language']}")
        if feedback_affinity >= 0.1:
            reasons.append("shares qualities with music you have liked")
        if novelty > popularity_familiarity and song["popularity"] < 45:
            reasons.append("adds a less-mainstream discovery")
        if not reasons:
            reasons.append("balances your listening goal with a fresh point of view")
        results.append({
            **song,
            "score": round(score, 3),
            "reason": " and ".join(reasons),
            "explanation": {
                "summary": " · ".join(reasons),
                "score_components": components,
                "note": "Scores are transparent ranking signals, not a claim of machine learning personalization.",
            },
        })

    ranked = _select_diverse(sorted(results, key=lambda item: item["score"], reverse=True), limit)
    if build_path:
        # Popular choices first make the sequence progressively more adventurous to explore.
        ranked.sort(key=lambda item: item["popularity"], reverse=True)
        for index, song in enumerate(ranked, start=1):
            song["path_step"] = index
            song["path_label"] = "Familiar start" if index == 1 else "Discovery step" if index < len(ranked) else "Bold finish"
    return ranked


def taste_summary(liked_ids: set[str]):
    liked = [song for song in SONGS if song["id"] in liked_ids]
    if not liked:
        return {
            "message": "Like a few recommendations to build your taste profile.",
            "genres": [],
            "moods": [],
            "languages": [],
            "artists": [],
        }
    return {
        "message": "Your profile is based on music you actively liked.",
        "genres": Counter(song["genre"] for song in liked).most_common(),
        "moods": Counter(song["mood"] for song in liked).most_common(),
        "languages": Counter(song["language"] for song in liked).most_common(),
        "artists": Counter(song["artist"] for song in liked).most_common(),
    }
