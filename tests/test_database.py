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
    song_data_2 = {"title": "Bohemian Rhapsody", "artist": "Queen", "startTime": 35.0, "assets": {}}
    db.add_or_update_song("queen-bohemian-rhapsody", song_data_1)
    db.add_or_update_song("queen-bohemian-rhapsody", song_data_2)
    songs = db.load_songs()
    assert len(songs) == 1
    assert songs[0]["startTime"] == 35.0

def test_alphabetical_sorting(temp_db):
    db = Database(str(temp_db))
    db.add_or_update_song("beatles-yesterday", {"title": "Yesterday", "artist": "The Beatles", "startTime": 0, "assets": {}})
    db.add_or_update_song("queen-bohemian", {"title": "Bohemian Rhapsody", "artist": "Queen", "startTime": 0, "assets": {}})
    songs = db.load_songs()
    assert songs[0]["id"] == "queen-bohemian" # Queen sorted first (Q < T)
    assert songs[1]["id"] == "beatles-yesterday"
