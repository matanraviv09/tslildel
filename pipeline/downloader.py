import os
import logging
from typing import Dict, Any
from urllib.parse import urlparse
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
        
        A valid track URL has the host soundcloud.com (or m.soundcloud.com/www.soundcloud.com)
        and contains exactly two path segments (artist and track slug), excluding reserved pages.
        """
        try:
            parsed = urlparse(url)
            netloc = parsed.netloc.lower()
            if netloc not in ("soundcloud.com", "www.soundcloud.com", "m.soundcloud.com"):
                return False
            
            # Clean and split the path segments
            path = parsed.path.strip("/")
            if not path:
                return False
                
            segments = path.split("/")
            if len(segments) != 2:
                return False
                
            # Exclude reserved SoundCloud pages
            reserved = {
                "tags", "discover", "sets", "playlists", "charts", "pages", "jobs", 
                "press", "terms", "privacy", "cookies", "imprint", "news", 
                "community", "creators", "upload", "pro", "help", "search"
            }
            if segments[0].lower() in reserved or segments[1].lower() in reserved:
                return False
                
            return True
        except Exception:
            return False

    def extract_metadata(self, url: str) -> Dict[str, str]:
        """
        Extracts song metadata (title and artist) from the SoundCloud URL using yt_dlp.
        
        Raises ValueError if URL is invalid or if extraction fails.
        """
        if not self.is_valid_url(url):
            logger.error("Attempted to extract metadata from invalid URL: %s", url)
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
            logger.error("Failed to extract metadata for URL %s: %s", url, str(e))
            raise ValueError(f"Metadata extraction failed: {e}") from e

    def download(self, url: str, output_path: str) -> str:
        """
        Downloads the audio stream from the SoundCloud URL and converts it to MP3 using ffmpeg postprocessors.
        
        Ensures the parent directories for output_path exist prior to downloading.
        Returns the output path on successful download.
        Raises ValueError if URL is invalid, or RuntimeError if download fails.
        """
        if not self.is_valid_url(url):
            logger.error("Attempted to download from invalid URL: %s", url)
            raise ValueError("Invalid SoundCloud URL")
        
        # Ensure the destination directory exists
        dir_name = os.path.dirname(output_path)
        if dir_name:
            os.makedirs(dir_name, exist_ok=True)
            
        # We split the path to avoid global replacement of .mp3 in folder names.
        # yt_dlp's FFmpegExtractAudio postprocessor will output the final file as .mp3.
        base_path, _ = os.path.splitext(output_path)
        final_mp3_path = base_path + ".mp3"
        
        ydl_opts = {
            "format": "bestaudio/best",
            "outtmpl": base_path + ".%(ext)s",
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
                return final_mp3_path
        except Exception as e:
            logger.error("Failed to download track from URL %s to %s: %s", url, output_path, str(e))
            raise RuntimeError(f"Download failed: {e}") from e

