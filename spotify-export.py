import json
import spotipy
from spotipy.oauth2 import SpotifyOAuth
from datetime import datetime
import os

# ==== Spotify Zugangsdaten hier eintragen ====
CLIENT_ID = "07fd00d9ea4a4e55bcf4485eb26389fa"
CLIENT_SECRET = "a6611fb5a25e4410a8bd4e00d9186f51"
REDIRECT_URI = "http://127.0.0.1:8000/callback"

SCOPE = "playlist-read-private"

# Authentifizierung mit automatischem Browser-Login
sp = spotipy.Spotify(auth_manager=SpotifyOAuth(
    client_id=CLIENT_ID,
    client_secret=CLIENT_SECRET,
    redirect_uri=REDIRECT_URI,
    scope=SCOPE
))

# ==== Playlisten abrufen ====
playlists = []
results = sp.current_user_playlists()
while results:
    for playlist in results['items']:
        print(f"Lade Playlist: {playlist['name']}")
        playlist_data = {
            "name": playlist["name"],
            "id": playlist["id"],
            "tracks": []
        }
        tracks = sp.playlist_tracks(playlist["id"])
        while tracks:
            for item in tracks["items"]:
                track = item["track"]
                if track:
                    playlist_data["tracks"].append({
                        "name": track["name"],
                        "id": track["id"],
                        "artists": [a["name"] for a in track["artists"]],
                        "album": track["album"]["name"],
                        "uri": track["uri"]
                    })
            if tracks["next"]:
                tracks = sp.next(tracks)
            else:
                tracks = None
        playlists.append(playlist_data)
    if results["next"]:
        results = sp.next(results)
    else:
        results = None

# ==== Datei mit Datum speichern ====
script_dir = os.path.dirname(os.path.abspath(__file__))
date_str = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
filename = f"spotify_playlists_{date_str}.json"
filepath = os.path.join(script_dir, filename)

# zusätzlich Export-Datum ins JSON einfügen
export_data = {
    "exported_at": datetime.now().isoformat(),
    "playlists": playlists
}

with open(filepath, "w", encoding="utf-8") as f:
    json.dump(export_data, f, indent=2, ensure_ascii=False)

print(f"Export abgeschlossen: {filepath}")