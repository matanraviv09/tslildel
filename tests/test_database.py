import os
import json
import pytest
from pipeline.database import Database

@pytest.fixture
def temp_db(tmp_path):
    return tmp_path / "songs.json"

def test_add_and_get_song(temp_db):
    db = Database(str(temp_db))
    song_data = {
        "title": "Bohemian Rhapsody",
        "artist": "Queen",
        "startTime": 30.0,
        "assets": {
            "bandle": ["songs/queen-bohemian-rhapsody/step1.mp3"],
            "songless": ["songs/queen-bohemian-rhapsody/songless_0.1.mp3"]
        }
    }
    db.add_or_update_song("queen-bohemian-rhapsody", song_data)
    songs = db.load_songs()
    assert len(songs) == 1
    assert songs[0]["id"] == "queen-bohemian-rhapsody"
    assert songs[0]["title"] == "Bohemian Rhapsody"

def test_overwrite_existing_song(temp_db):
    db = Database(str(temp_db))
    song_data_1 = {"title": "Bohemian Rhapsody", "artist": "Queen", "startTime": 30.0, "assets": {}}
    db.add_or_update_song("queen-bohemian-rhapsody", song_data_1)
    
    # Wait a bit to ensure timestamp wouldn't naturally match if overwritten
    songs_before = db.load_songs()
    original_added_at = songs_before[0]["addedAt"]
    
    song_data_2 = {"title": "Bohemian Rhapsody", "artist": "Queen", "startTime": 35.0, "assets": {}}
    db.add_or_update_song("queen-bohemian-rhapsody", song_data_2)
    
    songs_after = db.load_songs()
    assert len(songs_after) == 1
    assert songs_after[0]["startTime"] == 35.0
    assert songs_after[0]["addedAt"] == original_added_at # timestamp preserved

def test_alphabetical_sorting(temp_db):
    db = Database(str(temp_db))
    # Add songs by same artist but different titles to test secondary sorting
    db.add_or_update_song("queen-somebody", {"title": "Somebody to Love", "artist": "Queen", "startTime": 0, "assets": {}})
    db.add_or_update_song("queen-bohemian", {"title": "Bohemian Rhapsody", "artist": "Queen", "startTime": 0, "assets": {}})
    db.add_or_update_song("beatles-yesterday", {"title": "Yesterday", "artist": "The Beatles", "startTime": 0, "assets": {}})
    
    songs = db.load_songs()
    assert songs[0]["id"] == "queen-bohemian" # Queen - Bohemian Rhapsody (B < S)
    assert songs[1]["id"] == "queen-somebody" # Queen - Somebody to Love
    assert songs[2]["id"] == "beatles-yesterday" # The Beatles - Yesterday (Q < T)

def test_corrupted_json_raises_error(temp_db):
    # Write corrupted JSON to the file
    with open(temp_db, "w", encoding="utf-8") as f:
        f.write("{invalid-json}")
        
    db = Database(str(temp_db))
    with pytest.raises(ValueError) as exc:
        db.load_songs()
    assert "Database file is corrupted" in str(exc.value)

