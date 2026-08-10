from app.recommender import _diversity_adjustment, recommend

def test_discovery_prefers_less_popular_tracks_when_high():
    songs = recommend("calm acoustic", "calm", "study", None, 100, set(), set())
    assert songs
    assert any(song["popularity"] < 40 for song in songs)

def test_disliked_tracks_are_removed():
    songs = recommend("calm", "calm", None, None, 50, set(), {"s1"})
    assert all(song["id"] != "s1" for song in songs)


def test_result_set_balances_genres_moods_and_artists():
    songs = recommend("relaxed music for a long evening", None, None, None, 55, set(), set(), limit=8)
    assert len({song["artist"] for song in songs}) == len(songs)
    assert len({song["genre"] for song in songs}) >= 5
    assert len({song["mood"] for song in songs}) >= 4
    assert "set_diversity" in songs[1]["explanation"]["score_components"]


def test_recently_seen_track_is_rotated_down_when_alternatives_exist():
    baseline = recommend("calm acoustic music", "calm", "study", None, 50, set(), set(), limit=1)
    rotated = recommend(
        "calm acoustic music", "calm", "study", None, 50, set(), set(), limit=1,
        recent_song_ids={baseline[0]["id"]},
    )
    assert rotated[0]["id"] != baseline[0]["id"]
    all_candidates = recommend(
        "calm acoustic music", "calm", "study", None, 50, set(), set(), limit=8,
        recent_song_ids={baseline[0]["id"]},
    )
    seen = next(song for song in all_candidates if song["id"] == baseline[0]["id"])
    assert seen["explanation"]["score_components"]["recent_exposure"] < 0


def test_diversity_selector_discourages_repeating_an_artist():
    selected = [{"artist": "Same Artist", "genre": "ambient", "mood": "calm", "language": "English"}]
    repeated_artist = {"artist": "Same Artist", "genre": "synth pop", "mood": "happy", "language": "Hindi"}
    new_artist = {"artist": "New Artist", "genre": "synth pop", "mood": "happy", "language": "Hindi"}
    assert _diversity_adjustment(repeated_artist, selected)[0] < _diversity_adjustment(new_artist, selected)[0]


def test_metadata_weights_surface_energy_genre_and_artist_preference():
    songs = recommend(
        "bright electronic music for a workout", "energetic", "workout", "English", 55, set(), set(),
        favorite_genres={"electronic pop"}, favorite_artists={"Nila Rai"}, limit=12,
    )
    preferred = next(song for song in songs if song["artist"] == "Nila Rai")
    components = preferred["explanation"]["score_components"]
    assert components["artist_preference"] > 0
    assert components["genre_similarity"] >= 0
    assert components["energy_alignment"] > 0
    assert "artist in your preferences" in preferred["reason"]


def test_excluded_artist_is_filtered_before_reranking_and_explanations_are_grounded():
    songs = recommend(
        "calm acoustic reading music", "calm", "reading", "English", 55, set(), set(),
        excluded_artists={"Paper Harbour"}, limit=8,
    )
    assert all(song["artist"] != "Paper Harbour" for song in songs)
    assert all("energy_alignment" in song["explanation"]["score_components"] for song in songs)
    assert all("transparent content-ranking" in song["explanation"]["note"] for song in songs)
