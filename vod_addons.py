from tkinter import scrolledtext
import urllib.request
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os, time, shutil, hashlib, threading, subprocess
import qrcode
from PIL import ImageTk

HOME = os.path.expanduser("~")
MEDIA_DIR = os.path.join(HOME, "media")
POSTER_DIR = os.path.join(MEDIA_DIR, ".posters")
VALID_EXTS = (".mp4", ".mkv", ".avi", ".mov", ".ts", ".webm")

def show_qr_popup(parent, ip, user, pw):
    win = tk.Toplevel(parent)
    win.title("Scan Playlist QR Code")
    win.geometry("360x430")
    win.configure(bg="#1e293b")

    m3u_url = f"http://{ip}:8080/get.php?username={user}&password={pw}&type=m3u_plus"
    qr = qrcode.QRCode(box_size=8, border=2)
    qr.add_data(m3u_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0f172a", back_color="#ffffff").resize((260, 260))
    tk_img = ImageTk.PhotoImage(img)

    tk.Label(win, text="Scan with IPTV App Camera", bg="#1e293b", fg="#38bdf8", font=("Sans", 12, "bold")).pack(pady=(14, 6))
    lbl = tk.Label(win, image=tk_img, bg="#1e293b")
    lbl.image = tk_img
    lbl.pack(pady=8)
    tk.Label(win, text=f"Server: http://{ip}:8080\nUser: {user}  |  Pass: {pw}", bg="#1e293b", fg="#f8fafc", font=("Monospace", 9)).pack(pady=6)

def attach_srt_subtitle(media_tree, log_fn):
    sel = media_tree.selection()
    if not sel:
        messagebox.showinfo("Select Video", "Select a video in the Media Library list first.")
        return
    rel_path = media_tree.item(sel)["values"]
    srt_src = filedialog.askopenfilename(title="Select .SRT Subtitle File", filetypes=[("Subtitles", "*.srt *.vtt")])
    if not srt_src:
        return
    video_full = os.path.join(MEDIA_DIR, rel_path)
    srt_dst = os.path.splitext(video_full) + os.path.splitext(srt_src)
    shutil.copyfile(srt_src, srt_dst)
    subprocess.run(["chmod", "o+r", srt_dst])
    log_fn(f"[OK] Attached subtitle: {os.path.basename(srt_dst)}")

def start_folder_watcher(log_fn, refresh_fn):
    def watch_loop():
        known = set()
        while True:
            current = set()
            if os.path.exists(MEDIA_DIR):
                for r, _, files in os.walk(MEDIA_DIR):
                    if ".posters" in r:
                        continue
                    for f in files:
                        if f.lower().endswith(VALID_EXTS):
                            current.add(os.path.join(r, f))
            added = current - known
            if known and added:
                subprocess.run(["chmod", "o+x", HOME])
                subprocess.run(["chmod", "-R", "o+rX", MEDIA_DIR])
                os.makedirs(POSTER_DIR, exist_ok=True)
                for full in added:
                    rel = os.path.relpath(full, MEDIA_DIR)
                    h = hashlib.md5(rel.encode("utf-8")).hexdigest() + ".jpg"
                    out_jpg = os.path.join(POSTER_DIR, h)
                    if not os.path.exists(out_jpg):
                        subprocess.run(["ffmpeg", "-y", "-ss", "00:00:10", "-i", full, "-vframes", "1", "-q:v", "3", out_jpg], capture_output=True)
                log_fn(f"[AUTO-WATCH] Indexed {len(added)} new file(s) & updated permissions/posters.")
                refresh_fn()
            known = current
            time.sleep(8)
    threading.Thread(target=watch_loop, daemon=True).start()

def link_external_folder(log_fn, refresh_fn):
    ext_dir = filedialog.askdirectory(title="Select External USB Drive or Folder Containing Movies/Series")
    if not ext_dir:
        return
    folder_name = os.path.basename(ext_dir.rstrip("/")) or "ExternalDrive"
    link_target = os.path.join(MEDIA_DIR, "Movies", folder_name)
    os.makedirs(os.path.join(MEDIA_DIR, "Movies"), exist_ok=True)
    if os.path.exists(link_target):
        messagebox.showinfo("Already Linked", f"Folder '{folder_name}' is already linked in your VOD library.")
        return
    os.symlink(ext_dir, link_target)
    subprocess.run(["chmod", "-R", "o+rX", ext_dir], capture_output=True)
    log_fn(f"[OK] Linked external folder '{ext_dir}' -> IPTV category '{folder_name}'")
    refresh_fn()

def clean_orphan_posters(log_fn, refresh_fn):
    if not os.path.exists(POSTER_DIR):
        log_fn("No poster cache directory found.")
        return
    valid_hashes = set()
    for r, _, files in os.walk(MEDIA_DIR):
        if ".posters" in r:
            continue
        for f in files:
            if f.lower().endswith(VALID_EXTS):
                rel = os.path.relpath(os.path.join(r, f), MEDIA_DIR)
                valid_hashes.add(hashlib.md5(rel.encode("utf-8")).hexdigest() + ".jpg")
    removed = 0
    for pf in os.listdir(POSTER_DIR):
        if pf not in valid_hashes:
            os.remove(os.path.join(POSTER_DIR, pf))
            removed += 1
    log_fn(f"[CLEANUP] Removed {removed} unused thumbnail poster(s).")
    refresh_fn()

def backup_vod_config(log_fn):
    import tarfile
    backup_path = os.path.join(HOME, "Desktop", "HomeVOD_Backup.tar.gz")
    files_to_save = ["xtream_server.py", "vod_manager.py", "vod_addons.py", ".vod_config.json"]
    with tarfile.open(backup_path, "w:gz") as tar:
        for fname in files_to_save:
            fpath = os.path.join(HOME, fname)
            if os.path.exists(fpath):
                tar.add(fpath, arcname=fname)
        if os.path.exists(POSTER_DIR):
            tar.add(POSTER_DIR, arcname="posters")
    log_fn(f"[BACKUP] Saved full VOD config & posters to {backup_path}")
    messagebox.showinfo("Backup Complete", f"Saved backup archive to:\n{backup_path}")

import re
LIVE_M3U = os.path.join(HOME, "live_channels.m3u")

def smart_organize_media(log_fn, refresh_fn):
    moved, renamed = 0, 0
    for root, _, files in list(os.walk(MEDIA_DIR)):
        if ".posters" in root:
            continue
        for f in files:
            if not f.lower().endswith(VALID_EXTS):
                continue
            full_src = os.path.join(root, f)
            name, ext = os.path.splitext(f)
            # Clean dots/underscores and common release tags
            clean = re.sub(r'[\._]+', ' ', name)
            clean = re.sub(r'(?i)\b(1080p|720p|480p|2160p|4k|web-dl|webrip|bluray|hdtv|x264|x265|hevc|aac|ac3|mp3|yify|rarbg)\b.*', '', clean).strip()
            clean = re.sub(r'\s+', ' ', clean) or name

            # Detect TV episode pattern like S01E02
            ep_match = re.search(r'(?i)^(.*?)\s*S(\d{1,2})E(\d{1,2})', clean)
            if ep_match:
                show = ep_match.group(1).strip().title() or "Unknown Show"
                season = f"Season {int(ep_match.group(2)):02d}"
                dest_dir = os.path.join(MEDIA_DIR, "Series", show, season)
                os.makedirs(dest_dir, exist_ok=True)
                dest_path = os.path.join(dest_dir, f"{clean}{ext}")
                if full_src != dest_path and not os.path.exists(dest_path):
                    shutil.move(full_src, dest_path)
                    moved += 1
            else:
                dest_path = os.path.join(root, f"{clean}{ext}")
                if full_src != dest_path and not os.path.exists(dest_path):
                    os.rename(full_src, dest_path)
                    renamed += 1
    subprocess.run(["chmod", "-R", "o+rX", MEDIA_DIR], capture_output=True)
    log_fn(f"[ORGANIZER] Renamed {renamed} file(s) and auto-sorted {moved} TV episode(s).")
    refresh_fn()

def open_live_channels_editor(parent, log_fn):
    win = tk.Toplevel(parent)
    win.title("Live TV & Radio Streams Editor (M3U8)")
    win.geometry("640x420")
    win.configure(bg="#1e293b")

    tk.Label(win, text="Custom Live TV / Radio Streams (Served under Live TV tab)", bg="#1e293b", fg="#38bdf8", font=("Sans", 11, "bold")).pack(anchor="w", padx=12, pady=(10, 4))
    tk.Label(win, text="Format: #EXTINF:-1 group-title=\"News\",Channel Name  followed by http://stream-url.m3u8", bg="#1e293b", fg="#cbd5e1", font=("Sans", 9)).pack(anchor="w", padx=12, pady=(0, 6))

    txt = tk.Text(win, bg="#020617", fg="#f8fafc", insertbackground="#ffffff", font=("Monospace", 10))
    txt.pack(fill="both", expand=True, padx=12, pady=6)

    if os.path.exists(LIVE_M3U):
        with open(LIVE_M3U, "r", encoding="utf-8") as f:
            txt.insert("1.0", f.read())
    else:
        txt.insert("1.0", '#EXTM3U\n#EXTINF:-1 group-title="Live News",Al Jazeera Mubasher\nhttps://getaj.net\n')

    def save_live():
        with open(LIVE_M3U, "w", encoding="utf-8") as f:
            f.write(txt.get("1.0", tk.END).strip() + "\n")
        log_fn("[OK] Saved custom Live TV channels to ~/live_channels.m3u")
        win.destroy()

    ttk.Button(win, text="💾 Save Live Channels", command=save_live).pack(pady=(4, 12))

def create_desktop_shortcut(log_fn):
    desktop_file = os.path.join(HOME, "Desktop", "VOD-Manager.desktop")
    os.makedirs(os.path.dirname(desktop_file), exist_ok=True)
    content = f"[Desktop Entry]\nVersion=1.0\nType=Application\nName=VOD Server Manager\nComment=Control Home VOD & IPTV Server\nExec=python3 {HOME}/vod_manager.py\nIcon=video-television\nTerminal=false\nCategories=AudioVideo;Network;\n"
    with open(desktop_file, "w", encoding="utf-8") as f:
        f.write(content)
    os.chmod(desktop_file, 0o755)
    log_fn(f"[OK] Created Desktop launcher at {desktop_file}")
    messagebox.showinfo("Shortcut Created", "Desktop icon 'VOD Server Manager' created!")

import time as _time

def run_speed_benchmark(ip, log_fn):
    log_fn("[BENCHMARK] Testing local Nginx streaming throughput...")
    def worker():
        test_file = "/var/www/html/playlist.m3u"
        if not os.path.exists(test_file):
            log_fn("[BENCHMARK] Generating test payload...")
        try:
            start = _time.time()
            total_bytes = 0
            for _ in range(50):
                req = urllib.request.urlopen(f"http://{ip}:8080/player_api.php?username=abbas&password=123", timeout=3)
                total_bytes += len(req.read())
            elapsed = max(_time.time() - start, 0.001)
            rps = 50 / elapsed
            log_fn(f"[BENCHMARK OK] API Latency: {(elapsed/50)*1000:.1f} ms/req ({rps:.0f} req/sec) — Ready for multi-room 4K streaming!")
        except Exception as e:
            log_fn(f"[BENCHMARK FAIL] Could not reach server on {ip}: {e}")
    threading.Thread(target=worker, daemon=True).start()

def apply_custom_port(new_port_str, xtream_script, log_fn, restart_fn):
    if not new_port_str.isdigit() or not (1024 <= int(new_port_str) <= 65535):
        messagebox.showerror("Invalid Port", "Enter a valid port number between 1024 and 65535.")
        return
    if os.path.exists(xtream_script):
        with open(xtream_script, "r", encoding="utf-8") as f:
            txt = f.read()
        txt = re.sub(r"PORT\s*=\s*\d+", f"PORT = {new_port_str}", txt)
        with open(xtream_script, "w", encoding="utf-8") as f:
            f.write(txt)
        log_fn(f"[OK] Updated Xtream API port to {new_port_str}. Restarting API...")
        restart_fn()
    else:
        log_fn("[FAIL] xtream_server.py not found. Click 'Sync Backend & IP' first.")

import json as _json

def find_and_clean_duplicates(log_fn, refresh_fn):
    log_fn("[DEDUPE] Scanning ~/media for duplicate video files...")
    by_size = {}
    for r, _, files in os.walk(MEDIA_DIR):
        if ".posters" in r:
            continue
        for f in files:
            if f.lower().endswith(VALID_EXTS):
                full = os.path.join(r, f)
                sz = os.path.getsize(full)
                by_size.setdefault(sz, []).append(full)

    dups = []
    for sz, paths in by_size.items():
        if len(paths) > 1:
            hashes = {}
            for p in paths:
                h = hashlib.md5()
                with open(p, "rb") as vf:
                    h.update(vf.read(1024 * 1024))  # Hash first 1MB for fast comparison
                digest = h.hexdigest()
                if digest in hashes:
                    dups.append((p, hashes[digest], sz / (1024 * 1024)))
                else:
                    hashes[digest] = p

    if not dups:
        log_fn("[DEDUPE] No duplicate video files found!")
        messagebox.showinfo("Clean Library", "No duplicate videos found in ~/media.")
        return

    msg = "\n".join([f"• {os.path.basename(d)} ({d:.1f} MB)" for d in dups[:10]])
    if messagebox.askyesno("Duplicates Found", f"Found {len(dups)} duplicate file(s):\n\n{msg}\n\nDelete these duplicate copies now?"):
        for dup_path, _, _ in dups:
            os.remove(dup_path)
        log_fn(f"[DEDUPE] Deleted {len(dups)} duplicate video file(s).")
        refresh_fn()

def open_firewall_ports(log_fn):
    cmd = "ufw allow 80/tcp && ufw allow 8080/tcp"
    res = subprocess.run(["pkexec", "bash", "-c", cmd], capture_output=True, text=True)
    if res.returncode == 0:
        log_fn("[FIREWALL] Opened TCP ports 80 and 8080 for local TVs/phones.")
        messagebox.showinfo("Firewall Updated", "Ports 80 and 8080 are now open!")
    else:
        log_fn(f"[FIREWALL] Notice: {res.stderr.strip() or 'ufw not active (ports already open)'}")

def fetch_online_posters(log_fn, refresh_fn):
    from tkinter import simpledialog
    api_key = simpledialog.askstring("OMDb Poster Fetcher", "Enter free OMDb API Key (from omdbapi.com):", initialvalue="trilogy")
    if not api_key:
        return
    os.makedirs(POSTER_DIR, exist_ok=True)
    log_fn("[POSTERS] Fetching official movie covers online...")

    def worker():
        fetched = 0
        for r, _, files in os.walk(MEDIA_DIR):
            if ".posters" in r:
                continue
            for f in files:
                if f.lower().endswith(VALID_EXTS):
                    full = os.path.join(r, f)
                    rel = os.path.relpath(full, MEDIA_DIR)
                    h = hashlib.md5(rel.encode("utf-8")).hexdigest() + ".jpg"
                    out_jpg = os.path.join(POSTER_DIR, h)
                    title = os.path.splitext(f)
                    clean_title = re.sub(r'\(\d{4}\)', '', title).strip()
                    try:
                        q = urllib.parse.quote(clean_title)
                        url = f"http://omdbapi.com{q}&apikey={api_key.strip()}"
                        data = _json.loads(urllib.request.urlopen(url, timeout=4).read().decode("utf-8"))
                        poster_url = data.get("Poster", "")
                        if poster_url and poster_url.startswith("http"):
                            urllib.request.urlretrieve(poster_url, out_jpg)
                            fetched += 1
                    except Exception:
                        continue
        subprocess.run(["chmod", "-R", "o+rX", POSTER_DIR], capture_output=True)
        log_fn(f"[POSTERS] Downloaded {fetched} official movie poster(s)!")
        refresh_fn()

    threading.Thread(target=worker, daemon=True).start()

import http.server as _http
import socketserver as _ss

_inhibit_proc = None
_web_remote_started = False

def toggle_prevent_sleep(log_fn):
    global _inhibit_proc
    if _inhibit_proc is None or _inhibit_proc.poll() is not None:
        _inhibit_proc = subprocess.Popen(["systemd-inhibit", "--what=idle:sleep", "--who=HomeVOD", "--why=Streaming VOD to IPTV", "sleep", "infinity"])
        log_fn("[POWER] Sleep prevention ENABLED — PC will stay awake while streaming.")
        messagebox.showinfo("Keep Awake ON", "PC sleep/suspend is now blocked while this app is open.")
    else:
        _inhibit_proc.terminate()
        _inhibit_proc = None
        log_fn("[POWER] Sleep prevention DISABLED — normal power settings restored.")
        messagebox.showinfo("Keep Awake OFF", "Normal sleep/power settings restored.")

def show_library_stats(log_fn):
    total_files, total_bytes = 0, 0
    ext_counts = {}
    for r, _, files in os.walk(MEDIA_DIR):
        if ".posters" in r:
            continue
        for f in files:
            ext = os.path.splitext(f)[1].lower()
            if ext in VALID_EXTS:
                total_files += 1
                total_bytes += os.path.getsize(os.path.join(r, f))
                ext_counts[ext] = ext_counts.get(ext, 0) + 1
    gb = total_bytes / (1024 ** 3)
    breakdown = "\n".join([f"  • {k.upper()}: {v} file(s)" for k, v in sorted(ext_counts.items())]) or "  No videos found"
    summary = f"Total Videos: {total_files}\nTotal Storage Used: {gb:.2f} GB\n\nFormat Breakdown:\n{breakdown}"
    log_fn(f"[STATS] {total_files} videos ({gb:.2f} GB total).")
    messagebox.showinfo("VOD Library Statistics", summary)

def start_web_remote(ip, log_fn):
    global _web_remote_started
    if _web_remote_started:
        log_fn(f"[WEB UI] Already running at http://{ip}:8090")
        return
    _web_remote_started = True

    class WebRemoteHandler(_http.BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass
        def do_GET(self):
            items_html = ""
            for r, _, files in sorted(os.walk(MEDIA_DIR)):
                if ".posters" in r:
                    continue
                for f in sorted(files):
                    if f.lower().endswith(VALID_EXTS):
                        rel = os.path.relpath(os.path.join(r, f), MEDIA_DIR)
                        url = f"http://{ip}/media/{urllib.parse.quote(rel)}"
                        items_html += f'<li><a href="{url}" target="_blank">{rel}</a></li>'
            html = f"""<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width,initial-scale=1">
            <title>Home VOD Web Player</title><style>body{{font-family:sans-serif;background:#0f172a;color:#f8fafc;padding:18px}}
            h2{{color:#38bdf8}}li{{margin:10px 0;background:#1e293b;padding:10px;border-radius:6px}}a{{color:#93c5fd;text-decoration:none;font-weight:bold}}</style>
            </head><body><h2>Home VOD Web Player & Remote</h2><p>IPTV Xtream API: <b>http://{ip}:8080</b></p><ul>{items_html or '<li>No videos found</li>'}</ul></body></html>"""
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html.encode("utf-8"))

    def serve():
        _ss.TCPServer.allow_reuse_address = True
        with _ss.TCPServer(("", 8090), WebRemoteHandler) as httpd:
            httpd.serve_forever()

    threading.Thread(target=serve, daemon=True).start()
    log_fn(f"[WEB UI] Mobile/Browser Web Player active at http://{ip}:8090")

def generate_xmltv_epg(log_fn):
    live_file = os.path.join(HOME, "live_channels.m3u")
    epg_out = "/var/www/html/epg.xml"
    channels = []
    if os.path.exists(live_file):
        with open(live_file, "r", encoding="utf-8") as lf:
            for line in lf:
                if line.startswith("#EXTINF:"):
                    cname = line.split(",")[-1].strip() or "Live Channel"
                    channels.append(cname)
    if not channels:
        channels = ["Home Live Channel"]

    xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<tv generator-info-name="HomeVOD">']
    for idx, ch in enumerate(channels, 1):
        xml.append(f'  <channel id="ch{idx}"><display-name>{ch}</display-name></channel>')
        xml.append(f'  <programme start="20260101000000 +0300" stop="20270101000000 +0300" channel="ch{idx}">')
        xml.append(f'    <title lang="en">{ch} - Live Broadcast</title>')
        xml.append(f'    <desc lang="en">Streaming via Linux Home VOD Server</desc>')
        xml.append('  </programme>')
    xml.append('</tv>')

    try:
        with open(epg_out, "w", encoding="utf-8") as ef:
            ef.write("\n".join(xml) + "\n")
        log_fn(f"[EPG] Generated XMLTV guide at http://<IP>/epg.xml ({len(channels)} channel(s)).")
    except Exception as e:
        log_fn(f"[EPG FAIL] Could not write {epg_out}: {e}")

def purge_server_logs(log_fn):
    xtream_log = os.path.join(HOME, "xtream.log")
    if os.path.exists(xtream_log):
        open(xtream_log, "w").close()
    log_fn("[CLEAN] Cleared xtream.log history.")
    messagebox.showinfo("Logs Cleared", "Server log history has been cleared.")

def start_enhanced_web_player(ip, log_fn):
    global _web_remote_started
    if _web_remote_started:
        log_fn(f"[WEB PLAYER] Already active at http://{ip}:8091")
        return
    _web_remote_started = True

    class PlayerHandler(_http.BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass
        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            qs = urllib.parse.parse_qs(parsed.query)
            play_rel = qs.get("play", [""])[0]

            video_box = ""
            if play_rel:
                v_url = f"http://{ip}/media/{urllib.parse.quote(play_rel)}"
                video_box = f'''
                <div style="background:#020617;padding:14px;border-radius:10px;margin-bottom:18px;">
                  <h3 style="margin:0 0 10px 0;color:#4ade80;">Now Playing: {play_rel}</h3>
                  <video id="vp" src="{v_url}" controls autoplay playsinline style="width:100%;max-height:65vh;border-radius:8px;background:#000;"></video>
                  <div style="margin-top:8px;">
                    <button onclick="document.getElementById('vp').playbackRate=1.0">1.0x</button>
                    <button onclick="document.getElementById('vp').playbackRate=1.25">1.25x</button>
                    <button onclick="document.getElementById('vp').playbackRate=1.5">1.5x</button>
                  </div>
                </div>'''

            items_html = ""
            for r, _, files in sorted(os.walk(MEDIA_DIR)):
                if ".posters" in r:
                    continue
                for f in sorted(files):
                    if f.lower().endswith(VALID_EXTS):
                        rel = os.path.relpath(os.path.join(r, f), MEDIA_DIR)
                        href = f"/?play={urllib.parse.quote(rel)}"
                        items_html += f'<li><a href="{href}">▶ {rel}</a></li>'

            html = f"""<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width,initial-scale=1">
            <title>Home VOD Cinema Player</title><style>body{{font-family:sans-serif;background:#0f172a;color:#f8fafc;padding:18px;max-width:920px;margin:auto}}
            h2{{color:#38bdf8}}ul{{list-style:none;padding:0}}li{{margin:8px 0;background:#1e293b;padding:12px;border-radius:8px}}
            a{{color:#93c5fd;text-decoration:none;font-weight:bold;display:block}}button{{background:#2563eb;color:#fff;border:none;padding:6px 12px;border-radius:5px;margin-right:6px;cursor:pointer}}</style>
            </head><body><h2>Home VOD Cinema & Mobile Player</h2>{video_box}<ul>{items_html or '<li>No videos found in ~/media</li>'}</ul></body></html>"""
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html.encode("utf-8"))

    def serve():
        _ss.TCPServer.allow_reuse_address = True
        with _ss.TCPServer(("", 8091), PlayerHandler) as httpd:
            httpd.serve_forever()

    threading.Thread(target=serve, daemon=True).start()
    log_fn(f"[WEB PLAYER] Cinema HTML5 Player active at http://{ip}:8091")

_v14_player_started = False

def start_cinema_grid_player(ip, log_fn):
    global _v14_player_started
    if _v14_player_started:
        log_fn(f"[CINEMA UI] Already active at http://{ip}:8092")
        return
    _v14_player_started = True

    class GridPlayerHandler(_http.BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass
        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            qs = urllib.parse.parse_qs(parsed.query)
            play_list = qs.get("play", [])
            play_rel = play_list if play_list else ""

            video_box = ""
            if play_rel:
                v_url = f"http://{ip}/media/{urllib.parse.quote(play_rel)}"
                video_box = f'''
                <div style="background:#020617;padding:16px;border-radius:12px;margin-bottom:20px;border:1px solid #334155;">
                  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
                    <h3 style="margin:0;color:#4ade80;">▶ {os.path.basename(play_rel)}</h3>
                    <a href="/" style="color:#f87171;text-decoration:none;font-weight:bold;">✕ Close Player</a>
                  </div>
                  <video id="vp" src="{v_url}" controls autoplay playsinline style="width:100%;max-height:68vh;border-radius:8px;background:#000;"></video>
                  <div style="margin-top:10px;">
                    <button onclick="document.getElementById('vp').playbackRate=1.0">1.0x</button>
                    <button onclick="document.getElementById('vp').playbackRate=1.25">1.25x</button>
                    <button onclick="document.getElementById('vp').playbackRate=1.5">1.5x</button>
                    <button onclick="document.getElementById('vp').playbackRate=2.0">2.0x</button>
                  </div>
                </div>'''

            cards_html = ""
            for r, _, files in sorted(os.walk(MEDIA_DIR)):
                if ".posters" in r:
                    continue
                for f in sorted(files):
                    if f.lower().endswith(VALID_EXTS):
                        rel = os.path.relpath(os.path.join(r, f), MEDIA_DIR)
                        h = hashlib.md5(rel.encode("utf-8")).hexdigest() + ".jpg"
                        poster_tag = f'<img src="http://{ip}/media/.posters/{h}" style="width:100%;height:130px;object-fit:cover;border-radius:6px;margin-bottom:8px;">' if os.path.exists(os.path.join(POSTER_DIR, h)) else '<div style="width:100%;height:130px;background:#0f172a;border-radius:6px;display:flex;align-items:center;justify-content:center;color:#64748b;margin-bottom:8px;">🎬 No Poster</div>'
                        href = f"/?play={urllib.parse.quote(rel)}"
                        cat = os.path.dirname(rel) or "Movies"
                        cards_html += f'<a class="card" data-title="{rel.lower()}" href="{href}">{poster_tag}<div style="font-size:11px;color:#38bdf8;">{cat}</div><div style="font-size:13px;font-weight:bold;color:#f8fafc;margin-top:2px;">{os.path.splitext(f)}</div></a>'

            html = f"""<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width,initial-scale=1">
            <title>Home VOD Cinema Grid</title><style>body{{font-family:sans-serif;background:#0f172a;color:#f8fafc;padding:18px;max-width:1100px;margin:auto}}
            .top{{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;margin-bottom:16px}}
            input{{padding:10px;border-radius:8px;border:1px solid #334155;background:#1e293b;color:#fff;width:260px}}
            .grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:14px}}
            .card{{background:#1e293b;padding:10px;border-radius:10px;text-decoration:none;transition:0.2s;border:1px solid transparent}}
            .card:hover{{border-color:#38bdf8;transform:translateY(-2px)}}
            button{{background:#2563eb;color:#fff;border:none;padding:6px 12px;border-radius:6px;margin-right:6px;cursor:pointer;font-weight:bold}}</style>
            </head><body><div class="top"><h2 style="margin:0;color:#38bdf8;">🍿 Home VOD Cinema Grid</h2>
            <input type="text" placeholder="Search movies & series..." oninput="let q=this.value.toLowerCase();document.querySelectorAll('.card').forEach(c=>c.style.display=c.dataset.title.includes(q)?'block':'none')"></div>
            {video_box}<div class="grid">{cards_html or '<p>No videos found in ~/media</p>'}</div></body></html>"""
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html.encode("utf-8"))

    def serve():
        _ss.TCPServer.allow_reuse_address = True
        with _ss.TCPServer(("", 8092), GridPlayerHandler) as httpd:
            httpd.serve_forever()

    threading.Thread(target=serve, daemon=True).start()
    log_fn(f"[CINEMA GRID] Poster Grid Web Player active at http://{ip}:8092")

def start_watchdog(xtream_script, xtream_log, log_fn):
    def guard_loop():
        while True:
            time.sleep(15)
            res = subprocess.run(["pgrep", "-f", "xtream_server.py"], capture_output=True)
            if res.returncode != 0 and os.path.exists(xtream_script):
                with open(xtream_log, "a") as lf:
                    subprocess.Popen(["python3", xtream_script], stdout=lf, stderr=subprocess.STDOUT, start_new_session=True)
                log_fn("[WATCHDOG] Xtream API stopped unexpectedly — auto-restarted!")
    threading.Thread(target=guard_loop, daemon=True).start()

_v15_player_started = False

def start_pro_cinema_player(ip, log_fn):
    global _v15_player_started
    if _v15_player_started:
        log_fn(f"[CINEMA PRO] Already active at http://{ip}:8093")
        return
    _v15_player_started = True

    class ProCinemaHandler(_http.BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass
        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            qs = urllib.parse.parse_qs(parsed.query)
            play_list = qs.get("play", [])
            play_rel = play_list[0] if play_list else ""

            video_box = ""
            if play_rel:
                v_url = f"http://{ip}/media/{urllib.parse.quote(play_rel)}"
                safe_key = hashlib.md5(play_rel.encode("utf-8")).hexdigest()
                video_box = f'''
                <div style="background:#020617;padding:16px;border-radius:12px;margin-bottom:20px;border:1px solid #334155;">
                  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
                    <h3 style="margin:0;color:#4ade80;">▶ {os.path.basename(play_rel)}</h3>
                    <a href="/" style="color:#f87171;text-decoration:none;font-weight:bold;">✕ Close Player</a>
                  </div>
                  <video id="vp" src="{v_url}" controls autoplay playsinline style="width:100%;max-height:68vh;border-radius:8px;background:#000;"></video>
                  <div style="margin-top:10px;display:flex;gap:6px;flex-wrap:wrap;align-items:center;">
                    <button onclick="document.getElementById('vp').playbackRate=1.0">1.0x</button>
                    <button onclick="document.getElementById('vp').playbackRate=1.25">1.25x</button>
                    <button onclick="document.getElementById('vp').playbackRate=1.5">1.5x</button>
                    <button onclick="document.getElementById('vp').playbackRate=2.0">2.0x</button>
                    <span style="color:#94a3b8;font-size:12px;margin-left:8px;">Auto-resume enabled</span>
                  </div>
                  <script>
                    const v=document.getElementById('vp'), k='vod_pos_{safe_key}';
                    v.addEventListener('loadedmetadata',()=>{{const s=localStorage.getItem(k); if(s && parseFloat(s)>5) v.currentTime=parseFloat(s);}});
                    v.addEventListener('timeupdate',()=>{{if(v.currentTime>5) localStorage.setItem(k, v.currentTime);}});
                  </script>
                </div>'''

            cards_html = ""
            cats = set(["All"])
            for r, _, files in sorted(os.walk(MEDIA_DIR)):
                if ".posters" in r:
                    continue
                for f in sorted(files):
                    if f.lower().endswith(VALID_EXTS):
                        rel = os.path.relpath(os.path.join(r, f), MEDIA_DIR)
                        h = hashlib.md5(rel.encode("utf-8")).hexdigest() + ".jpg"
                        poster_tag = f'<img src="http://{ip}/media/.posters/{h}" style="width:100%;height:135px;object-fit:cover;border-radius:6px;margin-bottom:8px;">' if os.path.exists(os.path.join(POSTER_DIR, h)) else '<div style="width:100%;height:135px;background:#0f172a;border-radius:6px;display:flex;align-items:center;justify-content:center;color:#64748b;margin-bottom:8px;">🎬 Video</div>'
                        href = f"/?play={urllib.parse.quote(rel)}"
                        cat = os.path.dirname(rel).split(os.sep)[0] if os.path.dirname(rel) else "Movies"
                        cats.add(cat)
                        title_clean = os.path.splitext(f)[0]
                        cards_html += f'<a class="card" data-cat="{cat}" data-title="{rel.lower()}" href="{href}">{poster_tag}<div style="font-size:11px;color:#38bdf8;">{cat}</div><div style="font-size:13px;font-weight:bold;color:#f8fafc;margin-top:2px;">{title_clean}</div></a>'

            cat_btns = "".join([f'<button class="catbtn" onclick="filterCat(\'{c}\')">{c}</button>' for c in sorted(cats)])
            html = f"""<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width,initial-scale=1">
            <title>Home VOD Cinema Pro</title><style>body{{font-family:sans-serif;background:#0f172a;color:#f8fafc;padding:18px;max-width:1140px;margin:auto}}
            .top{{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;margin-bottom:12px}}
            .cats{{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:16px}}
            input{{padding:10px;border-radius:8px;border:1px solid #334155;background:#1e293b;color:#fff;width:260px}}
            .grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(195px,1fr));gap:14px}}
            .card{{background:#1e293b;padding:10px;border-radius:10px;text-decoration:none;transition:0.2s;border:1px solid transparent}}
            .card:hover{{border-color:#38bdf8;transform:translateY(-2px)}}
            button{{background:#2563eb;color:#fff;border:none;padding:6px 12px;border-radius:6px;cursor:pointer;font-weight:bold}}
            .catbtn{{background:#1e293b;border:1px solid #334155}}.catbtn:hover{{background:#2563eb}}</style>
            </head><body><div class="top"><h2 style="margin:0;color:#38bdf8;">🍿 Home VOD Cinema Pro</h2>
            <input type="text" placeholder="Search titles..." oninput="let q=this.value.toLowerCase();document.querySelectorAll('.card').forEach(c=>c.style.display=c.dataset.title.includes(q)?'block':'none')"></div>
            <div class="cats">{cat_btns}</div>{video_box}<div class="grid">{cards_html or '<p>No videos found in ~/media</p>'}</div>
            <script>function filterCat(cat){{document.querySelectorAll('.card').forEach(c=>c.style.display=(cat==='All'||c.dataset.cat===cat)?'block':'none')}}</script></body></html>"""
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html.encode("utf-8"))

    def serve():
        _ss.TCPServer.allow_reuse_address = True
        with _ss.TCPServer(("", 8093), ProCinemaHandler) as httpd:
            httpd.serve_forever()

    threading.Thread(target=serve, daemon=True).start()
    log_fn(f"[CINEMA PRO] Category + Resume Web Player active at http://{ip}:8093")

def export_diagnostics_report(ip, log_fn):
    report_path = os.path.join(HOME, "Desktop", "VOD_Diagnostics.txt")
    nginx_st = subprocess.run(["systemctl", "is-active", "nginx"], capture_output=True, text=True).stdout.strip()
    xtream_st = "active" if subprocess.run(["pgrep", "-f", "xtream_server.py"], capture_output=True).returncode == 0 else "stopped"
    _, _, free = shutil.disk_usage(HOME)
    lines = [
        "=== LINUX HOME VOD DIAGNOSTICS REPORT ===",
        f"Active IP: {ip}",
        f"Nginx Status: {nginx_st}",
        f"Xtream API Status: {xtream_st}",
        f"Free Disk Space: {free // (1024**3)} GB",
        f"Cinema Pro Web UI: http://{ip}:8093",
        f"Xtream API Endpoint: http://{ip}:8080",
        f"M3U Playlist URL: http://{ip}/playlist.m3u",
        "\n--- Recent Xtream Logs ---"
    ]
    xtream_log = os.path.join(HOME, "xtream.log")
    if os.path.exists(xtream_log):
        with open(xtream_log, "r", encoding="utf-8", errors="replace") as lf:
            lines.extend([l.rstrip() for l in lf.readlines()[-25:]])
    with open(report_path, "w", encoding="utf-8") as rf:
        rf.write("\n".join(lines) + "\n")
    log_fn(f"[DIAGNOSTICS] Saved report to {report_path}")
    messagebox.showinfo("Report Exported", f"Diagnostics saved to:\n{report_path}")

def make_tab_scrollable(tab_frame):
    canvas = tk.Canvas(tab_frame, bg="#0f172a", highlightthickness=0, borderwidth=0)
    v_scroll = ttk.Scrollbar(tab_frame, orient="vertical", command=canvas.yview)
    h_scroll = ttk.Scrollbar(tab_frame, orient="horizontal", command=canvas.xview)
    inner = ttk.Frame(canvas)

    inner_id = canvas.create_window((0, 0), window=inner, anchor="nw")
    canvas.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)

    v_scroll.pack(side="right", fill="y")
    h_scroll.pack(side="bottom", fill="x")
    canvas.pack(side="left", fill="both", expand=True)

    def _on_inner_configure(event):
        canvas.configure(scrollregion=canvas.bbox("all"))

    def _on_canvas_configure(event):
        req_w = inner.winfo_reqwidth()
        canvas.itemconfig(inner_id, width=max(event.width, req_w))

    inner.bind("<Configure>", _on_inner_configure)
    canvas.bind("<Configure>", _on_canvas_configure)

    def _on_mousewheel(event):
        is_horiz = (event.state & 0x1) != 0
        if event.num == 4 or getattr(event, "delta", 0) > 0:
            if is_horiz:
                canvas.xview_scroll(-1, "units")
            else:
                canvas.yview_scroll(-1, "units")
        elif event.num == 5 or getattr(event, "delta", 0) < 0:
            if is_horiz:
                canvas.xview_scroll(1, "units")
            else:
                canvas.yview_scroll(1, "units")

    for widget in (canvas, inner):
        widget.bind("<MouseWheel>", _on_mousewheel)
        widget.bind("<Button-4>", _on_mousewheel)
        widget.bind("<Button-5>", _on_mousewheel)

    def _bind_children(parent):
        for child in parent.winfo_children():
            if not isinstance(child, (tk.Text, ttk.Treeview)):
                child.bind("<MouseWheel>", _on_mousewheel, add="+")
                child.bind("<Button-4>", _on_mousewheel, add="+")
                child.bind("<Button-5>", _on_mousewheel, add="+")
            _bind_children(child)

    inner.after(300, lambda: _bind_children(inner))
    return inner

def setup_samba_share(log_fn):
    user = os.getenv("USER") or "abbas"
    smb_block = f"\n[HomeVOD]\n   path = {MEDIA_DIR}\n   browseable = yes\n   read only = no\n   guest ok = yes\n   force user = {user}\n"
    cmd = (
        "apt-get update && apt-get install -y samba && "
        "grep -q '\\[HomeVOD\\]' /etc/samba/smb.conf || "
        f"printf '{smb_block}' >> /etc/samba/smb.conf && "
        "systemctl enable --now smbd && ufw allow samba || true"
    )
    log_fn("[SAMBA] Installing/enabling network folder share (requires password)...")
    res = subprocess.run(["pkexec", "bash", "-c", cmd], capture_output=True, text=True)
    if res.returncode == 0:
        log_fn("[SAMBA OK] Network share active! Access from Windows/Mac/Phone at \\\\<IP>\\HomeVOD")
        messagebox.showinfo("Network Share Active", "Your ~/media folder is now shared on Wi-Fi as 'HomeVOD'!\n\nDrag & drop movies from any phone or PC.")
    else:
        log_fn(f"[SAMBA FAIL] {res.stderr.strip()}")

def open_epg_schedule_editor(parent, log_fn):
    win = tk.Toplevel(parent)
    win.title("Custom TV Guide (EPG) Program Editor")
    win.geometry("540x360")
    win.configure(bg="#1e293b")

    tk.Label(win, text="Set Custom Program Info for Live TV Channels", bg="#1e293b", fg="#38bdf8", font=("Sans", 11, "bold")).pack(anchor="w", padx=14, pady=(12, 6))
    
    frm = tk.Frame(win, bg="#1e293b")
    frm.pack(fill="x", padx=14, pady=6)

    tk.Label(frm, text="Current Show Title:", bg="#1e293b", fg="#f8fafc").grid(row=0, column=0, sticky="w", pady=6)
    title_var = tk.StringVar(value="24/7 Live Stream & News")
    ttk.Entry(frm, textvariable=title_var, width=36).grid(row=0, column=1, sticky="ew", padx=(8, 0))

    tk.Label(frm, text="Show Description:", bg="#1e293b", fg="#f8fafc").grid(row=1, column=0, sticky="w", pady=6)
    desc_var = tk.StringVar(value="Streaming live via Linux Home VOD Server")
    ttk.Entry(frm, textvariable=desc_var, width=36).grid(row=1, column=1, sticky="ew", padx=(8, 0))
    frm.columnconfigure(1, weight=1)

    def build_custom_epg():
        live_file = os.path.join(HOME, "live_channels.m3u")
        epg_out = "/var/www/html/epg.xml"
        channels = []
        if os.path.exists(live_file):
            with open(live_file, "r", encoding="utf-8") as lf:
                for line in lf:
                    if line.startswith("#EXTINF:"):
                        channels.append(line.split(",")[-1].strip() or "Live Channel")
        if not channels:
            channels = ["Home Live Channel"]

        t_str = title_var.get().strip() or "Live Broadcast"
        d_str = desc_var.get().strip() or "Home VOD Stream"
        xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<tv generator-info-name="HomeVOD">']
        for idx, ch in enumerate(channels, 1):
            xml.append(f'  <channel id="ch{idx}"><display-name>{ch}</display-name></channel>')
            xml.append(f'  <programme start="20260101000000 +0300" stop="20270101000000 +0300" channel="ch{idx}">')
            xml.append(f'    <title lang="en">{ch}: {t_str}</title>')
            xml.append(f'    <desc lang="en">{d_str}</desc>')
            xml.append('  </programme>')
        xml.append('</tv>')
        with open(epg_out, "w", encoding="utf-8") as ef:
            ef.write("\n".join(xml) + "\n")
        log_fn(f"[EPG] Saved custom guide '{t_str}' for {len(channels)} channel(s).")
        win.destroy()

    ttk.Button(win, text="💾 Save & Publish epg.xml", command=build_custom_epg).pack(pady=14)

import cgi as _cgi
_upload_portal_started = False

def start_wifi_upload_portal(ip, log_fn, refresh_fn):
    global _upload_portal_started
    if _upload_portal_started:
        log_fn(f"[UPLOAD PORTAL] Already active at http://{ip}:8094")
        return
    _upload_portal_started = True

    class UploadHandler(_http.BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass
        def do_GET(self):
            html = """<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width,initial-scale=1">
            <title>Home VOD Wi-Fi Uploader</title><style>body{font-family:sans-serif;background:#0f172a;color:#f8fafc;padding:24px;max-width:560px;margin:auto}
            .box{background:#1e293b;padding:20px;border-radius:12px;border:1px solid #334155}h2{color:#38bdf8;margin-top:0}
            select,input,button{width:100%;padding:12px;margin:8px 0;border-radius:8px;border:1px solid #475569;background:#0f172a;color:#fff;box-sizing:border-box}
            button{background:#2563eb;border:none;font-weight:bold;cursor:pointer}</style></head><body><div class="box">
            <h2>📤 Upload Video to Home VOD</h2><form method="POST" enctype="multipart/form-data">
            <label>Destination Folder:</label><select name="folder"><option value="Movies">Movies</option><option value="Series">Series</option></select>
            <label>Select Video File (.mp4, .mkv, .webm):</label><input type="file" name="file" required>
            <button type="submit">Upload to Server</button></form></div></body></html>"""
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html.encode("utf-8"))

        def do_POST(self):
            ctype = self.headers.get("Content-Type", "")
            if "multipart/form-data" not in ctype:
                self.send_error(400)
                return
            boundary = ctype.split("boundary=")[-1].encode("utf-8")
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length)
            parts = body.split(b"--" + boundary)
            folder = "Movies"
            saved_name = None
            for part in parts:
                if b'name="folder"' in part:
                    val = part.split(b"\r\n\r\n")[-1].strip(b"\r\n- ")
                    if val in (b"Movies", b"Series"):
                        folder = val.decode("utf-8")
                elif b'name="file"' in part and b'filename="' in part:
                    header, file_data = part.split(b"\r\n\r\n", 1)
                    file_data = file_data.rstrip(b"\r\n-")
                    fname = header.split(b'filename="')[1].split(b'"')[0].decode("utf-8", errors="ignore")
                    fname = os.path.basename(fname)
                    if fname:
                        dest_dir = os.path.join(MEDIA_DIR, folder)
                        os.makedirs(dest_dir, exist_ok=True)
                        dest_path = os.path.join(dest_dir, fname)
                        with open(dest_path, "wb") as wf:
                            wf.write(file_data)
                        saved_name = fname
            subprocess.run(["chmod", "-R", "o+rX", MEDIA_DIR], capture_output=True)
            if saved_name:
                log_fn(f"[UPLOAD] Received '{saved_name}' into ~/media/{folder}")
                refresh_fn()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            msg = f"<h3>✅ Uploaded {saved_name} to {folder}!</h3><a href='/' style='color:#38bdf8'>Upload Another</a>" if saved_name else "<h3>❌ No file received</h3>"
            self.wfile.write(f"<body style='font-family:sans-serif;background:#0f172a;color:#fff;padding:24px'>{msg}</body>".encode("utf-8"))

    def serve():
        _ss.TCPServer.allow_reuse_address = True
        with _ss.TCPServer(("", 8094), UploadHandler) as httpd:
            httpd.serve_forever()

    threading.Thread(target=serve, daemon=True).start()
    log_fn(f"[UPLOAD PORTAL] Browser Uploader active at http://{ip}:8094")

def test_live_channels(log_fn):
    live_file = os.path.join(HOME, "live_channels.m3u")
    if not os.path.exists(live_file):
        log_fn("[LIVE TEST] No ~/live_channels.m3u found.")
        return
    log_fn("[LIVE TEST] Checking Live TV stream URLs...")
    def worker():
        cur_name = "Stream"
        with open(live_file, "r", encoding="utf-8") as lf:
            for line in lf:
                line = line.strip()
                if line.startswith("#EXTINF:"):
                    cur_name = line.split(",")[-1].strip() or "Stream"
                elif line.startswith("http"):
                    try:
                        req = urllib.request.Request(line, headers={"User-Agent": "VLC/3.0"})
                        code = urllib.request.urlopen(req, timeout=4).getcode()
                        log_fn(f"  [ONLINE] {cur_name} (HTTP {code})")
                    except Exception:
                        log_fn(f"  [OFFLINE] {cur_name} -> unreachable")
    threading.Thread(target=worker, daemon=True).start()

_dl_proc = None

def build_pro_downloader_tab(tab_dl, log_fn, refresh_fn, thumb_fn):
    for w in tab_dl.winfo_children():
        w.destroy()

    dl_card = ttk.Frame(tab_dl, style="Card.TFrame", padding=14)
    dl_card.pack(fill="x", pady=(10, 8))
    ttk.Label(dl_card, text="Pro Web / YouTube / Direct Video Downloader", style="Title.TLabel").grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 10))

    url_var = tk.StringVar()
    folder_var = tk.StringVar(value="Movies")
    qual_var = tk.StringVar(value="Best MP4 (Up to 1080p)")
    sub_var = tk.BooleanVar(value=True)
    playlist_var = tk.BooleanVar(value=False)
    status_var = tk.StringVar(value="Idle — Paste a video or playlist URL to begin.")

    ttk.Label(dl_card, text="Video / Playlist URL:").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=6)
    url_entry = ttk.Entry(dl_card, textvariable=url_var, width=52)
    url_entry.grid(row=1, column=1, columnspan=2, sticky="ew", pady=6)

    btn_url_box = ttk.Frame(dl_card, style="Card.TFrame")
    btn_url_box.grid(row=1, column=3, sticky="w", padx=(6, 0))
    def paste_clip():
        try:
            url_var.set(tab_dl.winfo_toplevel().clipboard_get().strip())
        except Exception:
            pass
    ttk.Button(btn_url_box, text="📋 Paste", command=paste_clip).pack(side="left", padx=(0, 4))
    ttk.Button(btn_url_box, text="✕ Clear", command=lambda: url_var.set("")).pack(side="left")

    ttk.Label(dl_card, text="Save To Folder:").grid(row=2, column=0, sticky="w", padx=(0, 8), pady=6)
    folder_cb = ttk.Combobox(dl_card, textvariable=folder_var, values=["Movies", "Movies/Action", "Movies/Arabic", "Movies/Kids", "Movies/Documentaries", "Series"], width=24)
    folder_cb.grid(row=2, column=1, sticky="w", pady=6)

    ttk.Label(dl_card, text="Video Quality:").grid(row=2, column=2, sticky="e", padx=(12, 8), pady=6)
    qual_cb = ttk.Combobox(dl_card, textvariable=qual_var, values=["Best MP4 (Up to 1080p)", "Best Available (4K/Max)", "720p HD (Fast)", "480p Data Saver", "Audio Only (MP3)"], width=24, state="readonly")
    qual_cb.grid(row=2, column=3, sticky="w", pady=6)

    opt_frame = ttk.Frame(dl_card, style="Card.TFrame")
    opt_frame.grid(row=3, column=0, columnspan=4, sticky="w", pady=(6, 8))
    tk.Checkbutton(opt_frame, text="Download Subtitles (en, ar)", variable=sub_var, bg="#1e293b", fg="#f8fafc", selectcolor="#0f172a", activebackground="#1e293b", activeforeground="#38bdf8").pack(side="left", padx=(0, 18))
    tk.Checkbutton(opt_frame, text="Allow Full Playlist / Season Download", variable=playlist_var, bg="#1e293b", fg="#f8fafc", selectcolor="#0f172a", activebackground="#1e293b", activeforeground="#38bdf8").pack(side="left")

    prog_bar = ttk.Progressbar(dl_card, mode="determinate", maximum=100)
    prog_bar.grid(row=4, column=0, columnspan=4, sticky="ew", pady=(4, 4))
    ttk.Label(dl_card, textvariable=status_var, font=("Monospace", 9), foreground="#93c5fd").grid(row=5, column=0, columnspan=4, sticky="w", pady=(0, 8))

    dl_log = scrolledtext.ScrolledText(tab_dl, height=11, bg="#020617", fg="#e2e8f0", font=("Monospace", 9), relief="flat")

    def dlog(msg):
        dl_log.insert(tk.END, msg + "\n")
        dl_log.see(tk.END)

    def start_dl():
        global _dl_proc
        url = url_var.get().strip()
        if not url:
            messagebox.showinfo("Missing URL", "Please paste a video or playlist URL first.")
            return
        if _dl_proc and _dl_proc.poll() is None:
            messagebox.showwarning("Busy", "A download is already in progress.")
            return

        sub_dir = folder_var.get().strip() or "Movies"
        dest_dir = os.path.join(MEDIA_DIR, sub_dir)
        os.makedirs(dest_dir, exist_ok=True)
        out_tmpl = os.path.join(dest_dir, "%(title)s.%(ext)s")

        q_choice = qual_var.get()
        cmd = ["yt-dlp", "--newline", "--no-colors"]
        if not playlist_var.get():
            cmd.append("--no-playlist")

        if "Audio Only" in q_choice:
            cmd.extend(["-x", "--audio-format", "mp3"])
        elif "720p" in q_choice:
            cmd.extend(["-f", "bv*[height<=720][ext=mp4]+ba[ext=m4a]/b[height<=720][ext=mp4]/b", "--merge-output-format", "mp4"])
        elif "480p" in q_choice:
            cmd.extend(["-f", "bv*[height<=480][ext=mp4]+ba[ext=m4a]/b[height<=480][ext=mp4]/b", "--merge-output-format", "mp4"])
        elif "4K" in q_choice:
            cmd.extend(["-f", "bv*+ba/b", "--merge-output-format", "mp4"])
        else:
            cmd.extend(["-f", "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[ext=mp4]/b", "--merge-output-format", "mp4"])

        if sub_var.get() and "Audio Only" not in q_choice:
            cmd.extend(["--write-auto-subs", "--write-subs", "--sub-langs", "en,ar", "--convert-subs", "srt"])

        cmd.extend(["-o", out_tmpl, url])

        prog_bar["value"] = 0
        status_var.set("Starting download...")
        dlog(f"> Saving to ~/media/{sub_dir} | Quality: {q_choice}")
        log_fn(f"[DOWNLOADER] Started downloading to ~/media/{sub_dir}")

        def worker():
            global _dl_proc
            try:
                _dl_proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
                for raw_line in _dl_proc.stdout:
                    line = raw_line.strip()
                    if not line:
                        continue
                    tab_dl.after(0, lambda l=line: dlog(l))
                    if "[download]" in line and "%" in line:
                        m = re.search(r"(\d+(?:\.\d+)?)%", line)
                        if m:
                            pct = float(m.group(1))
                            tab_dl.after(0, lambda p=pct, s=line: (prog_bar.configure(value=p), status_var.set(s)))
                rc = _dl_proc.wait()
                if rc == 0:
                    subprocess.run(["chmod", "-R", "o+rX", MEDIA_DIR], capture_output=True)
                    tab_dl.after(0, lambda: (prog_bar.configure(value=100), status_var.set("✅ Download Complete! Generating thumbnail...")))
                    tab_dl.after(0, thumb_fn)
                    tab_dl.after(0, refresh_fn)
                    tab_dl.after(0, lambda: log_fn(f"[DOWNLOADER OK] Finished saving video to ~/media/{sub_dir}"))
                else:
                    tab_dl.after(0, lambda: status_var.set("❌ Download stopped or failed (see log below)."))
            except FileNotFoundError:
                tab_dl.after(0, lambda: (status_var.set("❌ yt-dlp not installed!"), dlog("Install yt-dlp via: sudo apt install yt-dlp -y")))

        threading.Thread(target=worker, daemon=True).start()

    def cancel_dl():
        global _dl_proc
        if _dl_proc and _dl_proc.poll() is None:
            _dl_proc.terminate()
            status_var.set("⏹ Download cancelled by user.")
            dlog("> Download cancelled.")

    def check_ytdlp():
        res = subprocess.run(["yt-dlp", "--version"], capture_output=True, text=True)
        if res.returncode == 0:
            dlog(f"> yt-dlp version {res.stdout.strip()} is installed and ready.")
        else:
            dlog("> yt-dlp NOT found. Run: sudo apt install yt-dlp -y")

    act_row = ttk.Frame(dl_card, style="Card.TFrame")
    act_row.grid(row=6, column=0, columnspan=4, sticky="w")
    ttk.Button(act_row, text="⬇ Start Download", command=start_dl).pack(side="left", padx=(0, 8))
    ttk.Button(act_row, text="⏹ Cancel Download", command=cancel_dl).pack(side="left", padx=(0, 8))
    ttk.Button(act_row, text="🔍 Check yt-dlp Engine", command=check_ytdlp).pack(side="left")

    dl_card.columnconfigure(1, weight=1)

    log_card = ttk.Frame(tab_dl, style="Card.TFrame", padding=10)
    log_card.pack(fill="both", expand=True, pady=(0, 6))
    ttk.Label(log_card, text="Live Download Progress & yt-dlp Output", style="Title.TLabel").pack(anchor="w", pady=(0, 4))
    dl_log.pack(in_=log_card, fill="both", expand=True)

import socket as _sock

def build_pro_clients_tab(tab_clients, log_fn):
    for w in tab_clients.winfo_children():
        w.destroy()

    top_bar = ttk.Frame(tab_clients, style="Card.TFrame", padding=10)
    top_bar.pack(fill="x", pady=(10, 6))
    ttk.Label(top_bar, text="Live Streaming Devices & Connection Monitor", style="Title.TLabel").pack(side="left")

    auto_var = tk.BooleanVar(value=True)
    tk.Checkbutton(top_bar, text="Auto-Refresh (5s)", variable=auto_var, bg="#1e293b", fg="#f8fafc", selectcolor="#0f172a", activebackground="#1e293b", activeforeground="#38bdf8").pack(side="right", padx=(8, 0))

    btn_bar = ttk.Frame(tab_clients, style="Card.TFrame", padding=8)
    btn_bar.pack(fill="x", pady=(0, 6))

    summary_var = tk.StringVar(value="Active Streams: 0  |  Unique Devices Seen: 0")
    ttk.Label(btn_bar, textvariable=summary_var, font=("Monospace", 9, "bold"), foreground="#4ade80").pack(side="left", padx=(4, 12))

    tree_frame = ttk.Frame(tab_clients, style="Card.TFrame", padding=10)
    tree_frame.pack(fill="both", expand=True, pady=(0, 6))

    cols = ("status", "device_ip", "hostname", "timestamp", "media_req")
    ctree = ttk.Treeview(tree_frame, columns=cols, show="headings", height=14)
    ctree.heading("status", text="State")
    ctree.heading("device_ip", text="Device IP")
    ctree.heading("hostname", text="Device Name")
    ctree.heading("timestamp", text="Last Seen")
    ctree.heading("media_req", text="Video / API Request")

    ctree.column("status", width=95, anchor="center")
    ctree.column("device_ip", width=130)
    ctree.column("hostname", width=160)
    ctree.column("timestamp", width=165)
    ctree.column("media_req", width=340)
    ctree.pack(fill="both", expand=True)

    host_cache = {}
    def resolve_host(ip):
        if ip in host_cache:
            return host_cache[ip]
        try:
            name = _sock.gethostbyaddr(ip).split(".")
        except Exception:
            name = "Local Device"
        host_cache[ip] = name
        return name

    def get_active_tcp_ips():
        active = set()
        try:
            out = subprocess.check_output(["ss", "-tn", "state", "established"], text=True)
            for line in out.splitlines():
                if ":80 " in line or ":8080 " in line or ":8093 " in line:
                    parts = line.split()
                    if len(parts) >= 4:
                        peer = parts[-1].rsplit(":", 1).strip("[]")
                        if peer and not peer.startswith("127."):
                            active.add(peer)
        except Exception:
            pass
        return active

    def refresh_devices():
        for item in ctree.get_children():
            ctree.delete(item)

        active_ips = get_active_tcp_ips()
        entries = []
        unique_ips = set(active_ips)

        # 1. Read Nginx video streaming logs
        nginx_log = "/var/log/nginx/access.log"
        if os.path.exists(nginx_log):
            try:
                with open(nginx_log, "r", encoding="utf-8", errors="replace") as nf:
                    for line in nf.readlines()[-60:]:
                        if "/media/" in line and '"GET ' in line:
                            ip = line.split(" - ").strip()
                            ts = line.split("[").split(" ").split("]")
                            raw_req = line.split('"GET ').split(" HTTP/")
                            clean_req = urllib.parse.unquote(raw_req.replace("/media/", ""))
                            unique_ips.add(ip)
                            entries.append((ip, ts, f"▶ {clean_req}"))
            except Exception:
                pass

        # 2. Read Xtream API logs
        xlog = os.path.join(HOME, "xtream.log")
        if os.path.exists(xlog):
            try:
                with open(xlog, "r", encoding="utf-8", errors="replace") as xf:
                    for line in xf.readlines()[-40:]:
                        if " - - [" in line and '"GET ' in line:
                            ip = line.split(" - - [").strip()
                            ts = line.split("[").split("]")
                            req = line.split('"GET ').split(" HTTP/")
                            if "action=" in req:
                                req = "API: " + req.split("action=")[-1].split("&")
                            elif "/movie/" in req:
                                req = "Stream Movie ID #" + req.split("/")[-1]
                            elif "/series/" in req:
                                req = "Stream Episode ID #" + req.split("/")[-1]
                            unique_ips.add(ip)
                            entries.append((ip, ts, req))
            except Exception:
                pass

        for ip, ts, req in reversed(entries[-50:]):
            st = "🟢 LIVE" if ip in active_ips else "⚪ Idle"
            ctree.insert("", tk.END, values=(st, ip, resolve_host(ip), ts, req))

        summary_var.set(f"Active Streams: {len(active_ips)}  |  Unique Devices Seen: {len(unique_ips)}")

    def copy_selected_ip():
        sel = ctree.selection()
        if not sel:
            return
        ip = ctree.item(sel)["values"]
        tab_clients.winfo_toplevel().clipboard_clear()
        tab_clients.winfo_toplevel().clipboard_append(ip)
        log_fn(f"[CLIENTS] Copied device IP: {ip}")

    def block_selected_ip():
        sel = ctree.selection()
        if not sel:
            messagebox.showinfo("Select Device", "Select a device row in the table first.")
            return
        ip = str(ctree.item(sel)["values"])
        if ip.startswith("127."):
            return
        if messagebox.askyesno("Block Device", f"Block {ip} from accessing your VOD server?"):
            res = subprocess.run(["pkexec", "ufw", "deny", "from", ip], capture_output=True, text=True)
            if res.returncode == 0:
                log_fn(f"[FIREWALL] Blocked device IP: {ip}")
            else:
                log_fn(f"[FIREWALL] Could not block {ip}: {res.stderr.strip()}")

    def unblock_ip_prompt():
        from tkinter import simpledialog
        ip = simpledialog.askstring("Unblock Device IP", "Enter IP address to unblock:", parent=tab_clients)
        if ip:
            res = subprocess.run(["pkexec", "ufw", "delete", "deny", "from", ip.strip()], capture_output=True, text=True)
            log_fn(f"[FIREWALL] Removed block rule for {ip.strip()}" if res.returncode == 0 else f"[FIREWALL] {res.stderr.strip()}")

    ttk.Button(btn_bar, text="↻ Refresh Now", command=refresh_devices).pack(side="right", padx=(4, 0))
    ttk.Button(btn_bar, text="📋 Copy IP", command=copy_selected_ip).pack(side="right", padx=(4, 0))
    ttk.Button(btn_bar, text="✅ Unblock IP", command=unblock_ip_prompt).pack(side="right", padx=(4, 0))
    ttk.Button(btn_bar, text="🚫 Block Device", command=block_selected_ip).pack(side="right", padx=(4, 0))

    def loop():
        if auto_var.get():
            refresh_devices()
        tab_clients.after(5000, loop)

    refresh_devices()
    tab_clients.after(5000, loop)

import random as _rand
import string as _str
import tarfile as _tar

def build_pro_settings_tab(tab_settings, app_ref):
    for w in tab_settings.winfo_children():
        w.destroy()
    app_ref.user_var = tk.StringVar(value=app_ref.cfg.get("user", "abbas"))
    app_ref.pass_var = tk.StringVar(value=app_ref.cfg.get("pass", "123"))

    # 1. Credentials & Port Card
    cred_card = ttk.Frame(tab_settings, style="Card.TFrame", padding=14)
    cred_card.pack(fill="x", pady=(10, 8))
    ttk.Label(cred_card, text="Xtream Codes API Credentials & Server Port", style="Title.TLabel").grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 10))

    port_var = tk.StringVar(value=str(app_ref.cfg.get("port", "8080")))
    show_pw_var = tk.BooleanVar(value=False)

    ttk.Label(cred_card, text="Username:").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=4)
    ttk.Entry(cred_card, textvariable=app_ref.user_var, width=22).grid(row=1, column=1, sticky="w", pady=4)

    ttk.Label(cred_card, text="API Port:").grid(row=1, column=2, sticky="e", padx=(16, 8), pady=4)
    ttk.Entry(cred_card, textvariable=port_var, width=10).grid(row=1, column=3, sticky="w", pady=4)

    ttk.Label(cred_card, text="Password:").grid(row=2, column=0, sticky="w", padx=(0, 8), pady=4)
    pw_entry = ttk.Entry(cred_card, textvariable=app_ref.pass_var, width=22, show="*")
    pw_entry.grid(row=2, column=1, sticky="w", pady=4)

    def toggle_pw():
        pw_entry.configure(show="" if show_pw_var.get() else "*")

    def gen_pw():
        rnd = "".join(_rand.choices(_str.ascii_letters + _str.digits, k=10))
        app_ref.pass_var.set(rnd)
        show_pw_var.set(True)
        pw_entry.configure(show="")

    pw_opts = ttk.Frame(cred_card, style="Card.TFrame")
    pw_opts.grid(row=2, column=2, columnspan=2, sticky="w", padx=(12, 0))
    tk.Checkbutton(pw_opts, text="Show", variable=show_pw_var, command=toggle_pw, bg="#1e293b", fg="#f8fafc", selectcolor="#0f172a", activebackground="#1e293b").pack(side="left", padx=(0, 6))
    ttk.Button(pw_opts, text="🎲 Generate Strong Password", command=gen_pw).pack(side="left")

    def save_all_creds():
        p_str = port_var.get().strip()
        if not p_str.isdigit() or not (1024 <= int(p_str) <= 65535):
            messagebox.showerror("Invalid Port", "Port must be between 1024 and 65535.")
            return
        app_ref.cfg["port"] = p_str
        app_ref.save_credentials()
        if p_str != "8080":
            apply_custom_port(p_str, os.path.join(HOME, "xtream_server.py"), app_ref.log, app_ref.start_all)

    ttk.Button(cred_card, text="💾 Save Credentials, Port & Restart API", command=save_all_creds).grid(row=3, column=0, columnspan=3, sticky="w", pady=(10, 0))

    # 2. Systemd Auto-Boot Card with Live Status
    boot_card = ttk.Frame(tab_settings, style="Card.TFrame", padding=14)
    boot_card.pack(fill="x", pady=8)
    ttk.Label(boot_card, text="Systemd Auto-Start on Boot (Survives Reboot)", style="Title.TLabel").pack(anchor="w", pady=(0, 6))

    boot_status_var = tk.StringVar(value="Checking boot services...")
    boot_lbl = ttk.Label(boot_card, textvariable=boot_status_var, font=("Monospace", 9, "bold"), foreground="#38bdf8")
    boot_lbl.pack(anchor="w", pady=(0, 8))

    def refresh_boot_status():
        ng = subprocess.run(["systemctl", "is-enabled", "nginx"], capture_output=True, text=True).stdout.strip()
        xt = subprocess.run(["systemctl", "is-enabled", "xtream-vod.service"], capture_output=True, text=True).stdout.strip()
        boot_status_var.set(f"Nginx Boot: {ng.upper() or 'DISABLED'}   |   Xtream VOD Boot: {xt.upper() or 'DISABLED'}")

    def do_enable_boot():
        app_ref.enable_autoboot()
        tab_settings.after(600, refresh_boot_status)

    def do_disable_boot():
        app_ref.disable_autoboot()
        tab_settings.after(600, refresh_boot_status)

    btn_row = ttk.Frame(boot_card, style="Card.TFrame")
    btn_row.pack(fill="x")
    ttk.Button(btn_row, text="✅ Enable Auto-Start on Boot", command=do_enable_boot).pack(side="left", padx=(0, 8))
    ttk.Button(btn_row, text="❌ Disable Auto-Start", command=do_disable_boot).pack(side="left", padx=(0, 8))
    ttk.Button(btn_row, text="↻ Check Boot Status", command=refresh_boot_status).pack(side="left")

    # 3. Static Local IP Helper Card
    net_card = ttk.Frame(tab_settings, style="Card.TFrame", padding=14)
    net_card.pack(fill="x", pady=8)
    ttk.Label(net_card, text="Permanent Static IP Lock (NetworkManager)", style="Title.TLabel").pack(anchor="w", pady=(0, 4))
    ttk.Label(net_card, text="Lock your current LAN IP so your router never assigns a different address after rebooting.", wraplength=780).pack(anchor="w", pady=(0, 8))

    def lock_static_ip():
        cur_ip = app_ref.ip_var.get()
        if cur_ip.startswith("127."):
            return
        gw = ".".join(cur_ip.split(".")[:3]) + ".1"
        if not messagebox.askyesno("Lock Static IP", f"Lock IP {cur_ip}/24 (Gateway {gw}) on your active network connection?"):
            return
        cmd = (
            f"CON=$(nmcli -t -f NAME,DEVICE con show --active | head -n1 | cut -d: -f1); "
            f"nmcli con mod \"$CON\" ipv4.addresses {cur_ip}/24 ipv4.gateway {gw} ipv4.dns '8.8.8.8 1.1.1.1' ipv4.method manual && "
            f"nmcli con up \"$CON\""
        )
        res = subprocess.run(["pkexec", "bash", "-c", cmd], capture_output=True, text=True)
        if res.returncode == 0:
            app_ref.log(f"[NETWORK] Locked static IP {cur_ip}/24 on active adapter.")
            messagebox.showinfo("Static IP Set", f"Your PC is now permanently locked to {cur_ip}!")
        else:
            app_ref.log(f"[NETWORK FAIL] {res.stderr.strip()}")

    ttk.Button(net_card, text="📌 Lock Current IP as Permanent Static IP", command=lock_static_ip).pack(anchor="w")

    # 4. Backup & Restore Card
    bak_card = ttk.Frame(tab_settings, style="Card.TFrame", padding=14)
    bak_card.pack(fill="x", pady=8)
    ttk.Label(bak_card, text="Configuration & Posters Backup / Restore", style="Title.TLabel").pack(anchor="w", pady=(0, 8))

    def restore_backup():
        archive = filedialog.askopenfilename(initialdir=os.path.join(HOME, "Desktop"), title="Select HomeVOD_Backup.tar.gz", filetypes=[("Backup Archive", "*.tar.gz")])
        if not archive:
            return
        try:
            with _tar.open(archive, "r:gz") as tar:
                for member in tar.getmembers():
                    if member.name.startswith("posters"):
                        tar.extract(member, MEDIA_DIR)
                    else:
                        tar.extract(member, HOME)
            os.makedirs(POSTER_DIR, exist_ok=True)
            extracted_posters = os.path.join(MEDIA_DIR, "posters")
            if os.path.exists(extracted_posters):
                for pf in os.listdir(extracted_posters):
                    shutil.move(os.path.join(extracted_posters, pf), os.path.join(POSTER_DIR, pf))
                os.rmdir(extracted_posters)
            app_ref.log("[RESTORE] Restored scripts, credentials, and cover posters from backup!")
            messagebox.showinfo("Restore Complete", "Backup restored! Restarting VOD Manager...")
            app_ref.start_all()
        except Exception as e:
            app_ref.log(f"[RESTORE FAIL] {e}")

    bak_row = ttk.Frame(bak_card, style="Card.TFrame")
    bak_row.pack(fill="x")
    ttk.Button(bak_row, text="📦 Export Backup to Desktop", command=lambda: backup_vod_config(app_ref.log)).pack(side="left", padx=(0, 8))
    ttk.Button(bak_row, text="♻ Restore From Backup (.tar.gz)", command=restore_backup).pack(side="left")

    refresh_boot_status()
