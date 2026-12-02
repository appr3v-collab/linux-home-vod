#!/usr/bin/env python3
import os, subprocess, tarfile, datetime, urllib.request

HOME = os.path.expanduser("~")
MEDIA_DIR = os.path.join(HOME, "media")
POSTER_DIR = os.path.join(MEDIA_DIR, ".posters")
BKP_DIR = os.path.join(HOME, "vod_backups")

def run_nightly():
    os.makedirs(BKP_DIR, exist_ok=True)
    os.makedirs(POSTER_DIR, exist_ok=True)

    # 1. Backup critical configs & users
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    out_tgz = os.path.join(BKP_DIR, f"vod_auto_{ts}.tar.gz")
    targets = [".vod_config.json", ".vod_iptv_users.json", ".vod_user_state.json", "live_channels.m3u", ".vod_device_names.json", ".vod_pipeline.json", ".vod_dlna_folders.json"]
    with tarfile.open(out_tgz, "w:gz") as tar:
        for fn in targets:
            fp = os.path.join(HOME, fn)
            if os.path.exists(fp):
                tar.add(fp, arcname=fn)
    snaps = sorted([os.path.join(BKP_DIR, f) for f in os.listdir(BKP_DIR) if f.endswith(".tar.gz")])
    for old_s in snaps[:-10]:
        try:
            os.remove(old_s)
        except Exception:
            pass

    # 2. Refresh XMLTV EPG guide
    try:
        urllib.request.urlretrieve("https://github.io", os.path.join(HOME, "epg.xml"))
    except Exception:
        pass

    # 3. Generate missing cover posters
    for r_d, _, fls in os.walk(MEDIA_DIR):
        if ".posters" in r_d:
            continue
        for fn in fls:
            stem, ext = os.path.splitext(fn)
            if ext.lower() in (".mp4", ".mkv", ".avi", ".mov", ".webm", ".ts"):
                jpg_p = os.path.join(POSTER_DIR, stem + ".jpg")
                if not os.path.exists(jpg_p):
                    subprocess.run(["ffmpeg", "-y", "-ss", "00:00:15", "-i", os.path.join(r_d, fn), "-vframes", "1", "-q:v", "3", jpg_p], capture_output=True)

if __name__ == "__main__":
    run_nightly()
