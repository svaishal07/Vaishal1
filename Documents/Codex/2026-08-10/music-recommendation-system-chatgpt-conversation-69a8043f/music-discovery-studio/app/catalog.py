"""Small curated demo catalog; replace with a licensed API/data source in production."""

SONGS = [
    {"id": "s1", "title": "Midnight Letters", "artist": "Aarav Mehta", "genre": "indie pop", "mood": "calm", "energy": 0.32, "language": "Hindi", "popularity": 42, "year": 2023, "tags": "acoustic reflective soft vocals night"},
    {"id": "s2", "title": "Monsoon Window", "artist": "Paper Harbour", "genre": "indie folk", "mood": "calm", "energy": 0.28, "language": "English", "popularity": 50, "year": 2022, "tags": "acoustic rainy warm gentle focus"},
    {"id": "s3", "title": "City Lights", "artist": "Nila Rai", "genre": "electronic pop", "mood": "energetic", "energy": 0.78, "language": "Hindi", "popularity": 58, "year": 2024, "tags": "synth dance city upbeat night"},
    {"id": "s4", "title": "Run With Me", "artist": "Violet Run", "genre": "electronic", "mood": "energetic", "energy": 0.91, "language": "English", "popularity": 61, "year": 2024, "tags": "workout running driving pulse energetic"},
    {"id": "s5", "title": "First Light", "artist": "Kavya Iyer", "genre": "indian classical fusion", "mood": "focus", "energy": 0.45, "language": "Instrumental", "popularity": 35, "year": 2021, "tags": "instrumental sitar ambient concentration study"},
    {"id": "s6", "title": "Paper Planes", "artist": "Mira Sol", "genre": "indie pop", "mood": "hopeful", "energy": 0.57, "language": "English", "popularity": 39, "year": 2020, "tags": "bright optimistic road trip female vocals"},
    {"id": "s7", "title": "After the Rain", "artist": "Rohan Das", "genre": "singer songwriter", "mood": "hopeful", "energy": 0.48, "language": "Hindi", "popularity": 29, "year": 2024, "tags": "healing acoustic hopeful gentle lyrics"},
    {"id": "s8", "title": "Tidal", "artist": "Lumen Coast", "genre": "ambient", "mood": "focus", "energy": 0.22, "language": "Instrumental", "popularity": 22, "year": 2023, "tags": "ambient deep work calm ocean minimal"},
    {"id": "s9", "title": "Saffron Skies", "artist": "Anaya Sen", "genre": "indie folk", "mood": "nostalgic", "energy": 0.38, "language": "Bengali", "popularity": 18, "year": 2024, "tags": "folk memories warm acoustic regional"},
    {"id": "s10", "title": "Neon Atlas", "artist": "Solar Echo", "genre": "synthwave", "mood": "energetic", "energy": 0.83, "language": "Instrumental", "popularity": 26, "year": 2022, "tags": "retro synth driving gaming night"},
    {"id": "s11", "title": "Chai at Dawn", "artist": "Ishaan Kapoor", "genre": "lofi hip hop", "mood": "focus", "energy": 0.36, "language": "Instrumental", "popularity": 48, "year": 2023, "tags": "lofi study beats coffee peaceful"},
    {"id": "s12", "title": "Little Victories", "artist": "Maple Street", "genre": "alternative pop", "mood": "happy", "energy": 0.69, "language": "English", "popularity": 54, "year": 2024, "tags": "celebration joyful feel good singalong"},
    {"id": "s13", "title": "Velvet Metro", "artist": "Night Archive", "genre": "downtempo electronic", "mood": "focus", "energy": 0.42, "language": "Instrumental", "popularity": 31, "year": 2024, "tags": "downtempo subway late night concentration pulse"},
    {"id": "s14", "title": "Blue Hour", "artist": "Elara June", "genre": "dream pop", "mood": "calm", "energy": 0.34, "language": "English", "popularity": 37, "year": 2023, "tags": "dreamy soft vocals dusk floating slow"},
    {"id": "s15", "title": "Small Town Satellites", "artist": "Juniper Tape", "genre": "indie rock", "mood": "nostalgic", "energy": 0.61, "language": "English", "popularity": 28, "year": 2022, "tags": "guitar memories driving open road hometown"},
    {"id": "s16", "title": "Mitti Ke Rang", "artist": "Sana Verma", "genre": "folk fusion", "mood": "hopeful", "energy": 0.52, "language": "Hindi", "popularity": 33, "year": 2024, "tags": "folk hand percussion sunrise warm uplifting"},
    {"id": "s17", "title": "Quiet Machines", "artist": "Halcyon Circuit", "genre": "minimal ambient", "mood": "focus", "energy": 0.18, "language": "Instrumental", "popularity": 17, "year": 2023, "tags": "minimal ambient deep work spacious quiet texture"},
    {"id": "s18", "title": "Kolkata Rain", "artist": "Ritu Saha", "genre": "bengali indie", "mood": "calm", "energy": 0.39, "language": "Bengali", "popularity": 24, "year": 2024, "tags": "rainy indie intimate guitar monsoon reflective"},
    {"id": "s19", "title": "Golden Sprint", "artist": "Pulse Cinema", "genre": "dance pop", "mood": "energetic", "energy": 0.88, "language": "English", "popularity": 46, "year": 2024, "tags": "dance workout bright tempo running confident"},
    {"id": "s20", "title": "Window Seat", "artist": "Arin Dey", "genre": "acoustic pop", "mood": "nostalgic", "energy": 0.41, "language": "Hindi", "popularity": 36, "year": 2022, "tags": "acoustic train travel memories tender evening"},
    {"id": "s21", "title": "Signal Bloom", "artist": "Azure Family", "genre": "synth pop", "mood": "happy", "energy": 0.74, "language": "English", "popularity": 41, "year": 2023, "tags": "synth bright playful spring celebration daytime"},
    {"id": "s22", "title": "Paper Lanterns", "artist": "Mira Bose", "genre": "indie folk", "mood": "hopeful", "energy": 0.44, "language": "Bengali", "popularity": 21, "year": 2021, "tags": "folk lanterns acoustic healing gentle home"},
    {"id": "s23", "title": "Static Garden", "artist": "Orchid Drive", "genre": "trip hop", "mood": "focus", "energy": 0.49, "language": "Instrumental", "popularity": 27, "year": 2024, "tags": "trip hop textured night study bass atmospheric"},
    {"id": "s24", "title": "Sunday Gravity", "artist": "Rowan Vale", "genre": "soul pop", "mood": "happy", "energy": 0.58, "language": "English", "popularity": 32, "year": 2023, "tags": "soul warm easy morning brunch relaxed joy"},
]

# All names and metadata below are fictional, hand-authored demo data. Keeping
# the schema normalized here makes a future licensed-catalog adapter a swap at
# the data boundary rather than a recommender rewrite.
_EXTRA_TRACKS = [
    ("s25", "Orbiting Home", "Cedar Motel", "indie pop", "hopeful", .56, "English", 44, 2025, 108, "bright guitars hometown open road warm chorus"),
    ("s26", "Apricot Sky", "Leena Roy", "acoustic pop", "calm", .30, "Hindi", 30, 2024, 78, "soft acoustic sunrise reflective gentle vocals"),
    ("s27", "Night Bus Bloom", "Glass Juniper", "dream pop", "nostalgic", .43, "English", 34, 2025, 92, "dreamy city bus neon memories slow shimmer"),
    ("s28", "Kinetic Kindness", "Mosaic State", "electronic pop", "happy", .76, "English", 47, 2025, 122, "synth bright playful dance daytime celebration"),
    ("s29", "Riverroom", "Nabin Sen", "bengali indie", "calm", .35, "Bengali", 26, 2023, 82, "river guitar monsoon intimate quiet afternoon"),
    ("s30", "Mercury Steps", "Aster Drive", "synthwave", "energetic", .86, "Instrumental", 38, 2025, 132, "retro synth arcade driving night pulse running"),
    ("s31", "Stillwater Study", "North Window", "ambient", "focus", .16, "Instrumental", 20, 2024, 62, "ambient study deep work water spacious minimal"),
    ("s32", "Side Street Cinema", "Ira Malik", "lofi hip hop", "focus", .39, "Instrumental", 41, 2025, 82, "lofi beats coffee study city rain concentration"),
    ("s33", "Borrowed Sun", "Vanya", "folk fusion", "hopeful", .51, "Hindi", 37, 2023, 101, "folk hand drums sunrise uplifting travel warm"),
    ("s34", "Open Frequency", "Signal Park", "alternative pop", "happy", .67, "English", 52, 2025, 116, "alternative pop celebration friends weekend singalong"),
    ("s35", "Pale Blue Tea", "Mira Bose", "indie folk", "nostalgic", .37, "Bengali", 23, 2024, 76, "folk tea memories acoustic home tender"),
    ("s36", "Voltage Garden", "Chrome Season", "dance pop", "energetic", .90, "English", 49, 2025, 128, "dance workout confident bright club cardio"),
    ("s37", "Sandalwood Air", "Kavya Iyer", "indian classical fusion", "focus", .40, "Instrumental", 27, 2025, 70, "sitar tanpura calm meditation focus breath"),
    ("s38", "Lowercase Stars", "Ember Vale", "singer songwriter", "calm", .29, "English", 33, 2025, 74, "acoustic soft vocals night reading reflective"),
    ("s39", "Copper Horizon", "Rohan Das", "singer songwriter", "hopeful", .54, "Hindi", 31, 2025, 96, "acoustic healing travel sunrise optimistic lyrics"),
    ("s40", "Static Coast", "Lumen Coast", "ambient", "focus", .20, "Instrumental", 19, 2025, 66, "ocean ambient concentration deep work minimal texture"),
    ("s41", "Violet Traffic", "Night Archive", "downtempo electronic", "focus", .47, "Instrumental", 36, 2025, 96, "downtempo subway night work pulse atmospheric"),
    ("s42", "Good Weather", "Maple Street", "alternative pop", "happy", .71, "English", 50, 2025, 118, "feel good celebration sunny driving friends"),
    ("s43", "Letters From Howrah", "Ritu Saha", "bengali indie", "nostalgic", .42, "Bengali", 25, 2025, 88, "train rain letters guitar city memories"),
    ("s44", "Mirage Runner", "Pulse Cinema", "dance pop", "energetic", .89, "English", 43, 2025, 130, "running workout electronic sprint energy confidence"),
    ("s45", "Cloud Practice", "Halcyon Circuit", "minimal ambient", "focus", .12, "Instrumental", 16, 2025, 58, "minimal quiet sleep study spacious soft drone"),
    ("s46", "Tamarind Moon", "Sana Verma", "folk fusion", "calm", .41, "Hindi", 28, 2025, 84, "folk moon hand percussion evening warm gentle"),
    ("s47", "Anywhere Soft", "Elara June", "dream pop", "calm", .33, "English", 35, 2025, 80, "dream pop floating dusk soft vocals sleep"),
    ("s48", "Satellite Snacks", "Azure Family", "synth pop", "happy", .73, "English", 46, 2025, 120, "synth playful colorful daytime joy dance"),
    ("s49", "Lantern Mile", "Juniper Tape", "indie rock", "hopeful", .64, "English", 32, 2025, 112, "guitar road trip uplifting open highway"),
    ("s50", "Mango Season", "Anaya Sen", "indie folk", "happy", .55, "Bengali", 22, 2025, 104, "folk bright home summer acoustic joyful"),
    ("s51", "Faint Signal", "Orchid Drive", "trip hop", "focus", .46, "Instrumental", 29, 2025, 94, "trip hop textured late night study bass"),
    ("s52", "Commuter Glow", "Solar Echo", "synthwave", "energetic", .79, "Instrumental", 31, 2025, 118, "retro synth commute night city motion"),
    ("s53", "Grain of Morning", "Rowan Vale", "soul pop", "happy", .60, "English", 40, 2025, 106, "soul warm brunch morning easy joy"),
    ("s54", "Quietly Electric", "Nila Rai", "electronic pop", "hopeful", .63, "Hindi", 45, 2025, 110, "synth hopeful city light bright forward"),
    ("s55", "Library Rain", "Ishaan Kapoor", "lofi hip hop", "focus", .32, "Instrumental", 39, 2025, 76, "lofi library study rain pages concentration"),
    ("s56", "Moss and Marble", "Cedar Motel", "indie pop", "nostalgic", .49, "English", 27, 2024, 98, "indie guitar memories apartment tender evening"),
    ("s57", "Small Bravery", "Leena Roy", "acoustic pop", "hopeful", .50, "Hindi", 34, 2025, 100, "acoustic optimistic warm voice healing courage"),
    ("s58", "Soft Landing", "North Window", "ambient", "calm", .18, "Instrumental", 18, 2025, 60, "ambient sleep rest slow cloud calm"),
    ("s59", "Airplane Mode", "Glass Juniper", "dream pop", "focus", .40, "English", 30, 2025, 90, "dreamy focus floating work soft synth"),
    ("s60", "Amber Platform", "Arin Dey", "acoustic pop", "nostalgic", .44, "Hindi", 29, 2025, 86, "train acoustic travel memories tender platform"),
    ("s61", "Parallel Park", "Mosaic State", "electronic pop", "energetic", .81, "English", 42, 2025, 124, "electronic workout pulse driving kinetic city"),
    ("s62", "Monsoon Atlas", "Nabin Sen", "bengali indie", "hopeful", .48, "Bengali", 24, 2025, 94, "monsoon folk guitar new beginnings rain"),
    ("s63", "Winter Fruit", "Vanya", "folk fusion", "nostalgic", .39, "Hindi", 26, 2025, 80, "folk intimate memories home soft percussion"),
    ("s64", "Blue Room Sprint", "Aster Drive", "synthwave", "energetic", .84, "Instrumental", 33, 2025, 126, "synth running arcade bright fast night"),
    ("s65", "Room Tone", "Quiet Field", "minimal ambient", "calm", .14, "Instrumental", 15, 2025, 54, "minimal sleep meditation quiet room tone"),
    ("s66", "Cherry Exit", "Chrome Season", "dance pop", "happy", .77, "English", 44, 2025, 124, "dance bright party confidence colorful weekend"),
    ("s67", "Kite String Theory", "Ember Vale", "singer songwriter", "nostalgic", .36, "English", 25, 2025, 78, "acoustic childhood letters soft reflective guitar"),
    ("s68", "Ghat at Six", "Mira Bose", "indie folk", "calm", .31, "Bengali", 20, 2025, 72, "folk river dawn acoustic quiet home"),
    ("s69", "Saffron Circuit", "Kavya Iyer", "indian classical fusion", "hopeful", .46, "Instrumental", 24, 2025, 92, "sitar fusion uplifting sunrise rhythmic focus"),
    ("s70", "Pebble Beach", "Lumen Coast", "ambient", "calm", .24, "Instrumental", 17, 2025, 68, "ocean sleep calm shoreline gentle ambient"),
    ("s71", "Golden Hourglass", "Ritu Saha", "bengali indie", "happy", .57, "Bengali", 28, 2025, 106, "bright bengali guitar afternoon friendship joy"),
    ("s72", "Afterimage", "Orchid Drive", "trip hop", "nostalgic", .45, "Instrumental", 23, 2025, 98, "trip hop night memories textured slow beat"),
]

for track_id, title, artist, genre, mood, energy, language, popularity, year, tempo, tags in _EXTRA_TRACKS:
    SONGS.append({
        "id": track_id, "title": title, "artist": artist, "genre": genre,
        "mood": mood, "energy": energy, "language": language,
        "popularity": popularity, "year": year, "tempo": tempo, "tags": tags,
        "description": f"A fictional {mood} {genre} track for {tags.split()[0]} listening moments.",
    })

_MOOD_TEMPO = {"calm": 76, "focus": 82, "energetic": 126, "hopeful": 102, "nostalgic": 88, "happy": 112}
for song in SONGS:
    song.setdefault("tempo", _MOOD_TEMPO[song["mood"]])
    song.setdefault("description", f"A fictional {song['mood']} {song['genre']} track for {song['tags'].split()[0]} listening moments.")


def local_catalog() -> tuple[dict, ...]:
    """Catalog adapter seam: replace this with a licensed provider adapter later."""
    return tuple(SONGS)
