import re
import os
import logging
from typing import Dict, Any
import yt_dlp

# Set up logger for the downloader component
logger = logging.getLogger("pipeline.downloader")

class SoundCloudDownloader:
    """
    A class to validate, extract metadata from, and download audio tracks from SoundCloud.
    """

    def is_valid_url(self, url: str) -> bool:
        """
        Validates whether the provided URL is a valid SoundCloud track URL.
        
        We match the structure of standard soundcloud track URLs, which contains
        the domain followed by the artist profile name and the track slug.
        """
        pattern = r"^https?://(www\.)?soundcloud\.com/[\w\-]+/[\w\-]+"
        return bool(re.match(pattern, url))

    def extract_metadata(self, url: str) -> Dict[str, str]:
        """
        Extracts song metadata (title and artist) from the SoundCloud URL using yt_dlp.
        
        Raises ValueError if URL is invalid or if extraction fails.
        """
        if not self.is_valid_url(url):
            logger.error(f"Attempted to extract metadata from invalid URL: {url}")
            raise ValueError("Invalid SoundCloud URL")
        
        ydl_opts = {
            "quiet": True,
            "skip_download": True,
        }
        
        # Using yt_dlp in non-download mode to fetch only the track's metadata dictionary.
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                if not info:
                    raise ValueError("No metadata returned by yt_dlp")
                return {
                    "title": info.get("title", "Unknown Title"),
                    "artist": info.get("uploader", "Unknown Artist")
                }
        except Exception as e:
            logger.error(f"Failed to extract metadata for {url}: {e}")
            raise ValueError(f"Metadata extraction failed: {e}") from e

    def download(self, url: str, output_path: str) -> str:
        """
        Downloads the audio stream from the SoundCloud URL and converts it to MP3 using ffmpeg postprocessors.
        
        Ensures the parent directories for output_path exist prior to downloading.
        Returns the output path on successful download.
        Raises ValueError if URL is invalid, or RuntimeError if download fails.
        """
        if not self.is_valid_url(url):
            logger.error(f"Attempted to download from invalid URL: {url}")
            raise ValueError("Invalid SoundCloud URL")
        
        # Ensure the destination directory exists
        dir_name = os.path.dirname(output_path)
        if dir_name:
            os.makedirs(dir_name, exist_ok=True)
            
        # We specify the output template. yt_dlp appends the extension automatically,
        # so we strip any existing .mp3 extension from the template name.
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
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.extract_info(url, download=True)
                return output_path
        except Exception as e:
            logger.error(f"Failed to download track from {url} to {output_path}: {e}")
            raise RuntimeError(f"Download failed: {e}") from e
