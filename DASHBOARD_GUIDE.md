# Linux Home VOD & IPTV Studio — Dashboard Tab Reference Guide

This guide describes every widget, status card, and interactive button inside the **Dashboard** tab of your iPadOS Studio Control Panel (`vod_manager.py`).

---

## 1. iPadOS KPI Hero Widget Tiles (Top Row)
4 live telemetry tiles that refresh automatically every **4 seconds**:

| Tile | What It Displays |
| :--- | :--- |
| **LIBRARY ITEMS** | Total count of playable videos and audio files (`.mp4`, `.mkv`, `.avi`, `.mov`, `.ts`, `.webm`, `.mp3`) indexed across `~/media`. |
| **FREE STORAGE** | Available free disk space (`GB`) on the drive storing your media library. |
| **ACTIVE STREAMS** | Live number of connected IPTV apps and browser clients streaming over ports `80`, `8080`, or `8093`. |
| **SYSTEM LOAD** | Current 1-minute Linux CPU load average (`/proc/loadavg`). |

---

## 2. Service Status Card
Real-time health indicators for your core server components:
* **Local LAN IP & Media Directory:** Shows your active Wi-Fi IP (`192.168.3.38`) and media root (`~/media`).
* **Free Disk & CPU / RAM:** Mirrors system storage and memory/load status.
* **Nginx (80):** Shows whether the Nginx high-speed HTTP media server is **Active** or **Inactive**.
* **Xtream (8080):** Shows whether the Xtream Codes API & Live TV relay server (`xtream_server.py`) is **Running** or **Stopped**.

---

## 3. IPTV App Login Details Card (3 Buttons)
Displays your active Xtream Codes API URL, username, and password, along with 3 quick-share buttons:

| Button | What It Does |
| :--- | :--- |
| **📋 Copy Server URL** | Copies your local Xtream Codes API server URL (`http://192.168.3.38:8080`) to the clipboard. |
| **📱 QR Code** | Opens a scannable QR code popup containing your local M3U playlist link for instant setup on phones or tablets. |
| **📋 Copy M3U URL** | Copies your full M3U Plus playlist link (`get.php?username=...&password=...&type=m3u_plus`) for VLC, Kodi, or Smart TVs. |

---

## 4. Quick Daily Actions & Collapsible Advanced Tools Card (26 Buttons)

### A. Quick Daily Actions (8 Primary Buttons — Always Visible)

| Button | What It Does |
| :--- | :--- |
| **▶ Start / Restart All** | Starts or restarts both the **Nginx** web server and the **Xtream Codes API** backend (`xtream_server.py`). |
| **⏹ Stop Xtream API** | Stops the running Xtream Codes API process (`xtream_server.py`) on port `8080`. |
| **🔄 Sync Backend & IP** | Saves your current LAN IP and credentials, regenerates the Xtream backend configuration, and restarts the API. |
| **🌍 Start Web Player** | Launches or verifies the **Cinema Pro Web Player** on port `8093` and logs its access URL. |
| **🖼 Auto-Thumbnails** | Scans `~/media` with `ffmpeg` in the background to generate missing `.jpg` poster thumbnails in `~/media/.posters`. |
| **📡 Live TV Channels** | Opens the desktop Live TV channel editor to add, edit, or remove custom `.m3u8` streams in `~/live_channels.m3u`. |
| **📤 Wi-Fi Uploader** | Starts a local browser upload portal so devices on your Wi-Fi can upload videos directly into `~/media`. |
| **📂 Open Media Folder** | Opens `~/media` directly in your Linux file manager. |

### B. Collapsible Drawer Toggle Button

| Button | What It Does |
| :--- | :--- |
| **▾ Advanced Tools, EPG & Diagnostics (17)** | Expands or collapses the 17 secondary EPG, media conversion, and system diagnostic tools below. |

### C. Advanced Tools Drawer (17 Secondary Buttons)

#### 📺 EPG & Stream Tools

| Button | What It Does |
| :--- | :--- |
| **📶 Test Live Streams** | Checks every URL in `~/live_channels.m3u` and logs whether each channel is online (`200 OK`) or unreachable. |
| **📅 Generate EPG** | Builds an `xmltv.xml` Electronic Program Guide file for your Live TV channels. |
| **📝 Edit EPG Guide** | Opens the EPG schedule editor to customize channel program listings. |
| **📋 Copy EPG URL** | Copies your XMLTV EPG guide URL (`http://<IP>:8080/xmltv.php`) to paste into TiviMate or IPTV Smarters. |

#### 🎬 Media & Network

| Button | What It Does |
| :--- | :--- |
| **🎬 Convert File to MP4** | Prompts you to select an `.mkv`, `.avi`, or `.mov` file and converts it to browser-friendly `.mp4` using `ffmpeg`. |
| **🔒 Fix Permissions (403)** | Repairs directory and file read permissions (`chmod`/`chown`) on `~/media` to prevent Nginx `403 Forbidden` errors. |
| **📊 Library Stats** | Calculates and logs total movie count, series episode count, and disk usage breakdown. |
| **🖧 Enable Wi-Fi Share** | Configures a Samba (`SMB`) network share so Windows, Mac, and mobile file managers can browse `~/media` over Wi-Fi. |

#### 🛠 Diagnostics & System

| Button | What It Does |
| :--- | :--- |
| **🩺 Run Health Check** | Audits Nginx, Xtream API, Web Player, disk space, and media folder readiness and logs a full status summary. |
| **🔌 Change API Port** | Prompts you to switch the Xtream Codes API port from `8080` to a custom port (`1024–65535`). |
| **🛡 Open Firewall Ports** | Opens ports `80`, `8080`, `8093`, and `8095` in `ufw`/`iptables` so LAN and Tailscale devices can connect. |
| **⚡ Speed Benchmark** | Runs an internal read/throughput test against your local media server and logs transfer speed (`MB/s`). |
| **📄 Export Diagnostics** | Saves a complete system, port, service, and log diagnostic report to your Desktop for troubleshooting. |
| **🧽 Purge Logs** | Clears `~/xtream.log` and download logs to free up space and start fresh. |
| **☕ Keep PC Awake** | Masks Linux sleep/suspend targets so your server stays online 24/7 without sleeping. |
| **🖥 Desktop Icon** | Creates a `.desktop` application launcher shortcut on your Linux Desktop. |
| **🔽 Minimize Window** | Minimizes the Desktop Control Panel window while leaving all background servers running. |

---

## 5. Live Console & Server Log Card (2 Buttons)
Displays real-time color-coded server events (`[OK]` in green, `[ERR]` in red, `[INFO]` in blue):

| Button | What It Does |
| :--- | :--- |
| **Load xtream.log** | Loads the latest lines from `~/xtream.log` into the console viewer. |
| **Clear Console** | Clears the on-screen console text area. |

---

## 6. Tailscale Remote VPN Card (5 Buttons)
Displays your remote Tailscale VPN IP (`100.115.72.123`) and connection state so you can stream and manage your server from anywhere outside your home:

| Button | What It Does |
| :--- | :--- |
| **↻ Refresh TS** | Re-checks `tailscale status` and updates your remote VPN IP and connection indicator. |
| **📋 Copy Invite** | Copies your complete remote Tailscale connection details (Xtream URL, Web Player URL, Mobile Admin URL, and credentials). |
| **📱 Remote QR** | Displays a scannable QR code encoded with your **Tailscale IP (`100.115.72.123`)** for remote phone/tablet setup. |
| **🍿 Open Web UI** | Opens the **Cinema Pro Web Player (`:8093`)** in your default browser. |
| **🔗 Connect / Login** | Runs `tailscale up` (or opens the Tailscale login URL) if your server is not yet signed into Tailscale. |

## Web Admin Telemetry Parity
- Real-time CPU load, memory usage, thermal sensors, and active `ffmpeg` relay counts are also accessible remotely from **Web Admin (`:8095`)** via `/api/telemetry`.
