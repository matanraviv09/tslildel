import os
import logging
from basic_pitch.inference import run_inference

logger = logging.getLogger("pipeline.midi_transcriber")

class MidiTranscriber:
    def transcribe(self, vocals_path: str, output_midi_path: str) -> None:
        """
        Transcribes the melody from vocals_path audio file and outputs a MIDI representation to output_midi_path.
        """
        # Ensure the input audio file actually exists before running inference
        if not os.path.exists(vocals_path):
            logger.error("Vocals audio file not found at path: %s", vocals_path)
            raise FileNotFoundError(f"Vocals file not found: {vocals_path}")
            
        # Ensure the destination directory exists
        dir_name = os.path.dirname(output_midi_path)
        if dir_name:
            os.makedirs(dir_name, exist_ok=True)
            
        try:
            logger.info("Running Basic Pitch MIDI transcription on %s", vocals_path)
            # Run Spotify Basic Pitch inference programmatically
            model_output, midi_data, note_events = run_inference(vocals_path)
            # Save the transcribed MIDI file to the target location
            midi_data.write(output_midi_path)
        except Exception as e:
            logger.error("Basic Pitch transcription failed: %s", str(e))
            raise RuntimeError(f"MIDI transcription failed: {e}") from e
