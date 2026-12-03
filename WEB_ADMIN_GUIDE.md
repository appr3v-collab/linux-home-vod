# Linux Home VOD & IPTV Studio — Web & Mobile Admin Control Panel Guide (`:8095`)

This guide describes every security screen, telemetry card, remote media tool, and action button inside the **Web & Mobile Admin Control Panel** (`http://<IP>:8095`, or `https://<tailnet-host>:8443`).

---

## 1. System Admin Authentication Gate
* **Admin-Only Access:** Only the primary **System Admin** account (`~/.vod_config.json`) can unlock port `8095`. All **IPTV-Only Viewer Accounts** (`~/.vod_iptv_users.json`) are strictly blocked from logging into the Web Admin panel.
* **Header Bar Controls:**
  * **⏱ Auto: ON / OFF Toggle:** Enables or disables automatic 10-second live telemetry refresh.
  * **Logout:** Clears your admin session cookie (`vod_sess`) and locks the panel immediately.

---

## 2. 📊 Live Server & Network Telemetry Card
Displays real-time server health at the top of the dashboard:
* **Service Status Badges:** Shows whether **Nginx (`:80`)**, **Xtream API (`:8080`)**, and **Web UI (`:8093`)** are **🟢 ON** or **🔴 OFF**.
* **System & Bandwidth Metrics:** Displays live 1-minute **CPU Load**, **Free Disk (`GB`)**, and real-time outbound streaming speed (**`Mbps`**).

---

## 3. ⚡ Server, Power & Media Controls Card (6 Buttons)

| Button | What It Does |
| :--- | :--- |
| **🔄 Restart Xtream API** | Restarts `xtream_server.py` (`:8080`) in the background to apply new channels, users, or media changes. |
| **🎞 Generate Posters** | Runs a background `ffmpeg` scan across `~/media` to generate missing `.jpg` cover posters. |
| **☕ Keep PC Awake** | Masks Linux sleep/suspend targets so your server stays online 24/7. |
| **⬆ Update yt-dlp** | Updates `yt-dlp` to the latest release so YouTube and web video downloads stay compatible. |
| **🧹 Purge Logs** | Clears `~/xtream.log` and background download logs to free up space. |
| **🔌 Reboot Server** | Prompts for confirmation and safely reboots the Linux host PC. |

---

## 4. 📱 Active Connected Devices Card
Lists all currently connected streaming devices (`:80`, `:8080`, `:8093`) with their IP address or VIP nickname:

| Button | What It Does |
| :--- | :--- |
| **🏷 (Rename Device)** | Opens a prompt to assign or update a friendly VIP nickname (e.g., *Living Room TV*, *Abbas Phone*) saved to `~/.vod_device_names.json`. |
| **⚡ Kick** | Immediately terminates the active TCP streaming connection for that device (`ss -K`). |

---

## 5. ⬇ Remote URL Downloader Card
Queues background video or audio downloads directly from your phone or remote browser:
* **Video URL Input:** Paste any YouTube video, playlist, or direct `.mp4` / `.mkv` link.
* **Folder & Quality Selectors:** Choose target folder (`Movies`, `Movies/Action`, `Movies/Arabic`, `Movies/Kids`, `Movies/Documentaries`, `Series`) and format (`Best MP4 1080p`, `720p HD`, `Audio MP3`).
* **⬇ Download to Server:** Launches `yt-dlp` in the background and logs progress to `/tmp/vod_web_dl.log`.

---

## 6. 📤 Upload Video From Phone Card
* **File Picker & ⬆ Upload to Movies:** Lets you select any video from your phone's camera roll or files app and upload it directly into `~/media/Movies`.

---

## 7. 🎬 Remote Media Manager Card
Provides a searchable list of all movies, series episodes, and audio files in `~/media` with file sizes (`MB`/`GB`):

| Button | What It Does |
| :--- | :--- |
| **▶ (Play Inline)** | Opens an inline HTML5 `<video>` player card at the top of the page with an **📱 Open in VLC** fallback button. |
| **✏ (Rename / Move)** | Renames the file or moves it to a different subfolder (automatically moving matching `.jpg` posters and `.srt` subtitles). |
| **🗑 (Delete)** | Permanently deletes the media file (along with its matching poster and `.srt` subtitle) after confirmation. |

---

## 8. 📺 Remote Live TV Card
Manages your custom `.m3u8` / `.ts` Live TV channels (`~/live_channels.m3u`):

| Button | What It Does |
| :--- | :--- |
| **🩺 Check Health** | Runs a background check on every stream URL and updates each channel's live status indicator (`🟢` Online / `🔴` Offline). |
| **➕ Add Live Channel** | Adds a new channel name and `.m3u8` / `.ts` stream URL to `~/live_channels.m3u`. |
| **🗑 (Delete Channel)** | Removes that channel from `~/live_channels.m3u`. |

---

## 9. 👥 IPTV-Only Viewer Accounts Card
Creates and manages family/guest viewer logins (`~/.vod_iptv_users.json`) that can watch **IPTV (`:8080`)** and **Cinema Pro Web Player (`:8093`)** without having access to Web Admin (`:8095`):

| Control / Button | What It Does |
| :--- | :--- |
| **User, Pass, Note, Expires (`YYYY-MM-DD`) & Folders** | Adds or updates a viewer account with optional expiration date and comma-separated folder restrictions (e.g., `Kids,Movies`). |
| **➕ Add / Update IPTV User** | Saves the account to `~/.vod_iptv_users.json`. |
| **📱 QR** | Opens a scannable M3U playlist QR code for instant phone or Smart TV setup. |
| **🗑 (Delete User)** | Deletes that IPTV viewer account. |

---

## 10. 🔐 System Admin Credentials & 📜 Live Logs Cards
* **💾 Save Password & Restart API:** Updates the master System Admin username/password in `~/.vod_config.json` and restarts `xtream_server.py`.
* **📜 Live Server & Download Logs:** Displays the latest combined output from `~/xtream.log` and `/tmp/vod_web_dl.log`.

---

## 11. 📺 Smart TV DLNA Folders & Security Quick-Actions
* **Remote Smart TV DLNA Folder Selector:** Check or uncheck which folders (`Movies`, `Movies/Kids`, `Series`, etc.) are broadcast over DLNA (`:8200`) and tap **💾 Apply & Rescan Smart TV DLNA** from your phone.
* **🛡️ Unlock Banned IPs & Reset Device Slots:** Clears any brute-force IP lockouts and resets occupied viewer device slots remotely.

## Admin Login Protection & Phone Push Alerts
- **Hardened Admin-Only Login:** Web Admin (`:8095`) accepts only System Admin credentials over `POST` with `HttpOnly; SameSite=Lax` cookies, `/logout` support, and a 5-strike brute-force lockout (`HTTP 429`).
- **Phone Push Notifications (`🔔 Phone Push Alerts`):** Configure a free `ntfy.sh` topic or Telegram Bot Token + Chat ID and click **🧪 Test Push**. You will receive instant mobile alerts whenever:
  1. An IPTV user requests a password reset on `:8093`.
  2. An external IP triggers a 15-minute brute-force login lockout.
  3. Free disk space drops below your configured minimum GB threshold.
- **Offline QR Invites & Multi-Folder Permissions:** Tap **📱 QR** next to any viewer account to open an offline `/qr.png` auto-login QR modal, or check any subset of folders when creating/updating accounts.

## Family Media Requests, 1-Tap Renewal & Duplicate Scanner
- **Family Media Requests (`🎬 Family Media Requests`):** View incoming title requests submitted from `:8093` and clear them with **✓ Done** once downloaded.
- **1-Tap Account Renewal (`+30d` / `+1y`):** Extend any IPTV viewer's expiration date directly from the user list without typing dates manually.
- **Library Health & Duplicate Scanner (`🧹 Library Health & Duplicate Scanner`):** Automatically detects broken `<100 KB` video files and duplicate copies across folders so you can reclaim storage in one tap.

## 1-Tap Request Downloads & Auto Poster Fetcher
- **1-Tap Request Download (`⬇ Download`):** Tap **⬇ Download** next to any item in **🎬 Family Media Requests** to immediately start a background `yt-dlp` download (handling direct URLs or automatic `ytsearch1:` title lookups) and clear the pending request.
- **Auto Cover Poster & Metadata Fetcher (`🖼 Fetch Posters`):** Tap **🖼 Fetch Posters** in the top action bar to scan `~/media` for missing artwork, download high-resolution cover posters into `~/media/.posters/`, and populate `~/.vod_metadata.json`.

## Live Server Health & Telemetry Strip
- The top banner of **Web Admin (`:8095`)** displays real-time **CPU Load**, **RAM %**, **CPU Temperature (`°C`)**, **System Uptime**, and **Active `ffmpeg` Relays** backed by `/api/telemetry`.
