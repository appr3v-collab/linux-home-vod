# Linux Home VOD & IPTV Studio — Media Library Tab Reference Guide

This guide describes every widget, preview card, filter control, and interactive button inside the **Media Library** tab (`Media Library Studio`) of your iPadOS Control Panel.

---

## 1. Apple TV-Style Poster Wall Bar (Top Bar)
Located at the very top of the Media Library tab for visual cover-art browsing:

| Control | What It Does |
| :--- | :--- |
| **Show / Hide Poster Wall Grid** | Expands or collapses a 6-column cover-art grid displaying your generated movie and series `.jpg` posters (`~/media/.posters`). Double-clicking any cover poster immediately launches local video playback. |

---

## 2. Media Library Studio Search, Filter & Action Toolbar (`top_bar`)

### A. Search & Category Filter Controls

| Control | What It Does |
| :--- | :--- |
| **🔍 Search Box** | Filters the media table in real time by movie title, series name, or folder path (`Ctrl+F` focuses search). |
| **Category Dropdown** | Filters displayed items by **`All`**, **`Movies`**, **`Series`**, **`Audio`**, or **`Other`**. |
| **Missing Poster Checkbox** | Shows only videos that do not yet have a cover `.jpg` poster in `~/media/.posters`. |

### B. ▶ Playback, File & Sharing Buttons (6 Buttons)

| Button | What It Does |
| :--- | :--- |
| **▶ Play** | Opens the selected video or audio file immediately in **VLC**, **MPV**, **FFplay**, or your default system player (also triggered by double-clicking any row). |
| **✏ Rename / Move** | Opens a dialog to rename the selected file or move it between `Movies` and `Series` folders—automatically renaming/moving matching `.jpg` posters and `.srt` subtitles (`F2` shortcut). |
| **ℹ Media Info** | Runs `ffprobe` on the selected file and displays full video/audio codec, resolution, bitrate, and duration details. |
| **🔗 Copy Link** | Copies the direct HTTP stream URL (`http://<IP>/media/...`) for the selected file to your clipboard. |
| **↻ Refresh** | Re-scans `~/media` and updates the library table and item counts (`F5` shortcut). |
| **🗑 Delete** | Permanently deletes the selected media file (along with its matching poster and subtitle file) after confirmation. |

### C. 🖼 Posters & Subtitles Buttons (6 Buttons)

| Button | What It Does |
| :--- | :--- |
| **🖼 Set Poster** | Opens a file picker to assign a custom `.jpg` or `.png` cover image to the selected movie or episode. |
| **🎞 Auto Posters** | Scans all videos in `~/media` in the background and extracts frame thumbnails with `ffmpeg` for any title missing a poster. |
| **🌐 Online Posters** | Searches online movie/TV metadata sources for missing cover artwork and downloads `.jpg` posters automatically. |
| **💬 Add .SRT** | Opens a file picker to attach an external `.srt` subtitle file to the selected video (auto-renaming it to match the video filename). |
| **🌐 Fetch Subs** | Searches and downloads matching `.srt` subtitles online for the selected movie or episode. |
| **🧹 Clean Posters** | Removes orphaned `.jpg` files in `~/media/.posters` whose corresponding video files no longer exist. |

### D. ⚙ Video & Library Maintenance Buttons (5 Buttons)

| Button | What It Does |
| :--- | :--- |
| **📦 Convert MP4** | Transcodes/remuxes the selected `.mkv`, `.avi`, or `.mov` file into browser- and iOS-compatible `.mp4` using `ffmpeg`. |
| **✂ Trim Video** | Opens a start/end timestamp trimmer to cut clips or remove intros/outros from the selected video without losing quality. |
| **✨ Auto-Organize** | Automatically detects `S01E01` TV episode patterns in `~/media` and sorts them into structured `Series/<Show>/Season X/` folders. |
| **💾 Link USB Drive** | Symlinks an external USB drive or secondary hard drive folder directly into `~/media` so its movies appear in your IPTV and Web Player without copying files. |
| **🔍 Duplicates** | Scans `~/media` for duplicate video files (by size/hash) and lets you clean up redundant copies. |

---

## 3. Split-View Media Table & Live Cover Preview (`split_frame`)

### A. Left Pane — Interactive Library Treeview (`mtree`)
* **Columns:** Displays **Category**, **Title / Path**, **Format**, **Size**, and **Poster / Sub Status** (`✅` / `❌`) with alternating dark rows.
* **Right-Click Context Menu:** Right-clicking any row opens quick shortcuts for **▶ Play Now**, **✏ Rename / Move (F2)**, **🖼 Set Cover Poster**, **💬 Attach .SRT Subtitle**, **🔗 Copy Stream URL**, and **🗑 Delete Selected**.
* **Library Stats Bar:** Displays total indexed video/audio file counts and total library storage size (`GB`) underneath the table.

### B. Right Pane — Live Cover & Info Card (`preview_card`)
* **Cover Artwork Preview (`160×225`):** Automatically renders the selected title's `.jpg` poster whenever you click a row in the table.
* **File Metadata Summary:** Displays the formatted filename, exact file size (`MB`/`GB`), and whether an `.srt` subtitle track is attached.

---

## 7. 🌟 TMDB Rich Metadata & Arabic/English Synopsis Fetcher
* **1-Click TMDB Metadata & Official Posters:** Click **🌟 TMDB Info** in **Media Library Studio** (with `"tmdb_api_key"` set in `~/.vod_config.json`) to fetch official cover art (`~/media/.posters/`) plus Arabic/English plot overviews, release years, and ratings (`~/.vod_tmdb_meta.json`), which appear automatically beneath the video player in **Cinema Pro Web Player (`:8093`)**.

## Automatic Cover Poster & Metadata Enrichment
- Missing cover artwork and plot metadata (`year`, `genre`, `summary`) can be fetched automatically via **🖼 Fetch Posters** in Web Admin (`:8095`) or `auto_fetch_missing_posters()` in `vod_addons.py`, storing `.jpg` covers in `~/media/.posters/` and metadata in `~/.vod_metadata.json`.
