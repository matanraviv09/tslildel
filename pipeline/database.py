import os
import json
import logging
from datetime import datetime, timezone
from typing import Dict, List, Any

logger = logging.getLogger("pipeline.database")

class Database:
    def __init__(self, db_path: str):
        self.db_path = db_path

    def load_songs(self) -> List[Dict[str, Any]]:
        if not os.path.exists(self.db_path):
            return []
        try:
            with open(self.db_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON database file at {self.db_path}: {e}")
            raise ValueError(f"Database file is corrupted: {e}") from e

    def save_songs(self, songs: List[Dict[str, Any]]) -> None:
        dir_name = os.path.dirname(self.db_path)
        if dir_name:
            os.makedirs(dir_name, exist_ok=True)
        with open(self.db_path, "w", encoding="utf-8") as f:
            json.dump(songs, f, indent=2, ensure_ascii=False)

    def add_or_update_song(self, song_id: str, song_data: Dict[str, Any]) -> None:
        songs = self.load_songs()
        
        # Preserve original addedAt if updating
        existing_song = next((s for s in songs if s.get("id") == song_id), None)
        if existing_song and "addedAt" in existing_song:
            added_at = existing_song["addedAt"]
        else:
            added_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            
        # Remove existing song with same ID if present
        songs = [s for s in songs if s.get("id") != song_id]
        
        new_song = {
            "id": song_id,
            "title": song_data.get("title", ""),
            "artist": song_data.get("artist", ""),
            "startTime": song_data.get("startTime", 0.0),
            "addedAt": added_at,
            "assets": song_data.get("assets", {})
        }
        songs.append(new_song)
        
        # Sort alphabetically by artist, then title
        songs.sort(key=lambda s: (s.get("artist", "").lower(), s.get("title", "").lower()))
        self.save_songs(songs)

