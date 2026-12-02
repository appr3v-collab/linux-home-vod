# Linux Home VOD & IPTV Studio

A self-hosted Linux media server, Xtream Codes IPTV backend, Netflix-style web player, mobile remote admin panel, and iPadOS-inspired desktop control studio.

## Key Features
* **Xtream Codes API & Live TV Relay (`:8080` + Nginx `:80`):** Works with TiviMate, IPTV Smarters, XCIPTV, Kodi, and VLC, with `ffmpeg` MPEG-TS relaying for `.m3u8` live channels over both Wi-Fi and Tailscale VPN.
* **Cinema Pro Web Player (`:8093`):** Installable PWA web app with cover-art grid, `hls.js` live TV streaming, cross-device watch progress/favorites sync, and automatic `.srt` to WebVTT subtitles.
* **Pro Mobile Admin Control Panel (`:8095`):** Admin-locked mobile dashboard for remote `yt-dlp` downloads, phone camera-roll uploads, live TV channel editing, stream health monitoring, and device kick/block controls.
* **Multi-User Roles & Permissions:** Supports unlimited IPTV-only viewer accounts with optional expiration dates (`YYYY-MM-DD`), folder restrictions, and one-click QR invites.
* **iPadOS Desktop Studio (`vod_manager.py`):** Single-pane segmented navigation with live KPI widget tiles, Apple TV-style poster wall, Smart TV DLNA (`minidlna`), automated watch-folder poster/remux pipeline, and snapshot backups.

## Documentation Guides
* [Dashboard Tab Guide](DASHBOARD_GUIDE.md)
* [Media Library Tab Guide](MEDIA_LIBRARY_GUIDE.md)
* [URL Downloader Tab Guide](URL_DOWNLOADER_GUIDE.md)
* [Active Devices Tab Guide](ACTIVE_DEVICES_GUIDE.md)
* [Settings & Boot Tab Guide](SETTINGS_BOOT_GUIDE.md)

## Quick Install on Any Fresh Linux / Debian / Ubuntu / Kali System
```bash
chmod +x install.sh && ./install.sh
```
