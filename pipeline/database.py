import os
import json
from datetime import datetime
from typing import Dict, List, Any

class Database:
    def __init__(self, db_path: str):
        self.db_path = db_path

    def load_songs(self) -> List[Dict[str, Any]]:
        if not os.path.exists(self.db_path):
            return []
        try:
            with open(self.db_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError:
            return []

    def save_songs(self, songs: List[Dict[str, Any]]) -> None:
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        with open(self.db_path, "w", encoding="utf-8") as f:
            json.dump(songs, f, indent=2, ensure_ascii=False)

    def add_or_update_song(self, song_id: str, song_data: Dict[str, Any]) -> None:
        songs = self.load_songs()
        # Remove existing song with same ID if present
        songs = [s for s in songs if s.get("id") != song_id]
        
        new_song = {
            "id": song_id,
            "title": song_data.get("title", ""),
            "artist": song_data.get("artist", ""),
            "startTime": song_data.get("startTime", 0.0),
            "addedAt": datetime.utcnow().isoformat() + "Z",
            "assets": song_data.get("assets", {})
        }
        songs.append(new_song)
        
        # Sort alphabetically by artist, then title
        songs.sort(key=lambda s: (s.get("artist", "").lower(), s.get("title", "").lower()))
        self.save_songs(songs)
