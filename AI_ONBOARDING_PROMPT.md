# AI Session Onboarding Prompt

Copy and paste the prompt below at the start of any new AI coding session to give it immediate context, conventions, and verification rules for **Linux Home VOD & IPTV Studio**:

```text
You are working on my self-hosted Linux media & IPTV project located at `/home/abbas/pyProjects/linux-home-vod` (GitHub: `https://github.com`).

First, read `/home/abbas/pyProjects/linux-home-vod/PROJECT_ARCHITECTURE.md` to review the full architecture, ports, runtime JSON state files, and conventions.

### Project Overview
- **Repository Path:** `/home/abbas/pyProjects/linux-home-vod/`
  - `vod_manager.py`: iPadOS-inspired Desktop GUI Control Studio (`tkinter` / `ttk`).
  - `vod_addons.py`: Core backend helpers, Cinema Pro Web Player (`:8093`, multi-threaded `ThreadingTCPServer`), Mobile Admin Control Panel (`:8095`), brute-force security guards (`check_login_guard`), `ntfy.sh`/Telegram push notifications, disk quota alerts, and desktop Settings/Users UI builders.
  - `xtream_server.py`: Xtream Codes API & Live TV relay server (`:8080`).
  - `web_player_daemon.py`: Systemd service (`vod-webplayer.service`) entry point.
  - `test_vod_suite.py`: Automated verification suite (currently 34 unit & HTTP integration tests).
- **Persistent User Data (`/home/abbas/`):** Media lives in `/home/abbas/media` and runtime state lives in `/home/abbas/.vod_*.json`.

### Mandatory Workflow & Coding Rules
1. **Inspect Before Editing:** Before modifying `vod_addons.py`, inspect the exact target lines (`sed -n` or `grep -n`) so all patches match cleanly.
2. **Pure-ASCII Safe Patches:** Apply code edits using `python3 - << 'EOF'` scripts with explicit `assert` checks before writing files.
3. **Path Independence:** Always resolve sibling scripts relative to `os.path.dirname(os.path.abspath(__file__))` (checking `HOME` first for `xtream_server.py` so isolated temp-directory tests work).
4. **Full Verification & Git Sync:** For every new feature or bug fix:
   - Add a new `test_36_...` (and onward) unit/HTTP integration test in `test_vod_suite.py`.
   - Run `python3 -m py_compile vod_addons.py vod_manager.py xtream_server.py test_vod_suite.py` and `python3 test_vod_suite.py` until all tests pass (`OK`).
   - Restart `sudo systemctl restart vod-webplayer.service` (and `vod_manager.py` if desktop UI changed).
   - Commit and push all changes to `origin main`.

My goal for this session is: [DESCRIBE YOUR FEATURE OR FIX HERE]
```

### Recently Added Helpers in `vod_addons.py`
- `get_server_telemetry()` & `/api/telemetry` (`:8095`)
- `auto_fetch_missing_posters()` & `get_media_metadata()` (`~/.vod_metadata.json`)
- `shift_vtt_timestamps()` & `shiftSub()` (`:8093`)
- `start_media_request_download()` & `/?act=dl_mreq` (`:8095`)
