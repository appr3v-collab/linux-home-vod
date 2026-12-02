import time
import datetime, subprocess, http.server, socketserver, urllib.parse, json, os, hashlib

PORT = 8080
SERVER_IP = "192.168.3.38"
USERNAME = "abbas"
PASSWORD = "R33m2847"
MEDIA_DIR = os.path.expanduser("~/media")
POSTER_DIR = os.path.join(MEDIA_DIR, ".posters")
VALID_EXTS = (".mp4", ".mkv", ".avi", ".mov", ".ts", ".webm")

def get_poster_url(rel_path, host_ip=SERVER_IP):
    base_jpg = os.path.splitext(os.path.basename(rel_path))[0] + ".jpg"
    if os.path.exists(os.path.join(POSTER_DIR, base_jpg)):
        return f"http://{host_ip}/media/.posters/{urllib.parse.quote(base_jpg)}"
    h = hashlib.md5(rel_path.encode("utf-8")).hexdigest() + ".jpg"
    if os.path.exists(os.path.join(POSTER_DIR, h)):
        return f"http://{host_ip}/media/.posters/{h}"
    return ""

def scan_library(host_ip=SERVER_IP, allowed_str=""):
    allow_list = [x.strip().lower() for x in allowed_str.split(",") if x.strip()]
    movies, vod_cats, series_map, ep_map = [], {"Linux Movies": "1"}, {}, {}
    m_idx, c_idx, s_idx, e_idx = 1, 10, 1, 1
    for root, dirs, files in sorted(os.walk(MEDIA_DIR)):
        if ".posters" in root:
            continue
        for file in sorted(files):
            if not file.lower().endswith(VALID_EXTS):
                continue
            full_path = os.path.join(root, file)
            rel_path = os.path.relpath(full_path, MEDIA_DIR)
            if allow_list and not any(a in rel_path.lower() for a in allow_list):
                continue
            parts = rel_path.split(os.sep)
            ext = os.path.splitext(file)[1].lstrip(".")
            title = os.path.splitext(file)[0]
            encoded = urllib.parse.quote(rel_path)
            direct_url = f"http://{host_ip}/media/{encoded}"
            poster_url = get_poster_url(rel_path, host_ip)

            if len(parts) >= 2 and parts[0].lower() == "series":
                show_name = parts[1]
                if show_name not in series_map:
                    sid = s_idx
                    s_idx += 1
                    series_map[show_name] = {
                        "num": sid, "name": show_name, "series_id": sid,
                        "cover": poster_url, "plot": "Home TV Series", "cast": "",
                        "director": "", "genre": "Series", "releaseDate": "2026-01-01",
                        "rating": "5", "rating_5based": 5, "category_id": "2"
                    }
                    ep_map[sid] = {}
                elif not series_map[show_name]["cover"] and poster_url:
                    series_map[show_name]["cover"] = poster_url
                sid = series_map[show_name]["series_id"]
                season_num = "1"
                if len(parts) >= 4 and "season" in parts[2].lower():
                    digits = "".join(c for c in parts[2] if c.isdigit())
                    season_num = digits or "1"
                ep_map[sid].setdefault(season_num, []).append({
                    "id": str(e_idx), "episode_num": len(ep_map[sid][season_num]) + 1,
                    "title": title, "container_extension": ext,
                    "info": {"plot": title, "movie_image": poster_url}, "season": int(season_num),
                    "direct_source": direct_url
                })
                e_idx += 1
            else:
                cat_name = "Linux Movies"
                if len(parts) >= 3 and parts[0].lower() == "movies":
                    cat_name = parts[1]
                elif len(parts) >= 2 and parts[0].lower() != "movies":
                    cat_name = parts[0]
                if cat_name not in vod_cats:
                    vod_cats[cat_name] = str(c_idx)
                    c_idx += 1
                movies.append({
                    "num": m_idx, "name": title, "stream_type": "movie",
                    "stream_id": m_idx, "stream_icon": poster_url, "rating": "5",
                    "rating_5based": 5, "added": "1700000000",
                    "category_id": vod_cats[cat_name], "category_name": cat_name,
                    "container_extension": ext, "custom_sid": "", "direct_source": direct_url
                })
                m_idx += 1
    cat_list = [{"category_id": cid, "category_name": cname, "parent_id": 0} for cname, cid in vod_cats.items()]
    return movies, cat_list, list(series_map.values()), ep_map

def load_live_streams():
    live_file = os.path.expanduser("~/live_channels.m3u")
    streams, l_idx, cur_name = [], 1, "Live Channel"
    if os.path.exists(live_file):
        with open(live_file, "r", encoding="utf-8", errors="replace") as lf:
            for line in lf:
                line = line.strip()
                if line.startswith("#EXTINF:"):
                    cur_name = line.split(",")[-1].strip() or f"Channel {l_idx}"
                elif line.startswith("http"):
                    streams.append({"num": l_idx, "name": cur_name, "stream_type": "live", "stream_id": l_idx, "stream_icon": "", "epg_channel_id": "", "added": "1700000000", "category_id": "99", "custom_sid": "", "tv_archive": 0, "direct_source": line, "tv_archive_duration": 0})
                    l_idx += 1
    return streams

def get_user_record(u_in, p_in):
    if u_in == USERNAME and p_in == PASSWORD:
        return {"user": USERNAME, "pass": PASSWORD, "allowed": "", "max_conn": 0}
    uf = os.path.expanduser("~/.vod_iptv_users.json")
    if os.path.exists(uf):
        try:
            today_s = datetime.date.today().isoformat()
            for acc in json.load(open(uf, "r", encoding="utf-8")):
                if acc.get("user") == u_in and acc.get("pass") == p_in:
                    exp_s = acc.get("expires", "").strip()
                    if exp_s and exp_s < today_s:
                        return None
                    return acc
        except Exception:
            pass
    return None

class XtreamHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_POST(self):
        clen = int(self.headers.get("Content-Length", "0"))
        if clen > 0:
            body_q = self.rfile.read(clen).decode("utf-8", errors="replace")
            sep = "&" if "?" in self.path else "?"
            self.path = f"{self.path}{sep}{body_q}"
        self.do_GET()

    def do_GET(self):
        host_ip = self.headers.get("Host", SERVER_IP).split(":", 1)[0]
        parsed = urllib.parse.urlparse(self.path)
        try:
            _qs_u = urllib.parse.parse_qs(parsed.query).get("username", [""])[0]
            if not _qs_u:
                _parts_u = [x for x in parsed.path.split("/") if x]
                if len(_parts_u) >= 3 and _parts_u[0] in ("live", "movie", "series"):
                    _qs_u = _parts_u[1]
            if _qs_u:
                _ipu_f = os.path.expanduser("~/.vod_ip_users.json")
                _ipu_d = json.load(open(_ipu_f, "r", encoding="utf-8")) if os.path.exists(_ipu_f) else {}
                _real_ip = (self.headers.get("X-Forwarded-For", "").split(",")[0].strip() or self.headers.get("X-Real-IP", "").strip() or self.client_address[0])
                if _real_ip == "127.0.0.1":
                    _real_ip = SERVER_IP
                _ipu_d[_real_ip] = _qs_u
                _ipu_d[self.client_address[0]] = _qs_u
                json.dump(_ipu_d, open(_ipu_f, "w", encoding="utf-8"), indent=2)
        except Exception:
            pass
        params = urllib.parse.parse_qs(parsed.query)
        action = params.get("action", [""])[0]
        u_req_q = params.get("username", [USERNAME])[0]
        p_req_q = params.get("password", [PASSWORD])[0]
        u_rec = get_user_record(u_req_q, p_req_q) or {}
        movies, cat_list, series_list, ep_map = scan_library(host_ip, u_rec.get("allowed", ""))
        live_streams = load_live_streams()

        if parsed.path.startswith("/live/"):
            lid = int(os.path.splitext(parsed.path.strip("/").split("/")[-1])[0])
            for ch in live_streams:
                if ch["stream_id"] == lid:
                    self.send_response(200)
                    self.send_header("Content-Type", "video/mp2t")
                    self.send_header("Cache-Control", "no-cache")
                    self.end_headers()
                    proc = subprocess.Popen(
                        ["ffmpeg", "-loglevel", "error", "-i", ch["direct_source"], "-c", "copy", "-f", "mpegts", "pipe:1"],
                        stdout=subprocess.PIPE
                    )
                    try:
                        while True:
                            chunk = proc.stdout.read(65536)
                            if not chunk:
                                break
                            self.wfile.write(chunk)
                    except Exception:
                        pass
                    finally:
                        proc.kill()
                    return
            self.send_error(404)
            return

        if parsed.path.startswith("/movie/"):
            stream_id = int(os.path.splitext(parsed.path.strip("/").split("/")[-1])[0])
            for m in movies:
                if m["stream_id"] == stream_id:
                    self.send_response(302)
                    self.send_header("Location", m["direct_source"])
                    self.end_headers()
                    return
            self.send_error(404)
            return

        if parsed.path.startswith("/series/"):
            ep_id = os.path.splitext(parsed.path.strip("/").split("/")[-1])[0]
            for seasons in ep_map.values():
                for eps in seasons.values():
                    for ep in eps:
                        if ep["id"] == ep_id:
                            self.send_response(302)
                            self.send_header("Location", ep["direct_source"])
                            self.end_headers()
                            return
            self.send_error(404)
            return

        if parsed.path.endswith("/get.php"):
            self.send_response(200)
            self.send_header("Content-Type", "audio/x-mpegurl; charset=utf-8")
            self.end_headers()
            lines = ["#EXTM3U"]
            for ch in live_streams:
                lines.append(f'#EXTINF:-1 tvg-name="{ch["name"]}" group-title="Custom Live TV",{ch["name"]}')
                lines.append(ch["direct_source"])
            for m in movies:
                lines.append(f'#EXTINF:-1 tvg-name="{m["name"]}" tvg-logo="{m["stream_icon"]}" group-title="{m["category_name"]}",{m["name"]}')
                lines.append(f'http://{host_ip}:{PORT}/movie/{USERNAME}/{PASSWORD}/{m["stream_id"]}.{m["container_extension"]}')
            self.wfile.write(("\n".join(lines) + "\n").encode("utf-8"))
            return

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()

        if action == "get_vod_categories":
            resp = cat_list
        elif action == "get_vod_streams":
            cid = params.get("category_id", [None])[0]
            resp = [m for m in movies if m["category_id"] == cid] if cid else movies
        elif action == "get_vod_info":
            vod_id = int(params.get("vod_id", ["1"])[0])
            movie = next((m for m in movies if m["stream_id"] == vod_id), {})
            resp = {"info": {"name": movie.get("name", "Movie"), "movie_image": movie.get("stream_icon", ""), "plot": "Home VOD", "rating": "5"}, "movie_data": movie}
        elif action == "get_series_categories":
            resp = [{"category_id": "2", "category_name": "Linux TV Series", "parent_id": 0}]
        elif action == "get_series":
            resp = series_list
        elif action == "get_series_info":
            sid = int(params.get("series_id", ["1"])[0])
            info = next((s for s in series_list if s["series_id"] == sid), {})
            resp = {"seasons": [], "info": info, "episodes": ep_map.get(sid, {})}
        elif action == "get_live_categories":
            resp = [{"category_id": "99", "category_name": "Custom Live TV", "parent_id": 0}]
        elif action == "get_live_streams":
            resp = live_streams
        else:
            _max_c_s = "99" if int(u_rec.get("max_conn", 2)) == 0 else str(u_rec.get("max_conn", 2))
            resp = {
                "user_info": {"username": u_req_q, "password": p_req_q, "auth": 1 if u_rec else 0, "status": "Active" if u_rec else "Disabled",
                              "exp_date": "1999999999", "is_trial": "0", "active_cons": "0", "max_connections": _max_c_s},
                "server_info": {"url": host_ip, "port": str(PORT), "https_port": "443", "server_protocol": "http",
                                "rtmp_port": "1935", "timezone": "UTC", "timestamp_now": 1700000000}
            }
        self.wfile.write(json.dumps(resp).encode("utf-8"))

socketserver.ThreadingTCPServer.allow_reuse_address = True
with socketserver.ThreadingTCPServer(("", PORT), XtreamHandler) as httpd:
    httpd.serve_forever()
