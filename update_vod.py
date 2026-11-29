import os
import urllib.parse

SERVER_IP = "192.168.3.38"
MEDIA_DIR = os.path.expanduser("~/media")
OUTPUT_M3U = "/var/www/html/playlist.m3u"
VALID_EXTS = (".mp4", ".mkv", ".avi", ".mov", ".ts", ".webm")

entries = ["#EXTM3U"]

for root, dirs, files in sorted(os.walk(MEDIA_DIR)):
    for file in sorted(files):
        if file.lower().endswith(VALID_EXTS):
            full_path = os.path.join(root, file)
            rel_path = os.path.relpath(full_path, MEDIA_DIR)
            
            parts = rel_path.split(os.sep)
            category = parts[0] if len(parts) > 1 else "Movies"
            title = os.path.splitext(file)[0]
            
            vod_type = "series" if "series" in category.lower() or "show" in category.lower() else "movie"
            
            encoded_path = urllib.parse.quote(rel_path)
            stream_url = f"http://{SERVER_IP}/media/{encoded_path}"
            
            entries.append(f'#EXTINF:-1 tvg-name="{title}" group-title="{category}" type="{vod_type}",{title}')
            entries.append(stream_url)

with open(OUTPUT_M3U, "w", encoding="utf-8") as f:
    f.write("\n".join(entries) + "\n")

print(f"Generated {len(entries)//2} VOD items in {OUTPUT_M3U}")
