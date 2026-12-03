# Linux Home VOD & IPTV Studio — Active Devices Tab Reference Guide

This guide describes every telemetry table, live stream/channel indicator, credential badge, Arabic display enhancement, inspection popup, and moderation button inside the **Active Devices** tab (`build_pro_clients_tab`).

---

## 1. Connected Devices & Stream Monitor Table (`ctree`)
Displays all devices currently connected to your VOD & IPTV server (`:80`, `:8080`, `:8093`) as well as known historical LAN devices, with auto-refresh every **4 seconds**:

* **Columns:**
  1. **Status / Role & Account Badge:** Shows live connection state (`🟢 LIVE`, `🔵 Wi-Fi`, or `⚪ Recent`), VIP/Guest status (`★ VIP` / `Guest`), and the exact **account credentials** used to connect (`[👤 abbas]`, `[👤 m3]`, `[👤 iptv]`, etc.) across both local Wi-Fi and Tailscale VPN.
  2. **IP Address:** Displays the device's real LAN IP (`192.168.3.x`) or Tailscale VPN IP (`100.x.x.x`).
  3. **Device Name & Room Note:** Displays resolved hostnames, custom VIP nicknames, and saved room notes (`[Room / Note]`) with full **Arabic ligature shaping and RTL ordering** (`arabic-reshaper` + `python-bidi`).
  4. **MAC / Vendor Info:** Hardware MAC address discovered on the local network.
  5. **Last Active / Timestamp:** Shows `NOW` for active streams/viewers or the timestamp of the last request.
  6. **Active Stream / Live TV Channel:** Displays live bandwidth (`[Mbps]`), current VOD movie/episode (`▶ <Title>`), or current **Live TV channel / browsing status** (`📺 Live TV: <Channel Name>` or `📺 Browsing Live TV`) tracked via Xtream `/live/` and Web Player heartbeats—all properly shaped in Arabic.
* **Right-Click Context Menu:** Right-clicking any device row opens quick actions for **Inspect**, **Rename**, **Ping**, **Kick Stream**, and **Block IP**.

---

## 2. Device Inspection, Naming & Network Discovery Buttons (7 Buttons)

| Button | What It Does |
| :--- | :--- |
| **↻ Refresh Now** | Immediately polls active TCP/HTTP connections (`ss`), Live TV watch heartbeats (`.vod_live_watching.json`), per-IP login records (`.vod_ip_users.json`), and Nginx access logs. |
| **🔍 Inspect Device** | Opens a detailed **Device Inspector** popup showing the device's Arabic-shaped name, IP address, **Account Login (`👤 username`)**, hardware MAC info, total data streamed (`MB`/`GB`), editable **Room / Note**, recent VOD + Live TV watch history, and quick Rename/Ping/Kick/Block actions. |
| **🏷 Rename Device** | Assigns a friendly VIP nickname (supports English and Arabic names) to an IP address so it appears everywhere in Desktop and Mobile Admin. |
| **📶 Ping Device** | Sends an ICMP ping test to the selected device IP and logs latency (`ms`) and reachability. |
| **📋 Copy IP** | Copies the selected device's IP address to your clipboard. |
| **📡 Scan Wi-Fi** | Scans your local subnet (`arp` / `nmap`) to discover all phones, Smart TVs, and computers on your Wi-Fi network. |
| **🔆 Wake Device** | Sends a Wake-on-LAN (`WoL`) magic packet to wake up a sleeping desktop or media PC on your LAN. |

---

## 3. Stream Moderation, Firewall & Logs Buttons (5 Buttons)

| Button | What It Does |
| :--- | :--- |
| **⚡ Kick Stream** | Immediately terminates the active TCP streaming connection for the selected client (`ss -K`). |
| **🚫 Block Device** | Adds a `UFW` firewall deny rule blocking the selected IP address from accessing your server. |
| **✅ Unblock IP** | Opens a list of currently blocked IPs in `UFW` and lets you unblock selected devices with one click. |
| **📊 Export CSV** | Exports your connected device history, nicknames, and usage stats to a `.csv` spreadsheet file. |
| **🧹 Clear History** | Clears saved historical device entries while keeping active connections intact. |

## Active Relay & Session Correlation
- Active `ffmpeg` relay counts shown in **Web Admin (`:8095`)** telemetry correspond directly to live `.m3u8` streams tracked in **Active Devices**.
