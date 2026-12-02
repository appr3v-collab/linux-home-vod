import time, vod_addons

if __name__ == "__main__":
    vod_addons.start_pro_cinema_player("0.0.0.0", print)
    vod_addons.start_mobile_admin_dashboard(print)
    while True:
        time.sleep(3600)
