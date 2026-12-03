# Linux Home VOD & IPTV Studio — URL Downloader Tab Reference Guide

This guide describes every input field, toggle option, progress indicator, and button inside the **URL Downloader** tab (`Pro Web / YouTube / Direct Video Downloader`).

---

## 1. URL & Destination Card (`dl_card`)

### A. URL Input & Quick Controls

| Control | What It Does |
| :--- | :--- |
| **Video / Playlist URL Box** | Accepts any YouTube video, YouTube playlist, social video, or direct `.mp4` / `.mkv` / `.m3u8` URL supported by `yt-dlp`. |
| **📋 Paste** | Pastes a copied link directly from your system clipboard into the URL box. |
| **✕ Clear** | Clears the URL input box with one click. |

### B. Destination, Quality & Naming Controls

| Control | What It Does |
| :--- | :--- |
| **Save To Folder Dropdown** | Selects where the downloaded file is stored (`Movies`, `Movies/Action`, `Movies/Arabic`, `Movies/Kids`, `Movies/Documentaries`, `Series`, or any custom subfolder name). |
| **Video Quality Dropdown** | Chooses encoding/format profile: **`Best MP4 (Up to 1080p)`**, **`Best Available (4K/Max)`**, **`720p HD (Fast)`**, **`480p Data Saver`**, or **`Audio Only (MP3)`**. |
| **Custom Name (Optional)** | Overrides the video's original filename with a clean custom title (leave blank to keep the original title). |

### C. Smart Download Options & Speed Limit

| Option | What It Does |
| :--- | :--- |
| **Download Subtitles (en, ar)** | Automatically fetches English (`en`) and Arabic (`ar`) subtitles alongside the video and converts them to `.srt` for Web Player and IPTV playback. |
| **Allow Full Playlist / Season Download** | Downloads every episode/video in a playlist link instead of only the first item. |
| **✂ Auto-Cut Sponsors & Intros** | Uses SponsorBlock integration in `yt-dlp` to automatically trim sponsor segments and intros out of downloaded videos. |
| **Speed Limit Selector** | Caps download bandwidth (`Unlimited`, `5M`, `2M`, `1M`, etc.) so downloads never saturate your home Wi-Fi while family members are streaming. |

---

## 2. Download Progress & Action Controls
* **Progress Bar & Live Status Line:** Displays real-time download percentage, transfer speed (`MB/s`), ETA, and active title.
* **Start / Cancel Download Controls & Live Output Log:** Starts background `yt-dlp` extraction, auto-generates a `.jpg` cover poster upon completion, and refreshes your Media Library automatically.

## 1-Tap Downloads From Family Media Requests
- Title requests submitted by viewers in **Cinema Pro (`:8093`)** appear in **Web Admin (`:8095`)** with a **⬇ Download** button that launches `yt-dlp` in the background (supporting direct URLs or automatic `ytsearch1:` title lookups).
