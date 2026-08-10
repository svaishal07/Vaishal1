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
