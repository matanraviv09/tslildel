import pytest
from unittest.mock import patch, MagicMock
from pipeline.downloader import SoundCloudDownloader

def test_url_validation():
    downloader = SoundCloudDownloader()
    
    # Valid track URLs
    assert downloader.is_valid_url("https://soundcloud.com/artist-name/track-name")
    assert downloader.is_valid_url("http://soundcloud.com/artist/track")
    assert downloader.is_valid_url("https://www.soundcloud.com/artist/track")
    assert downloader.is_valid_url("https://m.soundcloud.com/artist/track")
    assert downloader.is_valid_url("https://soundcloud.com/artist/track/")
    
    # Invalid URLs (general)
    assert not downloader.is_valid_url("https://google.com")
    assert not downloader.is_valid_url("https://soundcloud.com/")
    assert not downloader.is_valid_url("https://soundcloud.com/artist")
    
    # Invalid URLs (reserved keywords / non-tracks)
    assert not downloader.is_valid_url("https://soundcloud.com/tags/pop")
    assert not downloader.is_valid_url("https://soundcloud.com/discover/weekly")
    assert not downloader.is_valid_url("https://soundcloud.com/artist/sets/playlist-slug")
    assert not downloader.is_valid_url("https://soundcloud.com/artist/playlists/set-slug")

@patch("pipeline.downloader.yt_dlp.YoutubeDL")
def test_extract_metadata(mock_ytdl):
    downloader = SoundCloudDownloader()
    mock_info = {
        "title": "Bohemian Rhapsody",
        "uploader": "Queen"
    }
    mock_instance = MagicMock()
    mock_instance.extract_info.return_value = mock_info
    mock_ytdl.return_value.__enter__.return_value = mock_instance

    metadata = downloader.extract_metadata("https://soundcloud.com/queen/bohemian-rhapsody")
    assert metadata["title"] == "Bohemian Rhapsody"
    assert metadata["artist"] == "Queen"

@patch("pipeline.downloader.yt_dlp.YoutubeDL")
@patch("pipeline.downloader.os.makedirs")
def test_download_standard_mp3(mock_makedirs, mock_ytdl):
    downloader = SoundCloudDownloader()
    mock_instance = MagicMock()
    mock_ytdl.return_value.__enter__.return_value = mock_instance

    output_path = "downloads/track.mp3"
    res = downloader.download("https://soundcloud.com/queen/bohemian-rhapsody", output_path)
    
    assert res == "downloads/track.mp3"
    mock_instance.extract_info.assert_called_once_with("https://soundcloud.com/queen/bohemian-rhapsody", download=True)

@patch("pipeline.downloader.yt_dlp.YoutubeDL")
@patch("pipeline.downloader.os.makedirs")
def test_download_wav_to_mp3_extension_coercion(mock_makedirs, mock_ytdl):
    downloader = SoundCloudDownloader()
    mock_instance = MagicMock()
    mock_ytdl.return_value.__enter__.return_value = mock_instance

    # Even if output_path is requested as .wav, the postprocessor will save it as .mp3.
    # The download function must coerce the returned path to .mp3.
    output_path = "downloads/track.wav"
    res = downloader.download("https://soundcloud.com/queen/bohemian-rhapsody", output_path)
    
    assert res == "downloads/track.mp3"

@patch("pipeline.downloader.yt_dlp.YoutubeDL")
@patch("pipeline.downloader.os.makedirs")
def test_download_globally_protected_path(mock_makedirs, mock_ytdl):
    downloader = SoundCloudDownloader()
    mock_instance = MagicMock()
    mock_ytdl.return_value.__enter__.return_value = mock_instance

    # Directory name contains '.mp3'. Global replacement must not corrupt it.
    output_path = "downloads/my.mp3.tracks/track.mp3"
    res = downloader.download("https://soundcloud.com/queen/bohemian-rhapsody", output_path)
    
    assert res == "downloads/my.mp3.tracks/track.mp3"

def test_extract_metadata_invalid_url():
    downloader = SoundCloudDownloader()
    with pytest.raises(ValueError, match="Invalid SoundCloud URL"):
        downloader.extract_metadata("https://google.com")

def test_download_invalid_url():
    downloader = SoundCloudDownloader()
    with pytest.raises(ValueError, match="Invalid SoundCloud URL"):
        downloader.download("https://google.com", "downloads/track.mp3")

@patch("pipeline.downloader.yt_dlp.YoutubeDL")
def test_extract_metadata_failure(mock_ytdl):
    downloader = SoundCloudDownloader()
    mock_instance = MagicMock()
    mock_instance.extract_info.side_effect = Exception("API Error")
    mock_ytdl.return_value.__enter__.return_value = mock_instance

    with pytest.raises(ValueError, match="Metadata extraction failed: API Error"):
        downloader.extract_metadata("https://soundcloud.com/queen/bohemian-rhapsody")

@patch("pipeline.downloader.yt_dlp.YoutubeDL")
@patch("pipeline.downloader.os.makedirs")
def test_download_failure(mock_makedirs, mock_ytdl):
    downloader = SoundCloudDownloader()
    mock_instance = MagicMock()
    mock_instance.extract_info.side_effect = Exception("Network Error")
    mock_ytdl.return_value.__enter__.return_value = mock_instance

    with pytest.raises(RuntimeError, match="Download failed: Network Error"):
        downloader.download("https://soundcloud.com/queen/bohemian-rhapsody", "downloads/track.mp3")

