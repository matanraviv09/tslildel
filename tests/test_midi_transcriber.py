import os
import pytest
from unittest.mock import patch, MagicMock
from pipeline.midi_transcriber import MidiTranscriber

@patch("pipeline.midi_transcriber.run_inference")
@patch("pipeline.midi_transcriber.os.path.exists")
def test_transcribe(mock_exists, mock_inference):
    mock_exists.return_value = True
    mock_midi_data = MagicMock()
    mock_inference.return_value = (None, mock_midi_data, None)

    transcriber = MidiTranscriber()
    transcriber.transcribe("vocals.wav", "output.mid")
    mock_inference.assert_called_once_with("vocals.wav")
    mock_midi_data.write.assert_called_once_with("output.mid")

def test_transcribe_file_not_found():
    transcriber = MidiTranscriber()
    with pytest.raises(FileNotFoundError, match="Vocals file not found: vocals_missing.wav"):
        transcriber.transcribe("vocals_missing.wav", "output.mid")

@patch("pipeline.midi_transcriber.run_inference")
@patch("pipeline.midi_transcriber.os.path.exists")
def test_transcribe_inference_failure(mock_exists, mock_inference):
    mock_exists.return_value = True
    mock_inference.side_effect = Exception("Inference error")

    transcriber = MidiTranscriber()
    with pytest.raises(RuntimeError, match="MIDI transcription failed: Inference error"):
        transcriber.transcribe("vocals.wav", "output.mid")
