# Linux Home VOD & IPTV Studio

A self-hosted Linux media server, Xtream Codes IPTV backend, installable PWA Cinema Web Player, mobile remote admin panel, Smart TV DLNA server, and iPadOS-inspired desktop control studio.

## Key Features
* **Xtream Codes API & Live TV Relay (`:8080` + Nginx `:80`):** Works with TiviMate, IPTV Smarters, XCIPTV, Kodi, and VLC, featuring `ffmpeg` MPEG-TS relaying for `.m3u8` live channels over both Wi-Fi and Tailscale VPN.
* **Cinema Pro Web Player (`:8093`):** Installable Progressive Web App (PWA) with cover-art grid, `hls.js` live TV streaming, active user pill badge (`👤 <username>`) & instant logout/re-login, cross-device watch progress/favorites sync, and automatic `.srt` to WebVTT subtitles.
* **Pro Mobile Admin Control Panel (`:8095`):** System Admin-locked mobile dashboard for remote `yt-dlp` downloads, phone camera-roll uploads, live TV channel editing, stream health monitoring, Tailscale HTTPS activation, and device kick/block controls.
* **Native Smart TV DLNA Server (`:8200`):** Zero-app discovery (`Home VOD DLNA`) for Samsung, LG, Sony, and game consoles with an admin folder checklist (supporting Arabic ligature & RTL text shaping) so you control which folders appear on TVs.
* **Multi-User Roles & Permissions:** Supports unlimited IPTV-only viewer accounts with optional expiration dates (`YYYY-MM-DD`), folder restrictions, and one-click personal QR invites.
* **Real-Time Device, Credential & Live TV Telemetry:** Tracks connected local Wi-Fi and Tailscale devices with VIP nicknames, room notes, connected account badges (`[👤 user]`), active VOD titles, and Live TV channels—all properly shaped in Arabic.
* **iPadOS Desktop Studio (`vod_manager.py`):** Single-pane segmented navigation with live KPI hero tiles, Apple TV-style poster wall, automated watch-folder poster/MP4 remux pipeline, SMART drive health monitor, and `.tar.gz` config backups.

## Documentation Guides
* [Dashboard Tab Guide](DASHBOARD_GUIDE.md)
* [Media Library Tab Guide](MEDIA_LIBRARY_GUIDE.md)
* [URL Downloader Tab Guide](URL_DOWNLOADER_GUIDE.md)
* [Active Devices Tab Guide](ACTIVE_DEVICES_GUIDE.md)
* [Settings [Settings & Boot Tab Guide](SETTINGS_BOOT_GUIDE.md) Boot Tab Guide](SETTINGS_BOOT_GUIDE.md)
* [Web [Settings & Boot Tab Guide](SETTINGS_BOOT_GUIDE.md) Mobile Admin Panel Guide (:8095)](WEB_ADMIN_GUIDE.md)

## Quick Install on Any Fresh Debian / Ubuntu / Kali System
```bash
chmod +x install.sh && ./install.sh
```

## Latest Capabilities

- **Watch Party, Guest Links & Auto-Next ( :8093 ):** Synchronized multi-room Watch Party playback (`/?party=`), 24-hour single-video guest share passes (`/?guest=`), automatic next-episode queuing (`⏭ Next`), and 4-digit Parental PIN folder locks.
- **Disk Quota Alerts, Watch Analytics & Offline QR ( :8095 ):** Real-time low-disk threshold alerts with top-5 largest file cleanup, playback watch history & top-titles analytics, Live TV dead-channel auto-cleaner, and local offline `/qr.png` invite modals.
- **Automated Verification Suite ( `test_vod_suite.py` ):** 34 unit and HTTP integration tests covering authentication, brute-force lockouts, device limits, Watch Party sync, WebVTT subtitles, disk quotas, and nightly backup rotation.

### Recent Additions
- **Live Server Health & Telemetry Strip (`:8095`):** Real-time CPU load, RAM usage %, thermal temperature (`°C`), system uptime, and active `ffmpeg` Live TV relay counter (`/api/telemetry`).
- **1-Tap Request Downloads & Auto Poster Fetcher (`:8095`):** Launch background `yt-dlp` downloads directly from family title requests (`⬇ Download`) and auto-fetch cover artwork & synopses (`🖼 Fetch Posters`).
- **Live Subtitle Timing Sync (`:8093`):** Shift Arabic/English subtitle cues by `±0.5s` inside the HTML5 player without editing `.srt` files.
