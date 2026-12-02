#!/usr/bin/env python3
import os, json, tempfile, unittest, threading, urllib.request, urllib.error, http.cookiejar
from http.server import ThreadingHTTPServer
import vod_addons

class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

class TestVODSecurityAndLimits(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.orig_home = vod_addons.HOME
        self.orig_media = vod_addons.MEDIA_DIR
        self.orig_poster = vod_addons.POSTER_DIR
        vod_addons.HOME = self.tmp.name
        vod_addons.MEDIA_DIR = os.path.join(self.tmp.name, "media")
        vod_addons.POSTER_DIR = os.path.join(vod_addons.MEDIA_DIR, ".posters")
        os.makedirs(os.path.join(vod_addons.MEDIA_DIR, "Movies"), exist_ok=True)
        os.makedirs(os.path.join(vod_addons.MEDIA_DIR, "Series"), exist_ok=True)
        os.makedirs(vod_addons.POSTER_DIR, exist_ok=True)
        open(os.path.join(vod_addons.MEDIA_DIR, "Movies", "AllowedFilm.mp4"), "wb").write(b"00")
        open(os.path.join(vod_addons.MEDIA_DIR, "Series", "RestrictedShow.mp4"), "wb").write(b"00")

        json.dump({"user": "admin", "pass": "secret123"}, open(os.path.join(self.tmp.name, ".vod_config.json"), "w"))
        json.dump([
            {"user": "one_dev", "pass": "123", "allowed": "Movies", "max_conn": 1},
            {"user": "unlim_dev", "pass": "123", "allowed": "", "max_conn": 0},
        ], open(os.path.join(self.tmp.name, ".vod_iptv_users.json"), "w"))

    def tearDown(self):
        vod_addons.HOME = self.orig_home
        vod_addons.MEDIA_DIR = self.orig_media
        vod_addons.POSTER_DIR = self.orig_poster
        self.tmp.cleanup()

    def test_bruteforce_lockout_and_reset(self):
        ip = "10.0.0.99"
        for _ in range(4):
            ok, _ = vod_addons.check_login_guard(ip, "TestSvc", "baduser", False)
            self.assertTrue(ok)
        vod_addons.check_login_guard(ip, "TestSvc", "baduser", False)
        ok_blocked, wait_sec = vod_addons.check_login_guard(ip, "TestSvc", "baduser")
        self.assertFalse(ok_blocked)
        self.assertGreater(wait_sec, 0)
        ok_reset, _ = vod_addons.check_login_guard(ip, "TestSvc", "gooduser", True)
        self.assertTrue(ok_reset)

    def test_concurrent_device_limit(self):
        ok1, m1 = vod_addons.check_web_conn_limit("one_dev", "192.168.1.10")
        self.assertTrue(ok1)
        self.assertEqual(m1, 1)
        self.assertTrue(vod_addons.check_web_conn_limit("one_dev", "192.168.1.10")[0])
        self.assertFalse(vod_addons.check_web_conn_limit("one_dev", "192.168.1.11")[0])
        self.assertTrue(vod_addons.check_web_conn_limit("unlim_dev", "192.168.1.10")[0])
        self.assertTrue(vod_addons.check_web_conn_limit("unlim_dev", "192.168.1.11")[0])

    def test_http_admin_login_and_folder_restrictions(self):
        # Extract ProCinemaHandler via a lightweight server test
        cj_admin = http.cookiejar.CookieJar()
        op_admin = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj_admin))

        # Start real Cinema Pro server on ephemeral free port
        import socket
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()

        # Spin up ProCinemaHandler using start_pro_cinema_player
        t = threading.Thread(target=vod_addons.start_pro_cinema_player, args=(lambda m: None, port), daemon=True)
        t.start()
        import time
        time.sleep(0.4)

        base = f"http://127.0.0.1:{port}"
        # 1. Admin login sets cookie and sees both Movies and Series
        html_admin = op_admin.open(f"{base}/?u=admin&p=secret123").read().decode("utf-8")
        self.assertIn("AllowedFilm", html_admin)
        self.assertIn("RestrictedShow", html_admin)

        # 2. Viewer with allowed="Movies" sees AllowedFilm but NOT RestrictedShow
        cj_user = http.cookiejar.CookieJar()
        op_user = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj_user))
        html_user = op_user.open(f"{base}/?u=one_dev&p=123").read().decode("utf-8")
        self.assertIn("AllowedFilm", html_user)
        self.assertNotIn("RestrictedShow", html_user)

        # 3. Direct URL play of Series is blocked with Access Restricted
        html_tamper = op_user.open(f"{base}/?play=Series/RestrictedShow.mp4").read().decode("utf-8")
        self.assertIn("Access Restricted", html_tamper)

        # 4. Second IP for one_dev (max_conn=1) gets HTTP 429
        req_2nd = urllib.request.Request(f"{base}/", headers={"X-Forwarded-For": "10.99.99.2"})
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            op_user.open(req_2nd)
        self.assertEqual(ctx.exception.code, 429)

if __name__ == "__main__":
    unittest.main(verbosity=2)
