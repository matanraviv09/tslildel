# Music Web Game Backend Pipeline Design

This specification defines the backend pipeline for a music web game platform. The pipeline processes raw song audio files to generate copyright-safe game assets for two games: **Bandle** and **Songless**.

---

## 1. System Overview

```mermaid
graph TD
    SoundCloud[SoundCloud URL] -->|yt-dlp| Downloader[Audio Downloader]
    Downloader -->|Audio File| Sep[Demucs Audio Separator]
    Input[Local Audio File] --> Sep
    Sep --> |drums, bass, other| Mixer[Audio Mixer & Slicer]
    Sep --> |vocals| Trans[Basic Pitch Transcriber]
    Trans --> |MIDI File| Synth[Chiptune MIDI Synthesizer]
    Synth --> |Melody Synth Stem| Mixer
    Mixer --> |Pre-Mixed Progressive Tracks| BandleAssets[Bandle Assets]
    Mixer --> |Trimmed Slices| SonglessAssets[Songless Assets]
    Mixer --> DB[JSON Database Update]
```

The pipeline is packaged as a local Python command-line utility. When a new song is added (either via local file path or a SoundCloud URL), the pipeline downloads/streams the audio if necessary, splits the audio into stems, transcribes the vocal melody to a MIDI file, synthesizes the MIDI to a retro chiptune stem, pre-mixes progressive tracks, cuts trimmed audio clips, and updates the central metadata database.

---

## 2. Directory Structure

```text
tslildel/
├── requirements.txt            # Python dependencies (demucs, basic-pitch, mido, pydub, numpy, yt-dlp, pytest)
├── manage.py                   # Main CLI entry point
├── pipeline/                   # Python package for processing logic
│   ├── __init__.py
│   ├── downloader.py           # SoundCloud / URL downloader (yt-dlp wrapper)
│   ├── audio_separator.py      # Demucs wrapper with RMS validation
│   ├── midi_transcriber.py     # Basic Pitch wrapper
│   ├── midi_synthesizer.py     # Pure Python chiptune synth (mido + numpy)
│   ├── audio_mixer.py          # Stems mixer and slicer (pydub)
│   └── database.py             # JSON database reader/writer
├── tests/                      # Automated tests (TDD)
│   ├── test_downloader.py
│   ├── test_synthesizer.py
│   ├── test_mixer.py
│   └── test_database.py
└── public/                     # Output directory for the web frontend
    ├── songs.json              # Central song database
    └── songs/                  # Individual song asset directories
        └── <song-slug>/
            ├── step1.mp3       # Bandle Step 1: Drums only
            ├── step2.mp3       # Bandle Step 2: Drums + Bass
            ├── step3.mp3       # Bandle Step 3: Drums + Bass + Other
            ├── step4.mp3       # Bandle Step 4: Drums + Bass + Other + Melody Synth
            ├── songless_0.1.mp3# Songless Step 1 (0.1s)
            ├── songless_0.5.mp3# Songless Step 2 (0.5s)
            ├── songless_1.0.mp3# Songless Step 3 (1.0s)
            ├── songless_2.0.mp3# Songless Step 4 (2.0s)
            └── songless_4.0.mp3# Songless Step 5 (4.0s)
```

---

## 3. CLI Interface

The CLI command is run using `manage.py` and supports either a local audio file or a SoundCloud/web URL:

```bash
# Option A: Adding from a local file
python manage.py add-song \
  --file path/to/song.mp3 \
  --title "Bohemian Rhapsody" \
  --artist "Queen" \
  --start-time 35.5 \
  --volume-adjust-vocals 0.0

# Option B: Adding from a SoundCloud link (auto-fetching title/artist if omitted)
python manage.py add-song \
  --url "https://soundcloud.com/queen-official/bohemian-rhapsody" \
  --start-time 35.5
```

### Parameters
*   `--file` (Optional): Path to the input audio file. Required if `--url` is not provided.
*   `--url` (Optional): SoundCloud/web URL. Required if `--file` is not provided.
*   `--title` (Optional): Title of the song. If using `--url` and this is omitted, it will be auto-extracted from the webpage metadata.
*   `--artist` (Optional): Artist name. If using `--url` and this is omitted, it will be auto-extracted from the webpage metadata.
*   `--start-time` (Optional): Start timestamp (in seconds) for the Songless trimmed clips. If not provided, the pipeline skips initial silence and starts at the first detected sound.
*   `--volume-adjust-vocals` (Optional): Gain adjustment in decibels (dB) applied to the vocals track before running MIDI transcription.

---

## 4. Components Detail

### 4.1 Audio Separation (`pipeline/audio_separator.py`)
Uses the `demucs` library to separate the source audio into 4 stems: `vocals.wav`, `drums.wav`, `bass.wav`, and `other.wav`.
*   **Validation**:
    *   For each stem, computes the RMS energy using `pydub`.
    *   If the RMS of any stem is below `-50 dBFS`, a warning is logged to the CLI to alert the admin (e.g., a quiet or missing bass stem).
    *   Keeps raw WAV stems in `temp/<song-slug>/` for manual listening checks.

### 4.2 MIDI Transcription (`pipeline/midi_transcriber.py`)
Uses Spotify's `basic-pitch` library to analyze the isolated `vocals.wav` file and output a MIDI representation of the vocal/melody line to `vocals.mid`.

### 4.3 Chiptune MIDI Synthesizer (`pipeline/midi_synthesizer.py`)
A pure Python synthesizer built with `mido` and `numpy` to generate a chiptune/8-bit instrument track from `vocals.mid`.
*   **Synthesis**:
    *   Converts MIDI note numbers to frequencies ($f = 440 \times 2^{(\text{note} - 69) / 12}$).
    *   Generates square waves at a $44.1\text{ kHz}$ sample rate.
    *   Applies a fast $10\text{ ms}$ ADSR Attack/Release envelope to eliminate audio popping at note transitions.
*   **Result**: Produces `melody_synth.wav`, perfectly aligned with the original song timeline.

### 4.4 Audio Mixer & Slicer (`pipeline/audio_mixer.py`)
Combines the separated backing tracks and the synthesized melody into game-ready audio assets using `pydub`.
*   **Bandle Mixer**:
    *   Step 1 Mix: `drums` only.
    *   Step 2 Mix: `drums` + `bass`.
    *   Step 3 Mix: `drums` + `bass` + `other`.
    *   Step 4 Mix: `drums` + `bass` + `other` + `melody_synth`.
    *   All combinations are mixed and normalized in the backend, eliminating frontend synchronization issues.
*   **Songless Slicer**:
    *   Uses the Step 4 copyright-safe mix.
    *   Starts at the specified `--start-time` (or auto-detects first sound above `-40 dBFS`).
    *   Slices audio clips of lengths: `0.1s`, `0.5s`, `1.0s`, `2.0s`, and `4.0s`.
    *   Applies a $50\text{ ms}$ fade-out at the end of each clip to prevent popping.

### 4.5 Database Updater (`pipeline/database.py`)
Manages reading, updating, and writing the central song registry in `public/songs.json`.
*   Generates a slugified unique ID for the song (e.g. `artist-title` -> `queen-bohemian-rhapsody`).
*   Inserts or overwrites the song metadata and asset paths.
*   Sorts all entries alphabetically by `artist` and `title`.

### 4.6 Downloader (`pipeline/downloader.py`)
Fetches songs from remote URLs (specifically SoundCloud).
*   Uses `yt-dlp` to download the audio stream directly.
*   Extracts metadata (title, artist/uploader) from the track if not explicitly provided by the user.
*   Converts/saves the downloaded audio to a temporary WAV/MP3 file to feed into the Demucs separator.

---

## 5. Verification Plan

### 5.1 Automated Tests
We will build a test suite under `tests/` utilizing `pytest`:
*   **Downloader Tests** (`tests/test_downloader.py`): Verifies URL validation, metadata extraction, and successful download of temporary audio files.
*   **Synthesizer Tests** (`tests/test_synthesizer.py`): Verifies MIDI files are parsed correctly and output WAVs match the expected sample rate and duration.
*   **Mixer Tests** (`tests/test_mixer.py`): Verifies progressive stem mixes and songless slices are generated with the exact requested durations and have de-clicking fade-outs applied.
*   **Database Tests** (`tests/test_database.py`): Verifies that new songs append correctly, existing songs are overwritten, sorting works, and JSON files are formatted properly.

### 5.2 Manual Verification
*   Log checks: Verify that the CLI prints warnings for low RMS audio signals.
*   URL checks: Run the pipeline with active SoundCloud URLs and verify metadata extraction and downloading works.
*   Audit tracks: Admin listens to output files in `public/songs/<song-slug>/` to verify clean mixing and alignment.
