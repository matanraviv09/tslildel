import os
import subprocess
import math
import logging
from typing import Dict, List
from pydub import AudioSegment

logger = logging.getLogger("pipeline.audio_separator")

class AudioSeparator:
    """
    Handles separation of input audio into stems using Demucs CLI tool,
    and validation of stem audio levels (RMS).
    """
    def __init__(self, temp_dir: str):
        self.temp_dir = temp_dir

    def separate(self, input_audio_path: str, song_slug: str) -> Dict[str, str]:
        """
        Runs Demucs to split the input audio into 4 stems: drums, bass, vocals, other.
        Returns a dictionary of output paths.
        """
        out_dir = os.path.join(self.temp_dir, song_slug)
        os.makedirs(out_dir, exist_ok=True)
        
        # Demucs expects the file path to exist, and writes the output stems.
        cmd = [
            "demucs",
            "-n", "htdemucs",
            "-o", out_dir,
            input_audio_path
        ]
        try:
            logger.info("Running Demucs stem separation on %s", input_audio_path)
            # Run demucs subprocess with suppressed stdout/stderr to keep output clean.
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception as e:
            logger.error("Demucs separation failed for %s: %s", input_audio_path, str(e))
            raise RuntimeError(f"Audio separation failed: {e}") from e
        
        input_filename = os.path.basename(input_audio_path)
        name_stem = os.path.splitext(input_filename)[0]
        # Demucs saves stems under: out_dir/htdemucs/<name_stem>/
        stem_source_dir = os.path.join(out_dir, "htdemucs", name_stem)
        
        stems = {
            "vocals": os.path.join(stem_source_dir, "vocals.wav"),
            "drums": os.path.join(stem_source_dir, "drums.wav"),
            "bass": os.path.join(stem_source_dir, "bass.wav"),
            "other": os.path.join(stem_source_dir, "other.wav"),
        }
        return stems

    def validate_stems_rms(self, stems: Dict[str, str]) -> List[str]:
        """
        Validates the RMS energy of each stem and triggers warnings for
        stems that are silent or extremely quiet (below -50 dBFS).
        """
        warnings = []
        for name, path in stems.items():
            if not os.path.exists(path):
                warnings.append(f"Stem file for {name} does not exist at {path}")
                continue
            
            try:
                segment = AudioSegment.from_file(path, format="wav")
                if segment.rms == 0:
                    dbfs = -float("inf")
                else:
                    dbfs = 20 * math.log10(segment.rms / segment.max_possible_amplitude)
                
                # If stem is too quiet (threshold: -50 dBFS)
                if dbfs < -50.0:
                    warn_msg = f"Stem '{name}' is extremely quiet (RMS: {dbfs:.1f} dBFS). Please verify."
                    logger.warning(warn_msg)
                    warnings.append(warn_msg)
            except Exception as e:
                logger.error("Failed to calculate RMS for %s: %s", path, str(e))
                warnings.append(f"Could not calculate RMS for {name}: {e}")
                
        return warnings
