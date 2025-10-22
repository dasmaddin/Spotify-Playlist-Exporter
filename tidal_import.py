# tidal_import.py
import json
import os
from datetime import datetime
import tidalapi
from fuzzywuzzy import fuzz  # pip install fuzzywuzzy python-Levenshtein

# ==== KONFIGURATION ====
SPOTIFY_JSON_PATH = "spotify_playlists_2025-10-22_14-51-57.json"
MIN_SCORE = 80
CLIENT_ID = "2RGBearUVAcUzAjq"
CLIENT_SECRET = "5TrJzHRRjWuVeg4Jq2kvjC2shILjmE5MqXJOrc2du3E="
REDIRECT_URI = "https://scriba.de/tidal/callback"  # exakt so auch im Dashboard hinterlegt

# ==== Spotify-Export laden ====
if not os.path.exists(SPOTIFY_JSON_PATH):
    raise FileNotFoundError(f"Spotify-Export nicht gefunden: {SPOTIFY_JSON_PATH}")

with open(SPOTIFY_JSON_PATH, "r", encoding="utf-8") as f:
    export = json.load(f)

playlists = export.get("playlists", [])
exported_at = export.get("exported_at", "unbekannt")
print(f"Starte Import von {len(playlists)} Playlisten (Export: {exported_at})")

# ==== TIDAL-Login via OAuth (Client/Secret + Redirect) ====
session = tidalapi.Session()
session.login_oauth(
    client_id=CLIENT_ID,
    client_secret=CLIENT_SECRET,
    redirect_uri=REDIRECT_URI,
    scopes=["user.read", "playlists.read", "playlists.write", "search.read"]
)

user = tidalapi.User(session, session.user.id)

# ==== Helfer: besten Treffer via Fuzzy finden ====
def find_best_match(track_name: str, artist_name: str, min_score: int = MIN_SCORE):
    query = f"{track_name} {artist_name}".strip()
    results = session.search(query, models=[tidalapi.Track])

    best = None
    best_score = 0
    for cand in results.tracks:
        name_score = fuzz.token_set_ratio((cand.name or "").lower(), track_name.lower())
        cand_artist = (cand.artist.name or "").lower() if cand.artist else ""
        artist_score = fuzz.token_set_ratio(cand_artist, artist_name.lower())
        score = (name_score + artist_score) / 2
        if score > best_score:
            best, best_score = cand, score

    return (best, best_score) if best and best_score >= min_score else (None, best_score)

# ==== Import ====
all_not_found = []

for sp_pl in playlists:
    pl_name = sp_pl["name"]
    print(f"\n=== Importiere Playlist: {pl_name} ===")

    tidal_pl = user.create_playlist(
        pl_name,
        description=f"Importiert von Spotify am {exported_at}"
    )

    added = 0
    total = len(sp_pl["tracks"])

    for t in sp_pl["tracks"]:
        name = t.get("name", "")
        artists = t.get("artists", [])
        artist = artists[0] if artists else ""
        match, score = find_best_match(name, artist)

        if match:
            tidal_pl.add([match.id])
            added += 1
            print(f" ✔ {name} — {artist} → {match.name} (Score {score:.0f})")
        else:
            print(f" ✖ Nicht gefunden: {name} — {artist} (Score {score:.0f})")
            all_not_found.append(f"{pl_name} :: {name} — {artist}")

    print(f"→ Trefferquote: {added}/{total} ({(added/total*100 if total else 0):.1f}%)")

# ==== zentrales Logfile schreiben ====
if all_not_found:
    log_file = f"not_found_all_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    with open(log_file, "w", encoding="utf-8") as log:
        log.write("\n".join(all_not_found))
    print(f"\nInsgesamt {len(all_not_found)} nicht gemappte Songs → {log_file}")
else:
    print("\nAlle Songs gefunden und importiert.")
