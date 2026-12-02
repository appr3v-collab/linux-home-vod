# Linux Home VOD & IPTV Studio — Active Devices Tab Reference Guide

This guide describes every telemetry table, inspection popup, and moderation button inside the **Active Devices** tab (`build_pro_clients_tab`).

---

## 1. Connected Devices & Stream Monitor Table (`ctree`)
Displays all devices currently connected to your VOD & IPTV server (`:80`, `:8080`, `:8093`) as well as known historical LAN devices, with auto-refresh every **4 seconds**:
* **Columns:** Device Nickname / Room Note, IP Address, MAC / Vendor Info, Active Stream / Current Video Title, Data Transferred, and Connection Status (`Streaming` / `Idle` / `Blocked`).
* **Right-Click Context Menu:** Right-clicking any device row opens quick actions for **Inspect**, **Rename**, **Ping**, **Kick Stream**, and **Block IP**.

---

## 2. Device Inspection, Naming & Network Discovery Buttons (7 Buttons)

| Button | What It Does |
| :--- | :--- |
| **↻ Refresh Now** | Immediately polls active TCP/HTTP connections (`ss`) and Nginx access logs to update connected clients. |
| **🔍 Inspect Device** | Opens a detailed Device Inspector popup showing IP, hardware/MAC info, total data streamed, unique videos watched, and quick Rename/Ping/Kick/Block actions. |
| **🏷 Rename Device** | Assigns a friendly VIP nickname or room label (e.g., *Living Room TV*, *Abbas iPhone*) to an IP address so it appears everywhere in Desktop and Mobile Admin. |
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
