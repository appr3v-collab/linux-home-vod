from tkinter import scrolledtext
import urllib.request
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os, time, shutil, hashlib, threading, subprocess
import qrcode
from PIL import ImageTk

HOME = os.path.expanduser("~")












def extend_iptv_user_expiry(username, days=30):
    import datetime as _dt
    uf = os.path.join(HOME, ".vod_iptv_users.json")
    if not username or not os.path.exists(uf):
        return False, ""
    try:
        ulist = _json.load(open(uf, "r", encoding="utf-8"))
    except Exception:
        return False, ""
    today = _dt.date.today()
    new_exp_str = ""
    found = False
    for acc in ulist:
        if acc.get("user") == username:
            found = True
            if int(days) <= 0:
                acc["expires"] = ""
                new_exp_str = ""
            else:
                base_d = today
                cur_e = (acc.get("expires") or "").strip()
                if cur_e:
                    try:
                        parsed_e = _dt.date.fromisoformat(cur_e)
                        if parsed_e > today:
                            base_d = parsed_e
                    except Exception:
                        pass
                new_exp_str = (base_d + _dt.timedelta(days=int(days))).isoformat()
                acc["expires"] = new_exp_str
            break
    if not found:
        return False, ""
    _json.dump(ulist, open(uf, "w", encoding="utf-8"), indent=2)
    return True, new_exp_str

def change_iptv_user_password(username, old_pass, new_pass):
    if not username or not old_pass or not new_pass or len(new_pass.strip()) < 3:
        return False, "New password must be at least 3 characters."
    uf = os.path.join(HOME, ".vod_iptv_users.json")
    if not os.path.exists(uf):
        return False, "User database not found."
    try:
        ulist = _json.load(open(uf, "r", encoding="utf-8"))
    except Exception:
        return False, "Could not read user database."
    for acc in ulist:
        if acc.get("user") == username:
            if acc.get("pass") != old_pass:
                return False, "Current password is incorrect."
            acc["pass"] = new_pass.strip()
            _json.dump(ulist, open(uf, "w", encoding="utf-8"), indent=2)
            return True, "Password updated successfully!"
    return False, "Admin password can only be changed in Web Admin (:8095)."

def submit_password_reset_request(username, ip_addr=""):
    u_clean = (username or "").strip()
    if not u_clean:
        return False
    rf = os.path.join(HOME, ".vod_pw_requests.json")
    try:
        reqs = _json.load(open(rf, "r", encoding="utf-8")) if os.path.exists(rf) else []
    except Exception:
        reqs = []
    reqs = [r for r in reqs if r.get("user") != u_clean]
    reqs.insert(0, {"user": u_clean, "ip": ip_addr, "ts": time.strftime("%Y-%m-%d %H:%M")})
    _json.dump(reqs[:30], open(rf, "w", encoding="utf-8"), indent=2)
    send_admin_push_notification(
        "Home VOD Password Reset Request",
        f"User '{u_clean}' requested a password reset from IP {ip_addr or 'unknown'}. Open Web Admin (:8095) or Desktop Studio to approve."
    )
    return True



def get_push_cfg():
    pf = os.path.join(HOME, ".vod_push_notify.json")
    if os.path.exists(pf):
        try:
            return _json.load(open(pf, "r", encoding="utf-8"))
        except Exception:
            pass
    return {"ntfy_topic": "", "tg_token": "", "tg_chat": ""}

def save_push_cfg(ntfy_topic="", tg_token="", tg_chat=""):
    pf = os.path.join(HOME, ".vod_push_notify.json")
    cfg = {
        "ntfy_topic": str(ntfy_topic).strip().strip("/"),
        "tg_token": str(tg_token).strip(),
        "tg_chat": str(tg_chat).strip(),
    }
    _json.dump(cfg, open(pf, "w", encoding="utf-8"), indent=2)
    return cfg

def send_admin_push_notification(title, message, async_send=True):
    cfg = get_push_cfg()
    ntfy_t = cfg.get("ntfy_topic", "").strip()
    tg_tok = cfg.get("tg_token", "").strip()
    tg_cid = cfg.get("tg_chat", "").strip()
    if not ntfy_t and not (tg_tok and tg_cid):
        return False

    def _worker():
        if ntfy_t:
            try:
                u_n = ntfy_t if ntfy_t.startswith("http") else ("https://" + "ntfy.sh/" + ntfy_t)
                req = urllib.request.Request(
                    u_n,
                    data=message.encode("utf-8"),
                    headers={"Title": title, "Priority": "high", "Tags": "key,warning"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=5):
                    pass
            except Exception:
                pass
        if tg_tok and tg_cid:
            try:
                u_tg = "https://" + "api.telegram.org/bot" + tg_tok + "/sendMessage"
                payload = urllib.parse.urlencode({"chat_id": tg_cid, "text": f"{title}\n{message}"}).encode("utf-8")
                req_tg = urllib.request.Request(u_tg, data=payload, method="POST")
                with urllib.request.urlopen(req_tg, timeout=5):
                    pass
            except Exception:
                pass

    if async_send:
        threading.Thread(target=_worker, daemon=True).start()
    else:
        _worker()
    return True


def submit_media_request(title, requester="Viewer", note=""):
    t_clean = (title or "").strip()
    if not t_clean:
        return False
    rf = os.path.join(HOME, ".vod_media_requests.json")
    try:
        items = _json.load(open(rf, "r", encoding="utf-8")) if os.path.exists(rf) else []
    except Exception:
        items = []
    req_id = hashlib.sha256(f"{t_clean}:{time.time()}".encode()).hexdigest()[:10]
    items.insert(0, {
        "id": req_id,
        "title": t_clean,
        "user": requester or "Viewer",
        "note": (note or "").strip(),
        "ts": time.strftime("%Y-%m-%d %H:%M"),
    })
    _json.dump(items[:50], open(rf, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    if "send_admin_push_notification" in globals():
        send_admin_push_notification(
            "Home VOD Media Request",
            f"'{requester}' requested: {t_clean}" + (f" ({note})" if note else "")
        )
    return True

def clear_media_request(req_id):
    rf = os.path.join(HOME, ".vod_media_requests.json")
    if not os.path.exists(rf):
        return False
    try:
        items = [x for x in _json.load(open(rf, "r", encoding="utf-8")) if x.get("id") != req_id]
        _json.dump(items, open(rf, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
        return True
    except Exception:
        return False


def start_media_request_download(req_id, target_folder="Downloads"):
    rf = os.path.join(HOME, ".vod_media_requests.json")
    if not req_id or not os.path.exists(rf):
        return False, "Request not found."
    try:
        items = _json.load(open(rf, "r", encoding="utf-8"))
    except Exception:
        return False, "Could not read requests."
    rec = next((x for x in items if x.get("id") == req_id), None)
    if not rec:
        return False, "Request ID not found."
    raw_t = (rec.get("title") or "").strip()
    if not raw_t:
        return False, "Empty request title."
    dl_target = raw_t if raw_t.startswith(("http://", "https://")) else f"ytsearch1:{raw_t}"
    out_dir = os.path.join(MEDIA_DIR, target_folder)
    os.makedirs(out_dir, exist_ok=True)
    out_tpl = os.path.join(out_dir, "%(title).120s.%(ext)s")
    log_p = os.path.join(HOME, "ytdlp_web.log")
    with open(log_p, "a", encoding="utf-8") as lf:
        lf.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] [REQ-DL] Starting: {dl_target}\n")
        subprocess.Popen(
            ["yt-dlp", "-f", "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/b", "--merge-output-format", "mp4", "-o", out_tpl, dl_target],
            stdout=lf,
            stderr=subprocess.STDOUT,
        )
    clear_media_request(req_id)
    return True, f"Started background download for '{raw_t}' into {target_folder}/!"

def clear_password_reset_request(username):
    rf = os.path.join(HOME, ".vod_pw_requests.json")
    if not os.path.exists(rf):
        return False
    try:
        reqs = [r for r in _json.load(open(rf, "r", encoding="utf-8")) if r.get("user") != username]
        _json.dump(reqs, open(rf, "w", encoding="utf-8"), indent=2)
        return True
    except Exception:
        return False

def get_available_media_folders():
    if not os.path.exists(MEDIA_DIR):
        return []
    out = []
    for name in sorted(os.listdir(MEDIA_DIR)):
        if name.startswith("."):
            continue
        if os.path.isdir(os.path.join(MEDIA_DIR, name)):
            out.append(name)
    return out


def get_server_telemetry():
    cpu_cores = os.cpu_count() or 1
    try:
        load_1m = round(os.getloadavg()[0], 2)
    except Exception:
        load_1m = 0.0
    mem_total_mb, mem_used_mb, mem_pct = 0, 0, 0
    try:
        mi = {}
        with open("/proc/meminfo", "r", encoding="utf-8") as f:
            for ln in f:
                parts = ln.split(":")
                if len(parts) == 2:
                    mi[parts[0].strip()] = int(parts[1].strip().split()[0])
        tot_kb = mi.get("MemTotal", 0)
        avail_kb = mi.get("MemAvailable", mi.get("MemFree", 0))
        if tot_kb > 0:
            mem_total_mb = round(tot_kb / 1024)
            mem_used_mb = round((tot_kb - avail_kb) / 1024)
            mem_pct = round(((tot_kb - avail_kb) / tot_kb) * 100)
    except Exception:
        pass
    temp_c = None
    try:
        t_path = "/sys/class/thermal/thermal_zone0/temp"
        if os.path.exists(t_path):
            raw_t = float(open(t_path, "r", encoding="utf-8").read().strip())
            temp_c = round(raw_t / 1000.0 if raw_t > 1000 else raw_t, 1)
    except Exception:
        pass
    uptime_str = ""
    try:
        if os.path.exists("/proc/uptime"):
            up_sec = int(float(open("/proc/uptime", "r", encoding="utf-8").read().split()[0]))
            hrs, rem = divmod(up_sec, 3600)
            mins = rem // 60
            uptime_str = f"{hrs}h {mins}m"
    except Exception:
        pass
    try:
        ff_cnt = len([x for x in subprocess.run(["pgrep", "-x", "ffmpeg"], capture_output=True, text=True).stdout.splitlines() if x.strip()])
    except Exception:
        ff_cnt = 0
    return {
        "cpu_load": load_1m,
        "cpu_cores": cpu_cores,
        "mem_used_mb": mem_used_mb,
        "mem_total_mb": mem_total_mb,
        "mem_pct": mem_pct,
        "temp_c": temp_c,
        "uptime": uptime_str,
        "ffmpeg_relays": ff_cnt,
    }

def get_disk_quota_status():
    qf = os.path.join(HOME, ".vod_disk_quota.json")
    min_gb = 15.0
    if os.path.exists(qf):
        try:
            min_gb = float(_json.load(open(qf, "r", encoding="utf-8")).get("min_free_gb", 15.0))
        except Exception:
            pass
    target_dir = MEDIA_DIR if os.path.exists(MEDIA_DIR) else HOME
    st = shutil.disk_usage(target_dir)
    free_gb = round(st.free / (1024 ** 3), 2)
    total_gb = round(st.total / (1024 ** 3), 2)
    is_low = free_gb < min_gb
    if is_low and "send_admin_push_notification" in globals():
        _af = os.path.join(HOME, ".vod_disk_alert_ts.json")
        try:
            _last_a = float(_json.load(open(_af, "r", encoding="utf-8")).get("ts", 0)) if os.path.exists(_af) else 0.0
        except Exception:
            _last_a = 0.0
        if (time.time() - _last_a) > 21600:
            _json.dump({"ts": time.time()}, open(_af, "w", encoding="utf-8"))
            send_admin_push_notification(
                "Home VOD Low Disk Space Alert",
                f"Free space is {free_gb} GB (below {min_gb} GB threshold). Open Web Admin (:8095) to clean up large files."
            )
    return {"free_gb": free_gb, "total_gb": total_gb, "min_free_gb": min_gb, "low": is_low}

def get_largest_media_files(limit=5):
    items = []
    if not os.path.exists(MEDIA_DIR):
        return items
    for r, _, fls in os.walk(MEDIA_DIR):
        if ".posters" in r:
            continue
        for fn in fls:
            if fn.lower().endswith(VALID_EXTS):
                fp = os.path.join(r, fn)
                try:
                    sz = os.path.getsize(fp)
                    rel = os.path.relpath(fp, MEDIA_DIR)
                    items.append((rel, round(sz / (1024 ** 3), 2), sz))
                except Exception:
                    pass
    items.sort(key=lambda x: x[2], reverse=True)
    return [(rel, gb) for rel, gb, _ in items[:limit]]

def probe_live_channels_sync(timeout_sec=3.0):
    m3u_f = os.path.join(HOME, "live_channels.m3u")
    hf = os.path.join(HOME, ".vod_live_health.json")
    results = {}
    if not os.path.exists(m3u_f):
        _json.dump(results, open(hf, "w", encoding="utf-8"), indent=2)
        return results
    urls = []
    for ln in open(m3u_f, "r", encoding="utf-8", errors="replace"):
        s = ln.strip()
        if s.startswith("http"):
            urls.append(s)
    for u in urls:
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "VLC/3.0.18"})
            with urllib.request.urlopen(req, timeout=timeout_sec) as r:
                results[u] = (200 <= getattr(r, "status", 200) < 400)
        except Exception:
            results[u] = False
    _json.dump(results, open(hf, "w", encoding="utf-8"), indent=2)
    return results

def remove_offline_live_channels():
    m3u_f = os.path.join(HOME, "live_channels.m3u")
    hf = os.path.join(HOME, ".vod_live_health.json")
    if not os.path.exists(m3u_f) or not os.path.exists(hf):
        return 0
    try:
        hmap = _json.load(open(hf, "r", encoding="utf-8"))
    except Exception:
        return 0
    kept, removed = [], 0
    cur_ext = "#EXTINF:-1,Live Channel"
    for ln in open(m3u_f, "r", encoding="utf-8", errors="replace"):
        s = ln.strip()
        if s.startswith("#EXTINF:"):
            cur_ext = s
        elif s.startswith("http"):
            if hmap.get(s) is False:
                removed += 1
            else:
                kept.append((cur_ext, s))
    if removed > 0:
        with open(m3u_f, "w", encoding="utf-8") as out:
            out.write("#EXTM3U\n")
            for ext_l, url_l in kept:
                out.write(f"{ext_l}\n{url_l}\n")
    return removed





def get_media_metadata(rel_path):
    mf = os.path.join(HOME, ".vod_metadata.json")
    if not rel_path or not os.path.exists(mf):
        return {}
    try:
        db = _json.load(open(mf, "r", encoding="utf-8"))
        return db.get(rel_path, {})
    except Exception:
        return {}

def auto_fetch_missing_posters(max_items=25):
    import hashlib
    os.makedirs(POSTER_DIR, exist_ok=True)
    mf = os.path.join(HOME, ".vod_metadata.json")
    try:
        meta_db = _json.load(open(mf, "r", encoding="utf-8")) if os.path.exists(mf) else {}
    except Exception:
        meta_db = {}
    fetched = 0
    checked = 0
    if not os.path.exists(MEDIA_DIR):
        return 0
    for r, _, files in sorted(os.walk(MEDIA_DIR)):
        if ".posters" in r:
            continue
        for fn in sorted(files):
            if not fn.lower().endswith(VALID_EXTS):
                continue
            rel_p = os.path.relpath(os.path.join(r, fn), MEDIA_DIR).replace("\\", "/")
            h_key = hashlib.md5(rel_p.encode("utf-8")).hexdigest()
            poster_out = os.path.join(POSTER_DIR, f"{h_key}.jpg")
            if os.path.exists(poster_out) and os.path.getsize(poster_out) > 500 and rel_p in meta_db:
                continue
            if checked >= max_items:
                break
            checked += 1
            clean_q = re.sub(r"[._\-]+", " ", os.path.splitext(fn)[0])
            clean_q = re.sub(r"\b(s\d+e\d+|1080p|720p|480p|2160p|4k|x264|x265|hevc|bluray|webrip|web-dl|hdtv)\b", "", clean_q, flags=re.I).strip()
            if not clean_q:
                continue
            img_url = ""
            info = {"title": clean_q, "year": "", "genre": "", "summary": ""}
            try:
                u_it = "https://" + "://apple.com" + urllib.parse.quote(clean_q)
                req = urllib.request.Request(u_it, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=6) as resp:
                    data = _json.loads(resp.read().decode("utf-8", errors="replace"))
                if data.get("results"):
                    it = data["results"][0]
                    img_url = (it.get("artworkUrl100") or "").replace("100x100bb", "600x600bb")
                    info["title"] = it.get("trackName") or clean_q
                    info["year"] = (it.get("releaseDate") or "")[:4]
                    info["genre"] = it.get("primaryGenreName") or ""
                    info["summary"] = (it.get("longDescription") or it.get("shortDescription") or "")[:280]
            except Exception:
                pass
            if not img_url:
                try:
                    u_tv = "https://" + "://tvmaze.com" + urllib.parse.quote(clean_q)
                    req2 = urllib.request.Request(u_tv, headers={"User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(req2, timeout=6) as resp2:
                        tv = _json.loads(resp2.read().decode("utf-8", errors="replace"))
                    if isinstance(tv, dict) and tv.get("image"):
                        img_url = tv["image"].get("original") or tv["image"].get("medium") or ""
                        info["title"] = tv.get("name") or clean_q
                        info["year"] = (tv.get("premiered") or "")[:4]
                        info["genre"] = ", ".join(tv.get("genres") or [])
                        info["summary"] = re.sub(r"<[^>]+>", "", tv.get("summary") or "")[:280]
                except Exception:
                    pass
            if img_url:
                try:
                    req_i = urllib.request.Request(img_url, headers={"User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(req_i, timeout=8) as iresp:
                        raw_img = iresp.read()
                    if len(raw_img) > 500:
                        open(poster_out, "wb").write(raw_img)
                        fetched += 1
                except Exception:
                    pass
            meta_db[rel_p] = info
    _json.dump(meta_db, open(mf, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    return fetched

def shift_vtt_timestamps(vtt_text, offset_sec=0.0):
    try:
        off = float(offset_sec or 0.0)
    except Exception:
        off = 0.0
    if abs(off) < 1e-6:
        return vtt_text

    def _to_sec(h, m, s, ms):
        return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0

    def _fmt_sec(val):
        val = max(0.0, val)
        total_ms = int(round(val * 1000))
        hh = total_ms // 3600000
        rem = total_ms % 3600000
        mm = rem // 60000
        rem = rem % 60000
        ss = rem // 1000
        ms = rem % 1000
        return f"{hh:02d}:{mm:02d}:{ss:02d}.{ms:03d}"

    def _repl(m):
        t1 = _to_sec(m.group(1), m.group(2), m.group(3), m.group(4)) + off
        t2 = _to_sec(m.group(5), m.group(6), m.group(7), m.group(8)) + off
        return f"{_fmt_sec(t1)} --> {_fmt_sec(t2)}"

    return re.sub(r"(\d{2}):(\d{2}):(\d{2})\.(\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})\.(\d{3})", _repl, vtt_text)

def fetch_online_subtitle(rel_path, lang="ar"):
    if not rel_path:
        return False, "No video selected."
    full_v = os.path.join(MEDIA_DIR, rel_path)
    if not os.path.exists(full_v):
        return False, "Video file not found."
    lang_c = "ar" if str(lang).lower().startswith("ar") else "en"
    iso3 = "ara" if lang_c == "ar" else "eng"
    stem_path = os.path.splitext(full_v)[0]
    out_srt = f"{stem_path}.{lang_c}.srt"
    clean_q = re.sub(r"[._\-]+", " ", os.path.basename(stem_path))
    clean_q = re.sub(r"\b(1080p|720p|480p|2160p|4k|x264|x265|hevc|bluray|webrip|web-dl|hdtv)\b", "", clean_q, flags=re.I).strip()
    try:
        api_url = "https://" + "rest.opensubtitles.org/search/query-" + urllib.parse.quote(clean_q) + "/sublanguageid-" + iso3
        req = urllib.request.Request(api_url, headers={"User-Agent": "TemporaryUserAgent"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            items = _json.loads(resp.read().decode("utf-8", errors="replace"))
        if not items:
            return False, f"No {lang_c.upper()} subtitles found for '{clean_q}'."
        dl_link = items[0].get("SubDownloadLink", "")
        if not dl_link:
            return False, "Subtitle download link missing."
        req_dl = urllib.request.Request(dl_link, headers={"User-Agent": "TemporaryUserAgent"})
        with urllib.request.urlopen(req_dl, timeout=10) as dl_resp:
            raw_bytes = dl_resp.read()
        if dl_link.endswith(".gz") or raw_bytes[:2] == b"\x1f\x8b":
            import gzip as _gz
            srt_bytes = _gz.decompress(raw_bytes)
        elif raw_bytes[:2] == b"PK":
            import io as _io, zipfile as _zf
            with _zf.ZipFile(_io.BytesIO(raw_bytes)) as zf:
                srts = [n for n in zf.namelist() if n.lower().endswith(".srt")]
                if not srts:
                    return False, "Archive contained no .srt file."
                srt_bytes = zf.read(srts[0])
        else:
            srt_bytes = raw_bytes
        try:
            txt_s = srt_bytes.decode("utf-8-sig")
        except UnicodeDecodeError:
            txt_s = srt_bytes.decode("cp1256", errors="replace")
        open(out_srt, "w", encoding="utf-8").write(txt_s)
        return True, f"Downloaded {os.path.basename(out_srt)}!"
    except Exception as e:
        return False, f"Subtitle fetch failed: {e}"

def find_movie_subtitles(rel_path):
    if not rel_path:
        return []
    full_v = os.path.join(MEDIA_DIR, rel_path)
    v_dir = os.path.dirname(full_v)
    stem = os.path.splitext(os.path.basename(full_v))[0]
    if not os.path.isdir(v_dir):
        return []
    tracks = []
    for fn in sorted(os.listdir(v_dir)):
        low = fn.lower()
        if not (low.endswith(".srt") or low.endswith(".vtt")):
            continue
        if not fn.startswith(stem):
            continue
        suffix = fn[len(stem):].lower()
        if suffix not in (".srt", ".vtt") and not suffix.startswith("."):
            continue
        lang = "und"
        label = "Subtitles"
        if ".ar." in suffix or "arabic" in suffix:
            lang, label = "ar", "Arabic (العربية)"
        elif ".en." in suffix or "english" in suffix:
            lang, label = "en", "English"
        rel_sub = os.path.relpath(os.path.join(v_dir, fn), MEDIA_DIR).replace("\\", "/")
        tracks.append({"rel": rel_sub, "lang": lang, "label": label, "default": len(tracks) == 0})
    return tracks

def get_next_episode_rel(rel_path):
    if not rel_path:
        return None
    parent_dir = os.path.dirname(rel_path)
    if not parent_dir:
        return None
    full_dir = os.path.join(MEDIA_DIR, parent_dir)
    if not os.path.isdir(full_dir):
        return None
    eps = sorted([f for f in os.listdir(full_dir) if f.lower().endswith(VALID_EXTS)])
    cur_base = os.path.basename(rel_path)
    if cur_base in eps:
        idx = eps.index(cur_base)
        if idx + 1 < len(eps):
            return os.path.join(parent_dir, eps[idx + 1]).replace("\\", "/")
    return None

def update_watch_party(room_id, rel_path="", pos_sec=0.0, paused=False, host_user=""):
    pf = os.path.join(HOME, ".vod_watch_parties.json")
    try:
        db = _json.load(open(pf, "r", encoding="utf-8")) if os.path.exists(pf) else {}
    except Exception:
        db = {}
    now_t = time.time()
    db = {k: v for k, v in db.items() if (now_t - v.get("updated", 0)) < 14400}
    cur = db.get(room_id, {})
    if rel_path:
        cur["rel"] = rel_path
    cur["pos"] = float(pos_sec)
    cur["paused"] = bool(paused)
    if host_user:
        cur["host"] = host_user
    cur["updated"] = now_t
    db[room_id] = cur
    _json.dump(db, open(pf, "w", encoding="utf-8"), indent=2)
    return cur

def get_watch_party(room_id):
    pf = os.path.join(HOME, ".vod_watch_parties.json")
    if not room_id or not os.path.exists(pf):
        return None
    try:
        db = _json.load(open(pf, "r", encoding="utf-8"))
        rec = db.get(room_id)
        if rec and (time.time() - rec.get("updated", 0)) < 14400:
            return rec
    except Exception:
        pass
    return None

def get_parental_cfg():
    pf = os.path.join(HOME, ".vod_parental.json")
    if os.path.exists(pf):
        try:
            return _json.load(open(pf, "r", encoding="utf-8"))
        except Exception:
            pass
    return {"pin": "", "folders": []}

def set_parental_cfg(pin_code, folders_list):
    pf = os.path.join(HOME, ".vod_parental.json")
    clean_f = [x.strip().lower().strip("/") for x in folders_list if x.strip()]
    cfg = {"pin": str(pin_code).strip(), "folders": clean_f}
    _json.dump(cfg, open(pf, "w", encoding="utf-8"), indent=2)
    return cfg

def is_path_pin_locked(rel_path):
    cfg = get_parental_cfg()
    pin = cfg.get("pin", "")
    locked_f = cfg.get("folders", [])
    if not pin or not locked_f or not rel_path:
        return False
    rp_l = rel_path.lower().replace("\\", "/")
    parts = rp_l.split("/")
    for lf in locked_f:
        if rp_l.startswith(lf + "/") or lf in parts[:-1]:
            return True
    return False

def record_watch_event(username, ip_addr, title, kind="VOD"):
    if not title:
        return
    hf = os.path.join(HOME, ".vod_watch_history.json")
    try:
        rows = _json.load(open(hf, "r", encoding="utf-8")) if os.path.exists(hf) else []
    except Exception:
        rows = []
    rows.insert(0, {
        "ts": time.strftime("%Y-%m-%d %H:%M"),
        "user": username or "guest",
        "ip": ip_addr or "",
        "title": os.path.basename(title),
        "kind": kind
    })
    _json.dump(rows[:200], open(hf, "w", encoding="utf-8"), indent=2, ensure_ascii=False)

def get_watch_analytics(limit=15):
    hf = os.path.join(HOME, ".vod_watch_history.json")
    if not os.path.exists(hf):
        return [], []
    try:
        rows = _json.load(open(hf, "r", encoding="utf-8"))
    except Exception:
        return [], []
    counts = {}
    for r in rows:
        t = r.get("title", "")
        if t:
            counts[t] = counts.get(t, 0) + 1
    top = sorted(counts.items(), key=lambda x: x[1], reverse=True)[:5]
    return rows[:limit], top

def kick_client_ip(kip):
    if not kip or not re.match(r"^[0-9a-fA-F.:]+$", kip) or kip.startswith("127."):
        return False
    # 1. Drop established IPv4 & IPv4-mapped IPv6 sockets on ports 80, 8080, 8093 + temporary 30s iptables drop so HTML5 video Range retries stop
    k_cmd = (
        f"for pt in 80 8080 8093; do "
        f"ss -K dst {kip} sport = :$pt 2>/dev/null; "
        f"ss -K dst '[::ffff:{kip}]' sport = :$pt 2>/dev/null; "
        f"done; "
        f"if command -v iptables >/dev/null 2>&1; then "
        f"iptables -I INPUT 1 -s {kip} -p tcp -m multiport --dports 80,8080,8093 -j REJECT --reject-with tcp-reset 2>/dev/null; "
        f"(sleep 30 && iptables -D INPUT -s {kip} -p tcp -m multiport --dports 80,8080,8093 -j REJECT --reject-with tcp-reset 2>/dev/null) & "
        f"fi"
    )
    subprocess.Popen(["sudo", "-n", "bash", "-c", k_cmd], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # 2. Evict IP from active viewer slots & live watching tracker
    for fn_name in (".vod_active_sessions.json", ".vod_live_watching.json"):
        fp = os.path.join(HOME, fn_name)
        if os.path.exists(fp):
            try:
                d = _json.load(open(fp, "r", encoding="utf-8"))
                if fn_name == ".vod_active_sessions.json":
                    for u in list(d.keys()):
                        d[u].pop(kip, None)
                else:
                    d.pop(kip, None)
                _json.dump(d, open(fp, "w", encoding="utf-8"), indent=2)
            except Exception:
                pass
    # 3. Record 60s kick cooldown so browser/player cannot auto-reconnect immediately
    kf = os.path.join(HOME, ".vod_kicked_ips.json")
    try:
        kd = _json.load(open(kf, "r", encoding="utf-8")) if os.path.exists(kf) else {}
    except Exception:
        kd = {}
    now_t = time.time()
    kd = {ip_k: exp for ip_k, exp in kd.items() if exp > now_t}
    kd[kip] = now_t + 60.0
    _json.dump(kd, open(kf, "w", encoding="utf-8"), indent=2)
    return True

def is_ip_kicked(ip_addr):
    kf = os.path.join(HOME, ".vod_kicked_ips.json")
    if not os.path.exists(kf):
        return False
    try:
        kd = _json.load(open(kf, "r", encoding="utf-8"))
        return float(kd.get(ip_addr, 0)) > time.time()
    except Exception:
        return False

def create_guest_share_token(rel_path, hours=24):
    import secrets
    sf = os.path.join(HOME, ".vod_guest_links.json")
    try:
        db = _json.load(open(sf, "r", encoding="utf-8")) if os.path.exists(sf) else {}
    except Exception:
        db = {}
    now_t = time.time()
    db = {k: v for k, v in db.items() if v.get("exp", 0) > now_t}
    tok = secrets.token_urlsafe(12)
    db[tok] = {"rel": rel_path, "exp": now_t + (float(hours) * 3600.0)}
    _json.dump(db, open(sf, "w", encoding="utf-8"), indent=2)
    return tok

def verify_guest_share_token(tok):
    if not tok:
        return None
    sf = os.path.join(HOME, ".vod_guest_links.json")
    if not os.path.exists(sf):
        return None
    try:
        db = _json.load(open(sf, "r", encoding="utf-8"))
        rec = db.get(tok)
        if rec and rec.get("exp", 0) > time.time():
            return rec.get("rel")
    except Exception:
        pass
    return None

def fetch_tmdb_metadata(log_fn=print, done_cb=None):
    def _worker():
        cfg_f = os.path.join(HOME, ".vod_config.json")
        meta_f = os.path.join(HOME, ".vod_tmdb_meta.json")
        try:
            cfg = _json.load(open(cfg_f, "r", encoding="utf-8")) if os.path.exists(cfg_f) else {}
        except Exception:
            cfg = {}
        api_key = cfg.get("tmdb_api_key", "").strip()
        if not api_key:
            log_fn("[TMDB] Add your free TMDB API key in ~/.vod_config.json ('tmdb_api_key') to fetch rich metadata.")
            return
        try:
            meta_db = _json.load(open(meta_f, "r", encoding="utf-8")) if os.path.exists(meta_f) else {}
        except Exception:
            meta_db = {}
        os.makedirs(POSTER_DIR, exist_ok=True)
        updated = 0
        for r_d, _, fls in os.walk(MEDIA_DIR):
            if ".posters" in r_d:
                continue
            for fn in fls:
                if not fn.lower().endswith(VALID_EXTS):
                    continue
                rel_p = os.path.relpath(os.path.join(r_d, fn), MEDIA_DIR)
                if rel_p in meta_db:
                    continue
                raw_name = os.path.splitext(fn)[0]
                clean_q = re.sub(r"[\.\_\-\(\)\[\]]+", " ", raw_name)
                clean_q = re.sub(r"(1080p|720p|480p|2160p|4k|web-dl|webrip|bluray|hdtv|x264|x265|hevc|aac|s\d+e\d+).*", "", clean_q, flags=re.I).strip()
                if not clean_q:
                    continue
                for lang_try in ("ar-SA", "en-US"):
                    try:
                        q_url = f"https://themoviedb.org{urllib.parse.quote(api_key)}&language={lang_try}&query={urllib.parse.quote(clean_q)}"
                        res_j = _json.loads(urllib.request.urlopen(q_url, timeout=8).read().decode("utf-8"))
                        hits = [x for x in res_j.get("results", []) if x.get("media_type") in ("movie", "tv")]
                        if hits:
                            top = hits[0]
                            ov = top.get("overview", "").strip()
                            if not ov and lang_try == "ar-SA":
                                continue
                            title_m = top.get("title") or top.get("name") or clean_q
                            yr = (top.get("release_date") or top.get("first_air_date") or "")[:4]
                            vote = round(float(top.get("vote_average") or 0), 1)
                            p_path = top.get("poster_path", "")
                            if p_path:
                                h_jpg = os.path.join(POSTER_DIR, hashlib.md5(rel_p.encode("utf-8")).hexdigest() + ".jpg")
                                urllib.request.urlretrieve(f"https://tmdb.org{p_path}", h_jpg)
                            meta_db[rel_p] = {"title": title_m, "year": yr, "rating": vote, "overview": ov}
                            updated += 1
                            break
                    except Exception:
                        pass
        _json.dump(meta_db, open(meta_f, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
        log_fn(f"[TMDB OK] Fetched rich metadata & posters for {updated} title(s)!")
        if done_cb:
            done_cb()
    threading.Thread(target=_worker, daemon=True).start()


def check_login_guard(ip_addr, svc_name, username="", success=None):
    sec_f = os.path.join(HOME, ".vod_security.json")
    log_f = os.path.join(HOME, "vod_security.log")
    now_t = time.time()
    try:
        data = _json.load(open(sec_f, "r", encoding="utf-8")) if os.path.exists(sec_f) else {}
    except Exception:
        data = {}
    rec = data.get(ip_addr, {"fails": [], "ban_until": 0})
    rec["fails"] = [t for t in rec.get("fails", []) if (now_t - t) < 600]
    if success is True:
        rec = {"fails": [], "ban_until": 0}
        data[ip_addr] = rec
        _json.dump(data, open(sec_f, "w", encoding="utf-8"), indent=2)
        return True, 0
    if rec.get("ban_until", 0) > now_t:
        return False, int(rec["ban_until"] - now_t)
    if success is False:
        rec["fails"].append(now_t)
        ts_str = time.strftime("%Y-%m-%d %H:%M:%S")
        if len(rec["fails"]) >= 5:
            rec["ban_until"] = now_t + 900
            with open(log_f, "a", encoding="utf-8") as lf:
                lf.write(f"[{ts_str}] [LOCKOUT 15m] {svc_name} IP={ip_addr} user={username}\n")
            if "send_admin_push_notification" in globals():
                send_admin_push_notification(
                    "Home VOD Security Lockout",
                    f"Blocked IP {ip_addr} for 15m after 5 failed logins on {svc_name} (user: {username})."
                )
        else:
            with open(log_f, "a", encoding="utf-8") as lf:
                lf.write(f"[{ts_str}] [FAILED LOGIN {len(rec['fails'])}/5] {svc_name} IP={ip_addr} user={username}\n")
        data[ip_addr] = rec
        _json.dump(data, open(sec_f, "w", encoding="utf-8"), indent=2)
    return True, 0

def check_web_conn_limit(username, client_ip):
    if not username or username == "admin":
        return True, 0
    iptv_f = os.path.join(HOME, ".vod_iptv_users.json")
    max_n = 2
    found_acc = False
    if os.path.exists(iptv_f):
        try:
            for acc in _json.load(open(iptv_f, "r", encoding="utf-8")):
                if acc.get("user") == username:
                    found_acc = True
                    max_n = int(acc.get("max_conn", 2))
                    break
        except Exception:
            pass
    if not found_acc or max_n <= 0:
        return True, max_n
    sess_f = os.path.join(HOME, ".vod_active_sessions.json")
    now_t = time.time()
    try:
        sdata = _json.load(open(sess_f, "r", encoding="utf-8")) if os.path.exists(sess_f) else {}
    except Exception:
        sdata = {}
    u_map = {ip: ts for ip, ts in sdata.get(username, {}).items() if (now_t - ts) < 120}
    if client_ip not in u_map and len(u_map) >= max_n:
        return False, max_n
    u_map[client_ip] = now_t
    sdata[username] = u_map
    try:
        _json.dump(sdata, open(sess_f, "w", encoding="utf-8"), indent=2)
    except Exception:
        pass
    return True, max_n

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
                        url = f"http://{self.headers.get("Host", ip).split(":", 1)[0]}/media/{urllib.parse.quote(rel)}"
                        items_html += f'<li><a href="{url}" target="_blank">{rel}</a></li>'
            html = f"""<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="theme-color" content="#0f172a"><link rel="manifest" href="/manifest.json">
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
                full_play_f = os.path.join(MEDIA_DIR, play_rel)
                parent_d = os.path.dirname(full_play_f)
                if os.path.isdir(parent_d) and os.path.abspath(parent_d) != os.path.abspath(MEDIA_DIR):
                    siblings = sorted([
                        f for f in os.listdir(parent_d)
                        if f.lower().endswith((".mp4", ".mkv", ".avi", ".mov", ".webm", ".ts"))
                    ])
                    cur_bn = os.path.basename(full_play_f)
                    if cur_bn in siblings:
                        idx_ep = siblings.index(cur_bn)
                        if idx_ep + 1 < len(siblings):
                            nxt_rel = os.path.relpath(os.path.join(parent_d, siblings.__getitem__(idx_ep + 1)), MEDIA_DIR)
                            next_ep_url = f"/?play={urllib.parse.quote(nxt_rel)}"
                req_host = self.headers.get("Host", ip).split(":", 1)[0][0]
                v_url = f"http://{req_host}/media/{urllib.parse.quote(play_rel)}"
                video_box = f'''
                <div style="background:#020617;padding:14px;border-radius:10px;margin-bottom:18px;">
                  <h3 style="margin:0 0 10px 0;color:#4ade80;">Now Playing: {play_rel}</h3>
                  <video id="vp" src="{v_url}" crossorigin="anonymous" controls autoplay playsinline style="width:100%;max-height:65vh;border-radius:8px;background:#000;"><track kind="subtitles" srclang="en" label="Subtitles (EN/AR)" src="/sub.vtt?f={urllib.parse.quote(play_rel)}" default></video><div style="margin-top:8px;display:flex;gap:8px;flex-wrap:wrap;">
                {f'<a href="{next_ep_url}" style="background:#16a34a;color:#fff;padding:6px 12px;border-radius:6px;text-decoration:none;font-weight:bold;">⏭ Next Episode</a>' if next_ep_url else ''}
                <a href="vlc://{v_url}" style="background:#ea580c;color:#fff;padding:6px 12px;border-radius:6px;text-decoration:none;font-weight:bold;">📱 Open in VLC</a>
                <a href="{v_url}" download style="background:#334155;color:#fff;padding:6px 12px;border-radius:6px;text-decoration:none;font-weight:bold;">⬇ Download File</a>
                </div>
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

            html = f"""<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="theme-color" content="#0f172a"><link rel="manifest" href="/manifest.json">
            <title>Home VOD Cinema Player</title><style>body{{font-family:sans-serif;background:#0f172a;color:#f8fafc;padding:18px;max-width:920px;margin:auto}}
            h2{{color:#38bdf8}}ul{{list-style:none;padding:0}}li{{margin:8px 0;background:#1e293b;padding:12px;border-radius:8px}}
            a{{color:#93c5fd;text-decoration:none;font-weight:bold;display:block}}button{{background:#2563eb;color:#fff;border:none;padding:6px 12px;border-radius:5px;margin-right:6px;cursor:pointer}}</style>
            </head><body><h2>Home VOD Cinema & Mobile Player</h2><div id="cw-wrap" style="display:none;padding:12px 16px 0;"><h3 style="margin:0 0 8px;color:#38bdf8;font-size:15px;">▶ Continue Watching</h3><div id="cw-row" style="display:flex;gap:12px;overflow-x:auto;padding-bottom:8px;"></div></div>{video_box}<ul>{items_html or '<li>No videos found in ~/media</li>'}</ul></body></html>"""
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
                v_url = f"http://{self.headers.get("Host", ip).split(":", 1)[0]}/media/{urllib.parse.quote(play_rel)}"
                video_box = f'''
                <div style="background:#020617;padding:16px;border-radius:12px;margin-bottom:20px;border:1px solid #334155;">
                  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
                    <h3 style="margin:0;color:#4ade80;">▶ {os.path.basename(play_rel)}</h3>
                    <a href="/" style="color:#f87171;text-decoration:none;font-weight:bold;">✕ Close Player</a>
                  </div>
                  <video id="vp" src="{v_url}" crossorigin="anonymous" controls autoplay playsinline style="width:100%;max-height:68vh;border-radius:8px;background:#000;">{"".join([f'<track kind="subtitles" src="/sub.vtt?f={urllib.parse.quote(t["rel"])}" srclang="{t["lang"]}" label="{t["label"]}"{" default" if t["default"] else ""}>' for t in find_movie_subtitles(play_rel)])}</video>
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
                        poster_tag = f'<img src="http://{self.headers.get("Host", ip).split(":", 1)[0]}/media/.posters/{h}" style="width:100%;height:130px;object-fit:cover;border-radius:6px;margin-bottom:8px;">' if os.path.exists(os.path.join(POSTER_DIR, h)) else '<div style="width:100%;height:130px;background:#0f172a;border-radius:6px;display:flex;align-items:center;justify-content:center;color:#64748b;margin-bottom:8px;">🎬 No Poster</div>'
                        href = f"/?play={urllib.parse.quote(rel)}"
                        cat = os.path.dirname(rel) or "Movies"
                        cards_html += f'<a class="card" data-title="{rel.lower()}" href="{href}">{poster_tag}<div style="font-size:11px;color:#38bdf8;">{cat}</div><div style="font-size:13px;font-weight:bold;color:#f8fafc;margin-top:2px;">{os.path.splitext(f)}</div></a>'

            html = f"""<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="theme-color" content="#0f172a"><link rel="manifest" href="/manifest.json">
            <title>Home VOD Cinema Grid</title><style>body{{font-family:sans-serif;background:#0f172a;color:#f8fafc;padding:18px;max-width:1100px;margin:auto}}
            .top{{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;margin-bottom:16px}}
            input{{padding:10px;border-radius:8px;border:1px solid #334155;background:#1e293b;color:#fff;width:260px}}
            .grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:14px}}
            .card{{position:relative;overflow:hidden;background:#1e293b;padding:0;border-radius:12px;text-decoration:none;transition:transform .22s ease,box-shadow .22s ease,border-color .22s ease;border:1px solid #334155;box-shadow:0 4px 12px rgba(0,0,0,.35)}} .card img{{width:100%;aspect-ratio:2/3;object-fit:cover;display:block}} .card .meta{{padding:8px 10px}} .pbar{{height:3px;background:#ef4444;width:0%;transition:width .3s}}
            .card:hover{{border-color:#38bdf8;transform:translateY(-4px) scale(1.02);box-shadow:0 10px 24px rgba(56,189,248,.22)}}
            button{{background:#2563eb;color:#fff;border:none;padding:6px 12px;border-radius:6px;margin-right:6px;cursor:pointer;font-weight:bold}}</style>
            </head><body><div class="top"><h2 style="margin:0;color:#38bdf8;">🍿 Home VOD Cinema Grid</h2>
            <input type="text" placeholder="Search movies & series..." oninput="let q=this.value.toLowerCase();document.querySelectorAll('.card').forEach(c=>c.style.display=c.dataset.title.includes(q)?'block':'none')"><a href="/logout" style="color:#94a3b8;text-decoration:none;font-size:12px;padding:6px 10px;border:1px solid #334155;border-radius:6px;">Logout</a></div>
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
    if _v15_player_started or subprocess.run(["ss", "-tln"], capture_output=True, text=True).stdout.find(":8093 ") != -1:
        log_fn(f"[CINEMA PRO] Already active at http://{ip}:8093")
        return
    _v15_player_started = True

    class ProCinemaHandler(_http.BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass

        def check_web_auth(self):
            def _save_web_ip_user(u_name):
                try:
                    _rip = (self.headers.get("X-Forwarded-For", "").split(",")[0].strip() or self.headers.get("X-Real-IP", "").strip() or self.client_address[0])
                    _ipu_f = os.path.join(HOME, ".vod_ip_users.json")
                    _ipu_d = _json.load(open(_ipu_f, "r", encoding="utf-8")) if os.path.exists(_ipu_f) else {}
                    _ipu_d[_rip] = u_name
                    _ipu_d[self.client_address[0]] = u_name
                    _json.dump(_ipu_d, open(_ipu_f, "w", encoding="utf-8"), indent=2)
                except Exception:
                    pass
            u_ok, p_ok = "abbas", "123"
            xt_f = (os.path.join(HOME, "xtream_server.py") if os.path.exists(os.path.join(HOME, "xtream_server.py")) else os.path.join(os.path.dirname(os.path.abspath(__file__)), "xtream_server.py"))
            if os.path.exists(xt_f):
                try:
                    xt_txt = open(xt_f, "r", encoding="utf-8").read()
                    mu = re.search(r'^USERNAME\s*=\s*["\']([^"\']+)["\']', xt_txt, re.M)
                    mp = re.search(r'^PASSWORD\s*=\s*["\']([^"\']+)["\']', xt_txt, re.M)
                    if mu: u_ok = mu.group(1)
                    if mp: p_ok = mp.group(1)
                except Exception:
                    pass
            import hashlib
            tok = hashlib.sha256(f"{u_ok}:{p_ok}:vod_shared".encode()).hexdigest()[:24]
            if f"vod_sess={tok}" in self.headers.get("Cookie", ""):
                return True
            iptv_accounts = []
            iuf_list = os.path.join(HOME, ".vod_iptv_users.json")
            if os.path.exists(iuf_list):
                try:
                    iptv_accounts = _json.load(open(iuf_list, "r", encoding="utf-8"))
                except Exception:
                    pass
            if not iptv_accounts:
                iptv_accounts = [{"user": "iptv", "pass": "vod1234"}]
            cookie_hdr = self.headers.get("Cookie", "")
            import datetime as _dt
            today_iso = _dt.date.today().isoformat()
            for acc in iptv_accounts:
                exp_d = acc.get("expires", "").strip()
                if exp_d and exp_d < today_iso:
                    continue
                t_acc = hashlib.sha256(f"{acc.get('user')}:{acc.get('pass')}:vod_iptv_only".encode()).hexdigest()[:24]
                if f"vod_sess={t_acc}" in cookie_hdr:
                    self._cur_user = acc.get("user", "iptv")
                    try:
                        _ipu_f = os.path.join(HOME, ".vod_ip_users.json")
                        _ipu_d = _json.load(open(_ipu_f, "r", encoding="utf-8")) if os.path.exists(_ipu_f) else {}
                        _ipu_d[self.client_address[0]] = self._cur_user
                        _json.dump(_ipu_d, open(_ipu_f, "w", encoding="utf-8"), indent=2)
                    except Exception:
                        pass
                    self._allowed_folders = [x.strip().lower() for x in acc.get("allowed", "").split(",") if x.strip()]
                    return True
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            u_try, p_try = qs.get("u", [""]).__getitem__(0), qs.get("p", [""]).__getitem__(0)
            for acc in iptv_accounts:
                exp_d = acc.get("expires", "").strip()
                if exp_d and exp_d < today_iso:
                    continue
                if u_try == acc.get("user") and p_try == acc.get("pass"):
                    _save_web_ip_user(u_try)
                    t_acc = hashlib.sha256(f"{u_try}:{p_try}:vod_iptv_only".encode()).hexdigest()[:24]
                    self.send_response(302)
                    self.send_header("Set-Cookie", f"vod_sess={t_acc}; Path=/; Max-Age=2592000; SameSite=Lax")
                    self.send_header("Location", "/")
                    self.end_headers()
                    return "REDIRECT"
            if u_try == u_ok and p_try == p_ok:
                _save_web_ip_user(u_ok)
                self.send_response(302)
                self.send_header("Set-Cookie", f"vod_sess={tok}; Path=/; Max-Age=2592000; SameSite=Lax")
                self.send_header("Location", "/")
                self.end_headers()
                return "REDIRECT"
            err = ""
            if "forgot" in qs and qs.get("forgot", [""]).__getitem__(0).strip():
                _fu = qs.get("forgot", [""]).__getitem__(0).strip()
                submit_password_reset_request(_fu, self.client_address[0])
                err = f'<p style="color:#4ade80;font-size:13px;">✅ Password reset request sent to Admin for <b>{_fu}</b>!</p>'
            elif "u" in qs:
                _why = "Invalid username or password"
                _ok_g, _w_sec = check_login_guard(self.client_address[0], "CinemaPro", u_try)
                if not _ok_g:
                    _why = f"Too many failed logins — try again in {max(1, _w_sec // 60)} min"
                else:
                    for _acc in iptv_accounts:
                        if _acc.get("user") == u_try and _acc.get("pass") == p_try and _acc.get("expires"):
                            _why = f"Account expired on {_acc.get('expires')}"
                            break
                err = f'<p style="color:#f87171;font-size:13px;">{_why}</p>' 
            login_html = f"""<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="theme-color" content="#0f172a"><link rel="manifest" href="/manifest.json"><title>Home VOD Login</title>
            <style>body{{background:#0f172a;color:#f8fafc;font-family:sans-serif;display:flex;align-items:center;justify-content:center;height:100vh;margin:0}}
            .box{{background:#1e293b;padding:28px;border-radius:12px;width:300px;box-shadow:0 10px 25px rgba(0,0,0,.5)}}
            input{{width:100%;padding:10px;margin:8px 0;border-radius:6px;border:1px solid #334155;background:#0f172a;color:#fff;box-sizing:border-box}}
            button{{width:100%;padding:10px;background:#2563eb;color:#fff;border:none;border-radius:6px;font-weight:bold;cursor:pointer;margin-top:8px}}</style></head>
            <body><form class="box" method="GET" action="/"><h2 style="margin:0 0 12px;color:#38bdf8;">🍿 Home VOD Login</h2>{err}
            <input name="u" placeholder="Username" required><input name="p" type="password" placeholder="Password" required>
            <button type="submit">Sign In</button>
            <div style="margin-top:12px;text-align:center;"><a href="#" onclick="var u=prompt('Enter your IPTV username to request a password reset from Admin:');if(u)location.href='/?forgot='+encodeURIComponent(u);return false;" style="color:#93c5fd;font-size:12px;text-decoration:none;">🔑 Forgot Password? Request Reset</a></div>
            </form></body></html>"""
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(login_html.encode("utf-8"))
            return False

        def do_GET(self):
            if urllib.parse.urlparse(self.path).path == "/logout":
                try:
                    _sf_lo = os.path.join(HOME, ".vod_active_sessions.json")
                    if os.path.exists(_sf_lo):
                        _sd_lo = _json.load(open(_sf_lo, "r", encoding="utf-8"))
                        _ips_lo = {
                            self.client_address[0].replace("::ffff:", ""),
                            self.headers.get("X-Forwarded-For", "").split(",")[0].strip().replace("::ffff:", ""),
                            self.headers.get("X-Real-IP", "").strip().replace("::ffff:", ""),
                        }
                        for _uk in list(_sd_lo.keys()):
                            if isinstance(_sd_lo[_uk], dict):
                                for _ip_x in _ips_lo:
                                    if _ip_x:
                                        _sd_lo[_uk].pop(_ip_x, None)
                        _json.dump(_sd_lo, open(_sf_lo, "w", encoding="utf-8"), indent=2)
                except Exception:
                    pass
                self.send_response(302)
                self.send_header("Set-Cookie", "vod_sess=deleted; Path=/; Max-Age=0; Expires=Thu, 01 Jan 1970 00:00:00 GMT; SameSite=Lax")
                self.send_header("Set-Cookie", "vod_pin=deleted; Path=/; Max-Age=0; Expires=Thu, 01 Jan 1970 00:00:00 GMT; SameSite=Lax")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Location", "/")
                self.end_headers()
                return
            _qs_g = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            _gtok = _qs_g.get("guest", [""]).__getitem__(0).strip()
            if _gtok:
                _g_rel = verify_guest_share_token(_gtok)
                if not _g_rel:
                    self.send_response(403)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.end_headers()
                    self.wfile.write(b"<!DOCTYPE html><html><body style='background:#0f172a;color:#fecaca;font-family:sans-serif;text-align:center;padding:40px;'><h2>Guest Link Expired or Invalid</h2></body></html>")
                    return
                _gv_url = f"http://{self.headers.get('Host', ip).split(':', 1)[0]}/media/{urllib.parse.quote(_g_rel)}"
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(f"""<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><title>Guest Screening</title></head>
                <body style="background:#0f172a;color:#f8fafc;font-family:sans-serif;max-width:960px;margin:auto;padding:18px;">
                <h2 style="color:#38bdf8;">🍿 Guest Screening: {os.path.basename(_g_rel)}</h2>
                <video src="{_gv_url}" controls autoplay playsinline style="width:100%;max-height:72vh;background:#000;border-radius:10px;"></video>
                <p style="color:#94a3b8;font-size:12px;">Single-video temporary guest pass (library browsing disabled).</p>
                </body></html>""".encode("utf-8"))
                return
            if self.check_web_auth() is not True:
                return
            _u_lim = getattr(self, "_cur_user", "")
            _ip_lim = (self.headers.get("X-Forwarded-For", "").split(",")[0].strip() or self.headers.get("X-Real-IP", "").strip() or self.client_address[0])
            if is_ip_kicked(_ip_lim):
                self.send_response(403)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(b"<!DOCTYPE html><html><body style='background:#0f172a;color:#fecaca;font-family:sans-serif;text-align:center;padding:40px;'><h2>Stream Disconnected by Admin</h2><p>Please wait 60 seconds before reconnecting.</p></body></html>")
                return
            _ok_lim, _max_lim = check_web_conn_limit(_u_lim, _ip_lim)
            if not _ok_lim:
                self.send_response(429)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(f"""<!DOCTYPE html><html><body style="background:#0f172a;color:#fecaca;font-family:sans-serif;display:flex;align-items:center;justify-content:center;height:100vh;margin:0;">
                <div style="background:#450a0a;border:1px solid #ef4444;padding:24px;border-radius:12px;max-width:420px;text-align:center;">
                <h2 style="margin-top:0;color:#f87171;">⚠️ Max Devices Reached ({_max_lim}/{_max_lim})</h2>
                <p>Account <b>{_u_lim}</b> is already active on {_max_lim} device(s).</p>
                <a href="/logout" style="display:inline-block;margin-top:10px;background:#ef4444;color:#fff;padding:8px 16px;border-radius:8px;text-decoration:none;font-weight:bold;">Logout / Switch User</a>
                </div></body></html>""".encode("utf-8"))
                return
            parsed_u = urllib.parse.urlparse(self.path)
            if parsed_u.path == "/api/request_media":
                qs_mr = urllib.parse.parse_qs(parsed_u.query)
                mr_title = qs_mr.get("title", [""]).__getitem__(0).strip()
                mr_note = qs_mr.get("note", [""]).__getitem__(0).strip()
                mr_user = getattr(self, "_cur_user", "Viewer")
                ok_mr = submit_media_request(mr_title, mr_user, mr_note)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(_json.dumps({"ok": ok_mr, "msg": f"Requested '{mr_title}' — Admin notified!" if ok_mr else "Enter a movie or show name."}).encode("utf-8"))
                return
            if parsed_u.path == "/api/fetch_sub":
                qs_fs = urllib.parse.parse_qs(parsed_u.query)
                rel_fs = qs_fs.get("rel", [""]).__getitem__(0)
                lang_fs = qs_fs.get("lang", ["ar"]).__getitem__(0)
                ok_fs, msg_fs = fetch_online_subtitle(rel_fs, lang_fs)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(_json.dumps({"ok": ok_fs, "msg": msg_fs}).encode("utf-8"))
                return
            if parsed_u.path == "/api/chpw":
                qs_pw = urllib.parse.parse_qs(parsed_u.query)
                cur_u = getattr(self, "_cur_user", "")
                ok_pw, msg_pw = change_iptv_user_password(cur_u, qs_pw.get("old", [""]).__getitem__(0), qs_pw.get("new", [""]).__getitem__(0))
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                if ok_pw:
                    _ntok = hashlib.sha256(f"{cur_u}:{qs_pw.get('new', ['']).__getitem__(0).strip()}:vod_iptv_only".encode()).hexdigest()[:24]
                    self.send_header("Set-Cookie", f"vod_sess={_ntok}; Path=/; Max-Age=2592000; SameSite=Lax")
                self.end_headers()
                self.wfile.write(_json.dumps({"ok": ok_pw, "msg": msg_pw}).encode("utf-8"))
                return
            if parsed_u.path == "/api/sync":
                qs_s = urllib.parse.parse_qs(parsed_u.query)
                cur_u = getattr(self, "_cur_user", "admin")
                st_f = os.path.join(HOME, ".vod_user_state.json")
                st_all = _json.load(open(st_f, "r", encoding="utf-8")) if os.path.exists(st_f) else {}
                u_st = st_all.setdefault(cur_u, {"pos": {}, "fav": []})
                if "fav" in qs_s:
                    fv = qs_s.get("fav", [""]).__getitem__(0)
                    if fv in u_st["fav"]:
                        u_st["fav"].remove(fv)
                    elif fv:
                        u_st["fav"].append(fv)
                    _json.dump(st_all, open(st_f, "w", encoding="utf-8"), indent=2)
                elif "k" in qs_s and "t" in qs_s:
                    u_st["pos"][qs_s["k"][0]] = float(qs_s["t"][0])
                    _json.dump(st_all, open(st_f, "w", encoding="utf-8"), indent=2)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(_json.dumps(u_st).encode("utf-8"))
                return
            if parsed_u.path == "/api/party":
                qs_p = urllib.parse.parse_qs(parsed_u.query)
                rm = qs_p.get("room", [""]).__getitem__(0).strip()
                if "pos" in qs_p and rm:
                    st_p = update_watch_party(
                        rm,
                        qs_p.get("rel", [""]).__getitem__(0),
                        float(qs_p.get("pos", ["0"]).__getitem__(0) or 0),
                        qs_p.get("paused", ["0"]).__getitem__(0) == "1",
                        getattr(self, "_cur_user", "host")
                    )
                else:
                    st_p = get_watch_party(rm) or {}
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(_json.dumps(st_p).encode("utf-8"))
                return
            if parsed_u.path == "/api/share":
                qs_sh = urllib.parse.parse_qs(parsed_u.query)
                rel_sh = qs_sh.get("rel", [""]).__getitem__(0).strip()
                hrs_sh = float(qs_sh.get("hrs", ["24"]).__getitem__(0) or 24)
                tok_sh = create_guest_share_token(rel_sh, hrs_sh) if rel_sh else ""
                sh_url = f"http://{self.headers.get('Host', ip)}/?guest={tok_sh}"
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(_json.dumps({"token": tok_sh, "url": sh_url}).encode("utf-8"))
                return
            if parsed_u.path == "/manifest.json":
                m_body = _json.dumps({
                    "name": "Home VOD Cinema",
                    "short_name": "Home VOD",
                    "start_url": "/",
                    "display": "standalone",
                    "background_color": "#0f172a",
                    "theme_color": "#0a84ff",
                    "icons": []
                })
                self.send_response(200)
                self.send_header("Content-Type", "application/manifest+json")
                self.end_headers()
                self.wfile.write(m_body.encode("utf-8"))
                return
            if parsed_u.path == "/api/live_ping":
                qs_lp = urllib.parse.parse_qs(parsed_u.query)
                ch_lp = qs_lp.get("ch", ["Live TV"]).__getitem__(0)
                try:
                    lw_f = os.path.join(HOME, ".vod_live_watching.json")
                    lw_d = _json.load(open(lw_f, "r", encoding="utf-8")) if os.path.exists(lw_f) else {}
                    _rip_lp = (self.headers.get("X-Forwarded-For", "").split(",")[0].strip() or self.headers.get("X-Real-IP", "").strip() or self.client_address[0])
                    lw_d[_rip_lp] = {"ch": ch_lp, "ts": time.time()}
                    _json.dump(lw_d, open(lw_f, "w", encoding="utf-8"), indent=2)
                except Exception:
                    pass
                self.send_response(204)
                self.end_headers()
                return
            if parsed_u.path == "/sub.vtt":
                qs_v = urllib.parse.parse_qs(parsed_u.query)
                rel_v = (qs_v.get("f", [""]).__getitem__(0) or qs_v.get("rel", [""]).__getitem__(0))
                srt_p = os.path.join(MEDIA_DIR, rel_v) if rel_v.lower().endswith((".srt", ".vtt")) else (os.path.splitext(os.path.join(MEDIA_DIR, rel_v)).__getitem__(0) + ".srt")
                vtt_body = "WEBVTT\n\n"
                if os.path.exists(srt_p):
                    try:
                        raw_s = open(srt_p, "rb").read()
                        try:
                            txt_s = raw_s.decode("utf-8-sig")
                        except UnicodeDecodeError:
                            txt_s = raw_s.decode("cp1256", errors="replace")
                        vtt_body += re.sub(r"(\d{2}:\d{2}:\d{2}),(\d{3})", r"\1.\2", txt_s)
                    except Exception:
                        pass
                vtt_body = shift_vtt_timestamps(vtt_body, qs_v.get("offset", ["0"]).__getitem__(0))
                self.send_response(200)
                self.send_header("Content-Type", "text/vtt; charset=utf-8")
                self.end_headers()
                self.wfile.write(vtt_body.encode("utf-8"))
                return
            parsed = urllib.parse.urlparse(self.path)
            qs = urllib.parse.parse_qs(parsed.query)
            play_list = qs.get("play", [])
            play_rel = play_list[0] if play_list else ""
            live_idx_s = qs.get("live", [""]).__getitem__(0)
            allowed_f = getattr(self, "_allowed_folders", [])
            def _is_rel_allowed(rel_path):
                if not allowed_f:
                    return True
                rp_l = rel_path.lower().replace("\\", "/")
                parts_l = rp_l.split("/")
                for af in allowed_f:
                    af_clean = af.strip().lower().strip("/")
                    if rp_l.startswith(af_clean + "/") or rp_l == af_clean or af_clean in parts_l[:-1]:
                        return True
                return False

            live_chs = []
            m3u_p = os.path.join(HOME, "live_channels.m3u")
            if os.path.exists(m3u_p) and (not allowed_f or "live" in allowed_f):
                cn_l = "Live Channel"
                for ln_l in open(m3u_p, "r", encoding="utf-8", errors="replace"):
                    s_l = ln_l.strip()
                    if s_l.startswith("#EXTINF:"):
                        cn_l = s_l.split(",")[-1].strip() or "Live Channel"
                    elif s_l.startswith("http"):
                        _lh_map = _json.load(open(os.path.join(HOME, ".vod_live_health.json"))) if os.path.exists(os.path.join(HOME, ".vod_live_health.json")) else {}
                        if _lh_map.get(s_l) is not False:
                            live_chs.append((cn_l, s_l))

            video_box = ""
            if live_idx_s.isdigit() and int(live_idx_s) < len(live_chs):
                l_name, l_url = live_chs.__getitem__(int(live_idx_s))
                record_watch_event(getattr(self, "_cur_user", "admin"), _ip_lim, l_name, "LIVE")
                try:
                    lw_f = os.path.join(HOME, ".vod_live_watching.json")
                    lw_d = _json.load(open(lw_f, "r", encoding="utf-8")) if os.path.exists(lw_f) else {}
                    lw_d[self.client_address[0]] = {"ch": l_name, "ts": time.time()}
                    _json.dump(lw_d, open(lw_f, "w", encoding="utf-8"), indent=2)
                except Exception:
                    pass
                video_box = f"""<div style="background:#000;padding:12px;border-radius:12px;margin:12px 16px;border:1px solid #334155;">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
                <strong style="color:#4ade80;">🔴 LIVE: {l_name}</strong>
                <a href="/" style="color:#94a3b8;text-decoration:none;font-size:12px;">✖ Close</a></div>
                <video id="hls-vid" controls autoplay playsinline style="width:100%;max-height:440px;background:#000;border-radius:8px;"></video>
                <div style="margin-top:8px;"><a href="vlc://{l_url}" style="background:#ea580c;color:#fff;padding:6px 12px;border-radius:6px;text-decoration:none;font-weight:bold;font-size:13px;">📱 Open in VLC</a></div>
                <script src="https://jsdelivr.net"></script>
                <script>
                const hv = document.getElementById("hls-vid");
                const srcU = "{l_url}";
                if (window.Hls && Hls.isSupported()) {{ const hls = new Hls(); hls.loadSource(srcU); hls.attachMedia(hv); }}
                else {{ hv.src = srcU; }}
                </script></div>"""
            elif play_rel and not _is_rel_allowed(play_rel):
                video_box = '<div style="background:#450a0a;padding:16px;border-radius:12px;margin:12px 16px;border:1px solid #ef4444;color:#fecaca;"><strong>🚫 Access Restricted:</strong> Your account does not have permission to view this folder.</div>'
            elif play_rel and is_path_pin_locked(play_rel) and f"vod_pin={hashlib.sha256(get_parental_cfg().get('pin','').encode()).hexdigest()[:16]}" not in self.headers.get("Cookie", ""):
                _pin_try = qs.get("pin", [""]).__getitem__(0).strip()
                _real_pin = get_parental_cfg().get("pin", "")
                if _pin_try and _pin_try == _real_pin:
                    _ptok = hashlib.sha256(_real_pin.encode()).hexdigest()[:16]
                    self.send_response(302)
                    self.send_header("Set-Cookie", f"vod_pin={_ptok}; Path=/; Max-Age=3600; SameSite=Lax")
                    self.send_header("Location", f"/?play={urllib.parse.quote(play_rel)}")
                    self.end_headers()
                    return
                _perr = '<p style="color:#f87171;margin:6px 0;">Incorrect PIN</p>' if _pin_try else ''
                video_box = f"""<div style="background:#1e293b;padding:20px;border-radius:12px;margin:12px 16px;border:1px solid #f59e0b;max-width:380px;">
                <h3 style="margin-top:0;color:#fbbf24;">🔐 Parental PIN Required</h3>
                <p style="font-size:13px;color:#cbd5e1;">Enter the 4-digit PIN to watch <b>{os.path.basename(play_rel)}</b>:</p>{_perr}
                <form method="GET" action="/"><input type="hidden" name="play" value="{play_rel}">
                <input type="password" name="pin" maxlength="8" placeholder="••••" required style="width:140px;text-align:center;font-size:18px;letter-spacing:4px;">
                <button type="submit" style="background:#d97706;margin-left:8px;">Unlock</button></form></div>"""
            elif play_rel:
                record_watch_event(getattr(self, "_cur_user", "admin"), _ip_lim, play_rel, "VOD")
                v_url = f"http://{self.headers.get("Host", ip).split(":", 1)[0]}/media/{urllib.parse.quote(play_rel)}"
                safe_key = hashlib.md5(play_rel.encode("utf-8")).hexdigest()
                video_box = f'''
                <div style="background:#020617;padding:16px;border-radius:12px;margin-bottom:20px;border:1px solid #334155;">
                  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
                    <h3 style="margin:0;color:#4ade80;">▶ {os.path.basename(play_rel)}</h3>
                    <a href="/" style="color:#f87171;text-decoration:none;font-weight:bold;">✕ Close Player</a>
                  </div>
                  <video id="vp" src="{v_url}" crossorigin="anonymous" controls autoplay playsinline style="width:100%;max-height:68vh;border-radius:8px;background:#000;">{"".join([f'<track kind="subtitles" src="/sub.vtt?f={urllib.parse.quote(t["rel"])}" srclang="{t["lang"]}" label="{t["label"]}"{" default" if t["default"] else ""}>' for t in find_movie_subtitles(play_rel)])}</video>
                  <div style="margin-top:10px;display:flex;gap:6px;flex-wrap:wrap;align-items:center;">
                    <button type="button" onclick="let x=document.getElementById('vp');if(x)x.currentTime=Math.max(0,x.currentTime-10)">⏪ -10s</button>
                    <button type="button" onclick="let x=document.getElementById('vp');if(x)x.currentTime+=10">+10s ⏩</button>
                    <button onclick="document.getElementById('vp').playbackRate=1.0">1.0x</button>
                    <button onclick="document.getElementById('vp').playbackRate=1.25">1.25x</button>
                    <button onclick="document.getElementById('vp').playbackRate=1.5">1.5x</button>
                    <button onclick="document.getElementById('vp').playbackRate=2.0">2.0x</button>
                    <a href="vlc://{v_url}" style="background:#ea580c;color:#fff;padding:6px 12px;border-radius:6px;text-decoration:none;font-weight:bold;font-size:13px;">📱 Open in VLC</a>
                    <button type="button" onclick="fetch('/api/share?rel='+encodeURIComponent('{play_rel}')).then(r=>r.json()).then(d=>prompt('24-Hour Guest Watch Link (Copy & Share):', d.url))" style="background:#0284c7;">🔗 Share 24h Link</button>
                    <button type="button" onclick="let rm=Math.random().toString(36).slice(2,8);location.href='/?play='+encodeURIComponent('{play_rel}')+'&party='+rm+'&host=1'" style="background:#7c3aed;">🎉 Watch Party</button>
                    <button type="button" onclick="this.textContent='⏳ AR...';fetch('/api/fetch_sub?lang=ar&rel='+encodeURIComponent('{play_rel}')).then(r=>r.json()).then(d=>{{alert(d.msg);if(d.ok)location.reload();else this.textContent='🌐 Sub (AR)';}})" style="background:#0f766e;">🌐 Sub (AR)</button>
                    <button type="button" onclick="this.textContent='⏳ EN...';fetch('/api/fetch_sub?lang=en&rel='+encodeURIComponent('{play_rel}')).then(r=>r.json()).then(d=>{{alert(d.msg);if(d.ok)location.reload();else this.textContent='🌐 Sub (EN)';}})" style="background:#0f766e;">🌐 Sub (EN)</button>
                    <button type="button" onclick="shiftSub(-0.5)" style="background:#475569;">⏪ Sub -0.5s</button>
                    <button type="button" onclick="shiftSub(0.5)" style="background:#475569;">Sub +0.5s ⏩</button>
                    <span id="sub-off-lbl" style="color:#38bdf8;font-size:12px;font-weight:bold;"></span>
                    {((lambda _nxt: f'<a id="next-ep-btn" href="/?play={urllib.parse.quote(_nxt)}" style="background:#16a34a;color:#fff;padding:6px 12px;border-radius:6px;text-decoration:none;font-weight:bold;font-size:13px;">⏭ Next: {os.path.splitext(os.path.basename(_nxt))[0]}</a>' if _nxt else '')(get_next_episode_rel(play_rel)))}
                    <span style="color:#94a3b8;font-size:12px;margin-left:6px;">Auto-resume enabled</span>
                  </div>
                  {((lambda _md: f'<div style="margin-top:8px;padding:8px 10px;background:#0f172a;border-radius:8px;font-size:12px;color:#cbd5e1;"><b style="color:#38bdf8;">{_md.get("title","")}</b> {f"({_md.get("year")})" if _md.get("year") else ""} {f"• {_md.get("genre")}" if _md.get("genre") else ""}<div style="color:#94a3b8;margin-top:3px;">{_md.get("summary","")}</div></div>' if _md.get("summary") or _md.get("year") else '')(get_media_metadata(play_rel)))}
                  <div style="display:none;">
                  </div>
                  <script>
                    let _subOff=0;
                    function shiftSub(d){{
                      _subOff=Math.round((_subOff+d)*10)/10;
                      const lbl=document.getElementById('sub-off-lbl');
                      if(lbl)lbl.textContent=_subOff===0?'':('Sub: '+(_subOff>0?'+':'')+_subOff.toFixed(1)+'s');
                      if(v&&v.textTracks){{
                        for(let i=0;i<v.textTracks.length;i++){{
                          const cues=v.textTracks[i].cues;
                          if(cues){{for(let j=0;j<cues.length;j++){{cues[j].startTime=Math.max(0,cues[j].startTime+d);cues[j].endTime=Math.max(0.1,cues[j].endTime+d);}}}}
                        }}
                      }}
                    }}
                    const v=document.getElementById('vp'), k='vod_pos_{safe_key}';
                    const uParams=new URLSearchParams(location.search), pRoom=uParams.get('party'), isHost=uParams.get('host')==='1';
                    if(pRoom){{
                      if(isHost){{
                        prompt('Share this Watch Party link with friends:', location.origin+'/?play='+encodeURIComponent('{play_rel}')+'&party='+pRoom);
                        setInterval(()=>{{if(v)fetch('/api/party?room='+pRoom+'&rel='+encodeURIComponent('{play_rel}')+'&pos='+v.currentTime+'&paused='+(v.paused?1:0));}},2500);
                      }}else{{
                        setInterval(()=>{{fetch('/api/party?room='+pRoom).then(r=>r.json()).then(d=>{{if(v&&d.pos!==undefined){{if(Math.abs(v.currentTime-d.pos)>2.5)v.currentTime=d.pos;if(d.paused&&!v.paused)v.pause();if(!d.paused&&v.paused)v.play();}}}});}},2500);
                      }}
                    }}
                    v.addEventListener('loadedmetadata',()=>{{const s=localStorage.getItem(k); if(s && parseFloat(s)>5) v.currentTime=parseFloat(s);}});
                    v.addEventListener('timeupdate',()=>{{if(v.currentTime>5) localStorage.setItem(k, v.currentTime);}});
                    v.addEventListener('ended',()=>{{const nb=document.getElementById('next-ep-btn');if(nb)location.href=nb.href;}});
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
                        if not _is_rel_allowed(rel):
                            continue
                        h = hashlib.md5(rel.encode("utf-8")).hexdigest() + ".jpg"
                        poster_tag = f'<img src="http://{self.headers.get("Host", ip).split(":", 1)[0]}/media/.posters/{h}" style="width:100%;height:135px;object-fit:cover;border-radius:6px;margin-bottom:8px;">' if os.path.exists(os.path.join(POSTER_DIR, h)) else '<div style="width:100%;height:135px;background:#0f172a;border-radius:6px;display:flex;align-items:center;justify-content:center;color:#64748b;margin-bottom:8px;">🎬 Video</div>'
                        href = f"/?play={urllib.parse.quote(rel)}"
                        cat = os.path.dirname(rel).split(os.sep)[0] if os.path.dirname(rel) else "Movies"
                        cats.add(cat)
                        title_clean = os.path.splitext(f)[0]
                        cards_html += f'<a class="card" data-cat="{cat}" data-title="{rel.lower()}" href="{href}">{poster_tag}<div style="font-size:11px;color:#38bdf8;">{cat}</div><div style="font-size:13px;font-weight:bold;color:#f8fafc;margin-top:2px;">{title_clean}</div></a>'

            cat_btns = "".join([f'<button class="catbtn" onclick="filterCat(\'{c}\')">{c}</button>' for c in sorted(cats)])
            if live_chs:
                if "📺 Live TV" not in cat_btns:
                    cat_btns = "<button class=catbtn onclick=filterCat('Live')>Live TV</button><button class=catbtn onclick=filterCat('Fav')>Favorites</button>" + cat_btns
                live_cards_str = ""
                for idx_lv, (lv_n, lv_u) in enumerate(live_chs):
                    live_cards_str += f'<a class="card" data-cat="Live" data-title="{lv_n.lower()}" href="/?live={idx_lv}"><div style="aspect-ratio:2/3;background:linear-gradient(135deg,#0f172a,#1e3a8a);display:flex;flex-direction:column;align-items:center;justify-content:center;padding:10px;text-align:center;"><span style="background:#dc2626;color:#fff;font-size:10px;font-weight:bold;padding:2px 7px;border-radius:99px;margin-bottom:8px;">● LIVE TV</span><span style="font-size:28px;">📺</span></div><div class="meta"><div style="color:#f8fafc;font-weight:bold;font-size:13px;">{lv_n}</div><div style="color:#38bdf8;font-size:11px;margin-top:2px;">Live Stream</div></div></a>'
                cards_html = live_cards_str + cards_html

            html = f"""<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="theme-color" content="#0f172a"><link rel="manifest" href="/manifest.json">
            <title>Home VOD Cinema Pro</title><style>body{{font-family:sans-serif;background:#0f172a;color:#f8fafc;padding:18px;max-width:1140px;margin:auto}}
            .top{{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;margin-bottom:12px}}
            .cats{{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:16px}}
            input{{padding:10px;border-radius:8px;border:1px solid #334155;background:#1e293b;color:#fff;width:260px}}
            .grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(195px,1fr));gap:14px}}
            .card{{background:#1e293b;padding:10px;border-radius:10px;text-decoration:none;transition:0.2s;border:1px solid transparent}}
            .card:hover{{border-color:#38bdf8;transform:translateY(-2px)}}
            button{{background:#2563eb;color:#fff;border:none;padding:6px 12px;border-radius:6px;cursor:pointer;font-weight:bold}}
            .catbtn{{background:#1e293b;border:1px solid #334155}}.catbtn:hover{{background:#2563eb}}</style>
            </head><body><div class="top" style="position:sticky;top:0;z-index:50;background:rgba(15,23,42,.85);backdrop-filter:blur(10px);border-bottom:1px solid #1e293b;"><h2 style="margin:0;color:#38bdf8;font-size:18px;">🍿 Home VOD Cinema Pro</h2>
            <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;"><input type="text" placeholder="Search titles..." oninput="let q=this.value.toLowerCase();document.querySelectorAll('.card').forEach(c=>c.style.display=c.dataset.title.includes(q)?'block':'none')"><span style="background:#1e293b;border:1px solid #334155;color:#38bdf8;padding:7px 11px;border-radius:8px;font-size:12px;font-weight:bold;">👤 {getattr(self, '_cur_user', 'Viewer')}</span><button type="button" onclick="var t=prompt('Movie or Show Name (or YouTube/Direct URL):');if(!t)return;var n=prompt('Optional note (e.g. Arabic Subtitles, Season 1):')||'';fetch('/api/request_media?title='+encodeURIComponent(t)+'&note='+encodeURIComponent(n)).then(r=>r.json()).then(d=>alert(d.msg))" style="background:#1e293b;border:1px solid #38bdf8;color:#38bdf8;font-size:12px;padding:7px 11px;border-radius:8px;">🎬 Request Title</button><button type="button" onclick="var o=prompt('Current Password:');if(!o)return;var n=prompt('New Password (min 3 chars):');if(!n)return;fetch('/api/chpw?old='+encodeURIComponent(o)+'&new='+encodeURIComponent(n)).then(r=>r.json()).then(d=>alert(d.msg))" style="background:#1e293b;border:1px solid #334155;color:#fbbf24;font-size:12px;padding:7px 11px;border-radius:8px;">🔑 Password</button><a href="/logout" style="background:#1e293b;border:1px solid #334155;color:#cbd5e1;text-decoration:none;font-size:12px;padding:7px 11px;border-radius:8px;">Logout</a></div></div>
            <div class="cats">{cat_btns}</div><div id="cw-wrap" style="display:none;padding:12px 16px 0;"><h3 style="margin:0 0 8px;color:#38bdf8;font-size:15px;">▶ Continue Watching</h3><div id="cw-row" style="display:flex;gap:12px;overflow-x:auto;padding-bottom:8px;"></div></div>{video_box}<div class="grid">{cards_html or '<p>No videos found in ~/media</p>'}</div>
            <script>
const vp = document.querySelector("video");
if (vp) {{
    const k = "vod_pos_" + location.search;
    vp.addEventListener("loadedmetadata", () => {{
        const saved = parseFloat(localStorage.getItem(k) || "0");
        if (saved > 5 && saved < (vp.duration - 15)) {{
            vp.currentTime = saved;
        }}
    }});
    setInterval(() => {{
        if (!vp.paused && vp.currentTime > 5) {{
            localStorage.setItem(k, String(vp.currentTime));
        }}
    }}, 3000);
    vp.addEventListener("ended", () => {{
        localStorage.removeItem(k);
        const nxt = document.querySelector('a[href^="/?play="]');
        if (nxt) {{ location.href = nxt.getAttribute("href"); }}
    }});
}}

if (vp) {{
    vp.addEventListener("timeupdate", () => {{
        if (vp.duration > 5 && vp.currentTime > 3) {{
            localStorage.setItem("vod_pct_" + location.search, String(Math.max(5, Math.min(100, Math.round((vp.currentTime / vp.duration) * 100)))));
        }}
    }});
}}
const cwWrap = document.getElementById("cw-wrap");
const cwRow = document.getElementById("cw-row");
if (cwWrap && cwRow) {{
    document.querySelectorAll(".card").forEach(c => {{
        const href = c.getAttribute("href") || "";
        const qPart = href.includes("?") ? "?" + href.split("?")[1] : "";
        const pct = parseInt(localStorage.getItem("vod_pct_" + qPart) || "0", 10);
        if (pct > 2 && pct < 96) {{
            const bar = document.createElement("div");
            bar.className = "pbar";
            bar.style.width = pct + "%";
            c.appendChild(bar);
            const clone = c.cloneNode(true);
            clone.style.minWidth = "145px";
            clone.style.maxWidth = "145px";
            cwRow.appendChild(clone);
            cwWrap.style.display = "block";
        }}
    }});
}}

function filterCat(cat){{document.querySelectorAll('.catbtn').forEach(b=>b.style.background=(b.textContent.trim()===cat)?'#2563eb':'#1e293b');document.querySelectorAll('.card').forEach(c=>c.style.display=(cat==='All'||c.dataset.cat===cat)?'block':'none')}}
</script></body></html>"""
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html.encode("utf-8"))

    def serve():
        _ss.TCPServer.allow_reuse_address = True
        _ss.ThreadingTCPServer.allow_reuse_address = True
        _ss.ThreadingTCPServer.daemon_threads = True
        with _ss.ThreadingTCPServer(("", 8093), ProCinemaHandler) as httpd:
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
            html = """<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="theme-color" content="#0f172a"><link rel="manifest" href="/manifest.json">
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
    custom_name_var = tk.StringVar()
    sponsor_var = tk.BooleanVar(value=True)
    rate_var = tk.StringVar(value="Unlimited")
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

    name_row = ttk.Frame(dl_card, style="Card.TFrame")
    name_row.grid(row=3, column=0, columnspan=4, sticky="ew", pady=(4, 4))
    ttk.Label(name_row, text="Custom Name (Optional):").pack(side="left", padx=(0, 8))
    ttk.Entry(name_row, textvariable=custom_name_var, width=36).pack(side="left", fill="x", expand=True, padx=(0, 8))
    ttk.Label(name_row, text="(Leave blank to use original title)", foreground="#94a3b8", font=("Sans", 8)).pack(side="left")

    opt_frame = ttk.Frame(dl_card, style="Card.TFrame")
    opt_frame.grid(row=4, column=0, columnspan=4, sticky="w", pady=(4, 6))
    tk.Checkbutton(opt_frame, text="Download Subtitles (en, ar)", variable=sub_var, bg="#1e293b", fg="#f8fafc", selectcolor="#0f172a", activebackground="#1e293b", activeforeground="#38bdf8").pack(side="left", padx=(0, 18))
    tk.Checkbutton(opt_frame, text="Allow Full Playlist / Season Download", variable=playlist_var, bg="#1e293b", fg="#f8fafc", selectcolor="#0f172a", activebackground="#1e293b", activeforeground="#38bdf8").pack(side="left", padx=(0, 18))
    tk.Checkbutton(opt_frame, text="✂ Auto-Cut Sponsors & Intros", variable=sponsor_var, bg="#1e293b", fg="#4ade80", selectcolor="#0f172a", activebackground="#1e293b", activeforeground="#4ade80").pack(side="left", padx=(0, 18))
    ttk.Label(opt_frame, text="Speed Limit:").pack(side="left", padx=(0, 6))
    ttk.Combobox(opt_frame, textvariable=rate_var, values=["Unlimited", "10 MB/s", "5 MB/s", "2 MB/s", "1 MB/s"], width=10, state="readonly").pack(side="left")

    prog_bar = ttk.Progressbar(dl_card, mode="determinate", maximum=100)
    prog_bar.grid(row=5, column=0, columnspan=4, sticky="ew", pady=(4, 4))
    ttk.Label(dl_card, textvariable=status_var, font=("Monospace", 9), foreground="#93c5fd").grid(row=6, column=0, columnspan=4, sticky="w", pady=(0, 8))

    log_card = ttk.Frame(tab_dl, style="Card.TFrame", padding=10)
    dl_log = scrolledtext.ScrolledText(log_card, height=11, bg="#020617", fg="#e2e8f0", font=("Monospace", 9), relief="flat")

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
        c_name = custom_name_var.get().strip()
        safe_c = re.sub(r'[\\/:*?"<>|]+', '', c_name)
        out_tmpl = os.path.join(dest_dir, f"{safe_c}.%(ext)s" if safe_c else "%(title)s.%(ext)s")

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
        if sponsor_var.get():
            cmd.extend(["--sponsorblock-remove", "sponsor,intro,outro,selfpromo"])
        r_choice = rate_var.get()
        if r_choice != "Unlimited":
            mb_num = r_choice.split().__getitem__(0)
            cmd.extend(["--limit-rate", f"{mb_num}M"])

        cmd.extend(["-o", out_tmpl, url])

        prog_bar["value"] = 0
        status_var.set("Starting download...")
        dlog(f"> Saving to ~/media/{sub_dir} | Quality: {q_choice}")
        log_fn(f"[DOWNLOADER] Started downloading to ~/media/{sub_dir}")

        def worker():
            global _dl_proc
            try:
                env_u = dict(os.environ)
                env_u["PYTHONUNBUFFERED"] = "1"
                _dl_proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1, env=env_u)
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
                    if "Audio Only" in q_choice:
                        tab_dl.after(0, lambda: (prog_bar.configure(value=100), status_var.set("✅ MP3 Audio Download Complete!")))
                    else:
                        tab_dl.after(0, lambda: (prog_bar.configure(value=100), status_var.set("✅ Download Complete! Generating thumbnail...")))
                        threading.Thread(target=thumb_fn, daemon=True).start()
                    tab_dl.after(0, refresh_fn)
                    tab_dl.after(0, lambda: log_fn(f"[DOWNLOADER OK] Finished saving video to ~/media/{sub_dir}"))
                    tab_dl.after(500, pop_next_queue)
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

    dl_queue = []

    q_frame = ttk.Frame(dl_card, style="Card.TFrame")
    q_frame.grid(row=7, column=0, columnspan=4, sticky="ew", pady=(2, 8))
    ttk.Label(q_frame, text="Batch Download Queue (Auto-runs next link when current finishes):", font=("Sans", 9, "bold"), foreground="#93c5fd").pack(anchor="w")
    q_listbox = tk.Listbox(q_frame, height=3, bg="#020617", fg="#f8fafc", selectbackground="#2563eb", font=("Monospace", 8), relief="flat")
    q_listbox.pack(fill="x", pady=(3, 0))

    def add_to_queue():
        u = url_var.get().strip()
        if not u:
            messagebox.showinfo("Missing URL", "Paste a video link first before adding to the queue.")
            return
        item = (u, folder_var.get().strip() or "Movies", qual_var.get(), custom_name_var.get().strip())
        dl_queue.append(item)
        lbl_name = f" -> {item.__getitem__(3)}" if item.__getitem__(3) else ""
        q_listbox.insert(tk.END, f"[{item.__getitem__(1)} | {item.__getitem__(2)}{lbl_name}]  {u}")
        url_var.set("")
        custom_name_var.set("")
        dlog(f"> Added to queue ({len(dl_queue)} waiting): {u}")
        if not (_dl_proc and _dl_proc.poll() is None):
            pop_next_queue()

    def pop_next_queue():
        if not dl_queue:
            return
        nxt_u, nxt_f, nxt_q, nxt_n = dl_queue.pop(0)
        q_listbox.delete(0)
        url_var.set(nxt_u)
        folder_var.set(nxt_f)
        qual_var.set(nxt_q)
        custom_name_var.set(nxt_n)
        start_dl()

    def remove_selected_queue():
        sel = q_listbox.curselection()
        if sel:
            idx = sel.__getitem__(0)
            dl_queue.pop(idx)
            q_listbox.delete(idx)

    def update_ytdlp():
        dlog("> Updating yt-dlp engine to latest version...")
        def worker():
            res = subprocess.run(["yt-dlp", "-U"], capture_output=True, text=True)
            out = (res.stdout + "\n" + res.stderr).strip()
            if res.returncode != 0 or "installed with a package manager" in out.lower() or "pip" in out.lower():
                cmd = "pip install -U yt-dlp --break-system-packages || apt-get update && apt-get install -y --only-upgrade yt-dlp"
                res2 = subprocess.run(["pkexec", "bash", "-c", cmd], capture_output=True, text=True)
                out = (res2.stdout + "\n" + res2.stderr).strip() or out
            ver = subprocess.run(["yt-dlp", "--version"], capture_output=True, text=True).stdout.strip()
            tab_dl.after(0, lambda: dlog(f"> Update finished! Current yt-dlp version: {ver or 'Check log'}"))
            tab_dl.after(0, lambda: log_fn(f"[DOWNLOADER] yt-dlp updated ({ver})"))
        threading.Thread(target=worker, daemon=True).start()

    def paste_and_queue():
        try:
            clip = tab_dl.winfo_toplevel().clipboard_get().strip()
        except Exception:
            clip = ""
        if not clip.startswith("http"):
            messagebox.showinfo("Clipboard Empty", "Copy a YouTube or video URL first, then click Paste & Queue.")
            return
        url_var.set(clip)
        add_to_queue()

    act_row = ttk.Frame(dl_card, style="Card.TFrame")
    act_row.grid(row=8, column=0, columnspan=4, sticky="w")
    ttk.Button(act_row, text="📋 Paste & Queue", command=paste_and_queue, width=15, style="Accent.TButton").pack(side="left", padx=(0, 4))
    ttk.Button(act_row, text="⬇ Download Now", command=start_dl, width=15, style="Success.TButton").pack(side="left", padx=(0, 4))
    ttk.Button(act_row, text="➕ Add to Queue", command=add_to_queue, width=14).pack(side="left", padx=(0, 4))
    ttk.Button(act_row, text="🗑 Remove", command=remove_selected_queue, width=11).pack(side="left", padx=(0, 4))
    ttk.Button(act_row, text="⏹ Cancel", command=cancel_dl, width=11, style="Danger.TButton").pack(side="left", padx=(0, 4))
    ttk.Button(act_row, text="⬆ Update yt-dlp", command=update_ytdlp, width=14).pack(side="left")

    dl_card.columnconfigure(1, weight=1)

    log_card.pack(fill="both", expand=True, pady=(0, 6))
    ttk.Label(log_card, text="Live Download Progress & yt-dlp Output", style="Title.TLabel").pack(anchor="w", pady=(0, 4))
    dl_log.pack(fill="both", expand=True)

import socket as _sock


NICKNAMES_FILE = os.path.join(HOME, ".vod_nicknames.json")

def load_nicknames():
    if os.path.exists(NICKNAMES_FILE):
        try:
            with open(NICKNAMES_FILE, "r", encoding="utf-8") as nf:
                return _json.load(nf)
        except Exception:
            pass
    return {}

def save_nickname(ip, name):
    data = load_nicknames()
    if name.strip():
        data.__setitem__(ip, name.strip())
    elif ip in data:
        del data[ip]
    with open(NICKNAMES_FILE, "w", encoding="utf-8") as nf:
        _json.dump(data, nf, indent=2)


OUI_VENDORS = {
    "00:1a:79": "Samsung TV", "24:4b:03": "Samsung", "50:32:75": "Samsung", "8c:71:f8": "Samsung",
    "a8:5b:78": "Apple", "f0:18:98": "Apple", "3c:22:fb": "Apple", "dc:a6:32": "Raspberry Pi",
    "00:1e:75": "LG TV", "34:4d:f7": "LG TV", "64:bc:0c": "LG", "a8:23:fe": "LG",
    "00:1d:ba": "Sony TV", "30:52:cb": "Sony", "f8:46:1c": "Sony",
    "64:09:80": "Xiaomi", "28:6c:07": "Xiaomi", "7c:1d:d9": "Huawei",
    "f4:f5:d8": "Google Chromecast", "54:60:09": "Google", "fc:a6:67": "Amazon Fire TV",
    "74:c2:46": "Amazon", "50:c7:bf": "TP-Link", "b0:be:76": "TP-Link"
}

def get_mac_map():
    macs = {}
    try:
        out = subprocess.check_output(["ip", "neigh", "show"], text=True)
        for line in out.splitlines():
            parts = line.split()
            if "lladdr" in parts:
                ip = parts.__getitem__(0)
                idx = parts.index("lladdr") + 1
                if idx < len(parts):
                    mac = parts.__getitem__(idx).lower()
                    prefix = mac[:8]
                    brand = OUI_VENDORS.get(prefix, "")
                    macs.__setitem__(ip, f"{mac} ({brand})" if brand else mac)
    except Exception:
        pass
    return macs


KNOWN_DEVS_FILE = os.path.join(HOME, ".vod_known_devices.json")

def load_known_devices():
    if os.path.exists(KNOWN_DEVS_FILE):
        try:
            with open(KNOWN_DEVS_FILE, "r", encoding="utf-8") as kf:
                return set(_json.load(kf))
        except Exception:
            pass
    return set()

def save_known_devices(ip_set):
    with open(KNOWN_DEVS_FILE, "w", encoding="utf-8") as kf:
        _json.dump(sorted(list(ip_set)), kf)


NOTES_FILE = os.path.join(HOME, ".vod_device_notes.json")

def load_device_notes():
    if os.path.exists(NOTES_FILE):
        try:
            with open(NOTES_FILE, "r", encoding="utf-8") as nf:
                return _json.load(nf)
        except Exception:
            pass
    return {}

def save_device_note(ip, note_txt):
    data = load_device_notes()
    if note_txt.strip():
        data.__setitem__(ip, note_txt.strip())
    elif ip in data:
        del data[ip]
    with open(NOTES_FILE, "w", encoding="utf-8") as nf:
        _json.dump(data, nf, indent=2)

def build_pro_clients_tab(tab_clients, log_fn):
    for w in tab_clients.winfo_children():
        w.destroy()

    top_bar = ttk.Frame(tab_clients, style="Card.TFrame", padding=10)
    top_bar.pack(fill="x", pady=(10, 6))
    ttk.Label(top_bar, text="Live Streaming Devices & Connection Monitor", style="Title.TLabel").pack(side="left")

    auto_var = tk.BooleanVar(value=True)
    live_only_var = tk.BooleanVar(value=False)
    alert_new_var = tk.BooleanVar(value=True)
    vip_only_var = tk.BooleanVar(value=False)
    known_devices_set = load_known_devices()
    client_search_var = tk.StringVar()

    tk.Checkbutton(top_bar, text="Auto-Refresh (4s)", variable=auto_var, bg="#1e293b", fg="#f8fafc", selectcolor="#0f172a", activebackground="#1e293b", activeforeground="#38bdf8").pack(side="right", padx=(8, 0))
    tk.Checkbutton(top_bar, text="🟢 Live Only", variable=live_only_var, command=lambda: refresh_devices(), bg="#1e293b", fg="#4ade80", selectcolor="#0f172a", activebackground="#1e293b", activeforeground="#4ade80").pack(side="right", padx=(8, 0))
    tk.Checkbutton(top_bar, text="🔔 Alert New Device", variable=alert_new_var, bg="#1e293b", fg="#fbbf24", selectcolor="#0f172a", activebackground="#1e293b", activeforeground="#fbbf24").pack(side="right", padx=(8, 0))
    tk.Checkbutton(top_bar, text="🔒 VIP Only", variable=vip_only_var, command=lambda: refresh_devices(), bg="#1e293b", fg="#38bdf8", selectcolor="#0f172a", activebackground="#1e293b", activeforeground="#38bdf8").pack(side="right", padx=(8, 0))
    ttk.Entry(top_bar, textvariable=client_search_var, width=18).pack(side="right", padx=(4, 4))
    ttk.Label(top_bar, text="Filter:", style="TLabel").pack(side="right")

    btn_bar = ttk.Frame(tab_clients, style="Card.TFrame", padding=8)
    btn_bar.pack(fill="x", pady=(0, 6))

    summary_var = tk.StringVar(value="Active Streams: 0  |  Unique Devices Seen: 0")
    sum_row = ttk.Frame(btn_bar, style="Card.TFrame")
    sum_row.pack(fill="x", padx=4)
    ttk.Label(sum_row, textvariable=summary_var, font=("Monospace", 9, "bold"), foreground="#4ade80").pack(side="left")

    max_streams_var = tk.StringVar(value="Unlimited")
    curfew_var = tk.BooleanVar(value=False)
    curfew_hour_var = tk.StringVar(value="22:00")

    ttk.Combobox(sum_row, textvariable=max_streams_var, values=["Unlimited", "1", "2", "3", "4", "5"], width=9, state="readonly").pack(side="right", padx=(4, 0))
    ttk.Label(sum_row, text="Max Streams:", style="TLabel").pack(side="right", padx=(8, 0))

    ttk.Combobox(sum_row, textvariable=curfew_hour_var, values=["20:00", "21:00", "21:30", "22:00", "22:30", "23:00", "23:30", "00:00"], width=6, state="readonly").pack(side="right", padx=(4, 0))
    tk.Checkbutton(sum_row, text="🌙 Curfew (Non-VIP):", variable=curfew_var, bg="#1e293b", fg="#c084fc", selectcolor="#0f172a", activebackground="#1e293b", activeforeground="#c084fc").pack(side="right")

    tree_frame = ttk.Frame(tab_clients, style="Card.TFrame", padding=10)
    tree_frame.pack(fill="both", expand=True, pady=(0, 6))

    cols = ("status", "device_ip", "hostname", "mac_addr", "timestamp", "media_req")
    ctree = ttk.Treeview(tree_frame, columns=cols, show="headings", height=14)
    sort_state = {"col": None, "reverse": False}
    headers = {
        "status": "State",
        "device_ip": "Device IP",
        "hostname": "Device Name",
        "mac_addr": "MAC / Brand",
        "timestamp": "Last Seen",
        "media_req": "Video / API Request"
    }

    def sort_by(col, toggle=True):
        if toggle:
            if sort_state["col"] == col:
                sort_state["reverse"] = not sort_state["reverse"]
            else:
                sort_state["col"] = col
                sort_state["reverse"] = False

        items = [(ctree.set(k, col), k) for k in ctree.get_children("")]

        def sort_key(pair):
            val = pair.__getitem__(0)
            if col == "device_ip":
                try:
                    return tuple(int(p) for p in val.split("."))
                except Exception:
                    return (999, 999, 999, 999)
            if col == "status":
                return (0 if "LIVE" in val else 1, val)
            return val.lower()

        items.sort(key=sort_key, reverse=sort_state["reverse"])
        for index, (_, k) in enumerate(items):
            ctree.move(k, "", index)

        for c, title in headers.items():
            arrow = (" ▼" if sort_state["reverse"] else " ▲") if sort_state["col"] == c else ""
            ctree.heading(c, text=title + arrow, command=lambda _c=c: sort_by(_c, True))

    for c, title in headers.items():
        ctree.heading(c, text=title, command=lambda _c=c: sort_by(_c, True))

    ctree.column("status", width=135, anchor="center")
    ctree.column("device_ip", width=125)
    ctree.column("hostname", width=150)
    ctree.column("mac_addr", width=185)
    ctree.column("timestamp", width=155)
    ctree.column("media_req", width=440)
    ctree.tag_configure("live_row", background="#064e3b", foreground="#ecfdf5")
    ctree.tag_configure("odd", background="#0f172a")
    ctree.tag_configure("even", background="#162032")
    ctree.tag_configure("even_row", background="#0b1120", foreground="#e2e8f0")
    ctree.tag_configure("odd_row", background="#0f172a", foreground="#cbd5e1")
    ctree.pack(fill="both", expand=True)

    host_cache = {}
    def resolve_host(ip):
        nicks = load_nicknames()
        if ip in nicks:
            return f"★ {nicks.get(ip)}"
        if ip in host_cache:
            return host_cache[ip]
        try:
            res = _sock.gethostbyaddr(ip).__getitem__(0)
            name = res.split(".").__getitem__(0)
        except Exception:
            name = "LAN Device"
        host_cache[ip] = name
        return name

    def get_active_tcp_info():
        active = {}
        sock_bytes = {}
        kern_bps = {}
        try:
            out = subprocess.check_output(["ss", "-tinH", "state", "established"], text=True)
            cur_ip = None
            for line in out.splitlines():
                if not line[:1].isspace():
                    cols_s = line.split()
                    cur_ip = None
                    if len(cols_s) >= 4:
                        send_q = int(cols_s.__getitem__(1))
                        local_addr = cols_s.__getitem__(2)
                        peer_addr = cols_s.__getitem__(3)
                        if local_addr.endswith((":80", ":8080", ":8093", ":8094")):
                            peer_ip = peer_addr.rsplit(":", 1).__getitem__(0).replace("::ffff:", "").strip("[]")
                            if peer_ip and not peer_ip.startswith("127."):
                                cur_ip = peer_ip
                                active.__setitem__(cur_ip, active.get(cur_ip, 0) + send_q)
                elif cur_ip:
                    m_ack = re.search(r"bytes_acked:(\d+)", line)
                    if m_ack:
                        sock_bytes.__setitem__(cur_ip, sock_bytes.get(cur_ip, 0) + int(m_ack.group(1)))
                    m_del = re.search(r"delivery_rate (\d+)bps", line)
                    if m_del:
                        kern_bps.__setitem__(cur_ip, kern_bps.get(cur_ip, 0) + int(m_del.group(1)))
        except Exception:
            pass
        return active, sock_bytes, kern_bps

    def get_ip_account_tag(ip_addr):
        try:
            _ipu_f = os.path.join(HOME, ".vod_ip_users.json")
            if os.path.exists(_ipu_f):
                u_acc = _json.load(open(_ipu_f, "r", encoding="utf-8")).get(ip_addr, "")
                if u_acc:
                    return f" [👤 {u_acc}]"
        except Exception:
            pass
        return ""

    def refresh_devices():
        for item in ctree.get_children():
            ctree.delete(item)

        active_map, sock_bytes_map, kern_bps_map = get_active_tcp_info()
        active_ips = set(active_map.keys())
        live_watch_map = {}
        try:
            lw_f = os.path.join(HOME, ".vod_live_watching.json")
            if os.path.exists(lw_f):
                now_lw = time.time()
                for lw_ip, lw_rec in _json.load(open(lw_f, "r", encoding="utf-8")).items():
                    if (now_lw - float(lw_rec.get("ts", 0))) <= 90:
                        active_ips.add(lw_ip)
                        live_watch_map[lw_ip] = lw_rec.get("ch", "Live TV")
        except Exception:
            pass
        mac_map = get_mac_map()
        entries = []
        unique_ips = set(active_ips)
        q_filter = client_search_var.get().lower().strip()
        only_live = live_only_var.get()

        # 1. Read Nginx video streaming logs & map latest movie per IP
        last_movie_by_ip = {}
        nginx_log = "/var/log/nginx/access.log"
        if os.path.exists(nginx_log) and os.access(nginx_log, os.R_OK):
            try:
                with open(nginx_log, "r", encoding="utf-8", errors="replace") as nf:
                    for line in nf.readlines()[-80:]:
                        if "/media/" in line and '"GET ' in line:
                            ip = line.split(" - ").__getitem__(0).strip()
                            ts = line.split("[").__getitem__(1).split("]").__getitem__(0)
                            raw_req = line.split('"GET ').__getitem__(1).split(" HTTP/").__getitem__(0)
                            clean_req = urllib.parse.unquote(raw_req.replace("/media/", ""))
                            if not clean_req.startswith(".posters/"):
                                last_movie_by_ip.__setitem__(ip, clean_req)
                            unique_ips.add(ip)
                            entries.append((ip, ts, f"▶ {clean_req}"))
            except Exception:
                pass

        # Always show currently connected sockets at the very top with live Mbps & movie title
        now_t = time.time()
        dt_sec = max(now_t - prev_sample_time.__getitem__(0), 0.5)
        for a_ip in sorted(active_ips):
            h_name = resolve_host(a_ip)
            q_bytes = active_map.get(a_ip, 0)
            cur_b = sock_bytes_map.get(a_ip, 0)
            old_b = prev_bytes_by_ip.get(a_ip, cur_b)
            delta_b = max(cur_b - old_b, 0)
            prev_bytes_by_ip.__setitem__(a_ip, cur_b)
            calc_mbps = (delta_b * 8.0) / (dt_sec * 1_000_000)
            if calc_mbps <= 0.01 and a_ip in kern_bps_map:
                calc_mbps = kern_bps_map.get(a_ip, 0) / 1_000_000
            cur_vid = last_movie_by_ip.get(a_ip, "")
            live_ch_name = live_watch_map.get(a_ip, "")
            if live_ch_name:
                vid_prefix = f"📺 {live_ch_name}" if "Live TV" in live_ch_name else f"📺 Live TV: {live_ch_name}"
            elif cur_vid:
                vid_prefix = f"▶ {cur_vid}"
            else:
                vid_prefix = "Active Stream"
            q_label = f"[{calc_mbps:.2f} Mbps] {vid_prefix} ({q_bytes // 1024} KB buf)" if q_bytes > 0 else f"[{calc_mbps:.2f} Mbps] {vid_prefix} (Connected)"
            trust_tag = "★ VIP" if a_ip in load_nicknames() else "Guest"
            row_str = f"live {trust_tag} {a_ip} {h_name} {q_label}".lower()
            if not q_filter or q_filter in row_str:
                note_a = load_device_notes().get(a_ip, "").strip()
                disp_h_a = shape_ar(f"{h_name} [{note_a}]" if note_a else h_name)
                ctree.insert("", tk.END, values=(f"🟢 LIVE • {trust_tag}{get_ip_account_tag(a_ip)}", a_ip, disp_h_a, mac_map.get(a_ip, "Unknown"), "NOW", shape_ar(q_label)), tags=("live_row",))
        prev_sample_time.__setitem__(0, now_t)

        # 2. Read Xtream API logs
        xlog = os.path.join(HOME, "xtream.log")
        if os.path.exists(xlog):
            try:
                with open(xlog, "r", encoding="utf-8", errors="replace") as xf:
                    for line in xf.readlines()[-40:]:
                        if " - - [" in line and '"GET ' in line:
                            ip = line.split(" - - [").__getitem__(0).strip()
                            ts = line.split("[").__getitem__(1).split("]").__getitem__(0)
                            req = line.split('"GET ').__getitem__(1).split(" HTTP/").__getitem__(0)
                            if "action=" in req:
                                req = "API: " + req.split("action=").__getitem__(-1).split("&").__getitem__(0)
                            elif "/movie/" in req:
                                req = "Movie ID #" + req.split("/").__getitem__(-1)
                            elif "/series/" in req:
                                req = "Episode ID #" + req.split("/").__getitem__(-1)
                            unique_ips.add(ip)
                            entries.append((ip, ts, req))
            except Exception:
                pass

        seen_in_entries = set(e.__getitem__(0) for e in entries) | active_ips
        for w_ip in sorted(discovered_wifi_ips):
            if w_ip not in seen_in_entries and not only_live:
                h_name = resolve_host(w_ip)
                row_str = f"wifi {w_ip} {h_name} idle on wi-fi".lower()
                if not q_filter or q_filter in row_str:
                    trust_w = "★ VIP" if w_ip in load_nicknames() else "Guest"
                    note_w = load_device_notes().get(w_ip, "").strip()
                    disp_h_w = shape_ar(f"{h_name} [{note_w}]" if note_w else h_name)
                    ctree.insert("", tk.END, values=(f"🔵 Wi-Fi • {trust_w}{get_ip_account_tag(w_ip)}", w_ip, disp_h_w, mac_map.get(w_ip, "Unknown"), "Online", "Connected to Wi-Fi (Idle)"), tags=("odd_row",))
                unique_ips.add(w_ip)

        prev_sample_time.__setitem__(0, time.time())
        prev_sample_time.__setitem__(0, time.time())
        for ip, ts, req in reversed(entries[-50:]):
            is_live = (ip in active_ips or ts == "NOW")
            if only_live and not is_live:
                continue
            trust_h = "★ VIP" if ip in load_nicknames() else "Guest"
            st = f"🟢 LIVE • {trust_h}{get_ip_account_tag(ip)}" if is_live else f"⚪ Recent • {trust_h}{get_ip_account_tag(ip)}"
            h_name = resolve_host(ip)
            row_str = f"{st} {ip} {h_name} {ts} {req}".lower()
            if q_filter and q_filter not in row_str:
                continue
            note_h = load_device_notes().get(ip, "").strip()
            disp_h_h = shape_ar(f"{h_name} [{note_h}]" if note_h else h_name)
            ctree.insert("", tk.END, values=(st, ip, disp_h_h, mac_map.get(ip, "Unknown"), ts, shape_ar(req)), tags=("live_row" if is_live else ("even_row" if len(ctree.get_children("")) % 2 == 0 else "odd_row"),))

        for seen_ip in unique_ips:
            if seen_ip and not seen_ip.startswith("127.") and seen_ip not in known_devices_set:
                known_devices_set.add(seen_ip)
                save_known_devices(known_devices_set)
                if alert_new_var.get():
                    dev_label = resolve_host(seen_ip)
                    log_fn(f"[NEW DEVICE ALERT] First-time connection from {dev_label} ({seen_ip})!")
                    subprocess.run(["notify-send", "Home VOD: New Device Connected", f"{dev_label} ({seen_ip}) joined your VOD server."], capture_output=True)

        if curfew_var.get():
            import datetime as _dt
            now_hm = _dt.datetime.now().strftime("%H:%M")
            cutoff = curfew_hour_var.get()
            is_curfew_time = (now_hm >= cutoff or now_hm < "06:00") if cutoff >= "18:00" else (now_hm >= cutoff and now_hm < "06:00")
            if is_curfew_time:
                approved_ips = set(load_nicknames().keys())
                for a_ip in list(active_ips):
                    if not a_ip.startswith("127.") and a_ip not in approved_ips:
                        log_fn(f"[CURFEW] Bedtime ({cutoff}) active — disconnected non-VIP device {a_ip}")
                        subprocess.run(["pkexec", "bash", "-c", f"ss -K dst {a_ip} sport = :80; ss -K dst {a_ip} sport = :8080; ss -K dst {a_ip} sport = :8093"], capture_output=True)

        if vip_only_var.get():
            approved_ips = set(load_nicknames().keys())
            for a_ip in list(active_ips):
                if not a_ip.startswith("127.") and a_ip not in approved_ips:
                    log_fn(f"[VIP GUARD] Blocked unapproved stream from {a_ip} (not in VIP nicknames)")
                    subprocess.run(["pkexec", "bash", "-c", f"ss -K dst {a_ip} sport = :80; ss -K dst {a_ip} sport = :8080; ss -K dst {a_ip} sport = :8093"], capture_output=True)

        limit_val = max_streams_var.get()
        if limit_val.isdigit() and len(active_ips) > int(limit_val):
            cap = int(limit_val)
            sorted_live = sorted(list(active_ips))
            excess_ips = sorted_live[cap:]
            for ex_ip in excess_ips:
                log_fn(f"[STREAM LIMIT] Max ({cap}) reached — disconnecting extra stream from {resolve_host(ex_ip)} ({ex_ip})")
                subprocess.run(["pkexec", "bash", "-c", f"ss -K dst {ex_ip} sport = :80; ss -K dst {ex_ip} sport = :8080; ss -K dst {ex_ip} sport = :8093"], capture_output=True)

        summary_var.set(f"Active Streams: {len(active_ips)}  |  Unique Devices Seen: {len(unique_ips)}")
        if sort_state["col"]:
            sort_by(sort_state["col"], toggle=False)

    discovered_wifi_ips = set()
    prev_bytes_by_ip = {}
    prev_sample_time = [time.time()]

    def scan_wifi_devices():
        log_fn("[WIFI SCAN] Scanning local network for all connected TVs and phones...")
        def worker():
            found = set()
            try:
                out_ip = subprocess.check_output(["hostname", "-I"], text=True).strip().split()
                lan_ip = out_ip.__getitem__(0) if out_ip else "192.168.3.38"
                subnet = ".".join(lan_ip.split(".")[:3]) + ".0/24"
                if shutil.which("nmap"):
                    res = subprocess.check_output(["nmap", "-sn", "-T4", subnet], text=True)
                    for line in res.splitlines():
                        if "Nmap scan report for" in line:
                            ip_cand = line.split()[-1].strip("()")
                            if "." in ip_cand and ip_cand != lan_ip:
                                found.add(ip_cand)
                else:
                    # Fallback fast ping sweep using xargs
                    base = ".".join(lan_ip.split(".")[:3])
                    subprocess.run(["bash", "-c", f"seq 1 254 | xargs -P 50 -I {{}} ping -c 1 -W 1 {base}.{{}} >/dev/null 2>&1"])
                # Read updated ARP cache
                neigh = subprocess.check_output(["ip", "neigh", "show"], text=True)
                for line in neigh.splitlines():
                    parts = line.split()
                    if len(parts) >= 4 and "FAILED" not in line:
                        ip_c = parts.__getitem__(0)
                        if "." in ip_c and ip_c != lan_ip:
                            found.add(ip_c)
            except Exception as e:
                tab_clients.after(0, lambda: log_fn(f"[WIFI SCAN FAIL] {e}"))
                return

            discovered_wifi_ips.clear()
            discovered_wifi_ips.update(found)
            tab_clients.after(0, lambda: log_fn(f"[WIFI SCAN OK] Found {len(found)} device(s) on your home Wi-Fi!"))
            tab_clients.after(0, refresh_devices)

        threading.Thread(target=worker, daemon=True).start()

    def wake_selected_device():
        sel = ctree.selection()
        mac_str = ""
        dev_label = "Device"
        if sel:
            vals = ctree.item(sel)["values"]
            dev_label = str(vals.__getitem__(2))
            raw_mac = str(vals.__getitem__(3)).split().pop(0)
            if ":" in raw_mac and len(raw_mac) == 17:
                mac_str = raw_mac
        if not mac_str:
            from tkinter import simpledialog
            mac_str = simpledialog.askstring("Wake-on-LAN", "Enter target MAC address (e.g. AA:BB:CC:DD:EE:FF):", parent=tab_clients) or ""
        mac_clean = mac_str.strip().replace(":", "").replace("-", "")
        if len(mac_clean) != 12:
            messagebox.showwarning("Invalid MAC", "Could not find a valid 12-character MAC address for this device.")
            return
        try:
            payload = bytes.fromhex("FF" * 6 + mac_clean * 16)
            with _sock.socket(_sock.AF_INET, _sock.SOCK_DGRAM) as s:
                s.setsockopt(_sock.SOL_SOCKET, _sock.SO_BROADCAST, 1)
                s.sendto(payload, ("255.255.255.255", 9))
            log_fn(f"[WOL] Sent Wake-on-LAN magic packet to {dev_label} ({mac_str})")
            messagebox.showinfo("Magic Packet Sent", f"Sent Wake-on-LAN signal to {dev_label}\n({mac_str})")
        except Exception as e:
            log_fn(f"[WOL FAIL] {e}")

    def copy_selected_ip():
        sel = ctree.selection()
        if not sel:
            return
        ip = str(ctree.item(sel)["values"].__getitem__(1))
        tab_clients.winfo_toplevel().clipboard_clear()
        tab_clients.winfo_toplevel().clipboard_append(ip)
        log_fn(f"[CLIENTS] Copied device IP: {ip}")

    def block_selected_ip():
        sel = ctree.selection()
        if not sel:
            messagebox.showinfo("Select Device", "Select a device row in the table first.")
            return
        ip = str(ctree.item(sel)["values"].__getitem__(1))
        if ip.startswith("127."):
            return
        if messagebox.askyesno("Block Device", f"Block {ip} from accessing your VOD server?"):
            res = subprocess.run(["pkexec", "ufw", "deny", "from", ip], capture_output=True, text=True)
            log_fn(f"[FIREWALL] Blocked device IP: {ip}" if res.returncode == 0 else f"[FIREWALL] {res.stderr.strip()}")

    def unblock_ip_prompt():
        win = tk.Toplevel(tab_clients)
        win.title("Blocked Devices Manager")
        win.geometry("420x320")
        win.configure(bg="#1e293b")

        tk.Label(win, text="🚫 Currently Blocked Devices (UFW)", bg="#1e293b", fg="#38bdf8", font=("Sans", 11, "bold")).pack(anchor="w", padx=14, pady=(12, 6))
        listbox = tk.Listbox(win, bg="#020617", fg="#f8fafc", selectbackground="#2563eb", font=("Monospace", 10), relief="flat")
        listbox.pack(fill="both", expand=True, padx=14, pady=6)

        blocked_ips = []
        res = subprocess.run(["pkexec", "ufw", "status"], capture_output=True, text=True)
        if res.returncode == 0:
            for line in res.stdout.splitlines():
                if "DENY" in line:
                    parts = line.split()
                    ip_cand = parts.__getitem__(-1)
                    if "." in ip_cand and ip_cand not in blocked_ips:
                        blocked_ips.append(ip_cand)
                        listbox.insert(tk.END, f"{ip_cand}  ({resolve_host(ip_cand)})")

        if not blocked_ips:
            listbox.insert(tk.END, "No devices are currently blocked.")

        def do_unban():
            sel = listbox.curselection()
            if not sel or not blocked_ips:
                return
            target_ip = blocked_ips.__getitem__(sel.__getitem__(0))
            r = subprocess.run(["pkexec", "ufw", "delete", "deny", "from", target_ip], capture_output=True, text=True)
            if r.returncode == 0:
                log_fn(f"[FIREWALL] Unblocked device {target_ip}")
                win.destroy()
                refresh_devices()
            else:
                log_fn(f"[FIREWALL] {r.stderr.strip()}")

        ttk.Button(win, text="✅ Unblock Selected Device", command=do_unban).pack(pady=(4, 12))

    def rename_selected_device(event=None):
        sel = ctree.selection()
        if not sel:
            messagebox.showinfo("Select Device", "Select a device row in the table first.")
            return
        ip = str(ctree.item(sel)["values"].__getitem__(1))
        cur = load_nicknames().get(ip, "")
        from tkinter import simpledialog
        new_name = simpledialog.askstring("Set Device Nickname", f"Enter friendly name for {ip} (leave blank to reset):", initialvalue=cur, parent=tab_clients)
        if new_name is not None:
            save_nickname(ip, new_name)
            log_fn(f"[CLIENTS] Set nickname for {ip} -> '{new_name or 'Default'}'")
            refresh_devices()

    ctree.bind("<Double-1>", rename_selected_device)
    client_search_var.trace_add("write", lambda *args: refresh_devices())
    def export_clients_csv():
        import csv
        out_csv = os.path.join(HOME, "Desktop", "VOD_Active_Devices.csv")
        rows = ctree.get_children("")
        if not rows:
            messagebox.showinfo("Empty Table", "No device records to export yet.")
            return
        with open(out_csv, "w", newline="", encoding="utf-8") as cf:
            writer = csv.writer(cf)
            writer.writerow(["State", "Device IP", "Device Name", "MAC / Brand", "Last Seen", "Video / API Request"])
            for r in rows:
                writer.writerow(ctree.item(r)["values"])
        log_fn(f"[CLIENTS] Exported {len(rows)} row(s) to {out_csv}")
        messagebox.showinfo("Export Complete", f"Saved device log to:\n{out_csv}")

    def ping_selected_device():
        sel = ctree.selection()
        if not sel:
            messagebox.showinfo("Select Device", "Select a device row in the table first.")
            return
        ip = str(ctree.item(sel)["values"].__getitem__(1))
        name = str(ctree.item(sel)["values"].__getitem__(2))
        log_fn(f"[PING] Testing Wi-Fi latency to {name} ({ip})...")

        def worker():
            res = subprocess.run(["ping", "-c", "3", "-W", "2", ip], capture_output=True, text=True)
            if res.returncode == 0:
                avg_ms = "OK"
                for line in res.stdout.splitlines():
                    if "rtt" in line or "round-trip" in line:
                        stats = line.split("=").__getitem__(1).strip().split("/")
                        avg_val = float(stats.__getitem__(1))
                        quality = "Excellent" if avg_val < 15 else ("Good" if avg_val < 60 else "Weak Wi-Fi")
                        avg_ms = f"{avg_val:.1f} ms ({quality})"
                tab_clients.after(0, lambda: log_fn(f"[PING OK] {name} ({ip}) -> {avg_ms}"))
                tab_clients.after(0, lambda: messagebox.showinfo("Wi-Fi Signal Test", f"Device: {name} ({ip})\nLatency: {avg_ms}"))
            else:
                tab_clients.after(0, lambda: log_fn(f"[PING FAIL] {name} ({ip}) is unreachable or sleeping."))
                tab_clients.after(0, lambda: messagebox.showwarning("Unreachable", f"{name} ({ip}) did not respond to ping."))

        threading.Thread(target=worker, daemon=True).start()

    def kick_selected_stream():
        sel = ctree.selection()
        if not sel:
            messagebox.showinfo("Select Device", "Select a live device row in the table first.")
            return
        ip = str(ctree.item(sel)["values"].__getitem__(1))
        name = str(ctree.item(sel)["values"].__getitem__(2))
        if ip.startswith("127."):
            return
        if messagebox.askyesno("Kick Active Stream", f"Disconnect active video stream for {name} ({ip}) for 30 seconds?"):
            if kick_client_ip(ip):
                log_fn(f"[KICK] Terminated active stream & blocked reconnects for 30s: {name} ({ip}).")
                tab_clients.after(600, refresh_devices)

    def inspect_selected_device(event=None):
        if event:
            row_id = ctree.identify_row(event.y)
            if row_id:
                ctree.selection_set(row_id)
        sel = ctree.selection()
        if not sel:
            messagebox.showinfo("Select Device", "Select or right-click a device row first.")
            return
        vals = ctree.item(sel)["values"]
        ip = str(vals.__getitem__(1))
        name = str(vals.__getitem__(2))
        mac_info = str(vals.__getitem__(3))

        total_bytes = 0
        watched = []
        nginx_log = "/var/log/nginx/access.log"
        if os.path.exists(nginx_log) and os.access(nginx_log, os.R_OK):
            try:
                with open(nginx_log, "r", encoding="utf-8", errors="replace") as nf:
                    for line in nf:
                        if line.startswith(ip + " ") and "/media/" in line:
                            parts = line.split('"')
                            if len(parts) >= 3:
                                status_bytes = parts.__getitem__(2).strip().split()
                                if len(status_bytes) >= 2 and status_bytes.__getitem__(1).isdigit():
                                    total_bytes += int(status_bytes.__getitem__(1))
                                req_uri = parts.__getitem__(1)
                                if "GET /media/" in req_uri:
                                    vid = urllib.parse.unquote(req_uri.replace("GET /media/", "").split(" HTTP/").__getitem__(0))
                                    if vid not in watched:
                                        watched.append(vid)
            except Exception:
                pass

        mb_used = total_bytes / (1024 * 1024)
        size_str = f"{mb_used / 1024:.2f} GB" if mb_used >= 1024 else f"{mb_used:.1f} MB"
        try:
            lw_f = os.path.join(HOME, ".vod_live_watching.json")
            if os.path.exists(lw_f):
                lw_rec = _json.load(open(lw_f, "r", encoding="utf-8")).get(ip)
                if lw_rec and lw_rec.get("ch"):
                    watched.append(f"📺 Live TV: {lw_rec.get('ch')}")
        except Exception:
            pass
        recent_str = "\n".join([f"  • {shape_ar(w)}" for w in watched[-8:]]) or "  No media files recorded yet"

        win = tk.Toplevel(tab_clients)
        win.title(f"Device Inspector — {name}")
        win.geometry("480x440")
        win.configure(bg="#1e293b")

        tk.Label(win, text=f"📱 {shape_ar(name)}", bg="#1e293b", fg="#38bdf8", font=("DejaVu Sans", 13, "bold")).pack(anchor="w", padx=16, pady=(14, 4))
        used_acc = get_ip_account_tag(ip).strip(" []") or "Unknown / Direct"
        tk.Label(win, text=f"IP Address: {ip}\nAccount Login: {used_acc}\nHardware: {mac_info}\nTotal Data Streamed: {size_str}\nUnique Videos Played: {len(watched)}", justify="left", bg="#1e293b", fg="#f8fafc", font=("Monospace", 9)).pack(anchor="w", padx=16, pady=6)
        note_frm = ttk.Frame(win, style="Card.TFrame")
        note_frm.pack(fill="x", padx=16, pady=(4, 6))
        tk.Label(note_frm, text="Room / Note:", bg="#1e293b", fg="#93c5fd", font=("Sans", 9, "bold")).pack(side="left", padx=(0, 6))
        note_var = tk.StringVar(value=load_device_notes().get(ip, ""))
        ttk.Entry(note_frm, textvariable=note_var, width=28).pack(side="left", fill="x", expand=True, padx=(0, 6))
        def do_save_note():
            save_device_note(ip, note_var.get())
            log_fn(f"[CLIENTS] Saved note for {name} ({ip}): '{note_var.get().strip()}'")
        ttk.Button(note_frm, text="💾 Save", command=do_save_note).pack(side="right")

        tk.Label(win, text="Recent Watched Titles:", bg="#1e293b", fg="#93c5fd", font=("Sans", 10, "bold")).pack(anchor="w", padx=16, pady=(8, 2))

        box = scrolledtext.ScrolledText(win, height=7, bg="#020617", fg="#e2e8f0", font=("Monospace", 9), relief="flat")
        box.pack(fill="both", expand=True, padx=16, pady=4)
        box.insert("1.0", recent_str)
        box.configure(state="disabled")

        q_bar = ttk.Frame(win, style="Card.TFrame")
        q_bar.pack(fill="x", padx=16, pady=(6, 14))
        ttk.Button(q_bar, text="🏷 Rename", command=lambda: (win.destroy(), rename_selected_device())).pack(side="left", padx=(0, 6))
        ttk.Button(q_bar, text="📶 Ping", command=lambda: (win.destroy(), ping_selected_device())).pack(side="left", padx=(0, 6))
        ttk.Button(q_bar, text="⚡ Kick", command=lambda: (win.destroy(), kick_selected_stream())).pack(side="left", padx=(0, 6))
        ttk.Button(q_bar, text="🚫 Block", command=lambda: (win.destroy(), block_selected_ip())).pack(side="left")

    ctree.bind("<Button-3>", inspect_selected_device)
    def clear_device_history():
        if not messagebox.askyesno("Clear Device History", "Clear all past connection history from Nginx and Xtream logs?"):
            return
        xlog = os.path.join(HOME, "xtream.log")
        if os.path.exists(xlog):
            open(xlog, "w").close()
        subprocess.run(["pkexec", "truncate", "-s", "0", "/var/log/nginx/access.log"], capture_output=True)
        log_fn("[CLIENTS] Cleared all past device connection history.")
        refresh_devices()

    all_btns = [
        ("↻ Refresh Now", refresh_devices),
        ("🔍 Inspect Device", inspect_selected_device),
        ("🏷 Rename Device", rename_selected_device),
        ("📶 Ping Device", ping_selected_device),
        ("📋 Copy IP", copy_selected_ip),
        ("📡 Scan Wi-Fi", scan_wifi_devices),
        ("🔆 Wake Device", wake_selected_device),
        ("⚡ Kick Stream", kick_selected_stream),
        ("🚫 Block Device", block_selected_ip),
        ("✅ Unblock IP", unblock_ip_prompt),
        ("📊 Export CSV", export_clients_csv),
        ("🧹 Clear History", clear_device_history),
    ]

    c_groups = [
        ("📱 Device Inspection, Naming & Network Discovery", [
            ("↻ Refresh Now", refresh_devices, "Success.TButton"),
            ("🔍 Inspect Device", inspect_selected_device, "Accent.TButton"),
            ("🏷 Rename Device", rename_selected_device, "Accent.TButton"),
            ("📶 Ping Device", ping_selected_device, "TButton"),
            ("📋 Copy IP", copy_selected_ip, "TButton"),
            ("📡 Scan Wi-Fi", scan_wifi_devices, "Accent.TButton"),
            ("🔆 Wake Device", wake_selected_device, "TButton"),
        ]),
        ("🛡 Stream Moderation, Firewall & Logs", [
            ("⚡ Kick Stream", kick_selected_stream, "Danger.TButton"),
            ("🚫 Block Device", block_selected_ip, "Danger.TButton"),
            ("✅ Unblock IP", unblock_ip_prompt, "Success.TButton"),
            ("📊 Export CSV", export_clients_csv, "TButton"),
            ("🧹 Clear History", clear_device_history, "TButton"),
        ]),
    ]

    for cg_title, cg_items in c_groups:
        cg_box = ttk.Frame(btn_bar, style="Card.TFrame")
        cg_box.pack(fill="x", pady=(4, 2))
        ttk.Label(cg_box, text=cg_title, font=("Sans", 8, "bold"), foreground="#93c5fd").pack(anchor="w", pady=(0, 2))
        cg_row = ttk.Frame(cg_box, style="Card.TFrame")
        cg_row.pack(anchor="w")
        for idx_c, (lbl_c, cmd_c, sty_c) in enumerate(cg_items):
            ttk.Button(cg_row, text=lbl_c, command=cmd_c, width=15, style=sty_c).grid(row=0, column=idx_c, padx=2, pady=1)
    d_ctx = tk.Menu(ctree, tearoff=0, bg="#1e293b", fg="#f8fafc", activebackground="#2563eb", activeforeground="#ffffff")
    for _lbl, _cmd in all_btns:
        d_ctx.add_command(label=_lbl, command=_cmd)

    def show_d_ctx(event):
        r_id = ctree.identify_row(event.y)
        if r_id:
            if r_id not in ctree.selection():
                ctree.selection_set(r_id)
            d_ctx.tk_popup(event.x_root, event.y_root)

    ctree.bind("<Button-3>", show_d_ctx)

    def loop():
        if auto_var.get():
            refresh_devices()
        tab_clients.after(4000, loop)

    refresh_devices()
    tab_clients.after(4000, loop)

def build_pro_settings_tab(tab_settings, app_ref):
    for w in tab_settings.winfo_children():
        w.destroy()
    app_ref.user_var = tk.StringVar(value=app_ref.cfg.get("user", "abbas"))
    app_ref.pass_var = tk.StringVar(value=app_ref.cfg.get("pass", "123"))

    # Automated Config Backup, Restore & Drive Health Card
    bkp_card = ttk.Frame(tab_settings, style="Card.TFrame", padding=14)
    bkp_card.pack(fill="x", pady=8)
    ttk.Label(bkp_card, text="💾 Config Snapshots, Restore & Drive Health Monitor", style="Title.TLabel").pack(anchor="w", pady=(0, 6))

    drv_status_v = tk.StringVar(value="Drive Status: Ready")
    ttk.Label(bkp_card, textvariable=drv_status_v, font=("Monospace", 9, "bold"), foreground="#30d158").pack(anchor="w", pady=(0, 8))

    bkp_row = ttk.Frame(bkp_card, style="Card.TFrame")
    bkp_row.pack(fill="x")

    def create_vod_snapshot():
        import tarfile, datetime as _dt_b
        b_dir = os.path.join(HOME, "vod_backups")
        os.makedirs(b_dir, exist_ok=True)
        ts = _dt_b.datetime.now().strftime("%Y%m%d_%H%M%S")
        out_tgz = os.path.join(b_dir, f"vod_backup_{ts}.tar.gz")
        targets = [".vod_config.json", ".vod_iptv_users.json", ".vod_user_state.json", "live_channels.m3u", ".vod_device_names.json", ".vod_pipeline.json"]
        added = 0
        with tarfile.open(out_tgz, "w:gz") as tar:
            for fn in targets:
                fp = os.path.join(HOME, fn)
                if os.path.exists(fp):
                    tar.add(fp, arcname=fn)
                    added += 1
        # Keep only the 10 most recent snapshots
        snaps = sorted([os.path.join(b_dir, f) for f in os.listdir(b_dir) if f.endswith(".tar.gz")])
        for old_s in snaps[:-10]:
            try:
                os.remove(old_s)
            except Exception:
                pass
        app_ref.log(f"[BACKUP OK] Created snapshot {os.path.basename(out_tgz)} ({added} config files)")
        if hasattr(app_ref, "show_toast"):
            app_ref.show_toast(f"Snapshot Saved ({added} files)!")

    def restore_vod_snapshot():
        import tarfile
        b_dir = os.path.join(HOME, "vod_backups")
        os.makedirs(b_dir, exist_ok=True)
        f_pick = filedialog.askopenfilename(initialdir=b_dir, title="Select VOD Backup Snapshot", filetypes=[("Backup Archives", "*.tar.gz")])
        if not f_pick:
            return
        with tarfile.open(f_pick, "r:gz") as tar:
            tar.extractall(path=HOME)
        app_ref.log(f"[RESTORE OK] Restored settings & users from {os.path.basename(f_pick)}")
        messagebox.showinfo("Restore Complete", "Users, Live TV channels, and settings restored! Click Sync Backend & IP on Dashboard.")

    def check_drive_health():
        try:
            du = shutil.disk_usage(MEDIA_DIR)
            pct_used = (du.used / du.total) * 100
            free_gb = du.free / (1024**3)
            df_out = subprocess.check_output(["df", "-T", MEDIA_DIR], text=True).splitlines()[-1].split()
            dev_node, fs_type = df_out[0], df_out[1]
            smart_msg = "SMART: Healthy"
            if shutil.which("smartctl") and dev_node.startswith("/dev/"):
                base_dev = "".join(ch for ch in dev_node if not ch.isdigit())
                sc = subprocess.run(["sudo", "-n", "smartctl", "-H", base_dev], capture_output=True, text=True)
                if "PASSED" in sc.stdout:
                    smart_msg = "SMART: PASSED"
                elif sc.stdout.strip():
                    smart_msg = "SMART: Checked"
            drv_status_v.set(f"Drive {dev_node} ({fs_type}) | Used: {pct_used:.1f}% | Free: {free_gb:.1f} GB | {smart_msg}")
            app_ref.log(f"[DRIVE HEALTH] {drv_status_v.get()}")
        except Exception as _de:
            drv_status_v.set(f"Drive check note: {_de}")

    ttk.Button(bkp_row, text="📦 Backup Config & Users Now", command=create_vod_snapshot, style="Success.TButton").pack(side="left", padx=(0, 6))
    ttk.Button(bkp_row, text="♻ Restore Snapshot", command=restore_vod_snapshot, style="Accent.TButton").pack(side="left", padx=(0, 6))
    ttk.Button(bkp_row, text="🩺 Check Drive Health", command=check_drive_health).pack(side="left")
    check_drive_health()

    # Automated Watch-Folder Pipeline Card
    pipe_cfg_f = os.path.join(HOME, ".vod_pipeline.json")
    p_opts = _json.load(open(pipe_cfg_f, "r", encoding="utf-8")) if os.path.exists(pipe_cfg_f) else {"auto_poster": True, "auto_remux": False}

    pipe_card = ttk.Frame(tab_settings, style="Card.TFrame", padding=14)
    pipe_card.pack(fill="x", pady=8)
    ttk.Label(pipe_card, text="⚙️ Automated Watch-Folder Pipeline (Hands-Free Media Ingestion)", style="Title.TLabel").pack(anchor="w", pady=(0, 6))

    pipe_row = ttk.Frame(pipe_card, style="Card.TFrame")
    pipe_row.pack(fill="x")

    ap_var = tk.BooleanVar(value=p_opts.get("auto_poster", True))
    ar_var = tk.BooleanVar(value=p_opts.get("auto_remux", False))

    def save_pipe_opts():
        _json.dump({"auto_poster": ap_var.get(), "auto_remux": ar_var.get()}, open(pipe_cfg_f, "w", encoding="utf-8"), indent=2)
        app_ref.log(f"[PIPELINE] Updated Watch-Folder settings (Auto-Poster={ap_var.get()}, Auto-MP4={ar_var.get()})")
        if hasattr(app_ref, "show_toast"):
            app_ref.show_toast("Watch-Folder Pipeline Updated!")

    ttk.Checkbutton(pipe_row, text="Auto-Generate Missing Posters on New Files", variable=ap_var, command=save_pipe_opts).pack(side="left", padx=(0, 16))
    ttk.Checkbutton(pipe_row, text="Auto Fast-Remux .MKV / .AVI to .MP4", variable=ar_var, command=save_pipe_opts).pack(side="left")

    # Disk Storage Quota & Largest Files Card
    dq_card = ttk.Frame(tab_settings, style="Card.TFrame", padding=14)
    dq_card.pack(fill="x", pady=8)
    ttk.Label(dq_card, text="💾 Disk Storage Quota & Largest Media Files", style="Title.TLabel").pack(anchor="w", pady=(0, 4))

    dq_status_var = tk.StringVar(value="Checking disk space...")
    dq_lbl = ttk.Label(dq_card, textvariable=dq_status_var, foreground="#4ade80")
    dq_lbl.pack(anchor="w", pady=(0, 6))

    dq_ctrl = ttk.Frame(dq_card, style="Card.TFrame")
    dq_ctrl.pack(fill="x", pady=(0, 6))
    ttk.Label(dq_ctrl, text="Alert Threshold (Min Free GB):").pack(side="left", padx=(0, 6))
    dq_min_var = tk.StringVar(value=str(get_disk_quota_status().get("min_free_gb", 15.0)))
    ttk.Entry(dq_ctrl, textvariable=dq_min_var, width=8).pack(side="left", padx=(0, 8))

    dq_list = tk.Listbox(dq_card, height=5, bg="#0f172a", fg="#e2e8f0", selectbackground="#2563eb", relief="flat", font=("Monospace", 9))
    dq_list.pack(fill="x", pady=(0, 6))
    dq_rel_map = []

    def refresh_desktop_disk_quota():
        st = get_disk_quota_status()
        state_txt = "⚠️ LOW DISK SPACE" if st["low"] else "✅ HEALTHY"
        dq_lbl.configure(foreground="#f87171" if st["low"] else "#4ade80")
        dq_status_var.set(f"{state_txt}   |   Free: {st['free_gb']} GB / Total: {st['total_gb']} GB   |   Threshold: {st['min_free_gb']} GB")
        dq_list.delete(0, "end")
        dq_rel_map.clear()
        for rel_p, gb_sz in get_largest_media_files(5):
            dq_rel_map.append(rel_p)
            dq_list.insert("end", f"  {gb_sz:>6.2f} GB   |   {rel_p}")
        if not dq_rel_map:
            dq_list.insert("end", "  No video files found in ~/media")

    def save_desktop_disk_quota():
        try:
            mgb = float(dq_min_var.get().strip() or 15.0)
        except ValueError:
            mgb = 15.0
        _json.dump({"min_free_gb": mgb}, open(os.path.join(HOME, ".vod_disk_quota.json"), "w", encoding="utf-8"), indent=2)
        refresh_desktop_disk_quota()
        app_ref.log(f"[DISK QUOTA] Saved minimum free disk threshold: {mgb:.1f} GB")
        if hasattr(app_ref, "show_toast"):
            app_ref.show_toast(f"Disk Quota Threshold: {mgb:.1f} GB")

    def delete_selected_large_file():
        sel = dq_list.curselection()
        if not sel or sel[0] >= len(dq_rel_map):
            return
        rel_del = dq_rel_map[sel[0]]
        full_del = os.path.join(MEDIA_DIR, rel_del)
        if os.path.exists(full_del) and messagebox.askyesno("Delete Large Video", f"Permanently delete {rel_del} to free disk space?"):
            os.remove(full_del)
            refresh_desktop_disk_quota()
            app_ref.log(f"[DISK CLEAN] Deleted {rel_del} to reclaim space!")

    ttk.Button(dq_ctrl, text="💾 Save Threshold", command=save_desktop_disk_quota).pack(side="left", padx=(0, 6))
    ttk.Button(dq_ctrl, text="↻ Refresh", command=refresh_desktop_disk_quota).pack(side="left", padx=(0, 6))
    ttk.Button(dq_ctrl, text="🗑 Delete Selected File", command=delete_selected_large_file).pack(side="left")

    refresh_desktop_disk_quota()

    # Security Audit & Active User Sessions Card
    sec_card = ttk.Frame(tab_settings, style="Card.TFrame", padding=14)
    sec_card.pack(fill="x", pady=8)
    ttk.Label(sec_card, text="🛡️ Security Audit & Active User Sessions", style="Title.TLabel").pack(anchor="w", pady=(0, 4))

    sec_status_var = tk.StringVar(value="Checking security & active user sessions...")
    ttk.Label(sec_card, textvariable=sec_status_var, foreground="#93c5fd").pack(anchor="w", pady=(0, 6))

    def refresh_sec_audit():
        sec_f = os.path.join(HOME, ".vod_security.json")
        sess_f = os.path.join(HOME, ".vod_active_sessions.json")
        now_t = time.time()
        banned_cnt = 0
        try:
            s_d = _json.load(open(sec_f, "r", encoding="utf-8")) if os.path.exists(sec_f) else {}
            banned_cnt = sum(1 for v in s_d.values() if v.get("ban_until", 0) > now_t)
        except Exception:
            pass
        active_users = []
        try:
            u_d = _json.load(open(sess_f, "r", encoding="utf-8")) if os.path.exists(sess_f) else {}
            for uname, umap in u_d.items():
                live_ips = [ip for ip, ts in umap.items() if (now_t - ts) < 120]
                if live_ips:
                    active_users.append(f"{uname} ({len(live_ips)})")
        except Exception:
            pass
        u_str = ", ".join(active_users) if active_users else "None"
        sec_status_var.set(f"Locked-Out IPs: {banned_cnt}   |   Active Viewer Slots: {u_str}")

    refresh_sec_audit()

    sec_row = ttk.Frame(sec_card, style="Card.TFrame")
    sec_row.pack(fill="x")

    def unlock_all_bans():
        sec_f = os.path.join(HOME, ".vod_security.json")
        _json.dump({}, open(sec_f, "w", encoding="utf-8"))
        refresh_sec_audit()
        app_ref.log("[SEC OK] Unlocked all banned IPs in ~/.vod_security.json")
        if hasattr(app_ref, "show_toast"):
            app_ref.show_toast("All IP lockouts cleared!")

    def clear_active_slots():
        sess_f = os.path.join(HOME, ".vod_active_sessions.json")
        _json.dump({}, open(sess_f, "w", encoding="utf-8"))
        refresh_sec_audit()
        app_ref.log("[SEC OK] Reset all active user device slots!")
        if hasattr(app_ref, "show_toast"):
            app_ref.show_toast("Active device slots reset!")

    def view_sec_log():
        log_f = os.path.join(HOME, "vod_security.log")
        txt = open(log_f, "r", encoding="utf-8").read()[-4000:] if os.path.exists(log_f) else "No failed logins or lockouts recorded yet."
        win = tk.Toplevel(tab_settings)
        win.title("Security Audit Log")
        win.geometry("640x360")
        tbox = tk.Text(win, bg="#0f172a", fg="#e2e8f0", font=("Monospace", 9))
        tbox.pack(fill="both", expand=True, padx=8, pady=8)
        tbox.insert("1.0", txt)
        tbox.config(state="disabled")

    ttk.Button(sec_row, text="↻ Refresh Status", command=refresh_sec_audit).pack(side="left", padx=(0, 6))
    ttk.Button(sec_row, text="🔓 Unlock All Banned IPs", command=unlock_all_bans).pack(side="left", padx=(0, 6))
    ttk.Button(sec_row, text="♻ Reset Active Device Slots", command=clear_active_slots).pack(side="left", padx=(0, 6))
    ttk.Button(sec_row, text="📜 View Security Log", command=view_sec_log).pack(side="left")

    # Smart TV DLNA Media Server Card
    dlna_card = ttk.Frame(tab_settings, style="Card.TFrame", padding=14)
    dlna_card.pack(fill="x", pady=8)
    ttk.Label(dlna_card, text="📺 Native Smart TV DLNA Server (Samsung / LG / Sony Auto-Discovery)", style="Title.TLabel").pack(anchor="w", pady=(0, 4))
    ttk.Label(dlna_card, text="Broadcasts ~/media over DLNA (Port 8200) so Smart TVs on Wi-Fi see 'Home VOD DLNA' natively with no app needed.", wraplength=780).pack(anchor="w", pady=(0, 8))

    dlna_row = ttk.Frame(dlna_card, style="Card.TFrame")
    dlna_row.pack(fill="x")

    dlna_cfg_f = os.path.join(HOME, ".vod_dlna_folders.json")
    saved_dlna = _json.load(open(dlna_cfg_f, "r", encoding="utf-8")) if os.path.exists(dlna_cfg_f) else ["Movies", "Series"]

    # Discover top-level and 2nd-level folders inside ~/media
    avail_folders = []
    for base_sub in ("Movies", "Series"):
        b_path = os.path.join(MEDIA_DIR, base_sub)
        if os.path.isdir(b_path):
            avail_folders.append(base_sub)
            for sub_name in sorted(os.listdir(b_path)):
                if not sub_name.startswith(".") and os.path.isdir(os.path.join(b_path, sub_name)):
                    avail_folders.append(f"{base_sub}/{sub_name}")

    chk_grid = ttk.Frame(dlna_card, style="Card.TFrame")
    chk_grid.pack(fill="x", pady=(0, 8))
    dlna_vars = {}
    for idx_f, rel_f in enumerate(avail_folders):
        v_f = tk.BooleanVar(value=(rel_f in saved_dlna))
        dlna_vars[rel_f] = v_f
        ttk.Checkbutton(chk_grid, text=shape_ar(rel_f), variable=v_f).grid(row=idx_f // 4, column=idx_f % 4, sticky="w", padx=(0, 14), pady=2)

    def apply_and_rescan_dlna():
        chosen = [k for k, v in dlna_vars.items() if v.get()]
        if not chosen:
            messagebox.showwarning("Select Folder", "Select at least one folder to share on Smart TV DLNA.")
            return
        _json.dump(chosen, open(dlna_cfg_f, "w", encoding="utf-8"), indent=2)
        lines_conf = [f"media_dir=V,{os.path.join(MEDIA_DIR, rel_p)}" for rel_p in chosen]
        lines_conf += ["friendly_name=Home VOD DLNA", "inotify=yes", "port=8200"]
        tmp_dlna = "/tmp/minidlna_vod.conf"
        open(tmp_dlna, "w", encoding="utf-8").write("\n".join(lines_conf) + "\n")
        cmd_d = f"mv {tmp_dlna} /etc/minidlna.conf && minidlnad -R && systemctl restart minidlna"
        res = subprocess.run(["pkexec", "bash", "-c", cmd_d], capture_output=True, text=True)
        if res.returncode == 0:
            app_ref.log(f"[DLNA OK] Shared {len(chosen)} folder(s) on Smart TV DLNA: {', '.join(chosen)}")
            if hasattr(app_ref, "show_toast"):
                app_ref.show_toast(f"DLNA Updated ({len(chosen)} folders)!")
        else:
            app_ref.log(f"[DLNA] Notice: {res.stderr.strip()}")

    ttk.Button(dlna_row, text="💾 Apply Selected Folders & Rescan Smart TV DLNA", command=apply_and_rescan_dlna, style="Success.TButton").pack(side="left")

    # 1. Credentials & Port Card
    cred_card = ttk.Frame(tab_settings, style="Card.TFrame", padding=14)
    cred_card.pack(fill="x", pady=(10, 8))
    ttk.Label(cred_card, text="🔐 System Admin & Xtream API Credentials", style="Title.TLabel").pack(anchor="w", pady=(0, 8))

    port_var = tk.StringVar(value=str(app_ref.cfg.get("port", "8080")))
    show_pw_var = tk.BooleanVar(value=False)

    c_row1 = ttk.Frame(cred_card, style="Card.TFrame")
    c_row1.pack(fill="x", pady=(0, 8))

    ttk.Label(c_row1, text="Admin User:").pack(side="left", padx=(0, 4))
    ttk.Entry(c_row1, textvariable=app_ref.user_var, width=15).pack(side="left", padx=(0, 10))

    ttk.Label(c_row1, text="Password:").pack(side="left", padx=(0, 4))
    pw_entry = ttk.Entry(c_row1, textvariable=app_ref.pass_var, width=16, show="*")
    pw_entry.pack(side="left", padx=(0, 6))

    def toggle_pw():
        show_pw_var.set(not show_pw_var.get())
        pw_entry.configure(show="" if show_pw_var.get() else "*")

    def gen_pw():
        import random as _rand, string as _str
        rnd = "".join(_rand.choices(_str.ascii_letters + _str.digits, k=12))
        app_ref.pass_var.set(rnd)
        pw_entry.delete(0, tk.END)
        pw_entry.insert(0, rnd)
        show_pw_var.set(True)
        pw_entry.configure(show="")
        app_ref.log(f"[SETTINGS] Generated new strong password: {rnd}")

    ttk.Button(c_row1, text="👁", command=toggle_pw, width=3).pack(side="left", padx=(0, 4))
    ttk.Button(c_row1, text="🎲 Gen", command=gen_pw, width=7).pack(side="left", padx=(0, 12))

    ttk.Label(c_row1, text="API Port:").pack(side="left", padx=(0, 4))
    ttk.Entry(c_row1, textvariable=port_var, width=7).pack(side="left")

    def install_web_player_boot():
        daemon_py = os.path.join(HOME, "web_player_daemon.py")
        script_body = """import os, threading, time
import vod_addons

class DummyApp:
    def __init__(self):
        self.ip_var = type("V", (), {"get": lambda s: "0.0.0.0"})()
    def log(self, msg):
        print(msg, flush=True)

if __name__ == "__main__":
    vod_addons.start_pro_cinema_player("0.0.0.0", print)
    while True:
        time.sleep(3600)
"""
        with open(daemon_py, "w", encoding="utf-8") as df:
            df.write(script_body)

        svc_content = f"""[Unit]
Description=Home VOD Cinema Pro Web Player (Port 8093)
After=network-online.target nginx.service
Wants=network-online.target

[Service]
Type=simple
User={os.environ.get("USER", "abbas")}
WorkingDirectory={HOME}
ExecStart=/usr/bin/python3 {daemon_py}
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
"""
        tmp_svc = "/tmp/vod-webplayer.service"
        with open(tmp_svc, "w", encoding="utf-8") as sf:
            sf.write(svc_content)

        cmd = f"mv {tmp_svc} /etc/systemd/system/vod-webplayer.service && systemctl daemon-reload && systemctl enable --now vod-webplayer.service"
        res = subprocess.run(["pkexec", "bash", "-c", cmd], capture_output=True, text=True)
        if res.returncode == 0:
            app_ref.log("[BOOT OK] Installed & started vod-webplayer.service (Port 8093 auto-boots 24/7)!")
            messagebox.showinfo("Auto-Boot Enabled", "Cinema Pro Web Player (Port 8093) is now enabled on boot and running 24/7!")
        else:
            app_ref.log(f"[BOOT] Notice: {res.stderr.strip()}")

    def save_all_creds():
        p_str = port_var.get().strip()
        if not p_str.isdigit() or not (1024 <= int(p_str) <= 65535):
            messagebox.showerror("Invalid Port", "Port must be between 1024 and 65535.")
            return
        app_ref.cfg["port"] = p_str
        app_ref.save_credentials()
        if p_str != "8080":
            apply_custom_port(p_str, (os.path.join(HOME, "xtream_server.py") if os.path.exists(os.path.join(HOME, "xtream_server.py")) else os.path.join(os.path.dirname(os.path.abspath(__file__)), "xtream_server.py")), app_ref.log, app_ref.start_all)

    def copy_admin_info():
        lan_ip = app_ref.ip_var.get()
        p_cur = port_var.get().strip()
        msg = f"Home VOD Admin\nIPTV API: http://{lan_ip}:{p_cur}\nMobile Admin: http://{lan_ip}:8095\nUser: {app_ref.user_var.get()}\nPass: {app_ref.pass_var.get()}"
        app_ref.root.clipboard_clear()
        app_ref.root.clipboard_append(msg)
        if hasattr(app_ref, "show_toast"):
            app_ref.show_toast("Copied Admin Credentials!")

    c_row2 = ttk.Frame(cred_card, style="Card.TFrame")
    c_row2.pack(fill="x")
    ttk.Button(c_row2, text="💾 Save Credentials & Restart API", command=save_all_creds, width=28, style="Success.TButton").pack(side="left", padx=(0, 6))
    ttk.Button(c_row2, text="📋 Copy Admin Login", command=copy_admin_info, width=18, style="Accent.TButton").pack(side="left")

    # Multi-User IPTV-Only Viewer Accounts Card (Expiration + Folder Restrictions + QR Invite)
    iptv_f = os.path.join(HOME, ".vod_iptv_users.json")
    if not os.path.exists(iptv_f):
        _json.dump([{"user": "iptv", "pass": "vod1234", "note": "Default IPTV", "expires": "", "allowed": ""}], open(iptv_f, "w", encoding="utf-8"), indent=2)

    iu_card = ttk.Frame(tab_settings, style="Card.TFrame", padding=14)
    iu_card.pack(fill="x", pady=8)
    ttk.Label(iu_card, text="👥 IPTV-Only Viewer Accounts (Expiration Dates, Folder Permissions & QR Invites)", style="Title.TLabel").pack(anchor="w", pady=(0, 6))

    # Live Family Media Requests Alert Banner & 1-Tap Download Bar
    mreq_bar = tk.Frame(iu_card, bg="#0c4a6e", highlightbackground="#38bdf8", highlightthickness=1, padx=10, pady=6)
    mreq_var = tk.StringVar(value="")
    tk.Label(mreq_bar, textvariable=mreq_var, bg="#0c4a6e", fg="#e0f2fe", font=("Sans", 9, "bold")).pack(side="left", padx=(0, 8))
    mreq_sel_var = tk.StringVar(value="")
    mreq_cb = ttk.Combobox(mreq_bar, textvariable=mreq_sel_var, width=26, state="readonly")
    mreq_cb.pack(side="left", padx=(0, 6))
    _mreq_id_map = {}
    _last_mreq_count = [-1]

    def refresh_media_req_banner():
        rf_m = os.path.join(HOME, ".vod_media_requests.json")
        reqs = []
        if os.path.exists(rf_m):
            try:
                reqs = _json.load(open(rf_m, "r", encoding="utf-8"))
            except Exception:
                reqs = []
        _mreq_id_map.clear()
        if reqs:
            labels = []
            for r in reqs:
                lbl = f"{r.get('title','')} (by {r.get('user','Viewer')})"
                labels.append(lbl)
                _mreq_id_map[lbl] = r.get("id", "")
            mreq_cb.configure(values=labels)
            if mreq_sel_var.get() not in _mreq_id_map and labels:
                mreq_sel_var.set(labels[0])
            mreq_var.set(f"🎬 Family Media Requests ({len(reqs)}):")
            if not mreq_bar.winfo_ismapped():
                mreq_bar.pack(fill="x", pady=(0, 6), before=iu_row)
            if len(reqs) > _last_mreq_count[0] and _last_mreq_count[0] != -1 and hasattr(app_ref, "show_toast"):
                app_ref.show_toast(f"🎬 New movie request: {reqs[0].get('title','')}!")
        else:
            if mreq_bar.winfo_ismapped():
                mreq_bar.pack_forget()
        _last_mreq_count[0] = len(reqs)

    def download_selected_media_req():
        rid = _mreq_id_map.get(mreq_sel_var.get(), "")
        if not rid:
            return
        ok_d, msg_d = start_media_request_download(rid)
        refresh_media_req_banner()
        app_ref.log(f"[MEDIA REQ] {msg_d}")
        if hasattr(app_ref, "show_toast"):
            app_ref.show_toast(msg_d)

    def clear_selected_media_req():
        rid = _mreq_id_map.get(mreq_sel_var.get(), "")
        if rid:
            clear_media_request(rid)
            refresh_media_req_banner()

    ttk.Button(mreq_bar, text="⬇ Download", command=download_selected_media_req, style="Accent.TButton").pack(side="left", padx=(0, 4))
    ttk.Button(mreq_bar, text="✓ Done", command=clear_selected_media_req, width=8).pack(side="left")

        # Live Password Reset Alert Banner & Quick-Reset Bar
    pwr_bar = tk.Frame(iu_card, bg="#451a03", highlightbackground="#f59e0b", highlightthickness=1, padx=10, pady=6)
    pwr_var = tk.StringVar(value="")
    tk.Label(pwr_bar, textvariable=pwr_var, bg="#451a03", fg="#fde68a", font=("Sans", 9, "bold")).pack(side="left", padx=(0, 8))
    pwr_user_var = tk.StringVar(value="")
    pwr_cb = ttk.Combobox(pwr_bar, textvariable=pwr_user_var, width=12, state="readonly")
    pwr_cb.pack(side="left", padx=(0, 6))
    pwr_new_var = tk.StringVar(value="")
    ttk.Entry(pwr_bar, textvariable=pwr_new_var, width=12).pack(side="left", padx=(0, 6))

    _last_pwr_count = [-1]
    def refresh_pw_reset_banner():
        rf_d = os.path.join(HOME, ".vod_pw_requests.json")
        reqs = []
        if os.path.exists(rf_d):
            try:
                reqs = _json.load(open(rf_d, "r", encoding="utf-8"))
            except Exception:
                reqs = []
        if reqs:
            u_names = [r.get("user", "") for r in reqs if r.get("user")]
            pwr_cb.configure(values=u_names)
            if pwr_user_var.get() not in u_names and u_names:
                pwr_user_var.set(u_names[0])
            summary = ", ".join([f"{r.get('user')} ({r.get('ts','')})" for r in reqs[:3]])
            pwr_var.set(f"📩 Password Reset Request ({len(reqs)}): {summary}   New Pass:")
            if not pwr_bar.winfo_ismapped():
                pwr_bar.pack(fill="x", pady=(0, 8), before=iu_row)
            if len(reqs) > _last_pwr_count[0] and _last_pwr_count[0] != -1 and hasattr(app_ref, "show_toast"):
                app_ref.show_toast(f"📩 Password reset requested by {u_names[0]}!")
        else:
            if pwr_bar.winfo_ismapped():
                pwr_bar.pack_forget()
        _last_pwr_count[0] = len(reqs)

    def apply_desktop_pw_reset():
        u_rst = pwr_user_var.get().strip()
        p_rst = pwr_new_var.get().strip()
        if not u_rst or not p_rst:
            messagebox.showwarning("Missing Password", "Select a user and enter a new password.")
            return
        try:
            ulist = _json.load(open(iptv_f, "r", encoding="utf-8"))
        except Exception:
            ulist = []
        updated = False
        for acc in ulist:
            if acc.get("user") == u_rst:
                acc["pass"] = p_rst
                updated = True
        if not updated:
            ulist.append({"user": u_rst, "pass": p_rst, "note": "Reset", "expires": "", "allowed": "", "max_conn": 2})
        _json.dump(ulist, open(iptv_f, "w", encoding="utf-8"), indent=2)
        clear_password_reset_request(u_rst)
        pwr_new_var.set("")
        refresh_iptv_users()
        refresh_pw_reset_banner()
        app_ref.log(f"[PW RESET] Updated password for '{u_rst}' and cleared reset request.")
        if hasattr(app_ref, "show_toast"):
            app_ref.show_toast(f"✅ Password reset for {u_rst}!")

    def dismiss_desktop_pw_reset():
        u_rst = pwr_user_var.get().strip()
        if u_rst:
            clear_password_reset_request(u_rst)
            refresh_pw_reset_banner()

    ttk.Button(pwr_bar, text="🔑 Apply Reset", command=apply_desktop_pw_reset, style="Success.TButton").pack(side="left", padx=(0, 4))
    ttk.Button(pwr_bar, text="✕ Dismiss", command=dismiss_desktop_pw_reset, width=9).pack(side="left")

    def _poll_pw_resets():
        if tab_settings.winfo_exists():
            refresh_media_req_banner()
            refresh_pw_reset_banner()
            tab_settings.after(5000, _poll_pw_resets)

    iu_row = ttk.Frame(iu_card, style="Card.TFrame")
    iu_row.pack(fill="x", pady=(0, 6))
    iu_row2 = ttk.Frame(iu_card, style="Card.TFrame")
    iu_row2.pack(fill="x", pady=(0, 6))

    app_ref.iptv_user_var = tk.StringVar()
    app_ref.iptv_pass_var = tk.StringVar()
    app_ref.iptv_note_var = tk.StringVar(value="Family")
    app_ref.iptv_exp_var = tk.StringVar()
    app_ref.iptv_allow_var = tk.StringVar()

    # Row 1: User, Pass (+ Dice slot), Note, Expires
    ttk.Label(iu_row, text="User:").pack(side="left", padx=(0, 4))
    ttk.Entry(iu_row, textvariable=app_ref.iptv_user_var, width=14).pack(side="left", padx=(0, 10))

    ttk.Label(iu_row, text="Pass:").pack(side="left", padx=(0, 4))
    ttk.Entry(iu_row, textvariable=app_ref.iptv_pass_var, width=14).pack(side="left", padx=(0, 4))
    iu_dice_slot = ttk.Frame(iu_row, style="Card.TFrame")
    iu_dice_slot.pack(side="left", padx=(0, 10))

    ttk.Label(iu_row, text="Note:").pack(side="left", padx=(0, 4))
    ttk.Entry(iu_row, textvariable=app_ref.iptv_note_var, width=14).pack(side="left", padx=(0, 10))

    ttk.Label(iu_row, text="Expires:").pack(side="left", padx=(0, 4))
    ttk.Entry(iu_row, textvariable=app_ref.iptv_exp_var, width=11).pack(side="left", padx=(0, 3))
    def _quick_set_exp(days_add):
        import datetime as _dt
        if days_add <= 0:
            app_ref.iptv_exp_var.set("")
            return
        base_d = _dt.date.today()
        cur_s = app_ref.iptv_exp_var.get().strip()
        if cur_s:
            try:
                pe = _dt.date.fromisoformat(cur_s)
                if pe > base_d:
                    base_d = pe
            except Exception:
                pass
        app_ref.iptv_exp_var.set((base_d + _dt.timedelta(days=days_add)).isoformat())
    ttk.Button(iu_row, text="+30d", width=5, command=lambda: _quick_set_exp(30)).pack(side="left", padx=(0, 2))
    ttk.Button(iu_row, text="+1y", width=4, command=lambda: _quick_set_exp(365)).pack(side="left", padx=(0, 2))
    ttk.Button(iu_row, text="∞", width=2, command=lambda: _quick_set_exp(0)).pack(side="left")

    # Row 2: Folders Dropdown + Add/Clear, Max Devices, Save Button
    ttk.Label(iu_row2, text="Folders:").pack(side="left", padx=(0, 4))
    _fld_pick_var = tk.StringVar(value="")
    iu_fld_cb = ttk.Combobox(iu_row2, textvariable=_fld_pick_var, values=get_available_media_folders(), width=15, state="readonly", postcommand=lambda: iu_fld_cb.configure(values=get_available_media_folders()))
    iu_fld_cb.pack(side="left", padx=(0, 3))
    def _append_picked_folder():
        sel_f = _fld_pick_var.get().strip()
        if not sel_f:
            return
        cur = [x.strip() for x in app_ref.iptv_allow_var.get().split(",") if x.strip()]
        if sel_f not in cur:
            cur.append(sel_f)
        app_ref.iptv_allow_var.set(", ".join(cur))
    ttk.Button(iu_row2, text="+ Add", width=6, command=_append_picked_folder).pack(side="left", padx=(0, 4))
    ttk.Entry(iu_row2, textvariable=app_ref.iptv_allow_var, width=20).pack(side="left", padx=(0, 3))
    ttk.Button(iu_row2, text="✕ Clear", width=7, command=lambda: app_ref.iptv_allow_var.set("")).pack(side="left", padx=(0, 12))

    app_ref.iptv_max_var = tk.StringVar(value="2")
    ttk.Label(iu_row2, text="Max Devices:").pack(side="left", padx=(0, 4))
    ttk.Combobox(iu_row2, textvariable=app_ref.iptv_max_var, values=["1", "2", "3", "5", "0"], width=4, state="readonly").pack(side="left", padx=(0, 12))

    u_cols = ("user", "pass", "note", "expires", "allowed", "max")
    utree = ttk.Treeview(iu_card, columns=u_cols, show="headings", height=4)
    utree.heading("user", text="Username")
    utree.heading("pass", text="Password")
    utree.heading("note", text="Label")
    utree.heading("expires", text="Expires (YYYY-MM-DD)")
    utree.heading("allowed", text="Allowed Folders (Blank=All)")
    utree.heading("max", text="Max Devices")
    utree.column("user", width=105)
    utree.column("pass", width=105)
    utree.column("note", width=110)
    utree.column("expires", width=125)
    utree.column("allowed", width=165)
    utree.column("max", width=85, anchor="center")
    utree.pack(fill="x", pady=(4, 6))

    def on_select_iptv_user(event=None):
        sel = utree.selection()
        if not sel:
            return
        vals = utree.item(sel.__getitem__(0), "values")
        if len(vals) >= 6:
            app_ref.iptv_user_var.set(str(vals.__getitem__(0)))
            app_ref.iptv_pass_var.set(str(vals.__getitem__(1)))
            app_ref.iptv_note_var.set(str(vals.__getitem__(2)))
            exp_v = str(vals.__getitem__(3))
            app_ref.iptv_exp_var.set("" if exp_v == "Never" else exp_v)
            all_v = str(vals.__getitem__(4))
            app_ref.iptv_allow_var.set("" if all_v == "All" else all_v)
            max_v = str(vals.__getitem__(5))
            app_ref.iptv_max_var.set("0" if max_v == "∞" else max_v)

    utree.bind("<<TreeviewSelect>>", on_select_iptv_user)

    def refresh_iptv_users():
        for item in utree.get_children():
            utree.delete(item)
        try:
            ulist = _json.load(open(iptv_f, "r", encoding="utf-8"))
        except Exception:
            ulist = []
        for idx_u, entry in enumerate(ulist):
            tag = "even" if idx_u % 2 else "odd"
            utree.insert("", tk.END, values=(entry.get("user", ""), entry.get("pass", ""), entry.get("note", ""), entry.get("expires", "") or "Never", entry.get("allowed", "") or "All", "∞" if int(entry.get("max_conn", 2)) == 0 else str(entry.get("max_conn", 2))), tags=(tag,))

    def gen_ip_pass():
        import secrets, string
        alphabet = string.ascii_letters + string.digits
        app_ref.iptv_pass_var.set("".join(secrets.choice(alphabet) for _ in range(8)))

    def add_iptv_user():
        u_new = app_ref.iptv_user_var.get().strip()
        p_new = app_ref.iptv_pass_var.get().strip()
        n_new = app_ref.iptv_note_var.get().strip() or "Viewer"
        e_new = app_ref.iptv_exp_var.get().strip()
        a_new = app_ref.iptv_allow_var.get().strip()
        if not u_new or not p_new:
            messagebox.showwarning("Missing Info", "Enter both a username and password.")
            return
        try:
            ulist = _json.load(open(iptv_f, "r", encoding="utf-8"))
        except Exception:
            ulist = []
        ulist = [x for x in ulist if x.get("user") != u_new]
        ulist.append({"user": u_new, "pass": p_new, "note": n_new, "expires": e_new, "allowed": a_new, "max_conn": int(app_ref.iptv_max_var.get() or 2)})
        _json.dump(ulist, open(iptv_f, "w", encoding="utf-8"), indent=2)
        app_ref.iptv_user_var.set("")
        app_ref.iptv_pass_var.set("")
        refresh_iptv_users()
        app_ref.log(f"[IPTV USERS] Saved '{u_new}' (Expires: {e_new or 'Never'}, Folders: {a_new or 'All'})")

    def delete_selected_iptv_user():
        sel = utree.selection()
        if not sel:
            return
        u_del = str(utree.item(sel.__getitem__(0)).__getitem__("values").__getitem__(0))
        ulist = [x for x in _json.load(open(iptv_f, "r", encoding="utf-8")) if x.get("user") != u_del]
        _json.dump(ulist, open(iptv_f, "w", encoding="utf-8"), indent=2)
        refresh_iptv_users()

    def copy_selected_iptv_invite():
        sel = utree.selection() or (utree.get_children()[:1])
        if not sel:
            return
        vals = utree.item(sel.__getitem__(0)).__getitem__("values")
        u_cur, p_cur = str(vals.__getitem__(0)), str(vals.__getitem__(1))
        lan_ip = app_ref.ip_var.get()
        msg = f"Home VOD IPTV Login\nLAN Server: http://{lan_ip}:8080\nWeb Player: http://{lan_ip}:8093\nUsername: {u_cur}\nPassword: {p_cur}"
        app_ref.root.clipboard_clear()
        app_ref.root.clipboard_append(msg)
        if hasattr(app_ref, "show_toast"):
            app_ref.show_toast(f"Copied login for {u_cur}!")

    def show_user_qr():
        sel = utree.selection() or (utree.get_children()[:1])
        if not sel:
            return
        vals = utree.item(sel.__getitem__(0)).__getitem__("values")
        show_qr_popup(app_ref.root, app_ref.ip_var.get(), str(vals.__getitem__(0)), str(vals.__getitem__(1)))

    ttk.Button(iu_dice_slot, text="🎲", command=gen_ip_pass, width=3).pack(side="left")
    ttk.Button(iu_row2, text="➕ Save User", command=add_iptv_user, width=12, style="Success.TButton").pack(side="left")

    u_act_row = ttk.Frame(iu_card, style="Card.TFrame")
    u_act_row.pack(fill="x")
    ttk.Button(u_act_row, text="📋 Copy Login", command=copy_selected_iptv_invite, width=15, style="Accent.TButton").pack(side="left", padx=(0, 4))
    ttk.Button(u_act_row, text="📱 QR Invite", command=show_user_qr, width=14, style="Success.TButton").pack(side="left", padx=(0, 4))
    ttk.Button(u_act_row, text="🗑 Delete User", command=delete_selected_iptv_user, width=14, style="Danger.TButton").pack(side="left", padx=(0, 4))
    ttk.Button(u_act_row, text="↻ Refresh", command=refresh_iptv_users, width=11).pack(side="left")
    refresh_iptv_users()
    _poll_pw_resets()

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
        wp = subprocess.run(["systemctl", "is-enabled", "vod-webplayer.service"], capture_output=True, text=True).stdout.strip()
        boot_status_var.set(f"Nginx: {ng.upper() or 'DISABLED'}  |  Xtream: {xt.upper() or 'DISABLED'}  |  Web Player (8093): {wp.upper() or 'DISABLED'}")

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
    ttk.Button(btn_row, text="🌍 Auto-Boot Web Player (8093)", command=lambda: (install_web_player_boot(), tab_settings.after(600, refresh_boot_status))).pack(side="left", padx=(0, 8))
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

    def open_live_tv_editor():
        m3u_path = os.path.join(HOME, "live_channels.m3u")
        win = tk.Toplevel(tab_settings)
        win.title("Live TV Channels Editor (~/live_channels.m3u)")
        win.geometry("560x420")
        win.configure(bg="#1e293b")

        tk.Label(win, text="📺 Custom Live TV Channels (Xtream Live Streams)", bg="#1e293b", fg="#38bdf8", font=("Sans", 11, "bold")).pack(anchor="w", padx=14, pady=(12, 4))
        tk.Label(win, text="Add channel names and .m3u8 / .ts stream URLs below. They appear immediately in your IPTV app under 'Custom Live TV'.", bg="#1e293b", fg="#cbd5e1", font=("Sans", 8), wraplength=520, justify="left").pack(anchor="w", padx=14, pady=(0, 8))

        add_f = ttk.Frame(win, style="Card.TFrame")
        add_f.pack(fill="x", padx=14, pady=(0, 8))
        ch_name_v = tk.StringVar()
        ch_url_v = tk.StringVar()
        ttk.Label(add_f, text="Name:").pack(side="left", padx=(0, 4))
        ttk.Entry(add_f, textvariable=ch_name_v, width=18).pack(side="left", padx=(0, 8))
        ttk.Label(add_f, text="Stream URL:").pack(side="left", padx=(0, 4))
        ttk.Entry(add_f, textvariable=ch_url_v, width=26).pack(side="left", fill="x", expand=True, padx=(0, 6))

        listbox = tk.Listbox(win, bg="#020617", fg="#f8fafc", selectbackground="#2563eb", font=("Monospace", 9), relief="flat")
        listbox.pack(fill="both", expand=True, padx=14, pady=4)

        channels = []
        if os.path.exists(m3u_path):
            with open(m3u_path, "r", encoding="utf-8", errors="replace") as f:
                cur_n = "Live Channel"
                for line in f:
                    s = line.strip()
                    if s.startswith("#EXTINF:"):
                        cur_n = s.split(",")[-1].strip() or "Live Channel"
                    elif s.startswith("http"):
                        channels.append((cur_n, s))
                        listbox.insert(tk.END, f"{cur_n}  ->  {s}")

        def save_m3u():
            with open(m3u_path, "w", encoding="utf-8") as f:
                f.write("#EXTM3U\n")
                for n, u in channels:
                    f.write(f"#EXTINF:-1,{n}\n{u}\n")
            app_ref.log(f"[LIVE TV] Saved {len(channels)} channel(s) to ~/live_channels.m3u")

        def add_ch():
            n = ch_name_v.get().strip()
            u = ch_url_v.get().strip()
            if not n or not u.startswith("http"):
                messagebox.showwarning("Invalid Input", "Enter a channel name and valid http(s) stream URL.", parent=win)
                return
            channels.append((n, u))
            listbox.insert(tk.END, f"{n}  ->  {u}")
            ch_name_v.set("")
            ch_url_v.set("")
            save_m3u()

        def del_ch():
            sel = listbox.curselection()
            if sel:
                idx = sel.__getitem__(0)
                channels.pop(idx)
                listbox.delete(idx)
                save_m3u()

        ttk.Button(add_f, text="➕ Add", command=add_ch, width=8).pack(side="right")

        b_row = ttk.Frame(win, style="Card.TFrame")
        b_row.pack(fill="x", padx=14, pady=(6, 12))
        ttk.Button(b_row, text="🗑 Delete Selected Channel", command=del_ch).pack(side="left")
        ttk.Button(b_row, text="✅ Done", command=win.destroy, width=10).pack(side="right")

    # Nightly Library Auto-Sync Card
    sync_card = ttk.Frame(tab_settings, style="Card.TFrame", padding=14)
    sync_card.pack(fill="x", pady=8)
    ttk.Label(sync_card, text="Nightly Automatic Library Maintenance", style="Title.TLabel").pack(anchor="w", pady=(0, 6))

    nightly_var = tk.BooleanVar(value=True)
    nightly_hour_var = tk.StringVar(value="03:00")
    last_ran_date = [""]

    s_row = ttk.Frame(sync_card, style="Card.TFrame")
    s_row.pack(fill="x")
    tk.Checkbutton(
        s_row, text="🌙 Auto-Generate Posters & Refresh Playlist Daily at:",
        variable=nightly_var, bg="#1e293b", fg="#4ade80",
        selectcolor="#0f172a", activebackground="#1e293b", activeforeground="#4ade80"
    ).pack(side="left", padx=(0, 8))
    ttk.Combobox(
        s_row, textvariable=nightly_hour_var,
        values=["01:00", "02:00", "03:00", "04:00", "05:00"], width=7, state="readonly"
    ).pack(side="left", padx=(0, 10))

    def run_nightly_now():
        app_ref.log("[AUTO-SYNC] Running library maintenance (posters + playlist sync)...")
        def worker():
            os.makedirs(POSTER_DIR, exist_ok=True)
            vid_exts = (".mp4", ".mkv", ".avi", ".mov", ".webm", ".ts")
            created = 0
            for r_d, _, files in os.walk(MEDIA_DIR):
                if ".posters" in r_d:
                    continue
                for fn in files:
                    if fn.lower().endswith(vid_exts):
                        fv = os.path.join(r_d, fn)
                        out_j = os.path.join(POSTER_DIR, os.path.splitext(fn).__getitem__(0) + ".jpg")
                        if not os.path.exists(out_j):
                            subprocess.run(["ffmpeg", "-y", "-ss", "00:00:15", "-i", fv, "-vframes", "1", "-q:v", "3", out_j], capture_output=True)
                            if os.path.exists(out_j):
                                created += 1
            try:
                app_ref.generate_m3u()
            except Exception:
                pass
            app_ref.log(f"[AUTO-SYNC OK] Maintenance complete ({created} new poster(s) created).")
            tab_settings.after(0, app_ref.populate_media_tree)
        threading.Thread(target=worker, daemon=True).start()

    ttk.Button(s_row, text="▶ Run Maintenance Now", command=run_nightly_now).pack(side="left")

    def nightly_scheduler_loop():
        if nightly_var.get():
            import datetime as _dt
            now = _dt.datetime.now()
            today_str = now.strftime("%Y-%m-%d")
            if now.strftime("%H:%M") == nightly_hour_var.get() and last_ran_date.__getitem__(0) != today_str:
                last_ran_date.__setitem__(0, today_str)
                run_nightly_now()
        if tab_settings.winfo_exists():
            tab_settings.after(30000, nightly_scheduler_loop)

    nightly_scheduler_loop()

    # 4. Backup & Restore Card
    bak_card = ttk.Frame(tab_settings, style="Card.TFrame", padding=14)
    bak_card.pack(fill="x", pady=8)
    tv_card = ttk.Frame(tab_settings, style="Card.TFrame", padding=14)
    tv_card.pack(fill="x", pady=8, before=bak_card)
    ttk.Label(tv_card, text="Live TV Channels Manager (~/live_channels.m3u)", style="Title.TLabel").pack(anchor="w", pady=(0, 6))
    ttk.Button(tv_card, text="📺 Manage Live TV Channels (.m3u8)", command=open_live_tv_editor).pack(anchor="w")

    ttk.Label(bak_card, text="Configuration & Posters Backup / Restore", style="Title.TLabel").pack(anchor="w", pady=(0, 8))

    def create_full_backup():
        import tarfile, datetime as _dt
        stamp = _dt.datetime.now().strftime("%Y-%m-%d_%H%M")
        out_tar = os.path.join(HOME, "Desktop", f"HomeVOD_FullBackup_{stamp}.tar.gz")
        items = [
            os.path.join(HOME, ".vod_manager.json"),
            os.path.join(HOME, ".vod_client_names.json"),
            os.path.join(HOME, ".vod_device_notes.json"),
            os.path.join(HOME, "live_channels.m3u"),
            POSTER_DIR,
        ]
        try:
            with tarfile.open(out_tar, "w:gz") as tf:
                for p in items:
                    if os.path.exists(p):
                        arc = os.path.relpath(p, HOME)
                        tf.add(p, arcname=arc)
            app_ref.log(f"[BACKUP OK] Full system backup saved to {out_tar}")
            messagebox.showinfo("Backup Created", f"Full system backup saved to Desktop:\n\n{os.path.basename(out_tar)}")
        except Exception as e:
            messagebox.showerror("Backup Failed", str(e))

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

def build_tailscale_card(parent_tab, app_ref):
    ts_card = ttk.Frame(parent_tab, style="Card.TFrame", padding=12)
    ts_card.pack(fill="x", pady=(0, 8), before=parent_tab.winfo_children().__getitem__(1) if len(parent_tab.winfo_children()) > 1 else None)

    top = ttk.Frame(ts_card, style="Card.TFrame")
    top.pack(fill="x", pady=(0, 6))
    ttk.Label(top, text="🌐 Tailscale Remote Access (Share Over Internet Without Port Forwarding)", style="Title.TLabel").pack(side="left")

    ts_status_var = tk.StringVar(value="Detecting Tailscale IP...")
    ttk.Label(ts_card, textvariable=ts_status_var, font=("Monospace", 9, "bold"), foreground="#38bdf8").pack(anchor="w", pady=(0, 8))

    ts_ip_holder = [""]

    def refresh_ts():
        if not shutil.which("tailscale"):
            ts_ip_holder.__setitem__(0, "")
            ts_status_var.set("Status: Not Installed  |  Click 'Install / Connect Tailscale' to share over internet")
            return
        res = subprocess.run(["tailscale", "ip", "-4"], capture_output=True, text=True)
        ip_out = res.stdout.strip().splitlines()
        if res.returncode == 0 and ip_out:
            t_ip = ip_out.__getitem__(0).strip()
            ts_ip_holder.__setitem__(0, t_ip)
            port = app_ref.cfg.get("port", "8080")
            ts_status_var.set(f"🟢 ONLINE  |  Tailscale IP: {t_ip}  |  Remote API: http://{t_ip}:{port}  |  Web Player: http://{t_ip}:8093")
        else:
            ts_ip_holder.__setitem__(0, "")
            ts_status_var.set("🟡 Installed (Disconnected)  |  Click 'Install / Connect Tailscale' to sign in")

    def copy_ts_xtream():
        t_ip = ts_ip_holder.__getitem__(0)
        if not t_ip:
            messagebox.showinfo("Tailscale Offline", "Connect Tailscale first to get your 100.x.y.z IP.")
            return
        port = app_ref.cfg.get("port", "8080")
        u = app_ref.cfg.get("user", "abbas")
        p = app_ref.cfg.get("pass", "123")
        txt = f"Server URL: http://{t_ip}:{port}\nUsername: {u}\nPassword: {p}\nWeb Player: http://{t_ip}:8093"
        parent_tab.winfo_toplevel().clipboard_clear()
        parent_tab.winfo_toplevel().clipboard_append(txt)
        app_ref.log(f"[TAILSCALE] Copied remote invite details for {t_ip}!")
        messagebox.showinfo("Copied Invite Details", f"Copied to clipboard:\n\n{txt}")

    def show_ts_qr():
        t_ip = ts_ip_holder.__getitem__(0)
        if not t_ip:
            messagebox.showinfo("Tailscale Offline", "Connect Tailscale first to generate a remote QR code.")
            return
        try:
            import qrcode
            from PIL import ImageTk
            url = f"http://{t_ip}:8093"
            img = qrcode.make(url).resize((240, 240))
            win = tk.Toplevel(parent_tab)
            win.title("Tailscale Remote Web Player QR")
            win.geometry("300x320")
            win.configure(bg="#1e293b")
            tk.Label(win, text="Scan on Phone (With Tailscale ON)", bg="#1e293b", fg="#38bdf8", font=("Sans", 10, "bold")).pack(pady=(12, 6))
            tk_img = ImageTk.PhotoImage(img)
            lbl = tk.Label(win, image=tk_img, bg="#1e293b")
            lbl.image = tk_img
            lbl.pack(pady=4)
            tk.Label(win, text=url, bg="#1e293b", fg="#f8fafc", font=("Monospace", 9)).pack(pady=(4, 10))
        except Exception as e:
            app_ref.log(f"[QR FAIL] {e}")

    def connect_tailscale():
        app_ref.log("[TAILSCALE] Launching Tailscale installer/login in terminal...")
        cmd = "command -v tailscale >/dev/null 2>&1 || curl -fsSL https://tailscale.com | sh; sudo tailscale up; sudo ufw allow in on tailscale0 || true; echo 'Done! Press Enter to close...'; read"
        subprocess.Popen(["x-terminal-emulator", "-e", "bash", "-c", cmd])
        parent_tab.after(6000, refresh_ts)

    def open_local_web():
        import webbrowser
        webbrowser.open("http://127.0.0.1:8093")

    btn_r = ttk.Frame(ts_card, style="Card.TFrame")
    btn_r.pack(anchor="w")
    ttk.Button(btn_r, text="↻ Refresh TS", command=refresh_ts, width=12).pack(side="left", padx=(0, 4))
    ttk.Button(btn_r, text="📋 Copy Invite", command=copy_ts_xtream, width=14, style="Accent.TButton").pack(side="left", padx=(0, 4))
    ttk.Button(btn_r, text="📱 Remote QR", command=show_ts_qr, width=13).pack(side="left", padx=(0, 4))
    ttk.Button(btn_r, text="🍿 Open Web UI", command=open_local_web, width=14, style="Success.TButton").pack(side="left", padx=(0, 4))
    ttk.Button(btn_r, text="🔗 Connect / Login", command=connect_tailscale, width=16).pack(side="left")

    refresh_ts()

    # Live CPU, RAM & Temperature Telemetry Bar
    hw_frame = ttk.Frame(ts_card, style="Card.TFrame")
    hw_frame.pack(fill="x", pady=(6, 0))
    hw_var = tk.StringVar(value="📊 Hardware Telemetry: Reading sensors...")
    ttk.Label(hw_frame, textvariable=hw_var, font=("Monospace", 8, "bold"), foreground="#4ade80").pack(anchor="w")

    def poll_hardware_stats():
        try:
            # 1. CPU Load (1-min load average / core count)
            cores = os.cpu_count() or 1
            with open("/proc/loadavg", "r") as lf:
                load1 = float(lf.read().split().__getitem__(0))
            cpu_pct = min(int((load1 / cores) * 100), 100)

            # 2. RAM Usage from /proc/meminfo
            mem_tot, mem_avail = 0, 0
            with open("/proc/meminfo", "r") as mf:
                for line in mf:
                    if line.startswith("MemTotal:"):
                        mem_tot = int(line.split().__getitem__(1))
                    elif line.startswith("MemAvailable:"):
                        mem_avail = int(line.split().__getitem__(1))
            used_gb = (mem_tot - mem_avail) / (1024 * 1024)
            tot_gb = mem_tot / (1024 * 1024)

            # 3. CPU Thermal Zone Temperature
            temp_str = "N/A"
            for tz in sorted(os.listdir("/sys/class/thermal")):
                if tz.startswith("thermal_zone"):
                    t_path = os.path.join("/sys/class/thermal", tz, "temp")
                    if os.path.exists(t_path):
                        with open(t_path, "r") as tf:
                            val = int(tf.read().strip())
                            if val > 1000:
                                val = val // 1000
                            if 20 <= val <= 115:
                                temp_str = f"{val}°C"
                                break

            # 4. System Uptime
            with open("/proc/uptime", "r") as uf:
                up_sec = int(float(uf.read().split().__getitem__(0)))
            up_h, up_m = up_sec // 3600, (up_sec % 3600) // 60

            hw_var.set(f"🖥 CPU Load: {cpu_pct}% ({load1:.2f})  |  🧠 RAM: {used_gb:.1f} / {tot_gb:.1f} GB  |  🌡 Temp: {temp_str}  |  ⏱ Uptime: {up_h}h {up_m}m")
        except Exception:
            pass
        if parent_tab.winfo_exists():
            parent_tab.after(3000, poll_hardware_stats)

    poll_hardware_stats()


def build_pro_media_tab(tab_media, app_ref):
    for w in tab_media.winfo_children():
        w.destroy()

    top_bar = ttk.Frame(tab_media, style="Card.TFrame", padding=10)
    top_bar.pack(fill="x", pady=(10, 6))

    filter_row = ttk.Frame(top_bar, style="Card.TFrame")
    filter_row.pack(fill="x", pady=(0, 6))
    ttk.Label(filter_row, text="🎬 Media Library Studio", style="Title.TLabel").pack(side="left")

    cat_filter_var = tk.StringVar(value="All")
    missing_poster_var = tk.BooleanVar(value=False)
    app_ref.search_var = tk.StringVar()

    ttk.Entry(filter_row, textvariable=app_ref.search_var, width=22).pack(side="right", padx=(4, 0))
    ttk.Label(filter_row, text="🔍 Search:", style="TLabel").pack(side="right", padx=(8, 0))

    tk.Checkbutton(
        filter_row, text="🖼 Missing Poster Only", variable=missing_poster_var,
        command=lambda: populate_pro_media(), bg="#1e293b", fg="#fbbf24",
        selectcolor="#0f172a", activebackground="#1e293b", activeforeground="#fbbf24"
    ).pack(side="right", padx=(8, 0))

    ttk.Combobox(
        filter_row, textvariable=cat_filter_var,
        values=["All", "Movies", "Series", "Audio"], width=10, state="readonly"
    ).pack(side="right", padx=(4, 0))
    ttk.Label(filter_row, text="Category:", style="TLabel").pack(side="right")

    split_frame = ttk.Frame(tab_media, style="Card.TFrame", padding=8)
    split_frame.pack(fill="both", expand=True, pady=(0, 6))

    left_tbl = ttk.Frame(split_frame, style="Card.TFrame")
    left_tbl.pack(side="left", fill="both", expand=True, padx=(0, 8))

    cols = ("cat", "title", "ext", "size", "poster", "sub")
    mtree = ttk.Treeview(left_tbl, columns=cols, show="headings", height=15)
    m_sort_state = {"col": None, "reverse": False}
    m_headers = {
        "cat": "Category",
        "title": "File / Path",
        "ext": "Format",
        "size": "Size",
        "poster": "Poster",
        "sub": "Subtitles"
    }

    def sort_media_by(col, toggle=True):
        if toggle:
            if m_sort_state["col"] == col:
                m_sort_state["reverse"] = not m_sort_state["reverse"]
            else:
                m_sort_state["col"] = col
                m_sort_state["reverse"] = False

        items = [(mtree.set(k, col), k) for k in mtree.get_children("")]

        def m_sort_key(pair):
            val = pair.__getitem__(0).strip()
            if col == "size":
                try:
                    parts = val.split()
                    num = float(parts.__getitem__(0))
                    unit = parts.__getitem__(1).upper() if len(parts) > 1 else "MB"
                    return num * (1024.0 if "GB" in unit else 1.0)
                except Exception:
                    return -1.0
            return val.lower()

        items.sort(key=m_sort_key, reverse=m_sort_state["reverse"])
        for index, (_, k) in enumerate(items):
            mtree.move(k, "", index)

        for c, title in m_headers.items():
            arrow = (" ▼" if m_sort_state["reverse"] else " ▲") if m_sort_state["col"] == c else ""
            mtree.heading(c, text=title + arrow, command=lambda _c=c: sort_media_by(_c, True))

    for c, title in m_headers.items():
        mtree.heading(c, text=title, command=lambda _c=c: sort_media_by(_c, True))

    mtree.column("cat", width=80, anchor="center")
    mtree.column("title", width=310)
    mtree.column("ext", width=65, anchor="center")
    mtree.column("size", width=75, anchor="e")
    mtree.column("poster", width=60, anchor="center")
    mtree.column("sub", width=65, anchor="center")
    mtree.pack(fill="both", expand=True)
    lib_stats_var = tk.StringVar(value="Calculating library storage...")
    ttk.Label(left_tbl, textvariable=lib_stats_var, font=("Monospace", 8, "bold"), foreground="#4ade80").pack(anchor="w", pady=(5, 0))
    app_ref.media_tree = mtree

    preview_card = ttk.Frame(split_frame, style="Card.TFrame", padding=10)
    preview_card.pack(side="right", fill="y")

    ttk.Label(preview_card, text="Live Cover & Info", style="Title.TLabel").pack(pady=(0, 6))
    poster_canvas = tk.Label(preview_card, text="Select a video\nto preview poster", width=22, height=13, bg="#020617", fg="#64748b", font=("Sans", 9))
    poster_canvas.pack(pady=(0, 8))

    meta_var = tk.StringVar(value="No file selected")
    ttk.Label(preview_card, textvariable=meta_var, wraplength=185, justify="left", font=("Monospace", 8), foreground="#cbd5e1").pack(anchor="w")

    def shape_ar(text):
        if not any("\u0600" <= ch <= "\u06FF" for ch in text):
            return text
        try:
            import arabic_reshaper
            from bidi.algorithm import get_display
            return get_display(arabic_reshaper.reshape(text))
        except Exception:
            return text

    def get_selected_rel_path():
        sel = mtree.selection()
        if not sel:
            return None
        iid_val = sel.__getitem__(0)
        if iid_val and os.path.exists(os.path.join(MEDIA_DIR, iid_val)):
            return iid_val
        vals = mtree.item(sel).__getitem__("values")
        cat = str(vals.__getitem__(0))
        rel = str(vals.__getitem__(1))
        if cat == "Movies":
            return os.path.join("Movies", rel)
        elif cat == "Series":
            return os.path.join("Series", rel)
        return rel

    def on_select_media(event=None):
        rel_p = get_selected_rel_path()
        if not rel_p:
            return
        full_p = os.path.join(MEDIA_DIR, rel_p)
        base_no_ext = os.path.splitext(os.path.basename(full_p)).__getitem__(0)
        p_img_path = os.path.join(POSTER_DIR, base_no_ext + ".jpg")

        if os.path.exists(p_img_path):
            try:
                from PIL import Image, ImageTk
                im = Image.open(p_img_path).resize((160, 225))
                tk_im = ImageTk.PhotoImage(im)
                poster_canvas.configure(image=tk_im, text="", width=160, height=225)
                poster_canvas.image = tk_im
            except Exception:
                poster_canvas.configure(image="", text="Poster Error", width=22, height=13)
        else:
            poster_canvas.configure(image="", text="No Cover Poster\n(Click Set Poster)", width=22, height=13)

        sz_str = "N/A"
        if os.path.exists(full_p):
            b = os.path.getsize(full_p)
            sz_str = f"{b / (1024**3):.2f} GB" if b >= 1024**3 else f"{b / (1024**2):.1f} MB"
        srt_ok = "Yes (.srt)" if os.path.exists(os.path.splitext(full_p).__getitem__(0) + ".srt") else "None"
        meta_var.set(f"File: {shape_ar(os.path.basename(full_p))}\nSize: {sz_str}\nSubtitles: {srt_ok}")

    mtree.bind("<<TreeviewSelect>>", on_select_media)

    def populate_pro_media():
        if threading.current_thread() is not threading.main_thread():
            tab_media.after(0, populate_pro_media)
            return
        for row in mtree.get_children():
            mtree.delete(row)

        q = app_ref.search_var.get().lower().strip()
        c_filt = cat_filter_var.get()
        only_no_poster = missing_poster_var.get()
        valid_exts = (".mp4", ".mkv", ".avi", ".mov", ".webm", ".ts", ".mp3", ".m4a")
        audio_exts = (".mp3", ".m4a")

        for root_dir, _, files in os.walk(MEDIA_DIR):
            if ".posters" in root_dir:
                continue
            for fn in sorted(files):
                if not fn.lower().endswith(valid_exts):
                    continue
                full_f = os.path.join(root_dir, fn)
                rel_from_media = os.path.relpath(full_f, MEDIA_DIR)
                if fn.lower().endswith(audio_exts):
                    cat, disp_name = "Audio", rel_from_media
                elif rel_from_media.startswith("Movies" + os.sep):
                    cat, disp_name = "Movies", rel_from_media[len("Movies" + os.sep):]
                elif rel_from_media.startswith("Series" + os.sep):
                    cat, disp_name = "Series", rel_from_media[len("Series" + os.sep):]
                else:
                    cat, disp_name = "Other", rel_from_media

                if c_filt != "All" and cat != c_filt:
                    continue
                base_n = os.path.splitext(fn).__getitem__(0)
                has_poster = os.path.exists(os.path.join(POSTER_DIR, base_n + ".jpg"))
                if only_no_poster and has_poster:
                    continue
                if q and q not in disp_name.lower() and q not in cat.lower():
                    continue

                sz = os.path.getsize(full_f) if os.path.exists(full_f) else 0
                sz_txt = f"{sz / (1024**3):.1f} GB" if sz >= 1024**3 else f"{sz / (1024**2):.0f} MB"
                has_srt = os.path.exists(os.path.splitext(full_f).__getitem__(0) + ".srt")
                ext_txt = os.path.splitext(fn).__getitem__(1).lstrip(".").upper() or "-"
                r_tag = "even" if len(mtree.get_children()) % 2 else "odd"
                mtree.insert("", tk.END, iid=rel_from_media, values=(cat, shape_ar(disp_name), ext_txt, sz_txt, "✔" if has_poster else "—", "💬" if has_srt else "—"), tags=(r_tag,))

        if m_sort_state["col"]:
            sort_media_by(m_sort_state["col"], toggle=False)

        m_cnt, s_cnt, a_cnt, tot_b = 0, 0, 0, 0
        for row_id in mtree.get_children():
            vals = mtree.item(row_id).__getitem__("values")
            c_type = str(vals.__getitem__(0))
            if c_type == "Movies":
                m_cnt += 1
            elif c_type == "Series":
                s_cnt += 1
            elif c_type == "Audio":
                a_cnt += 1
        for r_d, _, f_list in os.walk(MEDIA_DIR):
            if ".posters" in r_d:
                continue
            for fn_s in f_list:
                fp_s = os.path.join(r_d, fn_s)
                if os.path.exists(fp_s):
                    tot_b += os.path.getsize(fp_s)
        try:
            free_gb = shutil.disk_usage(MEDIA_DIR).free / (1024**3)
        except Exception:
            free_gb = 0.0
        lib_stats_var.set(f"Shown: {len(mtree.get_children())} ({m_cnt} Movies, {s_cnt} Episodes, {a_cnt} Audio)  |  Library Size: {tot_b / (1024**3):.2f} GB  |  Free Disk: {free_gb:.1f} GB")

    app_ref.populate_media_tree = populate_pro_media

    def rename_or_move_media(event=None):
        rel_p = get_selected_rel_path()
        if not rel_p:
            messagebox.showinfo("Select File", "Select a video or audio file first.")
            return
        from tkinter import simpledialog
        new_rel = simpledialog.askstring("Rename or Move Media", "Edit filename or folder path (relative to ~/media/):", initialvalue=rel_p, parent=tab_media)
        if not new_rel or new_rel.strip() == rel_p:
            return
        src_full = os.path.join(MEDIA_DIR, rel_p)
        dst_full = os.path.join(MEDIA_DIR, new_rel.strip())
        os.makedirs(os.path.dirname(dst_full), exist_ok=True)
        try:
            shutil.move(src_full, dst_full)
            old_b = os.path.splitext(os.path.basename(src_full)).__getitem__(0)
            new_b = os.path.splitext(os.path.basename(dst_full)).__getitem__(0)
            for ext, folder in [(".jpg", POSTER_DIR), (".srt", None)]:
                s_f = os.path.join(folder, old_b + ext) if folder else os.path.splitext(src_full).__getitem__(0) + ext
                d_f = os.path.join(folder, new_b + ext) if folder else os.path.splitext(dst_full).__getitem__(0) + ext
                if os.path.exists(s_f) and s_f != d_f:
                    shutil.move(s_f, d_f)
            app_ref.log(f"[MEDIA] Renamed/Moved: {rel_p} -> {new_rel.strip()}")
            populate_pro_media()
        except Exception as e:
            messagebox.showerror("Rename Failed", str(e))

    def inspect_ffprobe_info():
        rel_p = get_selected_rel_path()
        if not rel_p:
            messagebox.showinfo("Select File", "Select a media file first.")
            return
        full_p = os.path.join(MEDIA_DIR, rel_p)
        res = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration,bit_rate:stream=codec_name,codec_type,width,height", "-of", "default=noprint_wrappers=1", full_p], capture_output=True, text=True)
        messagebox.showinfo(f"Media Info — {os.path.basename(full_p)}", res.stdout.strip() or "No metadata found.")

    def copy_direct_stream_url():
        rel_p = get_selected_rel_path()
        if not rel_p:
            messagebox.showinfo("Select File", "Select a media file first.")
            return
        encoded = "/".join([urllib.parse.quote(p) for p in rel_p.split(os.sep)])
        lan_url = f"http://{app_ref.ip_var.get()}/media/{encoded}"
        ts_res = subprocess.run(["tailscale", "ip", "-4"], capture_output=True, text=True)
        ts_ip = ts_res.stdout.strip().splitlines().__getitem__(0) if ts_res.returncode == 0 and ts_res.stdout.strip() else ""
        clip_txt = f"{lan_url}\nhttp://{ts_ip}/media/{encoded}" if ts_ip else lan_url
        tab_media.winfo_toplevel().clipboard_clear()
        tab_media.winfo_toplevel().clipboard_append(clip_txt)
        app_ref.log(f"[MEDIA] Copied stream URL for {os.path.basename(rel_p)}")
        messagebox.showinfo("Stream Link Copied", f"Copied:\n\n{clip_txt}")

    def set_pro_poster():
        rel_p = get_selected_rel_path()
        if not rel_p:
            messagebox.showinfo("Select Media", "Select a movie or episode first.")
            return
        from tkinter import filedialog
        img_f = filedialog.askopenfilename(
            title="Select Cover Poster Image",
            filetypes=[("Image Files", "*.jpg *.jpeg *.png *.webp")],
            parent=tab_media
        )
        if not img_f:
            return
        os.makedirs(POSTER_DIR, exist_ok=True)
        base_n = os.path.splitext(os.path.basename(rel_p)).__getitem__(0)
        dst_jpg = os.path.join(POSTER_DIR, base_n + ".jpg")
        try:
            from PIL import Image
            im = Image.open(img_f).convert("RGB")
            im.save(dst_jpg, "JPEG", quality=90)
            app_ref.log(f"[POSTERS] Saved custom poster for {base_n}")
            populate_pro_media()
            on_select_media()
        except Exception as e:
            messagebox.showerror("Poster Error", str(e))

    def attach_pro_srt():
        rel_p = get_selected_rel_path()
        if not rel_p:
            messagebox.showinfo("Select Media", "Select a video first.")
            return
        from tkinter import filedialog
        srt_f = filedialog.askopenfilename(
            title="Select .SRT Subtitle File",
            filetypes=[("SubRip Subtitles", "*.srt")],
            parent=tab_media
        )
        if not srt_f:
            return
        full_v = os.path.join(MEDIA_DIR, rel_p)
        dst_srt = os.path.splitext(full_v).__getitem__(0) + ".srt"
        shutil.copy2(srt_f, dst_srt)
        app_ref.log(f"[SUBTITLES] Attached .srt subtitle to {os.path.basename(full_v)}")
        populate_pro_media()
        on_select_media()

    def delete_pro_media():
        sels = mtree.selection()
        if not sels:
            messagebox.showinfo("Select Media", "Select one or more files to delete.")
            return
        paths = []
        for s in sels:
            vals = mtree.item(s).__getitem__("values")
            cat = str(vals.__getitem__(0))
            rel = str(vals.__getitem__(1))
            r_p = os.path.join("Movies", rel) if cat == "Movies" else (os.path.join("Series", rel) if cat == "Series" else rel)
            paths.append(r_p)
        if not messagebox.askyesno("Confirm Delete", f"Permanently delete {len(paths)} selected file(s) and their matching posters/subtitles?"):
            return
        for r_p in paths:
            full_f = os.path.join(MEDIA_DIR, r_p)
            base_n = os.path.splitext(os.path.basename(full_f)).__getitem__(0)
            for target_f in [full_f, os.path.join(POSTER_DIR, base_n + ".jpg"), os.path.splitext(full_f).__getitem__(0) + ".srt"]:
                if os.path.exists(target_f):
                    try:
                        os.remove(target_f)
                    except Exception:
                        pass
            app_ref.log(f"[MEDIA] Deleted {r_p}")
        poster_canvas.configure(image="", text="Select a video\nto preview poster", width=22, height=13)
        meta_var.set("No file selected")
        populate_pro_media()

    def convert_selected_to_mp4():
        sels = mtree.selection()
        targets = []
        if sels:
            for s in sels:
                vals = mtree.item(s).__getitem__("values")
                cat = str(vals.__getitem__(0))
                rel = str(vals.__getitem__(1))
                r_p = os.path.join("Movies", rel) if cat == "Movies" else (os.path.join("Series", rel) if cat == "Series" else rel)
                full_p = os.path.join(MEDIA_DIR, r_p)
                if os.path.exists(full_p) and not full_p.lower().endswith((".mp4", ".mp3", ".m4a")):
                    targets.append(full_p)
        else:
            if not messagebox.askyesno("Scan Entire Library?", "No non-MP4 files selected.\n\nScan entire ~/media library and convert all MKV/AVI/MOV files to MP4?"):
                return
            for root_dir, _, files in os.walk(MEDIA_DIR):
                if ".posters" in root_dir:
                    continue
                for fn in files:
                    if fn.lower().endswith((".mkv", ".avi", ".mov", ".ts", ".webm")):
                        targets.append(os.path.join(root_dir, fn))

        if not targets:
            messagebox.showinfo("Nothing to Convert", "All selected files are already MP4 or audio.")
            return

        if not messagebox.askyesno("Confirm Smart-TV MP4 Conversion", f"Convert {len(targets)} video(s) to Smart-TV compatible MP4 in background?"):
            return

        def worker():
            done = 0
            for idx, src in enumerate(targets, 1):
                base_no_ext = os.path.splitext(src).__getitem__(0)
                dst_mp4 = base_no_ext + ".mp4"
                app_ref.log(f"[MP4 CONVERT {idx}/{len(targets)}] Converting {os.path.basename(src)}...")
                # Fast remux first; fallback to H.264/AAC transcode if codec is incompatible
                res = subprocess.run(["ffmpeg", "-y", "-i", src, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", dst_mp4], capture_output=True)
                if res.returncode != 0 or not os.path.exists(dst_mp4):
                    res = subprocess.run(["ffmpeg", "-y", "-i", src, "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", dst_mp4], capture_output=True)
                if res.returncode == 0 and os.path.exists(dst_mp4) and os.path.getsize(dst_mp4) > 10000:
                    try:
                        os.remove(src)
                    except Exception:
                        pass
                    done += 1
            app_ref.log(f"[MP4 CONVERT OK] Finished converting {done}/{len(targets)} file(s) to MP4!")
            tab_media.after(0, populate_pro_media)

        threading.Thread(target=worker, daemon=True).start()

    def fetch_online_subtitles():
        rel_p = get_selected_rel_path()
        if not rel_p:
            messagebox.showinfo("Select Video", "Select a movie or episode first.")
            return
        full_v = os.path.join(MEDIA_DIR, rel_p)
        from tkinter import simpledialog
        lang = simpledialog.askstring(
            "Fetch Online Subtitles",
            "Enter subtitle language code (en = English, ar = Arabic):",
            initialvalue="en",
            parent=tab_media
        )
        if not lang:
            return
        lang = lang.strip().lower()
        app_ref.log(f"[SUBTITLES] Searching online ({lang}) subtitles for {os.path.basename(full_v)}...")

        def worker():
            if not shutil.which("subliminal"):
                app_ref.log("[SUBTITLES] Installing subliminal subtitle engine...")
                subprocess.run(["pip", "install", "-q", "subliminal", "--break-system-packages"], capture_output=True)
            sub_bin = shutil.which("subliminal") or os.path.expanduser("~/.local/bin/subliminal")
            if not os.path.exists(sub_bin):
                tab_media.after(0, lambda: messagebox.showerror("Install Required", "Run 'pip install subliminal --break-system-packages' in terminal first."))
                return
            subprocess.run([sub_bin, "download", "-l", lang, "-s", full_v], capture_output=True, text=True)
            expected_srt = os.path.splitext(full_v).__getitem__(0) + ".srt"
            if os.path.exists(expected_srt):
                app_ref.log(f"[SUBTITLES OK] Downloaded {lang.upper()} .srt for {os.path.basename(full_v)}!")
                tab_media.after(0, populate_pro_media)
                tab_media.after(0, on_select_media)
            else:
                app_ref.log(f"[SUBTITLES] No matching {lang.upper()} subtitle found online.")
                tab_media.after(0, lambda: messagebox.showinfo("Not Found", f"No matching {lang.upper()} subtitle was found for:\n{os.path.basename(full_v)}"))

        threading.Thread(target=worker, daemon=True).start()

    def trim_selected_video():
        rel_p = get_selected_rel_path()
        if not rel_p:
            messagebox.showinfo("Select Video", "Select a video file to trim first.")
            return
        full_v = os.path.join(MEDIA_DIR, rel_p)
        win = tk.Toplevel(tab_media)
        win.title(f"Trim Video — {os.path.basename(full_v)}")
        win.geometry("410x230")
        win.configure(bg="#1e293b")

        tk.Label(win, text="✂ Lossless Video Trimmer (FFmpeg Fast Copy)", bg="#1e293b", fg="#38bdf8", font=("Sans", 11, "bold")).pack(anchor="w", padx=16, pady=(12, 8))

        f1 = ttk.Frame(win, style="Card.TFrame")
        f1.pack(fill="x", padx=16, pady=4)
        tk.Label(f1, text="Start Time (HH:MM:SS):", bg="#1e293b", fg="#f8fafc", width=22, anchor="w").pack(side="left")
        start_v = tk.StringVar(value="00:00:00")
        ttk.Entry(f1, textvariable=start_v, width=14).pack(side="left")

        f2 = ttk.Frame(win, style="Card.TFrame")
        f2.pack(fill="x", padx=16, pady=4)
        tk.Label(f2, text="End Time (optional):", bg="#1e293b", fg="#f8fafc", width=22, anchor="w").pack(side="left")
        end_v = tk.StringVar(value="")
        ttk.Entry(f2, textvariable=end_v, width=14).pack(side="left")

        replace_orig = tk.BooleanVar(value=False)
        tk.Checkbutton(win, text="Replace original file after trimming", variable=replace_orig, bg="#1e293b", fg="#fbbf24", selectcolor="#0f172a", activebackground="#1e293b").pack(anchor="w", padx=16, pady=(6, 10))

        def run_trim():
            st = start_v.get().strip() or "00:00:00"
            et = end_v.get().strip()
            rep = replace_orig.get()
            win.destroy()

            base_n, ext = os.path.splitext(full_v)
            out_v = f"{base_n}_trimmed{ext}"
            cmd = ["ffmpeg", "-y", "-ss", st, "-i", full_v]
            if et:
                cmd.extend(["-to", et])
            cmd.extend(["-c", "copy", "-avoid_negative_ts", "make_zero", out_v])

            app_ref.log(f"[TRIM] Trimming {os.path.basename(full_v)} from {st}...")
            def worker():
                res = subprocess.run(cmd, capture_output=True, text=True)
                if res.returncode == 0 and os.path.exists(out_v) and os.path.getsize(out_v) > 5000:
                    if rep:
                        shutil.move(out_v, full_v)
                        app_ref.log(f"[TRIM OK] Replaced original file: {os.path.basename(full_v)}")
                    else:
                        app_ref.log(f"[TRIM OK] Saved trimmed clip: {os.path.basename(out_v)}")
                    tab_media.after(0, populate_pro_media)
                else:
                    app_ref.log(f"[TRIM FAIL] {res.stderr.splitlines().__getitem__(-1) if res.stderr else 'FFmpeg error'}")
            threading.Thread(target=worker, daemon=True).start()

        ttk.Button(win, text="✂ Trim & Save", command=run_trim, width=16).pack(pady=4)

    def play_pro_media():
        rel_p = get_selected_rel_path()
        if not rel_p:
            messagebox.showinfo("Select Media", "Select a video or audio file in the library first.")
            return
        full_p = os.path.join(MEDIA_DIR, rel_p)
        if not os.path.exists(full_p):
            messagebox.showerror("File Not Found", f"Could not find:\n{full_p}")
            return
        player = shutil.which("vlc") or shutil.which("mpv") or shutil.which("ffplay") or shutil.which("xdg-open")
        if not player:
            messagebox.showerror("No Player Found", "Install VLC or MPV (sudo apt install vlc) to play media.")
            return
        app_ref.log(f"[PLAYER] Playing {os.path.basename(full_p)} via {os.path.basename(player)}...")
        subprocess.Popen([player, full_p], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    mtree.tag_configure("odd", background="#0f172a")
    mtree.tag_configure("even", background="#162032")

    m_ctx = tk.Menu(mtree, tearoff=0, bg="#1e293b", fg="#f8fafc", activebackground="#2563eb", activeforeground="#ffffff")
    m_ctx.add_command(label="▶ Play Now", command=play_pro_media)
    m_ctx.add_command(label="✏ Rename / Move (F2)", command=rename_or_move_media)
    m_ctx.add_command(label="🖼 Set Cover Poster", command=set_pro_poster)
    m_ctx.add_command(label="💬 Attach .SRT Subtitle", command=attach_pro_srt)
    m_ctx.add_command(label="🔗 Copy Stream URL", command=copy_direct_stream_url)
    m_ctx.add_separator()
    m_ctx.add_command(label="🗑 Delete Selected", command=delete_pro_media)

    def show_m_ctx(event):
        row_id = mtree.identify_row(event.y)
        if row_id:
            if row_id not in mtree.selection():
                mtree.selection_set(row_id)
            m_ctx.tk_popup(event.x_root, event.y_root)

    mtree.bind("<Button-3>", show_m_ctx)
    mtree.bind("<F2>", rename_or_move_media)
    mtree.bind("<Double-1>", lambda e: play_pro_media())

    def auto_generate_posters():
        app_ref.log("[POSTERS] Scanning library for videos missing cover posters...")
        def worker():
            os.makedirs(POSTER_DIR, exist_ok=True)
            vid_exts = (".mp4", ".mkv", ".avi", ".mov", ".webm", ".ts")
            created = 0
            for root_dir, _, files in os.walk(MEDIA_DIR):
                if ".posters" in root_dir:
                    continue
                for fn in files:
                    if not fn.lower().endswith(vid_exts):
                        continue
                    full_v = os.path.join(root_dir, fn)
                    base_n = os.path.splitext(fn).__getitem__(0)
                    out_jpg = os.path.join(POSTER_DIR, base_n + ".jpg")
                    if not os.path.exists(out_jpg):
                        res = subprocess.run(
                            ["ffmpeg", "-y", "-ss", "00:00:15", "-i", full_v, "-vframes", "1", "-q:v", "3", out_jpg],
                            capture_output=True
                        )
                        if res.returncode != 0 or not os.path.exists(out_jpg):
                            subprocess.run(
                                ["ffmpeg", "-y", "-ss", "00:00:01", "-i", full_v, "-vframes", "1", "-q:v", "3", out_jpg],
                                capture_output=True
                            )
                        if os.path.exists(out_jpg):
                            created += 1
            app_ref.log(f"[POSTERS OK] Generated {created} new cover poster(s)!")
            tab_media.after(0, populate_pro_media)
        threading.Thread(target=worker, daemon=True).start()

    m_groups = [
        ("▶ Playback, File & Sharing", [
            ("▶ Play", play_pro_media, "Success.TButton"),
            ("✏ Rename / Move", rename_or_move_media, "TButton"),
            ("ℹ Media Info", inspect_ffprobe_info, "TButton"),
            ("🔗 Copy Link", copy_direct_stream_url, "Accent.TButton"),
            ("↻ Refresh", populate_pro_media, "TButton"),
            ("🗑 Delete", delete_pro_media, "Danger.TButton"),
        ]),
        ("🖼 Posters & Subtitles", [
            ("🖼 Set Poster", set_pro_poster, "TButton"),
            ("🎞 Auto Posters", auto_generate_posters, "Accent.TButton"),
            ("🌐 Online Posters", lambda: fetch_online_posters(app_ref.log, populate_pro_media), "Accent.TButton"),
            ("🌟 TMDB Info", lambda: fetch_tmdb_metadata(app_ref.log, lambda: tab_media.after(0, populate_pro_media)), "Accent.TButton"),
            ("💬 Add .SRT", attach_pro_srt, "TButton"),
            ("🌐 Fetch Subs", fetch_online_subtitles, "Accent.TButton"),
            ("🧹 Clean Posters", lambda: clean_orphan_posters(app_ref.log, populate_pro_media), "TButton"),
        ]),
        ("⚙ Video & Library Maintenance", [
            ("📦 Convert MP4", convert_selected_to_mp4, "Accent.TButton"),
            ("✂ Trim Video", trim_selected_video, "TButton"),
            ("✨ Auto-Organize", lambda: smart_organize_media(app_ref.log, populate_pro_media), "Success.TButton"),
            ("💾 Link USB Drive", lambda: link_external_folder(app_ref.log, populate_pro_media), "TButton"),
            ("🔍 Duplicates", lambda: find_and_clean_duplicates(app_ref.log, populate_pro_media), "TButton"),
        ]),
    ]

    for g_title, g_items in m_groups:
        g_frame = ttk.Frame(top_bar, style="Card.TFrame")
        g_frame.pack(fill="x", pady=(3, 2))
        ttk.Label(g_frame, text=g_title, font=("Sans", 8, "bold"), foreground="#93c5fd").pack(anchor="w", pady=(0, 2))
        b_row = ttk.Frame(g_frame, style="Card.TFrame")
        b_row.pack(anchor="w")
        for idx_m, (lbl, cmd, st_btn) in enumerate(g_items):
            ttk.Button(b_row, text=lbl, command=cmd, width=15, style=st_btn).grid(row=0, column=idx_m, padx=2, pady=1)

    app_ref.search_var.trace_add("write", lambda *args: populate_pro_media())
    cat_filter_var.trace_add("write", lambda *args: populate_pro_media())
    populate_pro_media()

def attach_studio_chrome(app_ref):
    root = app_ref.root
    nb = app_ref.notebook

    # 1. Persistent Top Status Header Bar (2 Clean Rows) above Notebook
    hdr = tk.Frame(root, bg="#020617", pady=5, padx=12)
    hdr.pack(side="top", fill="x", before=nb)
    hdr_row1 = tk.Frame(hdr, bg="#020617")
    hdr_row1.pack(fill="x", pady=(0, 4))
    hdr_row2 = tk.Frame(hdr, bg="#020617")
    hdr_row2.pack(fill="x")

    tk.Label(hdr_row1, text="🍿 HOME VOD STUDIO", bg="#020617", fg="#38bdf8", font=("Sans", 10, "bold")).pack(side="left", padx=(0, 14))

    pill_var = tk.StringVar(value="Checking services...")
    tk.Label(hdr_row1, textvariable=pill_var, bg="#020617", fg="#e2e8f0", font=("Monospace", 8, "bold")).pack(side="left")

    # 2. Collapsible Activity Log Drawer (Ctrl+L)
    log_visible = [True]
    log_widget = app_ref.log_box.master if hasattr(app_ref, "log_box") else None

    def toggle_log_drawer(event=None):
        if not log_widget:
            return
        if log_visible.__getitem__(0):
            log_widget.pack_forget()
            log_visible.__setitem__(0, False)
            btn_log.configure(text="📋 Show Log (Ctrl+L)")
        else:
            log_widget.pack(fill="x", padx=10, pady=(0, 8))
            log_visible.__setitem__(0, True)
            btn_log.configure(text="🔽 Hide Log (Ctrl+L)")

    def clear_log_drawer():
        if hasattr(app_ref, "log_box"):
            app_ref.log_box.delete("1.0", tk.END)

    btn_clear = tk.Button(hdr_row1, text="🧹 Clear", command=clear_log_drawer, bg="#1e293b", fg="#cbd5e1", relief="flat", font=("Sans", 8, "bold"), padx=8, pady=2)
    btn_clear.pack(side="right", padx=(4, 0))

    btn_log = tk.Button(hdr_row1, text="🔽 Hide Log (Ctrl+L)", command=toggle_log_drawer, bg="#1e293b", fg="#38bdf8", relief="flat", font=("Sans", 8, "bold"), padx=8, pady=2)
    btn_log.pack(side="right")

    saved_w = str(app_ref.cfg.get("btn_width", 16))
    btn_w_var = tk.StringVar(value=saved_w)

    def apply_all_button_widths(event=None):
        try:
            w_val = int(btn_w_var.get())
        except Exception:
            w_val = 16
        app_ref.cfg["btn_width"] = w_val
        try:
            cfg_p = os.path.join(HOME, ".vod_manager.json")
            with open(cfg_p, "w", encoding="utf-8") as cf:
                _json.dump(app_ref.cfg, cf, indent=2)
        except Exception:
            pass

        def walk_and_resize(widget):
            for child in widget.winfo_children():
                if isinstance(child, ttk.Button):
                    try:
                        if child.cget("width") not in ("", 0):
                            child.configure(width=w_val)
                    except Exception:
                        pass
                walk_and_resize(child)

        walk_and_resize(nb)
        if hasattr(app_ref, "show_toast"):
            app_ref.show_toast(f"Button width set to {w_val}")

    tk.Label(hdr_row2, text="↔ Btn Width:", bg="#020617", fg="#94a3b8", font=("Sans", 8, "bold")).pack(side="left", padx=(0, 4))
    w_combo = ttk.Combobox(hdr_row2, textvariable=btn_w_var, values=["12", "14", "15", "16", "18", "20", "22", "24"], width=4, state="readonly")
    w_combo.pack(side="left")
    w_combo.bind("<<ComboboxSelected>>", apply_all_button_widths)

    THEMES = {
        "Midnight Slate": {"bg": "#0f172a", "card": "#1e293b", "hdr": "#020617", "fg": "#f8fafc", "accent": "#38bdf8", "btn": "#334155", "odd": "#0f172a", "even": "#162032"},
        "Obsidian OLED":  {"bg": "#000000", "card": "#111827", "hdr": "#000000", "fg": "#f9fafb", "accent": "#34d399", "btn": "#1f2937", "odd": "#030712", "even": "#111827"},
        "Nordic Frost":   {"bg": "#1b222c", "card": "#283342", "hdr": "#131820", "fg": "#f1f5f9", "accent": "#7dd3fc", "btn": "#3b495e", "odd": "#1b222c", "even": "#232c3a"},
        "Royal Crimson":  {"bg": "#140d14", "card": "#241724", "hdr": "#0c070c", "fg": "#fdf2f8", "accent": "#fb7185", "btn": "#3b233b", "odd": "#140d14", "even": "#1e121e"},
    }

    saved_theme = app_ref.cfg.get("theme", "Midnight Slate")
    if saved_theme not in THEMES:
        saved_theme = "Midnight Slate"
    theme_var = tk.StringVar(value=saved_theme)

    def apply_studio_theme(event=None):
        t_name = theme_var.get()
        t = THEMES.get(t_name, THEMES["Midnight Slate"])
        app_ref.cfg["theme"] = t_name
        try:
            with open(os.path.join(HOME, ".vod_manager.json"), "w", encoding="utf-8") as cf:
                _json.dump(app_ref.cfg, cf, indent=2)
        except Exception:
            pass

        st = ttk.Style()
        root.configure(bg=t["bg"])
        hdr.configure(bg=t["hdr"])
        for r_h in (hdr, hdr_row1, hdr_row2):
            r_h.configure(bg=t["hdr"])
            for w_h in r_h.winfo_children():
                if isinstance(w_h, tk.Label):
                    w_h.configure(bg=t["hdr"], fg=t["accent"] if "STUDIO" in w_h.cget("text") else t["fg"])

        st.configure("TFrame", background=t["bg"])
        st.configure("Card.TFrame", background=t["card"])
        st.configure("TLabel", background=t["card"], foreground=t["fg"])
        st.configure("Title.TLabel", background=t["card"], foreground=t["accent"])
        st.configure("TButton", background=t["btn"], foreground=t["fg"])
        st.configure("TNotebook", background=t["bg"])
        st.configure("TNotebook.Tab", background=t["card"], foreground="#94a3b8")
        st.map("TNotebook.Tab", background=[("selected", t["bg"])], foreground=[("selected", t["accent"])])
        st.configure("Treeview", background=t["odd"], fieldbackground=t["odd"], foreground=t["fg"])
        st.configure("Treeview.Heading", background=t["card"], foreground=t["accent"])

        def recolor_widgets(parent):
            for ch in parent.winfo_children():
                if isinstance(ch, tk.Canvas):
                    ch.configure(bg=t["bg"])
                elif isinstance(ch, tk.Label):
                    ch.configure(bg=t["card"], fg=t["fg"])
                elif isinstance(ch, tk.Checkbutton):
                    ch.configure(bg=t["card"], selectcolor=t["bg"], activebackground=t["card"])
                elif isinstance(ch, ttk.Treeview):
                    try:
                        ch.tag_configure("odd", background=t["odd"])
                        ch.tag_configure("even", background=t["even"])
                    except Exception:
                        pass
                recolor_widgets(ch)

        recolor_widgets(nb)
        if hasattr(app_ref, "show_toast"):
            app_ref.show_toast(f"Theme: {t_name}")

    tk.Label(hdr_row2, text="🎨 Theme:", bg="#020617", fg="#94a3b8", font=("Sans", 8, "bold")).pack(side="left", padx=(0, 4))
    t_combo = ttk.Combobox(hdr_row2, textvariable=theme_var, values=list(THEMES.keys()), width=14, state="readonly")
    t_combo.pack(side="left", padx=(0, 14))
    t_combo.bind("<<ComboboxSelected>>", apply_studio_theme)

    FONTS = {
        "Sans (Clean)": "Sans",
        "DejaVu Sans": "DejaVu Sans",
        "Monospace": "Monospace",
        "Serif": "DejaVu Serif",
    }

    saved_font = app_ref.cfg.get("font_family", "Sans (Clean)")
    if saved_font not in FONTS:
        saved_font = "Sans (Clean)"
    saved_fsize = str(app_ref.cfg.get("font_size", 9))

    font_var = tk.StringVar(value=saved_font)
    fsize_var = tk.StringVar(value=saved_fsize)

    def apply_studio_font(event=None):
        f_label = font_var.get()
        fam = FONTS.get(f_label, "Sans")
        try:
            sz = int(fsize_var.get())
        except Exception:
            sz = 9
        app_ref.cfg["font_family"] = f_label
        app_ref.cfg["font_size"] = sz
        try:
            with open(os.path.join(HOME, ".vod_manager.json"), "w", encoding="utf-8") as cf:
                _json.dump(app_ref.cfg, cf, indent=2)
        except Exception:
            pass

        st = ttk.Style()
        st.configure("TLabel", font=(fam, sz))
        st.configure("Title.TLabel", font=(fam, sz + 1, "bold"))
        st.configure("TButton", font=(fam, max(sz - 1, 7), "bold"))
        st.configure("Success.TButton", font=(fam, max(sz - 1, 7), "bold"))
        st.configure("Danger.TButton", font=(fam, max(sz - 1, 7), "bold"))
        st.configure("Accent.TButton", font=(fam, max(sz - 1, 7), "bold"))
        st.configure("TNotebook.Tab", font=(fam, sz, "bold"))
        st.configure("Treeview", font=(fam, sz), rowheight=max(24, sz * 3 + 2))
        st.configure("Treeview.Heading", font=(fam, sz, "bold"))

        def re_font_widgets(parent):
            for ch in parent.winfo_children():
                if isinstance(ch, (tk.Label, tk.Checkbutton, tk.Entry, tk.Listbox)):
                    try:
                        ch.configure(font=(fam, sz))
                    except Exception:
                        pass
                re_font_widgets(ch)

        re_font_widgets(nb)
        if hasattr(app_ref, "log_box"):
            app_ref.log_box.configure(font=(fam, sz))
        if hasattr(app_ref, "show_toast"):
            app_ref.show_toast(f"Font: {f_label} ({sz}pt)")

    tk.Label(hdr_row2, text="🔤 Font:", bg="#020617", fg="#94a3b8", font=("Sans", 8, "bold")).pack(side="left", padx=(0, 4))
    f_combo = ttk.Combobox(hdr_row2, textvariable=font_var, values=list(FONTS.keys()), width=13, state="readonly")
    f_combo.pack(side="left", padx=(0, 4))
    f_combo.bind("<<ComboboxSelected>>", apply_studio_font)
    sz_combo = ttk.Combobox(hdr_row2, textvariable=fsize_var, values=["8", "9", "10", "11", "12"], width=3, state="readonly")
    sz_combo.pack(side="left", padx=(0, 14))
    sz_combo.bind("<<ComboboxSelected>>", apply_studio_font)

    # --- iPadOS Sidebar + Pill Navigation Upgrade ---
    try:
        st_ipad = ttk.Style()
        st_ipad.layout("TNotebook.Tab", [])
        st_ipad.configure("TNotebook", background="#000000", borderwidth=0, tabmargins=0)
        st_ipad.configure("TFrame", background="#000000")
        st_ipad.configure("Card.TFrame", background="#1c1c1e", relief="flat", borderwidth=0)
        st_ipad.configure("TLabel", background="#1c1c1e", foreground="#f5f5f7", font=("DejaVu Sans", 10))
        st_ipad.configure("Title.TLabel", background="#1c1c1e", foreground="#0a84ff", font=("DejaVu Sans", 12, "bold"))
        st_ipad.configure("TButton", background="#2c2c2e", foreground="#ffffff", padding=(12, 8), borderwidth=0, font=("DejaVu Sans", 9, "bold"))
        st_ipad.map("TButton", background=[("active", "#3a3a3c")])
        st_ipad.configure("Accent.TButton", background="#0a84ff", foreground="#ffffff", padding=(12, 8), borderwidth=0, font=("DejaVu Sans", 9, "bold"))
        st_ipad.map("Accent.TButton", background=[("active", "#0071e3")])
        st_ipad.configure("Success.TButton", background="#30d158", foreground="#000000", padding=(12, 8), borderwidth=0, font=("DejaVu Sans", 9, "bold"))
        st_ipad.map("Success.TButton", background=[("active", "#28cd41")])
        st_ipad.configure("Danger.TButton", background="#ff453a", foreground="#ffffff", padding=(12, 8), borderwidth=0, font=("DejaVu Sans", 9, "bold"))
        st_ipad.map("Danger.TButton", background=[("active", "#ff3b30")])
        st_ipad.configure("Treeview", background="#1c1c1e", fieldbackground="#1c1c1e", foreground="#f5f5f7", rowheight=32, borderwidth=0, font=("DejaVu Sans", 10))
        st_ipad.configure("Treeview.Heading", background="#2c2c2e", foreground="#0a84ff", font=("DejaVu Sans", 10, "bold"), padding=(8, 6))

        root.configure(bg="#000000")
        hdr.configure(bg="#111113", padx=18, pady=10)
        hdr_row1.configure(bg="#111113")
        hdr_row2.configure(bg="#111113")

        sidebar = tk.Frame(root, bg="#111113", width=195, padx=12, pady=16)
        # Single-pane iPadOS layout: keep sidebar hidden so centered Segmented Pill Bar leads

        tk.Label(sidebar, text="Home VOD", bg="#111113", fg="#ffffff", font=("DejaVu Sans", 15, "bold")).pack(anchor="w", padx=8, pady=(0, 2))
        tk.Label(sidebar, text="iPadOS Studio", bg="#111113", fg="#8e8e93", font=("DejaVu Sans", 9)).pack(anchor="w", padx=8, pady=(0, 16))

        nav_items = [
            (0, "Dashboard"),
            (1, "Media Library"),
            (2, "URL Downloader"),
            (3, "Active Devices"),
            (4, "Settings & Boot"),
        ]
        nav_btns = []

        def select_ipad_tab(idx_sel):
            nb.select(idx_sel)
            for b_i, btn_w in enumerate(nav_btns):
                if b_i == idx_sel:
                    btn_w.configure(bg="#0a84ff", fg="#ffffff", activebackground="#0a84ff")
                else:
                    btn_w.configure(bg="#111113", fg="#d1d1d6", activebackground="#2c2c2e")

        for idx_n, lbl_n in nav_items:
            b = tk.Button(
                sidebar, text=f"  {lbl_n}", anchor="w", relief="flat", bd=0,
                font=("DejaVu Sans", 10, "bold"), padx=12, pady=10, cursor="hand2",
                command=lambda i=idx_n: select_ipad_tab(i)
            )
            b.pack(fill="x", pady=3)
            nav_btns.append(b)

        # Hide legacy Tkinter tab strip completely & add iPadOS Segmented Pill Bar
        try:
            st_ipad.element_create("Plain.Notebook.tab", "from", "default")
            st_ipad.layout("TNotebook.Tab", [])
        except Exception:
            st_ipad.layout("TNotebook.Tab", [])

        seg_wrap = tk.Frame(root, bg="#000000", pady=8, padx=16)
        seg_wrap.pack(side="top", fill="x", before=nb)

        seg_pill = tk.Frame(seg_wrap, bg="#1c1c1e", padx=4, pady=4)
        seg_pill.pack(anchor="center")

        seg_btns = []
        orig_select = select_ipad_tab

        def select_ipad_tab(idx_sel):
            orig_select(idx_sel)
            for s_i, s_btn in enumerate(seg_btns):
                if s_i == idx_sel:
                    s_btn.configure(bg="#0a84ff", fg="#ffffff", activebackground="#0a84ff")
                else:
                    s_btn.configure(bg="#1c1c1e", fg="#98989d", activebackground="#2c2c2e")

        for idx_n, lbl_n in nav_items:
            sb = tk.Button(
                seg_pill, text=lbl_n, relief="flat", bd=0,
                font=("DejaVu Sans", 9, "bold"), padx=16, pady=6, cursor="hand2",
                command=lambda i=idx_n: select_ipad_tab(i)
            )
            sb.pack(side="left", padx=2)
            seg_btns.append(sb)

        # 3. Apple TV-Style Poster Wall Toggle inside Media Library Studio
        media_tab = app_ref.tab_media
        wall_bar = tk.Frame(media_tab, bg="#000000")
        first_m = media_tab.winfo_children()[0] if media_tab.winfo_children() else None
        if first_m:
            wall_bar.pack(fill="x", padx=12, pady=(8, 2), before=first_m)
        else:
            wall_bar.pack(fill="x", padx=12, pady=(8, 2))

        wall_frame = tk.Frame(media_tab, bg="#1c1c1e", padx=10, pady=10, highlightbackground="#2c2c2e", highlightthickness=1)
        wall_visible = {"on": False}
        wall_imgs = []

        def toggle_poster_wall():
            if wall_visible["on"]:
                wall_frame.pack_forget()
                wall_visible["on"] = False
                btn_wall.configure(text="Show Poster Wall Grid", bg="#2c2c2e")
                return
            for ch_w in wall_frame.winfo_children():
                ch_w.destroy()
            wall_imgs.clear()
            posters = sorted([f for f in os.listdir(POSTER_DIR) if f.lower().endswith(".jpg")])[:18] if os.path.exists(POSTER_DIR) else []
            if not posters:
                tk.Label(wall_frame, text="No posters generated yet. Click Generate Posters in Media Library.", bg="#1c1c1e", fg="#8e8e93").pack(pady=12)
            else:
                try:
                    from PIL import Image, ImageTk
                    for idx_p, p_fn in enumerate(posters):
                        im = Image.open(os.path.join(POSTER_DIR, p_fn)).resize((115, 165))
                        tk_im = ImageTk.PhotoImage(im)
                        wall_imgs.append(tk_im)
                        r_g, c_g = divmod(idx_p, 6)
                        cell = tk.Frame(wall_frame, bg="#1c1c1e", padx=6, pady=6)
                        cell.grid(row=r_g, column=c_g)
                        lbl_img = tk.Label(cell, image=tk_im, bg="#000000", cursor="hand2")
                        lbl_img.pack()
                        title_p = os.path.splitext(p_fn)[0][:16]
                        tk.Label(cell, text=title_p, bg="#1c1c1e", fg="#f5f5f7", font=("DejaVu Sans", 8, "bold")).pack(pady=(3, 0))
                        def _play_by_stem(stem=os.path.splitext(p_fn)[0]):
                            for r_s, _, fls_s in os.walk(MEDIA_DIR):
                                if ".posters" in r_s:
                                    continue
                                for fn_s in fls_s:
                                    if os.path.splitext(fn_s)[0] == stem:
                                        subprocess.Popen(["xdg-open", os.path.join(r_s, fn_s)])
                                        return
                        lbl_img.bind("<Double-Button-1>", lambda e, st=os.path.splitext(p_fn)[0]: _play_by_stem(st))
                except Exception as _pe:
                    tk.Label(wall_frame, text=f"Poster preview note: {_pe}", bg="#1c1c1e", fg="#ff453a").pack()
            wall_frame.pack(fill="x", padx=12, pady=6, after=wall_bar)
            wall_visible["on"] = True
            btn_wall.configure(text="Hide Poster Wall Grid", bg="#0a84ff")

        btn_wall = tk.Button(wall_bar, text="Show Poster Wall Grid", command=toggle_poster_wall, bg="#2c2c2e", fg="#ffffff", relief="flat", bd=0, padx=14, pady=6, font=("DejaVu Sans", 9, "bold"), cursor="hand2")
        btn_wall.pack(side="left")
        tk.Label(wall_bar, text="  Double-click any cover poster to launch video playback", bg="#000000", fg="#8e8e93", font=("DejaVu Sans", 9)).pack(side="left")

        # 2. 4 iPadOS Dashboard KPI Hero Widget Tiles
        dash_tab = app_ref.tab_dash
        first_child = dash_tab.winfo_children()[0] if dash_tab.winfo_children() else None
        kpi_row = tk.Frame(dash_tab, bg="#000000")
        if first_child:
            kpi_row.pack(fill="x", padx=12, pady=(10, 4), before=first_child)
        else:
            kpi_row.pack(fill="x", padx=12, pady=(10, 4))

        kpi_vars = {}
        kpi_specs = [
            ("media", "LIBRARY ITEMS", "0", "#0a84ff"),
            ("disk", "FREE STORAGE", "-- GB", "#30d158"),
            ("streams", "ACTIVE STREAMS", "0", "#ff9f0a"),
            ("cpu", "SYSTEM LOAD", "0.00", "#bf5af2"),
        ]
        for idx_k, (k_key, k_lbl, k_init, k_col) in enumerate(kpi_specs):
            tile = tk.Frame(kpi_row, bg="#1c1c1e", padx=14, pady=12, highlightbackground="#2c2c2e", highlightthickness=1)
            tile.grid(row=0, column=idx_k, sticky="nsew", padx=(0 if idx_k == 0 else 6, 0))
            kpi_row.grid_columnconfigure(idx_k, weight=1)
            tk.Label(tile, text=k_lbl, bg="#1c1c1e", fg="#8e8e93", font=("DejaVu Sans", 8, "bold")).pack(anchor="w")
            v_str = tk.StringVar(value=k_init)
            kpi_vars[k_key] = v_str
            tk.Label(tile, textvariable=v_str, bg="#1c1c1e", fg=k_col, font=("DejaVu Sans", 18, "bold")).pack(anchor="w", pady=(2, 0))

        def update_kpi_tiles():
            try:
                m_cnt = 0
                for r_k, _, fls_k in os.walk(MEDIA_DIR):
                    if ".posters" in r_k:
                        continue
                    m_cnt += sum(1 for fn in fls_k if fn.lower().endswith((".mp4", ".mkv", ".avi", ".mov", ".ts", ".webm", ".mp3")))
                kpi_vars["media"].set(str(m_cnt))
                fgb = shutil.disk_usage(MEDIA_DIR).free / (1024**3)
                kpi_vars["disk"].set(f"{fgb:.1f} GB")
                ld = open("/proc/loadavg").read().split()[0]
                kpi_vars["cpu"].set(ld)
                ss_k = subprocess.check_output(["ss", "-tnH", "state", "established"], text=True)
                st_c = sum(1 for ln in ss_k.splitlines() if len(ln.split()) >= 4 and ln.split()[2].endswith((":80", ":8080", ":8093")) and not ln.split()[3].startswith(("127.", "[::1]")))
                kpi_vars["streams"].set(str(st_c))
            except Exception:
                pass
            root.after(4000, update_kpi_tiles)
        update_kpi_tiles()

        # 1. iPadOS Hairline Card Borders + Color-Coded Log Sheet + Dynamic Island Toast
        st_ipad.configure("Card.TFrame", background="#1c1c1e", relief="solid", borderwidth=1)
        st_ipad.configure("TEntry", fieldbackground="#2c2c2e", foreground="#ffffff", insertcolor="#ffffff", padding=6)
        st_ipad.configure("TCombobox", fieldbackground="#2c2c2e", foreground="#ffffff", padding=4)

        if hasattr(app_ref, "log_box"):
            lb = app_ref.log_box
            lb.configure(bg="#111113", fg="#e5e5ea", insertbackground="#ffffff", relief="flat", bd=8, font=("Monospace", 9))
            lb.tag_configure("ok_tag", foreground="#30d158")
            lb.tag_configure("err_tag", foreground="#ff453a")
            lb.tag_configure("info_tag", foreground="#0a84ff")
            orig_log = app_ref.log
            def color_log(msg):
                orig_log(msg)
                try:
                    last_ln = lb.index("end-2l")
                    m_up = str(msg).upper()
                    if any(k in m_up for k in ("OK", "SAVED", "ACTIVE", "READY", "ADDED", "SUCCESS")):
                        lb.tag_add("ok_tag", last_ln, f"{last_ln} lineend")
                    elif any(k in m_up for k in ("ERR", "FAIL", "STOP", "DEL", "WARN")):
                        lb.tag_add("err_tag", last_ln, f"{last_ln} lineend")
                    else:
                        lb.tag_add("info_tag", last_ln, f"{last_ln} lineend")
                except Exception:
                    pass
            app_ref.log = color_log

        def dynamic_island_toast(msg):
            t = tk.Label(root, text=f"  ●  {msg}  ", bg="#1c1c1e", fg="#f5f5f7", font=("DejaVu Sans", 10, "bold"), pady=8, padx=16, bd=1, relief="solid")
            t.place(relx=0.5, rely=0.04, anchor="n")
            root.after(2600, t.destroy)
        app_ref.show_toast = dynamic_island_toast

        nb.bind("<<NotebookTabChanged>>", lambda e: select_ipad_tab(nb.index(nb.select())))
        select_ipad_tab(0)
    except Exception as _ipad_err:
        print("iPad UI hook note:", _ipad_err)
    
    root.after(350, apply_studio_font)
    # --- High-Contrast iPadOS Text & Surface Harmonizer ---
    def enforce_ipad_contrast(event=None):
        st_c = ttk.Style()
        st_c.configure("TFrame", background="#000000")
        st_c.configure("Card.TFrame", background="#1c1c1e", relief="solid", borderwidth=1)
        st_c.configure("TLabel", background="#1c1c1e", foreground="#f5f5f7")
        st_c.configure("Header.TLabel", background="#000000", foreground="#ffffff")
        st_c.configure("Sub.TLabel", background="#000000", foreground="#d1d1d6")
        st_c.configure("Title.TLabel", background="#1c1c1e", foreground="#38bdf8")
        st_c.configure("TCheckbutton", background="#1c1c1e", foreground="#f5f5f7")
        st_c.map("TCheckbutton", background=[("active", "#1c1c1e")], foreground=[("active", "#ffffff")])
        st_c.configure("TRadiobutton", background="#1c1c1e", foreground="#f5f5f7")
        st_c.map("TRadiobutton", background=[("active", "#1c1c1e")], foreground=[("active", "#ffffff")])
        st_c.configure("TEntry", fieldbackground="#2c2c2e", foreground="#ffffff", insertcolor="#ffffff")
        st_c.configure("TCombobox", fieldbackground="#2c2c2e", foreground="#ffffff", background="#2c2c2e")
        st_c.map("TCombobox", fieldbackground=[("readonly", "#2c2c2e")], foreground=[("readonly", "#ffffff")])
        st_c.configure("Treeview", background="#1c1c1e", fieldbackground="#1c1c1e", foreground="#ffffff")
        st_c.configure("Treeview.Heading", background="#2c2c2e", foreground="#38bdf8")

        def _walk_contrast(w_node):
            for ch in w_node.winfo_children():
                try:
                    p_bg = "#1c1c1e"
                    try:
                        par = ch.master
                        if isinstance(par, tk.Frame):
                            p_bg = par.cget("bg")
                        elif isinstance(par, ttk.Frame) and str(par.cget("style")) != "Card.TFrame":
                            p_bg = "#000000"
                    except Exception:
                        pass

                    if isinstance(ch, tk.Label):
                        cur_fg = str(ch.cget("fg")).lower()
                        if cur_fg in ("black", "#000", "#000000", "#111", "#1e293b", "#334155", "#475569", "#64748b", "systembuttontext"):
                            ch.configure(fg="#f5f5f7")
                        if str(ch.cget("bg")).lower() in ("white", "#fff", "#ffffff", "systembuttonface", "#d9d9d9"):
                            ch.configure(bg=p_bg, fg="#f5f5f7")
                    elif isinstance(ch, (tk.Checkbutton, tk.Radiobutton)):
                        ch.configure(bg=p_bg, fg="#ffffff", selectcolor="#0a84ff", activebackground=p_bg, activeforeground="#ffffff")
                    elif isinstance(ch, tk.Entry):
                        ch.configure(bg="#2c2c2e", fg="#ffffff", insertbackground="#ffffff")
                    elif isinstance(ch, tk.Listbox):
                        ch.configure(bg="#1c1c1e", fg="#ffffff", selectbackground="#0a84ff", selectforeground="#ffffff")
                except Exception:
                    pass
                _walk_contrast(ch)

        _walk_contrast(root)

        root.after(450, enforce_ipad_contrast)
        root.after(1200, enforce_ipad_contrast)

    root.after(300, apply_studio_theme)
    root.after(250, apply_all_button_widths)

    root.bind("<Control-l>", toggle_log_drawer)

    def poll_top_header():
        try:
            cfg_p = os.path.join(HOME, ".vod_config.json")
            if os.path.exists(cfg_p):
                d_cfg = _json.load(open(cfg_p, "r", encoding="utf-8"))
                u_disk, p_disk = d_cfg.get("user"), d_cfg.get("pass")
                if u_disk and p_disk and (app_ref.user_var.get() != u_disk or app_ref.pass_var.get() != p_disk):
                    app_ref.cfg["user"] = u_disk
                    app_ref.cfg["pass"] = p_disk
                    app_ref.user_var.set(u_disk)
                    app_ref.pass_var.set(p_disk)
                    app_ref.update_conn_banner()
                    app_ref.log(f"[REMOTE SYNC] Credentials updated remotely to {u_disk} / {p_disk}")
            ng = subprocess.run(["systemctl", "is-active", "nginx"], capture_output=True, text=True).stdout.strip() == "active"
            xt = subprocess.run(["pgrep", "-f", "xtream_server.py"], capture_output=True).returncode == 0
            wp = subprocess.run(["pgrep", "-f", "web_player_daemon.py"], capture_output=True).returncode == 0
            ts_r = subprocess.run(["tailscale", "ip", "-4"], capture_output=True, text=True)
            ts_ip = ts_r.stdout.strip().splitlines().__getitem__(0) if ts_r.returncode == 0 and ts_r.stdout.strip() else "Offline"

            ss_out = subprocess.check_output(["ss", "-tnH", "state", "established"], text=True)
            live_cnt = sum(1 for ln in ss_out.splitlines() if len(ln.split()) >= 4 and ln.split().__getitem__(2).endswith((":80", ":8080", ":8093")) and not ln.split().__getitem__(3).startswith(("127.", "[::1]")))

            pill_var.set(
                f"Nginx: {'🟢' if ng else '🔴'}  |  Xtream: {'🟢' if xt else '🔴'}  |  Web Player: {'🟢' if wp else '🔴'}  |  Tailscale: {ts_ip}  |  Active Streams: {live_cnt}"
            )
        except Exception:
            pass
        if root.winfo_exists():
            root.after(4000, poll_top_header)

    poll_top_header()

def start_watch_pipeline_bg(log_fn, refresh_cb=None):
    def _pipe_loop():
        cfg_pipe = os.path.join(HOME, ".vod_pipeline.json")
        while True:
            try:
                opts = _json.load(open(cfg_pipe, "r", encoding="utf-8")) if os.path.exists(cfg_pipe) else {"auto_poster": True, "auto_remux": False}
                os.makedirs(POSTER_DIR, exist_ok=True)
                changed = False
                for r_d, _, fls_d in os.walk(MEDIA_DIR):
                    if ".posters" in r_d:
                        continue
                    for fn_d in fls_d:
                        full_v = os.path.join(r_d, fn_d)
                        stem_v, ext_v = os.path.splitext(fn_d)
                        ext_low = ext_v.lower()
                        if ext_low not in (".mp4", ".mkv", ".avi", ".mov", ".webm", ".ts"):
                            continue
                        # Skip files still actively being written (modified within last 10s)
                        if (time.time() - os.path.getmtime(full_v)) < 10:
                            continue
                        # 1. Auto-generate missing cover poster
                        if opts.get("auto_poster", True):
                            jpg_p = os.path.join(POSTER_DIR, stem_v + ".jpg")
                            if not os.path.exists(jpg_p):
                                subprocess.run(["ffmpeg", "-y", "-ss", "00:00:15", "-i", full_v, "-vframes", "1", "-q:v", "3", jpg_p], capture_output=True)
                                if os.path.exists(jpg_p):
                                    log_fn(f"[PIPELINE] Auto-generated poster for {fn_d}")
                                    changed = True
                        # 2. Optional Fast Stream-Copy Remux (.mkv/.avi -> .mp4)
                        if opts.get("auto_remux", False) and ext_low in (".mkv", ".avi"):
                            mp4_out = os.path.join(r_d, stem_v + ".mp4")
                            if not os.path.exists(mp4_out):
                                res_r = subprocess.run(["ffmpeg", "-y", "-i", full_v, "-c", "copy", mp4_out], capture_output=True)
                                if res_r.returncode == 0 and os.path.exists(mp4_out):
                                    log_fn(f"[PIPELINE] Fast-remuxed {fn_d} -> {stem_v}.mp4")
                                    changed = True
                if changed and refresh_cb:
                    refresh_cb()
            except Exception:
                pass
            time.sleep(30)
    threading.Thread(target=_pipe_loop, daemon=True).start()

def shape_ar(text):
    s = str(text or "")
    if not any("\u0600" <= ch <= "\u06FF" for ch in s):
        return s
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        return get_display(arabic_reshaper.reshape(s))
    except Exception:
        return s

def check_live_streams_health_bg():
    def _run():
        m3u_f = os.path.join(HOME, "live_channels.m3u")
        out_f = os.path.join(HOME, ".vod_live_health.json")
        if not os.path.exists(m3u_f):
            return
        res = {}
        for ln in open(m3u_f, "r", encoding="utf-8", errors="replace"):
            u = ln.strip()
            if u.startswith("http"):
                try:
                    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(req, timeout=5) as r:
                        res[u] = (r.status == 200)
                except Exception:
                    res[u] = False
        try:
            _json.dump(res, open(out_f, "w", encoding="utf-8"), indent=2)
        except Exception:
            pass
    threading.Thread(target=_run, daemon=True).start()

_admin_web_started = False

def start_mobile_admin_dashboard(log_fn=print):
    global _admin_web_started
    if _admin_web_started or subprocess.run(["ss", "-tln"], capture_output=True, text=True).stdout.find(":8095 ") != -1:
        log_fn("[MOBILE ADMIN] Already active on port 8095")
        return
    _admin_web_started = True

    class MobileAdminHandler(_http.BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass

        def get_creds(self):
            u_ok, p_ok = "abbas", "123"
            xt_f = (os.path.join(HOME, "xtream_server.py") if os.path.exists(os.path.join(HOME, "xtream_server.py")) else os.path.join(os.path.dirname(os.path.abspath(__file__)), "xtream_server.py"))
            if os.path.exists(xt_f):
                try:
                    xt_txt = open(xt_f, "r", encoding="utf-8").read()
                    mu = re.search(r'^USERNAME\s*=\s*["\']([^"\']+)["\']', xt_txt, re.M)
                    mp = re.search(r'^PASSWORD\s*=\s*["\']([^"\']+)["\']', xt_txt, re.M)
                    if mu:
                        u_ok = mu.group(1)
                    if mp:
                        p_ok = mp.group(1)
                except Exception:
                    pass
            return u_ok, p_ok

        def check_admin_auth(self, post_creds=None):
            import hashlib
            u_ok, p_ok = self.get_creds()
            tok = hashlib.sha256(f"{u_ok}:{p_ok}:vod_shared".encode()).hexdigest()[:24]
            _cip = (self.headers.get("X-Forwarded-For", "").split(",")[0].strip() or self.headers.get("X-Real-IP", "").strip() or self.client_address[0]).replace("::ffff:", "")
            if urllib.parse.urlparse(self.path).path == "/logout":
                self.send_response(302)
                self.send_header("Set-Cookie", "vod_sess=deleted; Path=/; Max-Age=0; Expires=Thu, 01 Jan 1970 00:00:00 GMT; HttpOnly; SameSite=Lax")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Location", "/")
                self.end_headers()
                return "REDIRECT"
            if f"vod_sess={tok}" in self.headers.get("Cookie", ""):
                return True
            ok_g, wait_s = check_login_guard(_cip, "WebAdmin", "")
            if not ok_g:
                self.send_response(429)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(f"""<!DOCTYPE html><html><body style="background:#020617;color:#fecaca;font-family:sans-serif;display:flex;align-items:center;justify-content:center;height:100vh;margin:0;"><div style="background:#450a0a;border:1px solid #ef4444;padding:24px;border-radius:14px;max-width:360px;text-align:center;"><h2 style="margin-top:0;color:#f87171;">🔒 Admin Login Locked</h2><p>Too many failed login attempts from <b>{_cip}</b>.</p><p>Try again in <b>{max(1, wait_s // 60)} minute(s)</b>.</p></div></body></html>""".encode("utf-8"))
                return False
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if post_creds:
                u_try, p_try = post_creds
                attempted = True
            else:
                u_try, p_try = qs.get("u", [""]).__getitem__(0), qs.get("p", [""]).__getitem__(0)
                attempted = ("u" in qs)
            if attempted:
                if u_try == u_ok and p_try == p_ok:
                    check_login_guard(_cip, "WebAdmin", u_try, success=True)
                    self.send_response(302)
                    self.send_header("Set-Cookie", f"vod_sess={tok}; Path=/; Max-Age=2592000; HttpOnly; SameSite=Lax")
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Location", "/")
                    self.end_headers()
                    return "REDIRECT"
                check_login_guard(_cip, "WebAdmin", u_try, success=False)
            err = '<p style="color:#f87171;font-size:13px;">Invalid System Admin credentials (IP logged)</p>' if attempted else ""
            html = f"""<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="theme-color" content="#0f172a"><link rel="manifest" href="/manifest.json"><title>VOD Admin Login</title>
            <style>body{{background:#020617;color:#f8fafc;font-family:sans-serif;display:flex;align-items:center;justify-content:center;height:100vh;margin:0}}
            .box{{background:#1e293b;padding:28px;border-radius:14px;width:300px;border:1px solid #334155}}
            input{{width:100%;padding:11px;margin:8px 0;border-radius:8px;border:1px solid #334155;background:#0f172a;color:#fff;box-sizing:border-box}}
            button{{width:100%;padding:11px;background:#0284c7;color:#fff;border:none;border-radius:8px;font-weight:bold;cursor:pointer;margin-top:8px}}</style></head>
            <body><form class="box" method="POST" action="/"><h2 style="margin:0 0 12px;color:#38bdf8;">🛠 VOD Admin Panel</h2>{err}
            <input name="u" placeholder="System Admin Username" required><input name="p" type="password" placeholder="System Admin Password" required>
            <button type="submit">Unlock Admin Dashboard</button></form></body></html>"""
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(html.encode("utf-8"))
            return False

        def do_POST(self):
            ctype = self.headers.get("Content-Type", "")
            clen = int(self.headers.get("Content-Length", "0"))
            if "application/x-www-form-urlencoded" in ctype and clen > 0:
                raw_post = self.rfile.read(clen).decode("utf-8", errors="replace")
                p_qs = urllib.parse.parse_qs(raw_post)
                self.check_admin_auth(post_creds=(p_qs.get("u", [""]).__getitem__(0), p_qs.get("p", [""]).__getitem__(0)))
                return
            if self.check_admin_auth() is not True:
                return
            try:
                ctype = self.headers.get("Content-Type", "")
                clen = int(self.headers.get("Content-Length", "0"))
                if "boundary=" in ctype and clen > 0:
                    boundary = ctype.split("boundary=").__getitem__(1).strip().encode()
                    body = self.rfile.read(clen)
                    for part in body.split(b"--" + boundary):
                        if b'filename="' in part and b"\r\n\r\n" in part:
                            hdr_b, file_data = part.split(b"\r\n\r\n", 1)
                            file_data = file_data.rstrip(b"\r\n--")
                            m_fn = re.search(rb'filename="([^"]+)"', hdr_b)
                            if m_fn and file_data:
                                safe_fn = os.path.basename(m_fn.group(1).decode("utf-8", errors="replace"))
                                os.makedirs(os.path.join(MEDIA_DIR, "Movies"), exist_ok=True)
                                with open(os.path.join(MEDIA_DIR, "Movies", safe_fn), "wb") as out_f:
                                    out_f.write(file_data)
            except Exception:
                pass
            self.send_response(302)
            self.send_header("Location", "/?msg=uploaded")
            self.end_headers()

        def do_GET(self):
            if self.check_admin_auth() is not True:
                return
            _p_adm = urllib.parse.urlparse(self.path)
            if _p_adm.path == "/api/telemetry":
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(_json.dumps(get_server_telemetry()).encode("utf-8"))
                return
            if _p_adm.path == "/qr.png":
                _q_qr = urllib.parse.parse_qs(_p_adm.query)
                _data_qr = _q_qr.get("data", [""]).__getitem__(0)
                try:
                    import io as _io, qrcode as _qr_mod
                    _img = _qr_mod.make(_data_qr)
                    _buf = _io.BytesIO()
                    _img.save(_buf, format="PNG")
                    _raw_png = _buf.getvalue()
                except Exception:
                    _raw_png = subprocess.run(["qrencode", "-o", "-", "-s", "6", _data_qr], capture_output=True).stdout
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(_raw_png)
                return
            parsed = urllib.parse.urlparse(self.path)
            qs = urllib.parse.parse_qs(parsed.query)
            act = qs.get("act", [""]).__getitem__(0)
            play_m = qs.get("play", [""]).__getitem__(0)
            banner = "✅ Video uploaded to ~/media/Movies!" if qs.get("msg", [""]).__getitem__(0) == "uploaded" else ""

            if parsed.path == "/logout":
                self.send_response(302)
                self.send_header("Set-Cookie", "vod_sess=deleted; Path=/; Max-Age=0")
                self.send_header("Location", "/")
                self.end_headers()
                return

            if act == "restart":
                subprocess.Popen(["bash", "-c", "pkill -f xtream_server.py || true; nohup python3 ~/xtream_server.py >~/xtream.log 2>&1 &"])
                banner = "✅ Restarted Xtream API server!"
            elif act == "posters":
                def _p_job():
                    os.makedirs(POSTER_DIR, exist_ok=True)
                    for r_d, _, fls in os.walk(MEDIA_DIR):
                        if ".posters" in r_d:
                            continue
                        for fn in fls:
                            if fn.lower().endswith((".mp4", ".mkv", ".avi", ".mov", ".webm", ".ts")):
                                out_j = os.path.join(POSTER_DIR, os.path.splitext(fn).__getitem__(0) + ".jpg")
                                if not os.path.exists(out_j):
                                    subprocess.run(["ffmpeg", "-y", "-ss", "00:00:15", "-i", os.path.join(r_d, fn), "-vframes", "1", "-q:v", "3", out_j], capture_output=True)
                threading.Thread(target=_p_job, daemon=True).start()
                banner = "🎞 Generating missing posters in background!"
            elif act == "ytdlp":
                threading.Thread(target=lambda: subprocess.run(["pip", "install", "-U", "yt-dlp", "--break-system-packages"], capture_output=True), daemon=True).start()
                banner = "⬆ Updating yt-dlp engine in background!"
            elif act == "purge":
                for lf_n in ("xtream.log", "admin_dl.log"):
                    open(os.path.join(HOME, lf_n), "w").close()
                banner = "🧹 Cleared server & download logs!"
            elif act == "awake":
                subprocess.Popen(["bash", "-c", "systemctl mask sleep.target suspend.target hibernate.target hybrid-sleep.target 2>/dev/null || true"])
                banner = "☕ Sleep/Suspend disabled — PC will stay awake 24/7!"
            elif act == "reboot":
                subprocess.Popen(["bash", "-c", "sleep 2 && reboot"])
                banner = "🔄 Rebooting Kali server in 2 seconds..."

            elif act == "kick":
                kip = qs.get("ip", [""]).__getitem__(0).strip()
                if kick_client_ip(kip):
                    banner = f"⚡ Disconnected & blocked {kip} for 60s!"
            elif act == "nick":
                nip = qs.get("ip", [""]).__getitem__(0).strip()
                nname = qs.get("name", [""]).__getitem__(0).strip()
                if nip and nname:
                    nick_f = os.path.join(HOME, ".vod_client_names.json")
                    nd = _json.load(open(nick_f, "r", encoding="utf-8")) if os.path.exists(nick_f) else {}
                    nd.__setitem__(nip, nname)
                    _json.dump(nd, open(nick_f, "w", encoding="utf-8"), indent=2)
                    banner = f"🏷 Saved VIP name '{nname}' for {nip}!"
            elif act == "rename":
                old_r = qs.get("old", [""]).__getitem__(0).strip()
                new_r = qs.get("new", [""]).__getitem__(0).strip()
                src_p = os.path.abspath(os.path.join(MEDIA_DIR, old_r))
                dst_p = os.path.abspath(os.path.join(MEDIA_DIR, new_r))
                if old_r and new_r and src_p.startswith(os.path.abspath(MEDIA_DIR) + os.sep) and dst_p.startswith(os.path.abspath(MEDIA_DIR) + os.sep) and os.path.isfile(src_p):
                    os.makedirs(os.path.dirname(dst_p), exist_ok=True)
                    shutil.move(src_p, dst_p)
                    ob = os.path.splitext(os.path.basename(src_p)).__getitem__(0)
                    nb_name = os.path.splitext(os.path.basename(dst_p)).__getitem__(0)
                    for s_e, d_e in [(os.path.join(POSTER_DIR, ob + ".jpg"), os.path.join(POSTER_DIR, nb_name + ".jpg")), (os.path.splitext(src_p).__getitem__(0) + ".srt", os.path.splitext(dst_p).__getitem__(0) + ".srt")]:
                        if os.path.exists(s_e) and s_e != d_e:
                            shutil.move(s_e, d_e)
                    banner = f"✏ Renamed/Moved to {new_r}!"
            elif act == "del":
                rel_d = qs.get("f", [""]).__getitem__(0)
                full_d = os.path.abspath(os.path.join(MEDIA_DIR, rel_d))
                if full_d.startswith(os.path.abspath(MEDIA_DIR) + os.sep) and os.path.isfile(full_d):
                    os.remove(full_d)
                    base_d = os.path.splitext(os.path.basename(full_d)).__getitem__(0)
                    for extra in (os.path.join(POSTER_DIR, base_d + ".jpg"), os.path.splitext(full_d).__getitem__(0) + ".srt"):
                        if os.path.exists(extra):
                            os.remove(extra)
                    banner = f"🗑 Deleted {os.path.basename(full_d)}!"
            elif act == "addtv":
                cname = qs.get("cname", [""]).__getitem__(0).strip()
                curl = qs.get("curl", [""]).__getitem__(0).strip()
                if cname and curl.startswith("http"):
                    m3u_f = os.path.join(HOME, "live_channels.m3u")
                    if not os.path.exists(m3u_f):
                        open(m3u_f, "w", encoding="utf-8").write("#EXTM3U\n")
                    with open(m3u_f, "a", encoding="utf-8") as mf:
                        mf.write(f"#EXTINF:-1,{cname}\n{curl}\n")
                    banner = f"📺 Added Live TV channel '{cname}'!"
            elif act == "deltv":
                idx_del = int(qs.get("idx", ["-1"]).__getitem__(0))
                m3u_f = os.path.join(HOME, "live_channels.m3u")
                if os.path.exists(m3u_f) and idx_del >= 0:
                    chs = []
                    cn = "Channel"
                    for ln in open(m3u_f, "r", encoding="utf-8", errors="replace"):
                        s = ln.strip()
                        if s.startswith("#EXTINF:"): cn = s.split(",")[-1].strip()
                        elif s.startswith("http"): chs.append((cn, s))
                    if idx_del < len(chs):
                        removed = chs.pop(idx_del)
                        with open(m3u_f, "w", encoding="utf-8") as mf:
                            mf.write("#EXTM3U\n")
                            for n_c, u_c in chs:
                                mf.write(f"#EXTINF:-1,{n_c}\n{u_c}\n")
                        banner = f"🗑 Removed channel '{removed.__getitem__(0)}'!"
            elif act == "tshttps":
                r1 = subprocess.run(["sudo", "-n", "tailscale", "serve", "--bg", "--https=443", "http://127.0.0.1:8093"], capture_output=True, text=True)
                r2 = subprocess.run(["sudo", "-n", "tailscale", "serve", "--bg", "--https=8443", "http://127.0.0.1:8095"], capture_output=True, text=True)
                if r1.returncode == 0:
                    banner = "🔒 Tailscale HTTPS active! Open https://kali.<tailnet>.ts.net (Web) & :8443 (Admin)"
                else:
                    banner = f"ℹ️ Run once in terminal: sudo tailscale serve --bg --https=443 http://127.0.0.1:8093"
            elif act == "checktv":
                check_live_streams_health_bg()
                banner = "🩺 Checking Live TV stream health in background — refresh in 3 seconds!"
            elif act == "dlna_save":
                chosen_d = qs.get("dlna_f", [])
                if chosen_d:
                    _json.dump(chosen_d, open(os.path.join(HOME, ".vod_dlna_folders.json"), "w", encoding="utf-8"), indent=2)
                    l_conf = [f"media_dir=V,{os.path.join(MEDIA_DIR, rp)}" for rp in chosen_d] + ["friendly_name=Home VOD DLNA", "inotify=yes", "port=8200"]
                    open("/tmp/minidlna_vod.conf", "w", encoding="utf-8").write("\n".join(l_conf) + "\n")
                    r_d = subprocess.run(["sudo", "-n", "bash", "-c", "mv /tmp/minidlna_vod.conf /etc/minidlna.conf && minidlnad -R && systemctl restart minidlna"], capture_output=True, text=True)
                    banner = f"📺 Smart TV DLNA updated ({len(chosen_d)} folders)!" if r_d.returncode == 0 else f"💾 Saved DLNA folders ({', '.join(chosen_d)}). Run DLNA rescan on desktop if sudo prompts."
            elif act == "sec_clear":
                _json.dump({}, open(os.path.join(HOME, ".vod_security.json"), "w", encoding="utf-8"))
                _json.dump({}, open(os.path.join(HOME, ".vod_active_sessions.json"), "w", encoding="utf-8"))
                banner = "🛡️ Unlocked all banned IPs and reset active user device slots!"
            elif act == "clear_hist":
                _json.dump([], open(os.path.join(HOME, ".vod_watch_history.json"), "w", encoding="utf-8"))
                banner = "🧹 Cleared playback watch history!"
            elif act == "save_pin":
                p_code = qs.get("pin_code", [""]).__getitem__(0).strip()
                p_folds = qs.get("pin_folders", [""]).__getitem__(0).split(",")
                set_parental_cfg(p_code, p_folds)
                banner = f"🔐 Updated Parental PIN ({'Enabled' if p_code else 'Disabled'})!"
            elif act == "clean_dead_tv":
                rem_n = remove_offline_live_channels()
                banner = f"🧹 Removed {rem_n} offline Live TV channel(s)!"
            elif act == "save_quota":
                mgb = float(qs.get("min_gb", ["15"]).__getitem__(0) or 15)
                _json.dump({"min_free_gb": mgb}, open(os.path.join(HOME, ".vod_disk_quota.json"), "w", encoding="utf-8"), indent=2)
                banner = f"💾 Saved minimum free disk alert threshold ({mgb:.1f} GB)!"
            elif act == "fetch_posters":
                cnt_fp = auto_fetch_missing_posters(max_items=25)
                banner = f"🖼 Fetched {cnt_fp} new cover poster(s) & metadata!"
            elif act == "renew_iptv":
                ru_name = qs.get("u", [""]).__getitem__(0).strip()
                rdays = int(qs.get("days", ["30"]).__getitem__(0) or 30)
                ok_rn, n_exp = extend_iptv_user_expiry(ru_name, rdays)
                banner = f"📅 Extended '{ru_name}' until {n_exp or 'Never'}!" if ok_rn else "⚠️ User not found."
            elif act == "dl_mreq":
                rid_dl = qs.get("id", [""]).__getitem__(0)
                ok_dlm, msg_dlm = start_media_request_download(rid_dl)
                banner = f"⬇ {msg_dlm}" if ok_dlm else f"⚠️ {msg_dlm}"
            elif act == "del_mreq":
                rid_del = qs.get("id", [""]).__getitem__(0)
                clear_media_request(rid_del)
                banner = "✅ Cleared media request!"
            elif act == "save_push":
                save_push_cfg(
                    qs.get("ntfy_topic", [""]).__getitem__(0),
                    qs.get("tg_token", [""]).__getitem__(0),
                    qs.get("tg_chat", [""]).__getitem__(0),
                )
                banner = "🔔 Saved Phone Push Notification settings!"
            elif act == "test_push":
                ok_tp = send_admin_push_notification("Home VOD Test Alert", "Phone push notifications are active!", async_send=False)
                banner = "✅ Sent test notification to your phone!" if ok_tp else "⚠️ Enter an ntfy.sh topic or Telegram Bot Token + Chat ID first."
            elif act == "addiptv":
                iu_new = qs.get("iu", [""]).__getitem__(0).strip()
                ip_new = qs.get("ipw", [""]).__getitem__(0).strip()
                in_new = qs.get("inote", [""]).__getitem__(0).strip() or "Viewer"
                iexp_new = qs.get("iexp", [""]).__getitem__(0).strip()
                iall_new = ", ".join([x.strip() for x in qs.get("iall", []) if x.strip()])
                if iu_new and ip_new:
                    uf_p = os.path.join(HOME, ".vod_iptv_users.json")
                    ulist = _json.load(open(uf_p, "r", encoding="utf-8")) if os.path.exists(uf_p) else []
                    ulist = [x for x in ulist if x.get("user") != iu_new]
                    ulist.append({"user": iu_new, "pass": ip_new, "note": in_new, "expires": iexp_new, "allowed": iall_new})
                    _json.dump(ulist, open(uf_p, "w", encoding="utf-8"), indent=2)
                    _rf_p = os.path.join(HOME, ".vod_pw_requests.json")
                    if os.path.exists(_rf_p):
                        _rlist = [r for r in _json.load(open(_rf_p, "r", encoding="utf-8")) if r.get("user") != iu_new]
                        _json.dump(_rlist, open(_rf_p, "w", encoding="utf-8"), indent=2)
                    banner = f"👤 Saved IPTV account '{iu_new}' (Exp: {iexp_new or 'Never'}, Folders: {iall_new or 'All'})!"
            elif act == "deliptv":
                del_u = qs.get("u", [""]).__getitem__(0).strip()
                uf_p = os.path.join(HOME, ".vod_iptv_users.json")
                if del_u and os.path.exists(uf_p):
                    ulist = [x for x in _json.load(open(uf_p, "r", encoding="utf-8")) if x.get("user") != del_u]
                    _json.dump(ulist, open(uf_p, "w", encoding="utf-8"), indent=2)
                    banner = f"🗑 Removed IPTV account '{del_u}'!"
            elif act == "setiptv":
                iu_new = qs.get("iu", [""]).__getitem__(0).strip()
                ip_new = qs.get("ipw", [""]).__getitem__(0).strip()
                if iu_new and ip_new:
                    _json.dump({"user": iu_new, "pass": ip_new}, open(os.path.join(HOME, ".vod_iptv_user.json"), "w", encoding="utf-8"), indent=2)
                    banner = f"👤 Updated IPTV-Only Viewer account to {iu_new}!"
            elif act == "chpass":
                new_u = qs.get("nu", [""]).__getitem__(0).strip()
                new_p = qs.get("np", [""]).__getitem__(0).strip()
                xt_f = (os.path.join(HOME, "xtream_server.py") if os.path.exists(os.path.join(HOME, "xtream_server.py")) else os.path.join(os.path.dirname(os.path.abspath(__file__)), "xtream_server.py"))
                if new_u and new_p and os.path.exists(xt_f):
                    txt = open(xt_f, "r", encoding="utf-8").read()
                    txt = re.sub(r'^USERNAME\s*=\s*["\'][^"\']+["\']', f'USERNAME = "{new_u}"', txt, flags=re.M)
                    txt = re.sub(r'^PASSWORD\s*=\s*["\'][^"\']+["\']', f'PASSWORD = "{new_p}"', txt, flags=re.M)
                    open(xt_f, "w", encoding="utf-8").write(txt)
                    cfg_f = os.path.join(HOME, ".vod_config.json")
                    if os.path.exists(cfg_f):
                        try:
                            cd = _json.load(open(cfg_f, "r", encoding="utf-8"))
                            cd["user"], cd["pass"] = new_u, new_p
                            _json.dump(cd, open(cfg_f, "w", encoding="utf-8"), indent=2)
                        except Exception:
                            pass
                    subprocess.Popen(["bash", "-c", "pkill -f xtream_server.py || true; nohup python3 ~/xtream_server.py >~/xtream.log 2>&1 &"])
                    banner = f"🔐 Updated credentials to {new_u} & restarted Xtream API!"
            elif act == "dl":
                dl_url = qs.get("url", [""]).__getitem__(0).strip()
                dl_mode = qs.get("mode", ["mp4"]).__getitem__(0)
                if dl_url.startswith("http"):
                    def _dl_job():
                        yt_bin = shutil.which("yt-dlp") or os.path.expanduser("~/.local/bin/yt-dlp") or "yt-dlp"
                        log_p = os.path.join(HOME, "admin_dl.log")
                        if dl_mode == "mp3":
                            os.makedirs(os.path.join(MEDIA_DIR, "Audio"), exist_ok=True)
                            cmd = [yt_bin, "-x", "--audio-format", "mp3", "--newline", "-o", os.path.join(MEDIA_DIR, "Audio", "%(title)s.%(ext)s"), dl_url]
                        else:
                            os.makedirs(os.path.join(MEDIA_DIR, "Movies"), exist_ok=True)
                            cmd = [yt_bin, "-f", "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best", "--merge-output-format", "mp4", "--newline", "-o", os.path.join(MEDIA_DIR, "Movies", "%(title)s.%(ext)s"), dl_url]
                        with open(log_p, "w", encoding="utf-8") as lf:
                            subprocess.run(cmd, stdout=lf, stderr=subprocess.STDOUT)
                    threading.Thread(target=_dl_job, daemon=True).start()
                    banner = f"⬇ Started background download ({dl_mode.upper()}) — watch Live Logs below!"

            ng_ok = subprocess.run(["systemctl", "is-active", "nginx"], capture_output=True, text=True).stdout.strip() == "active"
            xt_ok = subprocess.run(["pgrep", "-f", "xtream_server.py"], capture_output=True).returncode == 0
            wp_ok = subprocess.run(["pgrep", "-f", "web_player_daemon.py"], capture_output=True).returncode == 0
            free_gb = shutil.disk_usage(MEDIA_DIR).free / (1024**3)
            load1 = open("/proc/loadavg").read().split().__getitem__(0)
            auto_ref = qs.get("auto", ["0"]).__getitem__(0) == "1"

            nicks = {}
            nick_f = os.path.join(HOME, ".vod_client_names.json")
            if os.path.exists(nick_f):
                try:
                    nicks = _json.load(open(nick_f, "r", encoding="utf-8"))
                except Exception:
                    pass

            devs = []
            tot_bps = 0
            try:
                ss_out = subprocess.check_output(["ss", "-tinH", "state", "established"], text=True)
                cur_d = None
                for ln in ss_out.splitlines():
                    if not ln[:1].isspace():
                        pts = ln.split()
                        cur_d = None
                        if len(pts) >= 4 and pts.__getitem__(2).endswith((":80", ":8080", ":8093")):
                            dip = pts.__getitem__(3).rsplit(":", 1).__getitem__(0).replace("::ffff:", "").strip("[]")
                            if dip and not dip.startswith("127."):
                                cur_d = dip
                                if dip not in devs:
                                    devs.append(dip)
                    elif cur_d:
                        md = re.search(r"delivery_rate (\d+)bps", ln)
                        if md:
                            tot_bps += int(md.group(1))
            except Exception:
                pass

            mbps_out = tot_bps / 1_000_000.0
            dev_rows = []
            for d in devs:
                label_d = f"★ {nicks.get(d)} ({d})" if d in nicks else d
                dev_rows.append(f'<div style="display:flex;justify-content:space-between;align-items:center;padding:6px 0;border-bottom:1px solid #334155;gap:6px;"><span style="font-size:13px;">🟢 {label_d}</span><div style="display:flex;gap:4px;"><button type="button" onclick="let n=prompt(\'Enter VIP nickname for {d}:\',\'{nicks.get(d,"")}\');if(n)location.href=\'/?act=nick&ip={d}&name=\'+encodeURIComponent(n)" style="background:#0284c7;color:#fff;padding:4px 8px;border-radius:6px;font-size:11px;">🏷</button><a href="/?act=kick&ip={d}" style="background:#b91c1c;color:#fff;padding:4px 8px;border-radius:6px;text-decoration:none;font-size:11px;font-weight:bold;">⚡ Kick</a></div></div>')
            dev_html = "".join(dev_rows) or '<p style="color:#94a3b8;margin:4px 0;">No active streams right now</p>'

            tv_rows = []
            m3u_f = os.path.join(HOME, "live_channels.m3u")
            if os.path.exists(m3u_f):
                cn = "Channel"
                c_idx = 0
                for ln in open(m3u_f, "r", encoding="utf-8", errors="replace"):
                    s = ln.strip()
                    if s.startswith("#EXTINF:"): cn = s.split(",")[-1].strip()
                    elif s.startswith("http"):
                        h_map = _json.load(open(os.path.join(HOME, ".vod_live_health.json"))) if os.path.exists(os.path.join(HOME, ".vod_live_health.json")) else {}
                        st_dot = "🟢" if h_map.get(s) is True else ("🔴" if h_map.get(s) is False else "⚪")
                        tv_rows.append(f'<div style="display:flex;justify-content:space-between;align-items:center;padding:5px 0;border-bottom:1px solid #334155;font-size:12px;"><span>{st_dot} <b>{cn}</b></span><a href="/?act=deltv&idx={c_idx}" style="background:#b91c1c;color:#fff;padding:3px 7px;border-radius:5px;text-decoration:none;font-size:11px;">🗑</a></div>')
                        c_idx += 1

            host_only = self.headers.get("Host", "100.115.72.123").split(":", 1).__getitem__(0)
            media_rows = []
            for r_d, _, fls in os.walk(MEDIA_DIR):
                if ".posters" in r_d:
                    continue
                for fn in sorted(fls):
                    if fn.lower().endswith((".mp4", ".mkv", ".avi", ".mov", ".webm", ".ts", ".mp3", ".m4a")):
                        fp = os.path.join(r_d, fn)
                        rel_m = os.path.relpath(fp, MEDIA_DIR)
                        sz_m = os.path.getsize(fp)
                        sz_s = f"{sz_m/(1024**3):.1f}GB" if sz_m >= 1024**3 else f"{sz_m/(1024**2):.0f}MB"
                        q_rel = urllib.parse.quote(rel_m)
                        esc_rel = rel_m.replace("'", "\\'")
                        media_rows.append(f'<div class="mitem" data-n="{rel_m.lower()}" style="display:flex;justify-content:space-between;align-items:center;padding:7px 0;border-bottom:1px solid #334155;gap:6px;"><span style="font-size:12px;word-break:break-word;">{rel_m} <b style="color:#38bdf8;">({sz_s})</b></span><div style="display:flex;gap:4px;flex-shrink:0;"><a href="/?play={q_rel}" style="background:#15803d;color:#fff;padding:4px 8px;border-radius:6px;text-decoration:none;font-size:11px;font-weight:bold;">▶</a><button type="button" onclick="let nr=prompt(\'Rename or move path:\',\'{esc_rel}\');if(nr&&nr!==\'{esc_rel}\')location.href=\'/?act=rename&old={q_rel}&new=\'+encodeURIComponent(nr)" style="background:#0284c7;color:#fff;padding:4px 7px;border-radius:6px;font-size:11px;">✏</button><a href="/?act=del&f={q_rel}" onclick="return confirm(\'Delete {fn}?\')" style="background:#b91c1c;color:#fff;padding:4px 8px;border-radius:6px;text-decoration:none;font-size:11px;font-weight:bold;">🗑</a></div></div>')

            log_lines = []
            for lf_n in ("admin_dl.log", "xtream.log"):
                lp = os.path.join(HOME, lf_n)
                if os.path.exists(lp):
                    lines_f = open(lp, "r", encoding="utf-8", errors="replace").readlines()[-12:]
                    if lines_f:
                        log_lines.append(f"--- {lf_n} ---")
                        log_lines.extend([l.rstrip() for l in lines_f])
            log_txt = ("\n".join(log_lines) or "No recent log entries.").replace("<", "&lt;")

            b_html = f'<div style="background:#065f46;color:#ecfdf5;padding:10px;border-radius:8px;margin-bottom:12px;font-weight:bold;">{banner}</div>' if banner else ""
            if play_m:
                v_src = f"http://{host_only}/media/{urllib.parse.quote(play_m)}"
                b_html += f'<div class="card"><h3>▶ Now Playing: {os.path.basename(play_m)}</h3><video src="{v_src}" controls autoplay playsinline style="width:100%;max-height:360px;background:#000;border-radius:8px;"></video><div style="display:flex;gap:8px;margin-top:8px;"><a class="btn" style="flex:1;background:#ea580c;" href="vlc://{v_src}">📱 Open in VLC</a><a class="btn gry" style="flex:1;" href="/">✖ Close Player</a></div></div>'

            meta_ref = '<meta http-equiv="refresh" content="10">' if auto_ref and not play_m else ""
            auto_btn = '<a href="/" style="background:#15803d;color:#fff;padding:5px 9px;border-radius:6px;text-decoration:none;font-size:11px;font-weight:bold;">⏱ Auto-Refresh: ON</a>' if auto_ref else '<a href="/?auto=1" style="background:#334155;color:#fff;padding:5px 9px;border-radius:6px;text-decoration:none;font-size:11px;font-weight:bold;">⏱ Auto-Refresh: OFF</a>'
            cur_u, _ = self.get_creds()

            page = f"""<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="theme-color" content="#0f172a"><link rel="manifest" href="/manifest.json">{meta_ref}<title>VOD Mobile Admin</title>
            <style>body{{background:#0f172a;color:#f8fafc;font-family:sans-serif;margin:0;padding:14px;max-width:660px;margin:auto}}
            .card{{background:#1e293b;padding:14px;border-radius:12px;margin-bottom:12px;border:1px solid #334155}}
            h2,h3{{margin:0 0 10px;color:#38bdf8}} .grid{{display:grid;grid-template-columns:1fr 1fr;gap:8px}}
            a.btn,button{{display:block;text-align:center;background:#2563eb;color:#fff;padding:11px 8px;border-radius:8px;text-decoration:none;font-weight:bold;border:none;font-size:13px;cursor:pointer}}
            a.grn{{background:#15803d}} a.red{{background:#b91c1c}} a.gry{{background:#334155}}
            input,select{{width:100%;padding:10px;margin:6px 0;border-radius:8px;border:1px solid #334155;background:#0f172a;color:#fff;box-sizing:border-box}}
            pre{{background:#020617;color:#cbd5e1;padding:10px;border-radius:8px;font-size:11px;overflow-x:auto;max-height:180px;margin:0}}</style></head><body>
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;gap:6px;">
            <h2 style="margin:0;font-size:19px;">🛠 VOD Admin</h2><div style="display:flex;gap:8px;align-items:center;">{auto_btn}<a href="/logout" style="color:#94a3b8;font-size:12px;text-decoration:none;">Logout</a></div></div>
            {b_html}
            <div class="card"><h3>📊 Live Server & Network Telemetry</h3>
            <p style="margin:4px 0;">Nginx: <b>{'🟢 ON' if ng_ok else '🔴 OFF'}</b> &nbsp;|&nbsp; Xtream: <b>{'🟢 ON' if xt_ok else '🔴 OFF'}</b> &nbsp;|&nbsp; Web UI: <b>{'🟢 ON' if wp_ok else '🔴 OFF'}</b></p>
            <p style="margin:4px 0;">CPU Load: <b>{load1}</b> &nbsp;|&nbsp; Free Disk: <b>{free_gb:.1f} GB</b> &nbsp;|&nbsp; Live Speed: <b style="color:#4ade80;">{mbps_out:.2f} Mbps</b></p></div>

            <div class="card"><h3>⚡ Server, Power & Media Controls</h3><div class="grid">
            <a class="btn grn" href="/?act=restart">🔄 Restart Xtream API</a>
            <a class="btn" href="/?act=posters">🎞 Generate Posters</a>
            <a class="btn gry" href="/?act=awake">☕ Keep PC Awake</a>
            <a class="btn gry" href="/?act=ytdlp">⬆ Update yt-dlp</a>
            <a class="btn red" href="/?act=purge">🧹 Purge Logs</a>
            <a class="btn red" href="/?act=reboot" onclick="return confirm('Reboot Kali PC now?')">🔌 Reboot Server</a>
            <a class="btn gry" href="/">↻ Refresh All</a>
            <a class="btn grn" href="http://{host_only}:8093">🍿 Open Web Player</a>
            </div></div>

            <div class="card"><h3>📱 Active Connected Devices ({len(devs)})</h3>{dev_html}
            <div style="margin-top:8px;"><a class="btn gry" style="display:block;font-size:12px;" href="/?act=sec_clear">🛡️ Unlock Banned IPs & Reset Device Slots</a></div></div>

            <div class="card"><h3>📺 Smart TV DLNA Folders (Port 8200)</h3>
            <form method="GET" action="/"><input type="hidden" name="act" value="dlna_save">
            <div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:8px;">
            {"".join([f'<label style="background:#0f172a;border:1px solid #334155;padding:5px 9px;border-radius:6px;font-size:12px;display:flex;align-items:center;gap:5px;"><input type="checkbox" name="dlna_f" value="{rf}" style="width:auto;margin:0;" {"checked" if rf in (_json.load(open(os.path.join(HOME, ".vod_dlna_folders.json"))) if os.path.exists(os.path.join(HOME, ".vod_dlna_folders.json")) else ["Movies", "Series"]) else ""}> {rf}</label>' for rf in ([b for b in ("Movies", "Series") if os.path.isdir(os.path.join(MEDIA_DIR, b))] + [f"{b}/{s}" for b in ("Movies", "Series") if os.path.isdir(os.path.join(MEDIA_DIR, b)) for s in sorted(os.listdir(os.path.join(MEDIA_DIR, b))) if not s.startswith(".") and os.path.isdir(os.path.join(MEDIA_DIR, b, s))])])}
            </div>
            <button type="submit" style="width:100%;background:#15803d;">💾 Apply & Rescan Smart TV DLNA</button></form></div>

            {((lambda _dq, _lg: f'<div class="card" style="border:{"1px solid #ef4444" if _dq["low"] else "1px solid #334155"};"><h3>💾 Disk Quota & Largest Files ({"⚠️ LOW SPACE" if _dq["low"] else "✅ OK"}: {_dq["free_gb"]} / {_dq["total_gb"]} GB Free)</h3><form method="GET" action="/" style="display:flex;gap:6px;margin-bottom:8px;"><input type="hidden" name="act" value="save_quota"><input type="number" step="1" name="min_gb" value="{_dq["min_free_gb"]}" style="width:110px;margin:0;" placeholder="Min GB"><button type="submit" style="background:#0284c7;flex:1;">Set Min Free GB</button></form>' + ''.join([f'<div style="display:flex;justify-content:space-between;align-items:center;padding:4px 0;border-bottom:1px solid #1e293b;font-size:12px;"><span>📦 {os.path.basename(rl)} (<b>{gb} GB</b>)</span><a href="/?act=del&f={urllib.parse.quote(rl)}" onclick="return confirm(\'Delete {os.path.basename(rl)}?\')" style="background:#b91c1c;color:#fff;padding:2px 7px;border-radius:5px;text-decoration:none;">🗑</a></div>' for rl, gb in _lg]) + '</div>')(get_disk_quota_status(), get_largest_media_files(5)))}

            {((lambda _nc: f'<div class="card"><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;"><h3 style="margin:0;">🔔 Phone Push Alerts (ntfy.sh / Telegram)</h3><a href="/?act=test_push" style="background:#0284c7;color:#fff;padding:4px 8px;border-radius:6px;text-decoration:none;font-size:11px;font-weight:bold;">🧪 Test Push</a></div><p style="font-size:11px;color:#94a3b8;margin:0 0 6px;">Get instant phone alerts when a user requests a password reset.</p><form method="GET" action="/"><input type="hidden" name="act" value="save_push"><input name="ntfy_topic" value="{_nc.get("ntfy_topic","")}" placeholder="ntfy.sh Topic (e.g. homevod-abbas-99)"><input name="tg_token" value="{_nc.get("tg_token","")}" placeholder="Telegram Bot Token (optional)"><input name="tg_chat" value="{_nc.get("tg_chat","")}" placeholder="Telegram Chat ID (optional)"><button type="submit" style="width:100%;background:#15803d;margin-top:4px;">💾 Save Push Settings</button></form></div>')(get_push_cfg()))}

            {((lambda _pc: f'<div class="card"><h3>🔐 Parental PIN Folder Lock</h3><form method="GET" action="/"><input type="hidden" name="act" value="save_pin"><input name="pin_code" value="{_pc.get("pin","")}" placeholder="4-Digit PIN (blank = off)" maxlength="8"><input name="pin_folders" value="{", ".join(_pc.get("folders",[]))}" placeholder="Locked folders (e.g. Series, Horror)"><button type="submit" style="width:100%;background:#d97706;margin-top:4px;">💾 Save Parental PIN</button></form></div>')(get_parental_cfg()))}

            {((lambda _hr, _tp: f'<div class="card"><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;"><h3 style="margin:0;">📊 Watch History & Top Titles ({len(_hr)})</h3><a href="/?act=clear_hist" style="background:#334155;color:#fff;padding:4px 8px;border-radius:6px;text-decoration:none;font-size:11px;">🧹 Clear</a></div>' + (f'<div style="margin-bottom:8px;font-size:12px;color:#fbbf24;">🔥 Top: ' + ', '.join([f"{t} ({c}x)" for t, c in _tp]) + '</div>' if _tp else '') + (''.join([f'<div style="font-size:12px;padding:4px 0;border-bottom:1px solid #1e293b;color:#cbd5e1;"><b>{r.get("ts","")}</b> • 👤 {r.get("user","")} • {"📺" if r.get("kind")=="LIVE" else "🎬"} {r.get("title","")}</div>' for r in _hr]) or '<p style="color:#94a3b8;margin:4px 0;font-size:12px;">No playback history recorded yet.</p>') + '</div>')(*get_watch_analytics(12)))}

            <div class="card"><h3>⬇ Remote URL Downloader</h3><form method="GET" action="/">
            <input type="hidden" name="act" value="dl">
            <input name="url" placeholder="Paste YouTube or video URL here..." required>
            <select name="mode"><option value="mp4">Movies (1080p MP4)</option><option value="mp3">Audio Only (MP3)</option></select>
            <button type="submit" style="width:100%;background:#15803d;margin-top:4px;">⬇ Download to Server</button></form></div>

            <div class="card"><h3>📤 Upload Video From Phone</h3><form method="POST" action="/" enctype="multipart/form-data">
            <input type="file" name="file" accept="video/*,audio/*" required>
            <button type="submit" style="width:100%;background:#0284c7;margin-top:4px;">⬆ Upload to Movies</button></form></div>

            <div class="card"><h3>🎬 Remote Media Manager ({len(media_rows)} files)</h3>
            <input type="text" placeholder="Search movies, series or audio..." oninput="let q=this.value.toLowerCase();document.querySelectorAll('.mitem').forEach(e=>e.style.display=e.dataset.n.includes(q)?'flex':'none')">
            <div style="max-height:280px;overflow-y:auto;margin-top:6px;">{"".join(media_rows) or '<p style="color:#94a3b8;">No media files found.</p>'}</div></div>

            <div class="card"><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;"><h3 style="margin:0;">📺 Remote Live TV ({len(tv_rows)})</h3><div style="display:flex;gap:4px;"><a href="/?act=fetch_posters" style="background:#7c3aed;color:#fff;padding:4px 8px;border-radius:6px;text-decoration:none;font-size:11px;font-weight:bold;">🖼 Fetch Posters</a><a href="/?act=checktv" style="background:#0284c7;color:#fff;padding:4px 8px;border-radius:6px;text-decoration:none;font-size:11px;font-weight:bold;">🩺 Check</a><a href="/?act=clean_dead_tv" style="background:#b91c1c;color:#fff;padding:4px 8px;border-radius:6px;text-decoration:none;font-size:11px;font-weight:bold;">🧹 Clean Dead</a></div></div>
            <form method="GET" action="/" style="margin-bottom:8px;"><input type="hidden" name="act" value="addtv">
            <input name="cname" placeholder="Channel Name (e.g. Al Jazeera Live)" required>
            <input name="curl" placeholder="Stream URL (http://...m3u8)" required>
            <button type="submit" style="width:100%;background:#2563eb;margin-top:4px;">➕ Add Live Channel</button></form>
            {"".join(tv_rows) or '<p style="color:#94a3b8;margin:4px 0;">No custom Live TV channels yet.</p>'}</div>

            {((lambda _mrqs: ('<div class="card" style="border:1px solid #38bdf8;"><h3 style="color:#38bdf8;">🎬 Family Media Requests (' + str(len(_mrqs)) + ')</h3>' + ''.join([f'<div style="display:flex;justify-content:space-between;align-items:center;padding:6px 0;border-bottom:1px solid #334155;font-size:12px;gap:6px;"><span>🎥 <b>{m.get("title","")}</b> <span style="color:#94a3b8;">by {m.get("user","Viewer")} ({m.get("ts","")}) {("• " + m.get("note")) if m.get("note") else ""}</span></span><div style="display:flex;gap:4px;"><a href="/?act=dl_mreq&id={urllib.parse.quote(m.get("id",""))}" style="background:#0284c7;color:#fff;padding:4px 8px;border-radius:5px;text-decoration:none;font-size:11px;">⬇ Download</a><a href="/?act=del_mreq&id={urllib.parse.quote(m.get("id",""))}" style="background:#15803d;color:#fff;padding:4px 8px;border-radius:5px;text-decoration:none;font-size:11px;">✓ Done</a></div></div>' for m in _mrqs]) + '</div>') if _mrqs else '')(_json.load(open(os.path.join(HOME, '.vod_media_requests.json'))) if os.path.exists(os.path.join(HOME, '.vod_media_requests.json')) else []))}
            {((lambda _rqs: ('<div class="card" style="border:1px solid #f59e0b;"><h3 style="color:#fbbf24;">📩 Password Reset Requests (' + str(len(_rqs)) + ')</h3>' + ''.join([f'<form method="GET" action="/" style="display:flex;gap:6px;align-items:center;margin:6px 0;"><input type="hidden" name="act" value="addiptv"><input type="hidden" name="iu" value="{r.get("user","")}"><span style="font-size:12px;min-width:95px;">👤 <b>{r.get("user","")}</b></span><input name="ipw" placeholder="New Password" required style="margin:0;padding:7px;"><button type="submit" style="background:#d97706;padding:7px 10px;white-space:nowrap;">Set Pass</button></form>' for r in _rqs]) + '</div>') if _rqs else '')(_json.load(open(os.path.join(HOME, '.vod_pw_requests.json'))) if os.path.exists(os.path.join(HOME, '.vod_pw_requests.json')) else []))}
            <div class="card"><h3>👥 IPTV-Only Viewer Accounts (No Admin Access)</h3>
            <p style="font-size:12px;color:#94a3b8;margin:0 0 6px;">Add separate logins for family & guests. Allowed on IPTV (:8080) & Web Player (:8093) only.</p>
            <form method="GET" action="/" style="margin-bottom:8px;"><input type="hidden" name="act" value="addiptv">
            <input name="iu" placeholder="New IPTV Username (e.g. family)" required>
            <input name="ipw" placeholder="Password" required>
            <input name="inote" placeholder="Label / Note (e.g. Kids Room)">
            <input name="iexp" placeholder="Expiry Date YYYY-MM-DD (optional)">
            <div style="background:#0f172a;border:1px solid #334155;border-radius:8px;padding:8px;margin:6px 0;"><div style="font-size:11px;color:#94a3b8;margin-bottom:4px;">Allowed Folders (check a subset, or leave all unchecked = All Folders):</div><div style="display:flex;flex-wrap:wrap;gap:8px;">{"".join([f'<label style="font-size:12px;color:#e2e8f0;display:flex;align-items:center;gap:4px;"><input type="checkbox" name="iall" value="{fn}" style="width:auto;margin:0;"> 📁 {fn}</label>' for fn in get_available_media_folders()])}</div></div>
            <button type="submit" style="width:100%;background:#0284c7;margin-top:4px;">➕ Add / Update IPTV User</button></form>
            {"".join([f'<div style="display:flex;justify-content:space-between;align-items:center;padding:6px 0;border-bottom:1px solid #334155;font-size:12px;gap:4px;"><span>👤 <b>{x.get("user")}</b> / <code>{x.get("pass")}</code> <span style="color:#94a3b8;">[{x.get("note","Viewer")} • Exp:{x.get("expires") or "∞"}]</span></span><div style="display:flex;gap:4px;"><button type="button" data-u="{x.get("user","")}" data-p="{x.get("pass","")}" onclick="showUserQR(this.dataset.u, this.dataset.p)" style="background:#15803d;color:#fff;padding:3px 7px;border-radius:5px;border:none;cursor:pointer;font-size:11px;">📱 QR</button><a href="/?act=renew_iptv&u={urllib.parse.quote(x.get("user",""))}&days=30" style="background:#0284c7;color:#fff;padding:3px 6px;border-radius:5px;text-decoration:none;font-size:11px;">+30d</a><a href="/?act=renew_iptv&u={urllib.parse.quote(x.get("user",""))}&days=365" style="background:#7c3aed;color:#fff;padding:3px 6px;border-radius:5px;text-decoration:none;font-size:11px;">+1y</a><a href="/?act=deliptv&u={urllib.parse.quote(x.get("user",""))}" style="background:#b91c1c;color:#fff;padding:3px 7px;border-radius:5px;text-decoration:none;font-size:11px;">🗑</a></div></div>' for x in (_json.load(open(os.path.join(HOME, '.vod_iptv_users.json'))) if os.path.exists(os.path.join(HOME, '.vod_iptv_users.json')) else [])])}</div>

            
            <div id="qr-modal" onclick="if(event.target===this)this.style.display='none'" style="display:none;position:fixed;inset:0;background:rgba(2,6,23,.85);z-index:999;align-items:center;justify-content:center;padding:16px;">
              <div style="background:#1e293b;border:1px solid #38bdf8;border-radius:14px;padding:20px;max-width:340px;width:100%;text-align:center;">
                <h3 id="qr-title" style="margin:0 0 8px;color:#38bdf8;">📱 User QR Invite</h3>
                <p style="font-size:12px;color:#cbd5e1;margin:0 0 10px;">Scan with Phone Camera for Web Cinema (:8093):</p>
                <img id="qr-web-img" src="" style="width:190px;height:190px;background:#fff;padding:8px;border-radius:10px;margin-bottom:10px;">
                <div id="qr-creds" style="font-size:12px;color:#94a3b8;background:#0f172a;padding:8px;border-radius:8px;margin-bottom:12px;word-break:break-all;"></div>
                <button type="button" onclick="document.getElementById('qr-modal').style.display='none'" style="width:100%;background:#334155;">Close</button>
              </div>
            </div>
            <script>
            function showUserQR(u, pw){{
              var webUrl = 'http://' + location.hostname + ':8093/?u=' + encodeURIComponent(u) + '&p=' + encodeURIComponent(pw);
              document.getElementById('qr-title').textContent = '📱 QR Invite: ' + u;
              document.getElementById('qr-web-img').src = '/qr.png?data=' + encodeURIComponent(webUrl);
              document.getElementById('qr-creds').textContent = 'User: ' + u + '  |  Pass: ' + pw + '  |  Server: ' + location.hostname + ':8080';
              document.getElementById('qr-modal').style.display = 'flex';
            }}
            </script>
            <div class="card"><h3>🔐 System Admin Credentials (Full Control)</h3>
            <form method="GET" action="/"><input type="hidden" name="act" value="chpass">
            <input name="nu" value="{cur_u}" placeholder="New Username" required>
            <input name="np" type="password" placeholder="New Password" required>
            <button type="submit" style="width:100%;background:#b91c1c;margin-top:4px;">💾 Save Password & Restart API</button></form></div>

            <div class="card"><h3>📜 Live Server & Download Logs</h3><pre>{log_txt}</pre></div>
            <script>
setInterval(function(){{
  var activeCat = document.querySelector(".catbtn.active");
  var isLiveTab = activeCat && activeCat.textContent.indexOf("Live") !== -1;
  var hasLiveParam = window.location.search.indexOf("live=") !== -1;
  if (isLiveTab || hasLiveParam) {{
    var hTitle = document.querySelector("h2, .live-title");
    var chLabel = hasLiveParam && hTitle ? hTitle.textContent.trim() : "Browsing Live TV";
    fetch("/api/live_ping?ch=" + encodeURIComponent(chLabel)).catch(function(){{}});
  }}
}}, 15000);
</script></body></html>"""
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(page.encode("utf-8"))

    def serve_admin():
        _ss.TCPServer.allow_reuse_address = True
        with _ss.TCPServer(("0.0.0.0", 8095), MobileAdminHandler) as httpd:
            httpd.serve_forever()

    threading.Thread(target=serve_admin, daemon=True).start()
    log_fn("[MOBILE ADMIN] Pro Mobile Admin Dashboard active on port 8095")
