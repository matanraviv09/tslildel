# Music Web Game Pipeline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Python CLI pipeline that takes a local audio file or SoundCloud URL and generates copyright-safe, progressive stem mixes (for Bandle) and trimmed audio slices (for Songless), registering the song metadata in a central JSON database.

**Architecture:** A modular Python codebase with standalone components for downloading, stem separating, transcribing, synthesizing, mixing, and database registration, driven by a `manage.py` CLI interface and validated by unit tests (TDD).

**Tech Stack:** Python, yt-dlp, demucs, basic-pitch, mido, pydub, numpy, scipy, pytest

---

## Proposed Changes & Tasks

### Task 1: Scaffolding and Dependency Setup

**Files:**
- Create: `requirements.txt`
- Create: `pipeline/__init__.py`
- Create: `tests/__init__.py`

- [ ] **Step 1: Write requirements.txt file**
  Create `requirements.txt` containing the necessary libraries.
  ```text
  demucs==4.0.1
  basic-pitch==0.2.4
  mido==1.3.2
  pydub==0.25.1
  numpy==1.26.4
  scipy==1.12.0
  yt-dlp==2024.3.10
  pytest==8.1.1
  ```
- [ ] **Step 2: Create packages**
  Create empty `__init__.py` files in `pipeline/` and `tests/` directories to enable Python package discovery.
- [ ] **Step 3: Verify installation**
  Create a virtual environment and run the install command to ensure all packages download and install successfully.
  Run: `python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
  Expected: Installation succeeds without dependency resolution conflicts.

---

### Task 2: Database Component (`pipeline/database.py`)

**Files:**
- Create: `pipeline/database.py`
- Create: `tests/test_database.py`

- [ ] **Step 1: Write failing tests for Database operations**
  Create `tests/test_database.py` to assert JSON read/write, song additions, duplication overrides, and sorting logic.
  ```python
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
  ```
- [ ] **Step 2: Run tests to verify they fail**
  Run: `pytest tests/test_database.py -v`
  Expected: FAIL (ModuleNotFoundError: No module named 'pipeline.database')
- [ ] **Step 3: Implement Database class**
  Create `pipeline/database.py` with metadata loading, saving, and sorting.
  ```python
  import os
  import json
  from datetime import datetime
  from typing import Dict, List, Any

  class Database:
      def __init__(self, db_path: str):
          self.db_path = db_path

      def load_songs(self) -> List[Dict[str, Any]]:
          if not os.path.exists(self.db_path):
              return []
          try:
              with open(self.db_path, "r", encoding="utf-8") as f:
                  return json.load(f)
          except json.JSONDecodeError:
              return []

      def save_songs(self, songs: List[Dict[str, Any]]) -> None:
          os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
          with open(self.db_path, "w", encoding="utf-8") as f:
              json.dump(songs, f, indent=2, ensure_ascii=False)

      def add_or_update_song(self, song_id: str, song_data: Dict[str, Any]) -> None:
          songs = self.load_songs()
          # Remove existing song with same ID if present
          songs = [s for s in songs if s.get("id") != song_id]
          
          new_song = {
              "id": song_id,
              "title": song_data.get("title", ""),
              "artist": song_data.get("artist", ""),
              "startTime": song_data.get("startTime", 0.0),
              "addedAt": datetime.utcnow().isoformat() + "Z",
              "assets": song_data.get("assets", {})
          }
          songs.append(new_song)
          
          # Sort alphabetically by artist, then title
          songs.sort(key=lambda s: (s.get("artist", "").lower(), s.get("title", "").lower()))
          self.save_songs(songs)
  ```
- [ ] **Step 4: Run tests to verify they pass**
  Run: `pytest tests/test_database.py -v`
  Expected: PASS
- [ ] **Step 5: Commit changes**
  Run: `git add pipeline/database.py tests/test_database.py && git commit -m "feat: implement JSON database component"`

---

### Task 3: Downloader Component (`pipeline/downloader.py`)

**Files:**
- Create: `pipeline/downloader.py`
- Create: `tests/test_downloader.py`

- [ ] **Step 1: Write failing tests for Downloader**
  Create `tests/test_downloader.py` checking URL validation, title extraction, and mock downloads.
  ```python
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
  ```
- [ ] **Step 2: Run tests to verify they fail**
  Run: `pytest tests/test_downloader.py -v`
  Expected: FAIL (ModuleNotFoundError)
- [ ] **Step 3: Implement SoundCloudDownloader**
  Create `pipeline/downloader.py` using `yt-dlp`.
  ```python
  import re
  import os
  from typing import Dict, Any
  import yt_dlp

  class SoundCloudDownloader:
      def is_valid_url(self, url: str) -> bool:
          pattern = r"^https?://(www\.)?soundcloud\.com/[\w\-]+/[\w\-]+"
          return bool(re.match(pattern, url))

      def extract_metadata(self, url: str) -> Dict[str, str]:
          if not self.is_valid_url(url):
              raise ValueError("Invalid SoundCloud URL")
          
          ydl_opts = {
              "quiet": True,
              "skip_download": True,
          }
          with yt_dlp.YoutubeDL(ydl_opts) as ydl:
              info = ydl.extract_info(url, download=False)
              return {
                  "title": info.get("title", "Unknown Title"),
                  "artist": info.get("uploader", "Unknown Artist")
              }

      def download(self, url: str, output_path: str) -> str:
          if not self.is_valid_url(url):
              raise ValueError("Invalid SoundCloud URL")
          
          # Clean temp path directory
          os.makedirs(os.path.dirname(output_path), exist_ok=True)
          
          ydl_opts = {
              "format": "bestaudio/best",
              "outtmpl": output_path.replace(".mp3", "") + ".%(ext)s",
              "quiet": True,
              "postprocessors": [{
                  "key": "FFmpegExtractAudio",
                  "preferredcodec": "mp3",
                  "preferredquality": "192",
              }],
          }
          with yt_dlp.YoutubeDL(ydl_opts) as ydl:
              info = ydl.extract_info(url, download=True)
              ext = info.get("ext", "mp3")
              # yt-dlp might download as webm/m4a first then convert to mp3
              return output_path
  ```
- [ ] **Step 4: Run tests to verify they pass**
  Run: `pytest tests/test_downloader.py -v`
  Expected: PASS
- [ ] **Step 5: Commit changes**
  Run: `git add pipeline/downloader.py tests/test_downloader.py && git commit -m "feat: implement soundcloud downloader using yt-dlp"`

---

### Task 4: Separator Component (`pipeline/audio_separator.py`)

**Files:**
- Create: `pipeline/audio_separator.py`
- Create: `tests/test_separator.py`

- [ ] **Step 1: Write failing tests for AudioSeparator**
  Create `tests/test_separator.py` to mock demucs separation and test RMS validation.
  ```python
  import pytest
  from unittest.mock import patch, MagicMock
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
  ```
- [ ] **Step 2: Run tests to verify they fail**
  Run: `pytest tests/test_separator.py -v`
  Expected: FAIL
- [ ] **Step 3: Implement AudioSeparator class**
  Create `pipeline/audio_separator.py` calling demucs CLI or API and calculating stem RMS.
  ```python
  import os
  import subprocess
  import math
  from typing import Dict, List
  from pydub import AudioSegment

  class AudioSeparator:
      def __init__(self, temp_dir: str):
          self.temp_dir = temp_dir

      def separate(self, input_audio_path: str, song_slug: str) -> Dict[str, str]:
          out_dir = os.path.join(self.temp_dir, song_slug)
          os.makedirs(out_dir, exist_ok=True)
          
          # Execute demucs command line tool to split audio
          # Demucs will save files inside out_dir/htdemucs/<input_filename_stem>/
          cmd = [
              "demucs",
              "-n", "htdemucs",
              "--two-stems", "vocals", # Keep it modular, or get all 4 stems: drums, bass, vocals, other
              "-o", out_dir,
              input_audio_path
          ]
          # Run demucs command
          subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
          
          input_filename = os.path.basename(input_audio_path)
          name_stem = os.path.splitext(input_filename)[0]
          stem_source_dir = os.path.join(out_dir, "htdemucs", name_stem)
          
          stems = {
              "vocals": os.path.join(stem_source_dir, "vocals.wav"),
              "drums": os.path.join(stem_source_dir, "drums.wav"),
              "bass": os.path.join(stem_source_dir, "bass.wav"),
              "other": os.path.join(stem_source_dir, "other.wav"),
          }
          return stems

      def validate_stems_rms(self, stems: Dict[str, str]) -> List[str]:
          warnings = []
          for name, path in stems.items():
              if not os.path.exists(path):
                  warnings.append(f"Stem file for {name} does not exist at {path}")
                  continue
              
              segment = AudioSegment.from_file(path, format="wav")
              # Calculate dBFS manually
              if segment.rms == 0:
                  dbfs = -float("inf")
              else:
                  dbfs = 20 * math.log10(segment.rms / segment.max_possible_amplitude)
              
              # Warning threshold: -50 dBFS
              if dbfs < -50.0:
                  warnings.append(f"Stem '{name}' is extremely quiet (RMS: {dbfs:.1f} dBFS). Please verify.")
          return warnings
  ```
- [ ] **Step 4: Run tests to verify they pass**
  Run: `pytest tests/test_separator.py -v`
  Expected: PASS
- [ ] **Step 5: Commit changes**
  Run: `git add pipeline/audio_separator.py tests/test_separator.py && git commit -m "feat: implement demucs audio separator with rms checks"`

---

### Task 5: MIDI Transcriber Component (`pipeline/midi_transcriber.py`)

**Files:**
- Create: `pipeline/midi_transcriber.py`
- Create: `tests/test_midi_transcriber.py`

- [ ] **Step 1: Write failing tests for MidiTranscriber**
  Create `tests/test_midi_transcriber.py` to assert transcription is called correctly on the vocals audio.
  ```python
  import pytest
  from unittest.mock import patch, MagicMock
  from pipeline.midi_transcriber import MidiTranscriber

  @patch("pipeline.midi_transcriber.run_inference")
  def test_transcribe(mock_inference):
      mock_midi_data = MagicMock()
      mock_inference.return_value = (None, mock_midi_data, None)

      transcriber = MidiTranscriber()
      transcriber.transcribe("vocals.wav", "output.mid")
      mock_inference.assert_called_once_with("vocals.wav")
      mock_midi_data.write.assert_called_once_with("output.mid")
  ```
- [ ] **Step 2: Run tests to verify they fail**
  Run: `pytest tests/test_midi_transcriber.py -v`
  Expected: FAIL
- [ ] **Step 3: Implement MidiTranscriber class**
  Create `pipeline/midi_transcriber.py` using basic-pitch API.
  ```python
  from basic_pitch.inference import run_inference

  class MidiTranscriber:
      def transcribe(self, vocals_path: str, output_midi_path: str) -> None:
          # Run Spotify Basic Pitch inference programmatically
          model_output, midi_data, note_events = run_inference(vocals_path)
          midi_data.write(output_midi_path)
  ```
- [ ] **Step 4: Run tests to verify they pass**
  Run: `pytest tests/test_midi_transcriber.py -v`
  Expected: PASS
- [ ] **Step 5: Commit changes**
  Run: `git add pipeline/midi_transcriber.py tests/test_midi_transcriber.py && git commit -m "feat: implement basic-pitch melody to midi transcriber"`

---

### Task 6: Chiptune Synthesizer Component (`pipeline/midi_synthesizer.py`)

**Files:**
- Create: `pipeline/midi_synthesizer.py`
- Create: `tests/test_midi_synthesizer.py`

- [ ] **Step 1: Write failing tests for MidiSynthesizer**
  Create `tests/test_midi_synthesizer.py` validating synth wave length and wave output.
  ```python
  import pytest
  import os
  import mido
  from pipeline.midi_synthesizer import MidiSynthesizer

  def test_chiptune_generation(tmp_path):
      # Create a simple 1-second MIDI file
      mid = mido.MidiFile()
      track = mido.MidiTrack()
      mid.tracks.append(track)
      # Note 60 (Middle C) ON, delta 0
      track.append(mido.Message('note_on', note=60, velocity=64, time=0))
      # Note OFF after 480 ticks (approx 1 second at default tempo)
      track.append(mido.Message('note_off', note=60, velocity=64, time=480))
      
      midi_path = tmp_path / "test.mid"
      mid.save(str(midi_path))

      out_wav = tmp_path / "synth.wav"
      synthesizer = MidiSynthesizer(sample_rate=44100)
      synthesizer.synthesize(str(midi_path), str(out_wav), total_duration=2.0)
      
      assert os.path.exists(out_wav)
      assert os.path.getsize(out_wav) > 0
  ```
- [ ] **Step 2: Run tests to verify they fail**
  Run: `pytest tests/test_midi_synthesizer.py -v`
  Expected: FAIL
- [ ] **Step 3: Implement MidiSynthesizer using numpy/scipy**
  Create `pipeline/midi_synthesizer.py` with MIDI notes to square waves rendering and ADSR.
  ```python
  import mido
  import numpy as np
  from scipy.io import wavfile

  class MidiSynthesizer:
      def __init__(self, sample_rate: int = 44100):
          self.sample_rate = sample_rate

      def synthesize(self, midi_path: str, output_path: str, total_duration: float) -> None:
          mid = mido.MidiFile(midi_path)
          ticks_per_beat = mid.ticks_per_beat
          
          # Initialize output buffer filled with silence
          num_samples = int(total_duration * self.sample_rate)
          audio_data = np.zeros(num_samples, dtype=np.float32)
          
          # Default tempo: 500000 microseconds per beat (120 BPM)
          current_tempo = 500000
          
          # We parse midi messages and track elapsed time in seconds
          current_time_sec = 0.0
          active_notes = {}  # note_number -> start_time
          
          for msg in mid:
              # Convert delta time (ticks) to seconds
              if msg.time > 0:
                  seconds_per_tick = current_tempo / (ticks_per_beat * 1000000.0)
                  current_time_sec += msg.time * seconds_per_tick
              
              if msg.type == 'set_tempo':
                  current_tempo = msg.tempo
                  
              elif msg.type == 'note_on' and msg.velocity > 0:
                  active_notes[msg.note] = (current_time_sec, msg.velocity)
                  
              elif (msg.type == 'note_off') or (msg.type == 'note_on' and msg.velocity == 0):
                  if msg.note in active_notes:
                      start_time, velocity = active_notes.pop(msg.note)
                      end_time = current_time_sec
                      
                      # Synthesize note
                      freq = 440.0 * (2.0 ** ((msg.note - 69) / 12.0))
                      duration = end_time - start_time
                      if duration <= 0:
                          continue
                      
                      t = np.arange(int(duration * self.sample_rate)) / self.sample_rate
                      # Generate Square Wave
                      wave = np.sign(np.sin(2.0 * np.pi * freq * t))
                      
                      # Apply volume velocity
                      volume = (velocity / 127.0) * 0.3 # Scale down to prevent clipping
                      wave *= volume
                      
                      # Apply fast ADSR Envelope (10ms attack, 10ms release)
                      envelope = np.ones_like(wave)
                      attack_samples = int(0.010 * self.sample_rate)
                      release_samples = int(0.010 * self.sample_rate)
                      
                      if len(wave) > attack_samples + release_samples:
                          envelope[:attack_samples] = np.linspace(0, 1, attack_samples)
                          envelope[-release_samples:] = np.linspace(1, 0, release_samples)
                      elif len(wave) > 0:
                          # If note is too short, just fade in/out completely
                          half = len(wave) // 2
                          envelope[:half] = np.linspace(0, 1, half)
                          envelope[half:] = np.linspace(1, 0, len(wave) - half)
                      
                      wave *= envelope
                      
                      # Overlay wave into output buffer
                      start_idx = int(start_time * self.sample_rate)
                      end_idx = start_idx + len(wave)
                      if start_idx >= len(audio_data):
                          continue
                      
                      # Clip if overflow bounds
                      actual_end_idx = min(end_idx, len(audio_data))
                      overlay_len = actual_end_idx - start_idx
                      audio_data[start_idx:actual_end_idx] += wave[:overlay_len]
          
          # Normalize to prevent clipping, convert to 16-bit PCM WAV
          max_val = np.max(np.abs(audio_data))
          if max_val > 1.0:
              audio_data /= max_val
              
          int_audio = (audio_data * 32767).astype(np.int16)
          wavfile.write(output_path, self.sample_rate, int_audio)
  ```
- [ ] **Step 4: Run tests to verify they pass**
  Run: `pytest tests/test_midi_synthesizer.py -v`
  Expected: PASS
- [ ] **Step 5: Commit changes**
  Run: `git add pipeline/midi_synthesizer.py tests/test_midi_synthesizer.py && git commit -m "feat: implement pure python chiptune synthesizer"`

---

### Task 7: Audio Mixer & Slicer Component (`pipeline/audio_mixer.py`)

**Files:**
- Create: `pipeline/audio_mixer.py`
- Create: `tests/test_audio_mixer.py`

- [ ] **Step 1: Write failing tests for AudioMixer**
  Create `tests/test_audio_mixer.py` verifying file slices, fade-outs, and mixing.
  ```python
  import pytest
  import os
  from pydub import AudioSegment
  from pipeline.audio_mixer import AudioMixer

  @pytest.fixture
  def dummy_wavs(tmp_path):
      # Create 10-second silent wavs
      silent = AudioSegment.silent(duration=10000)
      stems = {}
      for name in ["drums", "bass", "other", "melody_synth"]:
          p = tmp_path / f"{name}.wav"
          silent.export(str(p), format="wav")
          stems[name] = str(p)
      return stems

  def test_bandle_mix(dummy_wavs, tmp_path):
      mixer = AudioMixer()
      out_dir = tmp_path / "bandle"
      os.makedirs(out_dir, exist_ok=True)
      
      bandle_files = mixer.mix_bandle_stems(dummy_wavs, str(out_dir))
      assert len(bandle_files) == 4
      assert os.path.exists(bandle_files[0]) # step1
      
  def test_songless_slice(dummy_wavs, tmp_path):
      mixer = AudioMixer()
      out_dir = tmp_path / "songless"
      os.makedirs(out_dir, exist_ok=True)
      
      # Make step4 mix first
      step4_path = tmp_path / "step4.wav"
      AudioSegment.silent(duration=10000).export(str(step4_path), format="wav")
      
      songless_files = mixer.slice_songless_clips(str(step4_path), str(out_dir), start_time=1.0)
      assert len(songless_files) == 5
      # Check 0.1s clip has approx 100ms duration (plus/minus some frame padding)
      seg = AudioSegment.from_file(songless_files[0])
      assert 90 <= len(seg) <= 150
  ```
- [ ] **Step 2: Run tests to verify they fail**
  Run: `pytest tests/test_audio_mixer.py -v`
  Expected: FAIL
- [ ] **Step 3: Implement AudioMixer class**
  Create `pipeline/audio_mixer.py` using `pydub`.
  ```python
  import os
  from typing import Dict, List
  from pydub import AudioSegment

  class AudioMixer:
      def mix_bandle_stems(self, stems: Dict[str, str], output_dir: str) -> List[str]:
          os.makedirs(output_dir, exist_ok=True)
          
          # Load all stems
          drums = AudioSegment.from_file(stems["drums"])
          bass = AudioSegment.from_file(stems["bass"])
          other = AudioSegment.from_file(stems["other"])
          melody_synth = AudioSegment.from_file(stems["melody_synth"])
          
          # Normalize stems to -12 dBFS to avoid clipping
          stems_loaded = [drums, bass, other, melody_synth]
          for i, stem in enumerate(stems_loaded):
              stems_loaded[i] = stem.normalize(headroom=3.0)
          
          drums, bass, other, melody_synth = stems_loaded
          
          # Step 1: Drums only
          step1 = drums
          # Step 2: Drums + Bass
          step2 = drums.overlay(bass)
          # Step 3: Drums + Bass + Other
          step3 = step2.overlay(other)
          # Step 4: Drums + Bass + Other + Melody Synth
          step4 = step3.overlay(melody_synth)
          
          steps = [step1, step2, step3, step4]
          output_paths = []
          for idx, step in enumerate(steps, start=1):
              p = os.path.join(output_dir, f"step{idx}.mp3")
              # Export as 192kbps MP3
              step.export(p, format="mp3", bitrate="192k")
              output_paths.append(p)
              
          return output_paths

      def slice_songless_clips(self, source_audio_path: str, output_dir: str, start_time: float) -> List[str]:
          os.makedirs(output_dir, exist_ok=True)
          full_mix = AudioSegment.from_file(source_audio_path)
          
          # Slice durations in milliseconds
          durations_ms = [100, 500, 1000, 2000, 4000]
          names = ["0.1", "0.5", "1.0", "2.0", "4.0"]
          
          start_ms = int(start_time * 1000)
          output_paths = []
          
          for duration, name in zip(durations_ms, names):
              clip = full_mix[start_ms : start_ms + duration]
              # Pad with silence if song is shorter than duration
              if len(clip) < duration:
                  clip = clip + AudioSegment.silent(duration=duration - len(clip))
              
              # Apply 50ms fade-out to prevent audio clicking/popping
              clip = clip.fade_out(50)
              
              p = os.path.join(output_dir, f"songless_{name}.mp3")
              clip.export(p, format="mp3", bitrate="192k")
              output_paths.append(p)
              
          return output_paths

      def detect_start_time(self, audio_path: str) -> float:
          # Automatically detects start time by finding first sound > -40 dBFS
          seg = AudioSegment.from_file(audio_path)
          # Check in chunks of 10ms
          chunk_size = 10
          for ms in range(0, len(seg), chunk_size):
              chunk = seg[ms : ms + chunk_size]
              if chunk.dbfs > -40.0:
                  return ms / 1000.0
          return 0.0
  ```
- [ ] **Step 4: Run tests to verify they pass**
  Run: `pytest tests/test_audio_mixer.py -v`
  Expected: PASS
- [ ] **Step 5: Commit changes**
  Run: `git add pipeline/audio_mixer.py tests/test_audio_mixer.py && git commit -m "feat: implement stems mixer and songless clips slicer"`

---

### Task 8: CLI Entry Point (`manage.py`)

**Files:**
- Create: `manage.py`
- Create: `tests/test_manage.py`

- [ ] **Step 1: Write failing tests for CLI workflow**
  Create `tests/test_manage.py` to test parsing arguments and checking that it calls appropriate pipeline helpers.
  ```python
  import pytest
  from unittest.mock import patch, MagicMock
  from manage import main

  @patch("manage.sys.argv")
  @patch("manage.SoundCloudDownloader")
  @patch("manage.AudioSeparator")
  @patch("manage.MidiTranscriber")
  @patch("manage.MidiSynthesizer")
  @patch("manage.AudioMixer")
  @patch("manage.Database")
  def test_cli_soundcloud_flow(mock_db, mock_mixer, mock_synth, mock_trans, mock_separator, mock_downloader, mock_argv):
      # Set CLI arguments
      mock_argv.value = [
          "manage.py", "add-song",
          "--url", "https://soundcloud.com/queen/bohemian-rhapsody"
      ]
      
      # Mock downloader metadata extraction
      mock_dl_instance = mock_downloader.return_value
      mock_dl_instance.is_valid_url.return_value = True
      mock_dl_instance.extract_metadata.return_value = {"title": "Bohemian Rhapsody", "artist": "Queen"}
      mock_dl_instance.download.return_value = "/tmp/download.mp3"
      
      # Mock separator output paths
      mock_sep_instance = mock_separator.return_value
      mock_stems = {"vocals": "/tmp/v.wav", "drums": "/tmp/d.wav", "bass": "/tmp/b.wav", "other": "/tmp/o.wav"}
      mock_sep_instance.separate.return_value = mock_stems
      mock_sep_instance.validate_stems_rms.return_value = []
      
      # Mock mixer detection
      mock_mixer_instance = mock_mixer.return_value
      mock_mixer_instance.detect_start_time.return_value = 5.0
      mock_mixer_instance.mix_bandle_stems.return_value = ["step1.mp3", "step2.mp3", "step3.mp3", "step4.mp3"]
      mock_mixer_instance.slice_songless_clips.return_value = ["sl_0.1.mp3"]

      # Run main CLI code
      with pytest.raises(SystemExit) as exc:
          main()
      assert exc.value.code == 0
  ```
- [ ] **Step 2: Run tests to verify they fail**
  Run: `pytest tests/test_manage.py -v`
  Expected: FAIL
- [ ] **Step 3: Implement main CLI script**
  Create `manage.py` tying together all pipeline classes.
  ```python
  import sys
  import os
  import argparse
  import shutil
  from pipeline.downloader import SoundCloudDownloader
  from pipeline.audio_separator import AudioSeparator
  from pipeline.midi_transcriber import MidiTranscriber
  from pipeline.midi_synthesizer import MidiSynthesizer
  from pipeline.audio_mixer import AudioMixer
  from pipeline.database import Database
  from pydub import AudioSegment

  def slugify(text: str) -> str:
      import re
      text = text.lower().strip()
      text = re.sub(r'[^\w\s-]', '', text)
      text = re.sub(r'[\s_-]+', '-', text)
      return text

  def main():
      parser = argparse.ArgumentParser(description="Music Web Game Pipeline CLI")
      subparsers = parser.add_subparsers(dest="command", required=True)
      
      add_parser = subparsers.add_parser("add-song", help="Process and add a new song")
      add_parser.add_file_group = add_parser.add_mutually_exclusive_group(required=True)
      add_parser.add_file_group.add_argument("--file", help="Path to local audio file")
      add_parser.add_file_group.add_argument("--url", help="SoundCloud track URL")
      
      add_parser.add_argument("--title", help="Song Title (auto-extracted if URL is provided)")
      add_parser.add_argument("--artist", help="Song Artist (auto-extracted if URL is provided)")
      add_parser.add_argument("--start-time", type=float, help="Start offset in seconds for Songless clips (auto-detected if omitted)")
      add_parser.add_argument("--volume-adjust-vocals", type=float, default=0.0, help="Adjustment in dB for vocals before MIDI conversion")
      
      args = parser.parse_args()
      
      if args.command == "add-song":
          temp_dir = os.path.abspath("temp")
          public_dir = os.path.abspath("public")
          db_path = os.path.join(public_dir, "songs.json")
          
          # Initialize helpers
          downloader = SoundCloudDownloader()
          separator = AudioSeparator(temp_dir=temp_dir)
          transcriber = MidiTranscriber()
          synthesizer = MidiSynthesizer()
          mixer = AudioMixer()
          db = Database(db_path)
          
          # Step 1: Handle input source
          input_file_path = ""
          song_title = args.title
          song_artist = args.artist
          
          if args.url:
              print(f"[*] Analyzing URL: {args.url}")
              metadata = downloader.extract_metadata(args.url)
              if not song_title:
                  song_title = metadata["title"]
              if not song_artist:
                  song_artist = metadata["artist"]
              
              song_slug = slugify(f"{song_artist}-{song_title}")
              input_file_path = os.path.join(temp_dir, song_slug, "downloaded.mp3")
              print(f"[*] Downloading track from SoundCloud...")
              downloader.download(args.url, input_file_path)
          else:
              if not song_title or not song_artist:
                  print("[-] Error: --title and --artist are required when using local file.")
                  sys.exit(1)
              song_slug = slugify(f"{song_artist}-{song_title}")
              input_file_path = os.path.abspath(args.file)
          
          print(f"[*] Processing Song: {song_artist} - {song_title} (ID: {song_slug})")
          
          # Step 2: Separate Stems
          print(f"[*] Separating stems using Demucs...")
          stems = separator.separate(input_file_path, song_slug)
          
          # Validate stems quality
          warnings = separator.validate_stems_rms(stems)
          for warning in warnings:
              print(f"[WARNING] {warning}")
          
          # Step 3: Transcribe Vocals to MIDI
          print(f"[*] Transcribing vocal melody to MIDI...")
          vocals_file = stems["vocals"]
          
          # If volume adjust is requested, apply it
          if args.volume_adjust_vocals != 0.0:
              vocals_seg = AudioSegment.from_file(vocals_file, format="wav")
              vocals_seg = vocals_seg + args.volume_adjust_vocals
              adjusted_vocals_path = vocals_file.replace(".wav", "_adjusted.wav")
              vocals_seg.export(adjusted_vocals_path, format="wav")
              vocals_file = adjusted_vocals_path
              
          midi_path = os.path.join(temp_dir, song_slug, "vocals.mid")
          transcriber.transcribe(vocals_file, midi_path)
          
          # Step 4: Synthesize MIDI to retro audio
          print(f"[*] Synthesizing MIDI to chiptune...")
          vocals_len_sec = len(AudioSegment.from_file(stems["vocals"])) / 1000.0
          melody_synth_path = os.path.join(temp_dir, song_slug, "melody_synth.wav")
          synthesizer.synthesize(midi_path, melody_synth_path, total_duration=vocals_len_sec)
          stems["melody_synth"] = melody_synth_path
          
          # Step 5: Mix Bandle steps
          print(f"[*] Mixing progressive Bandle stems...")
          song_output_dir = os.path.join(public_dir, "songs", song_slug)
          bandle_files = mixer.mix_bandle_stems(stems, song_output_dir)
          
          # Step 6: Detect start time and slice Songless clips
          start_time = args.start_time
          if start_time is None:
              print(f"[*] Auto-detecting Songless start offset...")
              # Use the mixed step 4 track for start point detection
              start_time = mixer.detect_start_time(bandle_files[3])
              print(f"[*] Auto-detected start offset: {start_time:.2f}s")
              
          print(f"[*] Slicing Songless clips at offset {start_time:.2f}s...")
          songless_files = mixer.slice_songless_clips(bandle_files[3], song_output_dir, start_time)
          
          # Step 7: Update Database
          # Relative paths for frontend serving
          relative_bandle = [os.path.relpath(f, public_dir) for f in bandle_files]
          relative_songless = [os.path.relpath(f, public_dir) for f in songless_files]
          
          song_data = {
              "title": song_title,
              "artist": song_artist,
              "startTime": start_time,
              "assets": {
                  "bandle": relative_bandle,
                  "songless": relative_songless
              }
          }
          db.add_or_update_song(song_slug, song_data)
          print(f"[+] Success! Fully processed and added {song_artist} - {song_title}")
          
          # Clean temporary working files
          shutil.rmtree(os.path.join(temp_dir, song_slug), ignore_errors=True)
          sys.exit(0)

  if __name__ == "__main__":
      main()
  ```
- [ ] **Step 4: Run tests to verify they pass**
  Run: `pytest tests/test_manage.py -v`
  Expected: PASS
- [ ] **Step 5: Commit changes**
  Run: `git add manage.py tests/test_manage.py && git commit -m "feat: implement CLI command manager interface"`
