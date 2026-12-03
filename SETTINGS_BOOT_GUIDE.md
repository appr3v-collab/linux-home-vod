# Linux Home VOD & IPTV Studio — Settings & Boot Tab Reference Guide

This guide describes every security card, multi-user manager, backup & health monitor, watch-folder pipeline, Smart TV DLNA folder control, boot service control, and network lock tool inside the **Settings & Boot** tab (`build_pro_settings_tab`).

---

## 1. Config Snapshots, Restore & Drive Health Monitor Card (`bkp_card`)
Protects your configuration, multi-user accounts, watch states, and storage health:

| Control | What It Does |
| :--- | :--- |
| **Drive & SMART Health Status Line** | Displays the storage device node, filesystem type, disk usage percentage, free space (`GB`), and SMART drive health status (`SMART: PASSED` / `Healthy`). |
| **📦 Backup Config & Users Now** | Archives `.vod_config.json`, `.vod_iptv_users.json`, `.vod_user_state.json`, `live_channels.m3u`, `.vod_device_names.json`, and `.vod_pipeline.json` into a timestamped `.tar.gz` snapshot inside `~/vod_backups/` (automatically keeping the 10 most recent snapshots). |
| **♻ Restore Snapshot** | Opens a file picker in `~/vod_backups/` to restore user accounts, channels, and settings from any saved `.tar.gz` snapshot. |
| **🩺 Check Drive Health** | Re-runs disk usage and `smartctl` SMART hardware diagnostics on your media drive. |

---

## 2. Automated Watch-Folder Pipeline Card (`pipe_card`)
Automates background media processing whenever new videos are added to `~/media`:

| Control | What It Does |
| :--- | :--- |
| **Auto-Generate Missing Posters on New Files** | Automatically extracts `.jpg` cover thumbnails with `ffmpeg` for any newly added movie or episode missing artwork in `~/media/.posters`. |
| **Auto Fast-Remux .MKV / .AVI to .MP4** | Automatically stream-copies (`ffmpeg -c copy`) new `.mkv` and `.avi` files into browser- and iOS-compatible `.mp4` files without re-encoding or quality loss. |

---

## 3. Native Smart TV DLNA Server Card (`dlna_card`)
Broadcasts selected media folders over DLNA (`minidlna` on Port `8200`) so **Samsung, LG, Sony, Hisense, and game consoles** on your Wi-Fi discover **`Home VOD DLNA`** natively with zero IPTV app required:

| Control | What It Does |
| :--- | :--- |
| **Folder Selector Checklist** | Lists all top-level and category folders inside `~/media/Movies` and `~/media/Series` (with proper Arabic ligature and RTL text shaping) so the admin can choose exact folders to show or hide on Smart TVs. |
| **💾 Apply Selected Folders & Rescan Smart TV DLNA** | Saves your chosen folders to `~/.vod_dlna_folders.json`, updates `/etc/minidlna.conf`, rebuilds the DLNA index (`minidlnad -R`), and restarts `minidlna`. |

---

## 4. System Admin & Xtream API Credentials Card (`cred_card`)
Manages your primary **System Admin** credentials (full access to Desktop GUI, Mobile Admin `:8095`, Web Player `:8093`, and IPTV `:8080`):

| Control | What It Does |
| :--- | :--- |
| **Admin User & Password Boxes** | Sets your master administrator username and password. |
| **👁 (Show/Hide Toggle)** | Reveals or masks the password field. |
| **🎲 Gen** | Generates a strong 12-character alphanumeric admin password. |
| **API Port Box** | Configures the Xtream Codes API listening port (default `8080`). |
| **💾 Save Credentials & Restart API** | Saves your updated credentials and port to `~/.vod_config.json`, updates `xtream_server.py`, and restarts the API service. |
| **📋 Copy Admin Login** | Copies your complete Admin URLs (`:8080` and `:8095`), username, and password to the clipboard. |

---

## 5. IPTV-Only Viewer Accounts Card (`iu_card`)
Manages unlimited family and guest accounts (`~/.vod_iptv_users.json`) that can watch **IPTV (`:8080`)** and **Cinema Web Player (`:8093`)**, while remaining **blocked from Mobile Admin (`:8095`)**:

| Control | What It Does |
| :--- | :--- |
| **User, Pass & Note Inputs** | Creates a new viewer login with a friendly label (e.g., *Kids Room*, *Guest*). |
| **Expires (`YYYY-MM-DD`)** | Optional expiration date after which the account is automatically blocked from logging in (leave blank for permanent access). |
| **Folders (`Blank=All`)** | Optional comma-separated folder filter (e.g., `Kids,Movies`) restricting what categories that viewer can see. |
| **🎲 / ➕ Save** | Generates a random 8-character viewer password and saves the account to `~/.vod_iptv_users.json`. |
| **📋 Copy Login** | Copies the selected viewer's LAN IPTV URL, Web Player URL, username, and password. |
| **📱 QR Invite** | Opens a personal scannable QR code popup for the selected viewer account. |
| **🗑 Delete User / ↻ Refresh** | Removes the selected viewer account or reloads the user table from disk. |

---

## 6. Systemd Auto-Start on Boot Card (`boot_card`)
Ensures your server survives reboots and runs 24/7 in the background:

| Button | What It Does |
| :--- | :--- |
| **✅ Enable Auto-Start on Boot** | Enables systemd services so Nginx and the Xtream API start automatically when Linux boots. |
| **❌ Disable Auto-Start** | Disables automatic boot startup for the VOD services. |
| **🌍 Auto-Boot Web Player (8093)** | Installs and enables `vod-webplayer.service` so both **Cinema Web Player (`:8093`)** and **Mobile Admin (`:8095`)** run 24/7 even when the desktop window is closed. |
| **↻ Check Boot Status** | Queries `systemctl is-enabled` and displays current boot status for all services. |

---

## 7. Permanent Static IP Lock Card (`net_card`)

| Button | What It Does |
| :--- | :--- |
| **📌 Lock Current IP as Permanent Static IP** | Configures NetworkManager so your Linux machine always keeps its current LAN IP (`192.168.3.38`) after router or PC reboots. |

---

## 9. 🛡️ Security Audit & Active User Sessions Manager
* **Live Security & Session Telemetry:** Shows the count of currently locked-out IPs (`~/.vod_security.json`) and occupied simultaneous viewer slots (`~/.vod_active_sessions.json`).
* **1-Click Recovery Controls:** Includes **↻ Refresh Status**, **🔓 Unlock All Banned IPs**, **♻ Reset Active Device Slots**, and **📜 View Security Log** (`~/vod_security.log`).

## Two-Row Multi-Folder User Management & Live Reset Alerts
- **Multi-Folder Subset Picker:** Select folders from the live `~/media` dropdown and click **+ Add** to grant a user a specific subset of folders (e.g. `Movies, Series`), or click **✕ Clear** to grant full access.
- **Live Password Reset Alert Banner:** Whenever a viewer requests a password reset on `:8093`, an amber alert banner appears at the top of **Users & Access** with a dropdown and **🔑 Apply Reset** button.
- **Disk Storage Quota & Largest Media Files:** Configure your minimum free GB threshold (synced with `:8095`) and inspect or delete your 5 largest media files in one click.
