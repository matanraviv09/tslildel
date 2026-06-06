import pytest
from unittest.mock import patch, MagicMock
from pipeline.downloader import SoundCloudDownloader

def test_invalid_url():
    downloader = SoundCloudDownloader()
    assert not downloader.is_valid_url("https://google.com")
    assert downloader.is_valid_url("https://soundcloud.com/artist/track")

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
def test_download(mock_makedirs, mock_ytdl):
    downloader = SoundCloudDownloader()
    mock_instance = MagicMock()
    mock_ytdl.return_value.__enter__.return_value = mock_instance

    output_path = "downloads/track.mp3"
    res = downloader.download("https://soundcloud.com/queen/bohemian-rhapsody", output_path)
    
    assert res == output_path
    mock_instance.extract_info.assert_called_once_with("https://soundcloud.com/queen/bohemian-rhapsody", download=True)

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
