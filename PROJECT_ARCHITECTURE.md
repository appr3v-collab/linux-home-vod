# Linux Home VOD & IPTV Studio — Architecture & Maintenance Handoff

## 1. Project Location & Runtime Layout
- **Repository & Source Scripts:** `/home/abbas/pyProjects/linux-home-vod/`
  - `vod_manager.py` — Main iPadOS-inspired Desktop GUI Control Studio (`tkinter` / `ttk`).
  - `vod_addons.py` — Core backend logic, Cinema Pro Web Player (`:8093`), Mobile Admin Dashboard (`:8095`), security guards, push notifications, disk quota, and desktop tab builders.
  - `xtream_server.py` — Xtream Codes API & Live TV MPEG-TS relay server (`:8080`).
  - `web_player_daemon.py` — Systemd background service entry point (`vod-webplayer.service`) running `:8091`, `:8092`, `:8093`, `:8095`, and DLNA (`:8200`).
  - `nightly_maintenance.py` — Scheduled poster fetching, media cleanup, and `.tar.gz` config backup rotation.
  - `test_vod_suite.py` — Automated verification suite (**34 unit & HTTP integration tests**).
- **Persistent User & Media Data (`/home/abbas/`):**
  - Media Library: `/home/abbas/media` (subfolders such as `Movies`, `Series`, etc., plus `.posters/`).
  - Config & State JSONs: `~/.vod_iptv_users.json`, `~/.vod_active_sessions.json`, `~/.vod_security.json`, `~/.vod_security.log`, `~/.vod_pw_requests.json`, `~/.vod_push_notify.json`, `~/.vod_disk_quota.json`, `~/.vod_parental.json`, `~/.vod_guest_links.json`, `~/.vod_watch_parties.json`, `~/.vod_watch_history.json`, `~/.vod_live_health.json`, `~/.vod_dlna_folders.json`.

---

## 2. Active Network Ports & Services

| Port | Service | Auth & Key Capabilities |
| :--- | :--- | :--- |
| `:8080` / `:80` | `xtream_server.py` + Nginx | Xtream Codes API (`player_api.php`, `get.php`), live `.m3u8` ffmpeg relay, folder permissions, expiration & `max_conn` enforcement. |
| `:8093` | Cinema Pro Web Player (`ThreadingTCPServer`) | Multi-user login, exact failure reason (`Account expired on YYYY-MM-DD`, lockout timer), self-service `🔑 Password` (`/api/chpw`), `🔑 Forgot Password? Request Reset` (`/?forgot=`), instant `/logout` session slot eviction, multi-language `.ar.srt`/`.en.srt` WebVTT tracks (`/sub.vtt`), Watch Party (`/?party=`), 24h guest links (`/?guest=`), Parental PIN locks, and auto-next episode. |
| `:8095` | Mobile Admin Dashboard | Hardened System Admin-only `POST` login (`HttpOnly; SameSite=Lax`), 5-strike brute-force lockout (`HTTP 429`), `/logout`, `🔔 Phone Push Alerts` (`ntfy.sh` & Telegram Bot), `📩 Password Reset Requests` approval card, `💾 Disk Quota & Largest Files` cleaner, multi-folder checkbox subset picker, Live TV health probe/cleaner, and offline `/qr.png` user invite modals. |
| `:8200` | Smart TV DLNA (`minidlna`) | Zero-app TV discovery with Arabic ligature/RTL shaping and folder visibility checklist. |

---

## 3. Maintenance & Testing Workflow
Before committing any future change, always verify syntax, run all 34 tests, restart `vod-webplayer.service`, and push to `origin main`:

```bash
cd /home/abbas/pyProjects/linux-home-vod
python3 -m py_compile vod_addons.py vod_manager.py xtream_server.py test_vod_suite.py
python3 test_vod_suite.py
sudo systemctl restart vod-webplayer.service
git add -A && git commit -m "Describe change" && git push
```

## 4. Coding & Testing Conventions Established
- **Pure-ASCII Shell Commands:** Always write edits via `python3 - << 'EOF'` scripts with explicit `assert` checks before writing files.
- **Path Independence:** Resolve sibling scripts via `os.path.dirname(os.path.abspath(__file__))` (checking `HOME` first for `xtream_server.py` so isolated temp-dir tests work seamlessly).
- **Concurrency:** `ProCinemaHandler` (`:8093`) uses `ThreadingTCPServer` (`daemon_threads = True`) so `/logout` and API calls never block behind active video range streams.

## 5. Latest Completed Feature Modules (Tests 28–31)
- **1-Click AR/EN Subtitle Fetcher (`fetch_online_subtitle` / `/api/fetch_sub`):** Downloads and extracts `.ar.srt` / `.en.srt` subtitles directly alongside videos in `~/media` from Cinema Pro (`:8093`).
- **Family Media Request Workflow (`submit_media_request` / `/api/request_media`):** Lets viewers submit movie/show requests (`~/.vod_media_requests.json`), triggers instant phone push alerts, and displays a 1-tap approval list in Web Admin (`:8095`).
- **1-Tap Account Expiration Renewal (`extend_iptv_user_expiry`):** Extends expired or active viewer accounts by `+30d`, `+1y`, or `∞ Never` in both Desktop Studio and Web Admin (`:8095`).
- **Library Health & Duplicate Scanner (`scan_media_duplicates_and_broken`):** Flags `<100 KB` corrupt/incomplete video files and duplicate titles across folders in Web Admin (`:8095`) with 1-tap deletion.

## 6. Latest Completed Feature Modules (Tests 32–35)
- **1-Tap Media Request Downloader (`start_media_request_download` / `/?act=dl_mreq`):** Launches background `yt-dlp` downloads directly from pending items in `~/.vod_media_requests.json` and clears the queue entry.
- **Live Subtitle Timing Sync (`shift_vtt_timestamps` / `shiftSub()`):** Shifts active HTML5 `VTTCue` start/end timestamps by `±0.5s` in Cinema Pro (`:8093`) and supports server-side `/sub.vtt?offset=` shifting.
- **Automatic Poster & Metadata Auto-Fill (`auto_fetch_missing_posters` / `get_media_metadata`):** Fetches cover posters into `~/media/.posters/` and stores title, year, genre, and synopsis in `~/.vod_metadata.json`.

- **Live Server Health & Telemetry (`get_server_telemetry` / `/api/telemetry`):** Reads `/proc/meminfo`, `/proc/uptime`, `/sys/class/thermal/thermal_zone0/temp`, `os.getloadavg()`, and active `ffmpeg` relay processes to render the live telemetry strip on `:8095` (`test_35`).
