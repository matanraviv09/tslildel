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
    def __init__(self, temp_dir: str) -> None:
        self.temp_dir = temp_dir

    def separate(self, input_audio_path: str, song_slug: str) -> Dict[str, str]:
        """
        Runs Demucs to split the input audio into 4 stems: drums, bass, vocals, other.
        Returns a dictionary of output paths.
        """
        out_dir = os.path.join(self.temp_dir, song_slug)
        os.makedirs(out_dir, exist_ok=True)
        
        # We run demucs as a CLI command
        # It splits the audio into 4 stems: drums, bass, vocals, other
        cmd = [
            "demucs",
            "-n", "htdemucs",
            "-o", out_dir,
            input_audio_path
        ]
        try:
            logger.info("Running Demucs stem separation: %s", input_audio_path)
            # Capture output so we can inspect stderr on failure
            subprocess.run(cmd, check=True, capture_output=True, text=True)
        except subprocess.CalledProcessError as e:
            logger.error("Demucs separation failed: %s", e.stderr or e.stdout)
            raise RuntimeError(f"Audio separation failed: {e.stderr or e.stdout}") from e
        except Exception as e:
            logger.error("Failed to run Demucs separation subprocess: %s", str(e))
            raise RuntimeError(f"Audio separation subprocess failed: {e}") from e
        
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
        warnings: List[str] = []
        for name, path in stems.items():
            if not os.path.exists(path):
                warn_msg = f"Stem file for {name} does not exist at {path}"
                logger.warning("Stem file missing: %s at path: %s", name, path)
                warnings.append(warn_msg)
                continue
            
            try:
                segment = AudioSegment.from_file(path, format="wav")
                # Using pydub's native dBFS property
                dbfs = segment.dBFS
                
                # If stem is too quiet (threshold: -50 dBFS)
                if dbfs < -50.0:
                    warn_msg = f"Stem '{name}' is extremely quiet (RMS: {dbfs:.1f} dBFS). Please verify."
                    logger.warning("Stem is extremely quiet: %s, dbfs: %.1f", name, dbfs)
                    warnings.append(warn_msg)
            except Exception as e:
                logger.error("Failed to calculate RMS for stem %s at path %s: %s", name, path, str(e))
                warnings.append(f"Could not calculate RMS for {name}: {e}")
                
        return warnings
