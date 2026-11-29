# Linux Home VOD & IPTV Server Manager

A lightweight Linux Video-on-Demand (VOD) and IPTV streaming suite powered by **Nginx** and a custom **Python Xtream Codes API + Tkinter GUI Control Panel**.

## Features
- **Xtream Codes API & M3U Server:** Serves Movies, TV Series (with seasons/episodes), and custom Live TV channels to IPTV apps (TiviMate, IPTV Smarters, XCIPTV, VLC).
- **GUI Control Panel (`vod_manager.py`):** Manage Nginx and Xtream services, generate video thumbnails (`ffmpeg`), batch-convert videos to MP4, and attach `.srt` subtitles.
- **Cinema Pro Web Player & Wi-Fi Uploader:** Built-in HTML5 browser player (port `8093`) with auto-resume memory and a mobile drag-and-drop upload portal (port `8094`).
- **URL Downloader (`yt-dlp`):** Download web videos and playlists directly into your VOD categories with live progress tracking.

## Quick Start
```bash
sudo apt update && sudo apt install nginx python3-tk python3-qrcode python3-pil python3-pil.imagetk ffmpeg yt-dlp -y
python3 vod_manager.py
```
