# Linux Home VOD & IPTV Studio — Settings & Boot Tab Reference Guide

This guide describes every security card, multi-user manager, boot service control, and network lock tool inside the **Settings & Boot** tab (`build_pro_settings_tab`).

---

## 1. System Admin & Xtream API Credentials Card (`cred_card`)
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

## 2. IPTV-Only Viewer Accounts Card (`iu_card`)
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

## 3. Systemd Auto-Start on Boot Card (`boot_card`)
Ensures your server survives reboots and runs 24/7 in the background:

| Button | What It Does |
| :--- | :--- |
| **✅ Enable Auto-Start on Boot** | Enables systemd services so Nginx and the Xtream API start automatically when Linux boots. |
| **❌ Disable Auto-Start** | Disables automatic boot startup for the VOD services. |
| **🌍 Auto-Boot Web Player (8093)** | Installs and enables `vod-webplayer.service` so both **Cinema Web Player (`:8093`)** and **Mobile Admin (`:8095`)** run 24/7 even when the desktop window is closed. |
| **↻ Check Boot Status** | Queries `systemctl is-enabled` and displays current boot status for all services. |

---

## 4. Permanent Static IP Lock Card (`net_card`)

| Button | What It Does |
| :--- | :--- |
| **📌 Lock Current IP as Permanent Static IP** | Configures NetworkManager so your Linux machine always keeps its current LAN IP (`192.168.3.38`) after router or PC reboots. |
