import pytest
from unittest.mock import patch, MagicMock
import subprocess
from pipeline.audio_separator import AudioSeparator

@patch("pipeline.audio_separator.os.path.exists")
@patch("pipeline.audio_separator.AudioSegment")
def test_rms_validation_warning(mock_audioseg, mock_exists):
    mock_exists.return_value = True
    # Mock quiet drum track (-60 dBFS)
    mock_drum = MagicMock()
    mock_drum.rms = 10  # Low value
    mock_drum.max_possible_amplitude = 32768
    # Mock loud bass track (-10 dBFS)
    mock_bass = MagicMock()
    mock_bass.rms = 10000
    mock_bass.max_possible_amplitude = 32768

    mock_audioseg.from_file.side_effect = lambda path, format: mock_drum if "drums" in path else mock_bass

    separator = AudioSeparator(temp_dir="/tmp")
    warnings = separator.validate_stems_rms({
        "drums": "/tmp/drums.wav",
        "bass": "/tmp/bass.wav"
    })
    assert len(warnings) == 1
    assert "drums" in warnings[0]

@patch("pipeline.audio_separator.subprocess.run")
@patch("pipeline.audio_separator.os.makedirs")
def test_separate_demucs_mock(mock_makedirs, mock_run):
    separator = AudioSeparator(temp_dir="/tmp/test_sep")
    stems = separator.separate(input_audio_path="/some/input/song.mp3", song_slug="my_song")
    
    # Check subprocess.run called with correct CLI command
    mock_run.assert_called_once_with(
        ["demucs", "-n", "htdemucs", "-o", "/tmp/test_sep/my_song", "/some/input/song.mp3"],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )
    
    # Check dictionary structure
    assert stems == {
        "vocals": "/tmp/test_sep/my_song/htdemucs/song/vocals.wav",
        "drums": "/tmp/test_sep/my_song/htdemucs/song/drums.wav",
        "bass": "/tmp/test_sep/my_song/htdemucs/song/bass.wav",
        "other": "/tmp/test_sep/my_song/htdemucs/song/other.wav",
    }
