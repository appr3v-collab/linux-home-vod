# Linux Home VOD & IPTV Studio — Cinema Pro Web Player Guide (`:8093`)

This guide describes every feature, navigation bar control, player mode, and sync capability inside the **Cinema Pro Web Player** (`http://<IP>:8093`, or `https://<tailnet-host>`).

---

## 1. Login & Progressive Web App (PWA) Home-Screen Installation
* **Unified Multi-User Login:** Both **System Admin** (`~/.vod_config.json`) and **IPTV-Only Viewer Accounts** (`~/.vod_iptv_users.json`) can sign in using their username and password (`?u=...&p=...`), with automatic enforcement of account expiration dates (`YYYY-MM-DD`) and folder permissions.
* **Install as Standalone Mobile / Tablet App:** Includes a full PWA manifest (`/manifest.json`) and mobile app metadata—open in **Chrome** (Android) or **Safari** (iOS/iPadOS) and tap **Add to Home Screen** to launch Cinema Pro as a full-screen standalone app with no browser address bar.

---

## 2. Sticky Top Navigation Bar

| Control | What It Does |
| :--- | :--- |
| **Search Titles Box** | Filters all Live TV channels, movies, and series episodes in real time as you type. |
| **👤 `<username>` Pill Badge** | Displays the currently signed-in account name (`abbas`, `m3`, `iptv`, etc.) so you always know which profile's watch progress and favorites are active. |
| **Logout Button** | Clears your session cookie (`vod_sess`) with `no-store` cache headers and returns immediately to the sign-in screen so another user can log in from the same browser. |

---

## 3. Category Filter Pills & Continue Watching Row
* **Category Filter Pills (`All`, `Live TV`, `Favorites`, plus Library Folders):** One-tap filtering across **Live TV** channels, saved **❤️ Favorites**, and any permitted folders (`Movies`, `Movies/Kids`, `Movies/Arabic`, `Series`, etc.).
* **▶ Continue Watching Row:** Automatically appears whenever you have partially watched videos, displaying resume cards with progress bars synced to your user profile.

---

## 4. Built-In VOD & HLS Live TV Players

### A. On-Demand Video Player (`/?play=<file>`)
* **HTML5 Adaptive Player with `.SRT` Subtitles:** Streams `.mp4`, `.mkv`, `.webm`, and `.mov` files directly over Nginx (`:80`) and automatically converts matching `.srt` subtitle files (UTF-8 and Windows-1256 Arabic) into WebVTT (`/sub.vtt`).
* **Cross-Device Watch Progress & Favorites (`/api/sync`):** Saves playback resume timestamps and **❤️ Favorite** toggles per logged-in user in `~/.vod_user_state.json` so you can pause on your phone and resume on your tablet or PC.
* **📱 Open in VLC:** One-tap external launch link (`vlc://...`) for hardware-accelerated playback of high-bitrate `.mkv` files.

### B. Live TV HLS Player (`/?live=<index>`)
* **Built-In `hls.js` Stream Player:** Plays `.m3u8` Live TV channels directly inside desktop and mobile browsers without requiring an external IPTV app.
* **Live Presence Heartbeat (`/api/live_ping`):** Sends a lightweight 15-second heartbeat while watching or browsing Live TV so the **Active Devices** monitor on your server always shows your device as **🟢 LIVE** along with the active channel name.

---

## 5. Security, Concurrent Device Caps & Folder Permissions
* **Per-User Max Concurrent Devices (`max_conn`):** Enforces each viewer account's simultaneous device limit (`1`, `2`, `3`, `5`, or `∞`) across both **Cinema Pro Web Player (`:8093`)** and **Xtream Codes IPTV (`:8080`)**, blocking extra devices with `HTTP 429` without interrupting active streams.
* **Folder & Category Permissions (`allowed`):** Restricts viewer accounts to their assigned folders (e.g., `Movies` or `Movies/Kids`), hiding unauthorized categories, Live TV channels, and blocking direct URL tampering (`/?play=...`).
* **Brute-Force Login Protection (`~/vod_security.log`):** Automatically locks out any IP for 15 minutes after 5 failed login attempts within 10 minutes on `:8093` and `:8095`.

## Self-Service Password Change & Reset Requests
- **Change Password (`🔑 Password`):** Logged-in IPTV viewers can click **🔑 Password** in the top bar of Cinema Pro (`:8093`) to update their password immediately without losing their active session.
- **Forgot Password (`🔑 Forgot Password? Request Reset`):** On the login screen, viewers can submit their username to notify the admin via the Desktop Studio alert banner, Web Admin (`:8095`), and instant phone push notifications.
- **Clear Login Diagnostics & Instant Logout:** Expired accounts see their exact expiration date (`Account expired on YYYY-MM-DD`), locked IPs see their remaining cooldown, and clicking **Logout** frees the viewer's device slot immediately.

## Multi-Language Subtitles (`AR` / `EN`)
- Place `<MovieName>.ar.srt` and `<MovieName>.en.srt` alongside any video in `~/media`. Cinema Pro (`:8093`) automatically converts both files to WebVTT (`/sub.vtt`) and lists **Arabic (العربية)** and **English** inside the player's **CC** menu.

## 1-Click Subtitle Fetcher & Family Title Requests
- **Fetch Subtitles (`🌐 Sub (AR)` / `🌐 Sub (EN)`):** While watching any movie on `:8093`, click **🌐 Sub (AR)** or **🌐 Sub (EN)** to search, download, and attach Arabic or English subtitles automatically.
- **Request a Movie or Show (`🎬 Request Title`):** Tap **🎬 Request Title** in the top bar to submit a movie/series request directly to the Admin's phone and Web Admin dashboard.

## Live Subtitle Timing Sync & Rich Metadata Display
- **Live Subtitle Cue Sync (`⏪ Sub -0.5s` / `Sub +0.5s ⏩`):** Shift out-of-sync Arabic or English subtitle cues earlier or later in real time inside the HTML5 player without editing `.srt` files on disk (also supported via `/sub.vtt?f=<rel>&offset=<seconds>`).
- **Rich Movie & Series Synopsis:** Automatically displays fetched release year, genre, and plot summary directly beneath the player when metadata is available (`~/.vod_metadata.json`).
