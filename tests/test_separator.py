import os
import pytest
import subprocess
from unittest.mock import patch, MagicMock
from pydub import AudioSegment
from pipeline.audio_separator import AudioSeparator

@pytest.fixture
def temp_dir(tmp_path):
    return tmp_path / "temp"

@patch("pipeline.audio_separator.os.path.exists")
@patch("pipeline.audio_separator.AudioSegment")
def test_rms_validation_warning(mock_audioseg, mock_exists, temp_dir):
    mock_exists.return_value = True
    # Mock quiet drum track (-60 dBFS)
    mock_drum = MagicMock()
    mock_drum.dBFS = -60.0
    # Mock loud bass track (-10 dBFS)
    mock_bass = MagicMock()
    mock_bass.dBFS = -10.0

    mock_audioseg.from_file.side_effect = lambda path, format: mock_drum if "drums" in path else mock_bass

    separator = AudioSeparator(temp_dir=str(temp_dir))
    warnings = separator.validate_stems_rms({
        "drums": "drums.wav",
        "bass": "bass.wav"
    })
    assert len(warnings) == 1
    assert "drums" in warnings[0]

@patch("pipeline.audio_separator.os.path.exists")
@patch("pipeline.audio_separator.AudioSegment")
def test_rms_validation_success_no_warnings(mock_audioseg, mock_exists, temp_dir):
    mock_exists.return_value = True
    mock_stem = MagicMock()
    mock_stem.dBFS = -12.0
    mock_audioseg.from_file.return_value = mock_stem

    separator = AudioSeparator(temp_dir=str(temp_dir))
    warnings = separator.validate_stems_rms({
        "drums": "drums.wav",
        "bass": "bass.wav"
    })
    assert len(warnings) == 0

@patch("pipeline.audio_separator.os.path.exists")
def test_rms_validation_missing_files(mock_exists, temp_dir):
    mock_exists.return_value = False

    separator = AudioSeparator(temp_dir=str(temp_dir))
    warnings = separator.validate_stems_rms({
        "drums": "drums.wav"
    })
    assert len(warnings) == 1
    assert "does not exist" in warnings[0]

@patch("pipeline.audio_separator.subprocess.run")
def test_separate_demucs_success(mock_run, temp_dir):
    mock_run.return_value = MagicMock(returncode=0)

    separator = AudioSeparator(temp_dir=str(temp_dir))
    
    stems = separator.separate("input.mp3", "song-slug")
        
    assert stems["vocals"] == os.path.join(temp_dir, "song-slug", "htdemucs", "input", "vocals.wav")
    assert stems["drums"] == os.path.join(temp_dir, "song-slug", "htdemucs", "input", "drums.wav")

@patch("pipeline.audio_separator.subprocess.run")
def test_separate_demucs_failure(mock_run, temp_dir):
    # Mock subprocess.run raising CalledProcessError
    mock_run.side_effect = subprocess.CalledProcessError(
        returncode=1,
        cmd=["demucs"],
        stderr="GPU Out of Memory"
    )

    separator = AudioSeparator(temp_dir=str(temp_dir))
    with pytest.raises(RuntimeError, match="Audio separation failed: GPU Out of Memory"):
        separator.separate("input.mp3", "song-slug")

