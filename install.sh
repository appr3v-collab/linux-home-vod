#!/usr/bin/env bash
set -e
echo "Installing Linux Home VOD & IPTV Studio dependencies..."
sudo apt-get update -qq
sudo apt-get install -y -qq python3 python3-tk python3-pil python3-pil.imagetk nginx ffmpeg yt-dlp minidlna

mkdir -p "$HOME/media/Movies" "$HOME/media/Series" "$HOME/media/.posters" "$HOME/vod_backups"
cp -f vod_manager.py vod_addons.py xtream_server.py web_player_daemon.py "$HOME/"

echo "Installation complete! Launch the studio with: python3 ~/vod_manager.py"
