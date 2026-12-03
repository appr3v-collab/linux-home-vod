#!/usr/bin/env python3
import os, sys, json, tempfile, unittest, urllib.request, urllib.error, http.cookiejar, socket, time, socketserver, subprocess, tarfile
from unittest.mock import patch, MagicMock
import vod_addons
import nightly_maintenance


class _RealThreadingServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True

class TestVODFullSuite(unittest.TestCase):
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
        open(os.path.join(vod_addons.MEDIA_DIR, "Movies", "AllowedFilm.srt"), "w", encoding="utf-8").write(
            "1\n00:00:01,500 --> 00:00:04,000\nمرحبا بكم في السينما\n"
        )
        open(os.path.join(vod_addons.MEDIA_DIR, "Series", "RestrictedShow.mp4"), "wb").write(b"00")

        open(os.path.join(self.tmp.name, "xtream_server.py"), "w").write('USERNAME = "admin"\nPASSWORD = "secret123"\n')
        json.dump([
            {"user": "one_dev", "pass": "123", "allowed": "Movies", "max_conn": 1},
            {"user": "unlim_dev", "pass": "123", "allowed": "", "max_conn": 0},
            {"user": "expired_u", "pass": "123", "allowed": "", "expires": "2020-01-01", "max_conn": 2},
        ], open(os.path.join(self.tmp.name, ".vod_iptv_users.json"), "w"))

    def tearDown(self):
        vod_addons.HOME = self.orig_home
        vod_addons.MEDIA_DIR = self.orig_media
        vod_addons.POSTER_DIR = self.orig_poster
        self.tmp.cleanup()

    def _free_port(self):
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        p = s.getsockname()[1]
        s.close()
        return p

    def test_1_bruteforce_lockout_and_reset(self):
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

    def test_2_concurrent_device_limit(self):
        ok1, m1 = vod_addons.check_web_conn_limit("one_dev", "192.168.1.10")
        self.assertTrue(ok1)
        self.assertEqual(m1, 1)
        self.assertTrue(vod_addons.check_web_conn_limit("one_dev", "192.168.1.10")[0])
        self.assertFalse(vod_addons.check_web_conn_limit("one_dev", "192.168.1.11")[0])
        self.assertTrue(vod_addons.check_web_conn_limit("unlim_dev", "192.168.1.10")[0])
        self.assertTrue(vod_addons.check_web_conn_limit("unlim_dev", "192.168.1.11")[0])

    def test_3_cinema_pro_login_folders_and_http_429(self):
        port = self._free_port()
        orig_srv = _RealThreadingServer
        def test_srv(addr, handler):
            return orig_srv(("127.0.0.1", port), handler)

        vod_addons._v15_player_started = False
        mock_proc = MagicMock(stdout="")
        with patch.object(socketserver, "ThreadingTCPServer", side_effect=test_srv), patch.object(subprocess, "run", return_value=mock_proc):
            vod_addons.start_pro_cinema_player("127.0.0.1", lambda m: None)
            time.sleep(0.35)

            base = f"http://127.0.0.1:{port}"
            cj_admin = http.cookiejar.CookieJar()
            op_admin = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj_admin))
            html_admin = op_admin.open(f"{base}/?u=admin&p=secret123").read().decode("utf-8")
            self.assertIn("AllowedFilm", html_admin)
            self.assertIn("RestrictedShow", html_admin)

            cj_user = http.cookiejar.CookieJar()
            op_user = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj_user))
            html_user = op_user.open(f"{base}/?u=one_dev&p=123").read().decode("utf-8")
            self.assertIn("AllowedFilm", html_user)
            self.assertNotIn("RestrictedShow", html_user)

            html_tamper = op_user.open(f"{base}/?play=Series/RestrictedShow.mp4").read().decode("utf-8")
            self.assertIn("Access Restricted", html_tamper)

            req_2nd = urllib.request.Request(f"{base}/", headers={"X-Forwarded-For": "10.99.99.2"})
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                op_user.open(req_2nd)
            self.assertEqual(ctx.exception.code, 429)

    def test_4_web_admin_dlna_and_security_actions(self):
        port = self._free_port()
        orig_tcp = socketserver.ThreadingTCPServer
        orig_ttcp = socketserver.ThreadingTCPServer
        def test_tcp(addr, handler):
            return orig_tcp(("127.0.0.1", port), handler)
        def test_ttcp(addr, handler):
            return orig_ttcp(("127.0.0.1", port), handler)

        vod_addons._admin_web_started = False
        mock_proc = MagicMock(stdout="", returncode=0)
        with patch.object(socketserver, "TCPServer", side_effect=test_tcp), \
             patch.object(socketserver, "ThreadingTCPServer", side_effect=test_ttcp), \
             patch.object(subprocess, "run", return_value=mock_proc):
            vod_addons.start_mobile_admin_dashboard(lambda m: None)
            time.sleep(0.35)

            base = f"http://127.0.0.1:{port}"
            cj = http.cookiejar.CookieJar()
            op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))

            dash = op.open(f"{base}/?u=admin&p=secret123").read().decode("utf-8")
            self.assertIn("Smart TV DLNA Folders", dash)

            op.open(f"{base}/?act=dlna_save&dlna_f=Movies").read()
            saved_dlna = json.load(open(os.path.join(self.tmp.name, ".vod_dlna_folders.json")))
            self.assertEqual(saved_dlna, ["Movies"])

            json.dump({"1.2.3.4": {"ban_until": time.time() + 900}}, open(os.path.join(self.tmp.name, ".vod_security.json"), "w"))
            op.open(f"{base}/?act=sec_clear").read()
            self.assertEqual(json.load(open(os.path.join(self.tmp.name, ".vod_security.json"))), {})


    def test_5_xtream_api_folders_limits_and_expiration(self):
        port = self._free_port()
        orig_xt = os.path.join(os.path.dirname(os.path.abspath(__file__)), "xtream_server.py")
        xt_src = (open(orig_xt, "r", encoding="utf-8").read()
                  .replace("PORT = 8080", f"PORT = {port}", 1)
                  .replace("MEDIA_DIR = os.path.expanduser('~/media')", f"MEDIA_DIR = {vod_addons.MEDIA_DIR!r}", 1))
        tmp_xt = os.path.join(self.tmp.name, "run_xt.py")
        open(tmp_xt, "w", encoding="utf-8").write(xt_src)

        env = os.environ.copy()
        env["HOME"] = self.tmp.name
        proc = subprocess.Popen([sys.executable, tmp_xt], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            time.sleep(0.45)
            base = f"http://127.0.0.1:{port}"
            info = json.loads(urllib.request.urlopen(f"{base}/player_api.php?username=one_dev&password=123").read().decode("utf-8"))
            self.assertEqual(info["user_info"]["auth"], 1)
            self.assertEqual(info["user_info"]["max_connections"], "1")

            vods = json.loads(urllib.request.urlopen(f"{base}/player_api.php?username=one_dev&password=123&action=get_vod_streams").read().decode("utf-8"))
            names = [v.get("name", "") for v in vods]
            self.assertTrue(any("AllowedFilm" in n for n in names))
            self.assertFalse(any("RestrictedShow" in n for n in names))

            exp_info = json.loads(urllib.request.urlopen(f"{base}/player_api.php?username=expired_u&password=123").read().decode("utf-8"))
            self.assertEqual(exp_info["user_info"]["auth"], 0)
        finally:
            proc.terminate()
            proc.wait(timeout=3)

    def test_6_watch_sync_and_webvtt_subtitles(self):
        port = self._free_port()
        orig_srv = _RealThreadingServer
        def test_srv(addr, handler):
            return orig_srv(("127.0.0.1", port), handler)

        vod_addons._v15_player_started = False
        mock_proc = MagicMock(stdout="")
        with patch.object(socketserver, "ThreadingTCPServer", side_effect=test_srv), patch.object(subprocess, "run", return_value=mock_proc):
            vod_addons.start_pro_cinema_player("127.0.0.1", lambda m: None)
            time.sleep(0.35)

            base = f"http://127.0.0.1:{port}"
            cj = http.cookiejar.CookieJar()
            op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
            op.open(f"{base}/?u=unlim_dev&p=123").read()

            op.open(f"{base}/api/sync?k=film1&t=142.5").read()
            st = json.loads(op.open(f"{base}/api/sync?fav=Movies/AllowedFilm.mp4").read().decode("utf-8"))
            self.assertAlmostEqual(st["pos"]["film1"], 142.5)
            self.assertIn("Movies/AllowedFilm.mp4", st["fav"])

            vtt = op.open(f"{base}/sub.vtt?f=Movies/AllowedFilm.mp4").read().decode("utf-8")
            self.assertIn("WEBVTT", vtt)
            self.assertIn("00:00:01.500 --> 00:00:04.000", vtt)
            self.assertIn("مرحبا بكم في السينما", vtt)

    def test_7_nightly_maintenance_backup_rotation(self):
        orig_nh = nightly_maintenance.HOME
        orig_nm = nightly_maintenance.MEDIA_DIR
        orig_np = nightly_maintenance.POSTER_DIR
        orig_nb = nightly_maintenance.BKP_DIR
        try:
            nightly_maintenance.HOME = self.tmp.name
            nightly_maintenance.MEDIA_DIR = vod_addons.MEDIA_DIR
            nightly_maintenance.POSTER_DIR = vod_addons.POSTER_DIR
            nightly_maintenance.BKP_DIR = os.path.join(self.tmp.name, "vod_backups")
            os.makedirs(nightly_maintenance.BKP_DIR, exist_ok=True)
            for i in range(12):
                open(os.path.join(nightly_maintenance.BKP_DIR, f"vod_auto_2025010{i:02d}_000000.tar.gz"), "wb").write(b"123")

            with patch("urllib.request.urlretrieve"), patch("subprocess.run"):
                nightly_maintenance.run_nightly()

            snaps = [f for f in os.listdir(nightly_maintenance.BKP_DIR) if f.endswith(".tar.gz")]
            self.assertEqual(len(snaps), 10)
            newest = os.path.join(nightly_maintenance.BKP_DIR, sorted(snaps)[-1])
            with tarfile.open(newest, "r:gz") as tf:
                self.assertIn(".vod_iptv_users.json", tf.getnames())
        finally:
            nightly_maintenance.HOME = orig_nh
            nightly_maintenance.MEDIA_DIR = orig_nm
            nightly_maintenance.POSTER_DIR = orig_np
            nightly_maintenance.BKP_DIR = orig_nb


    def test_8_guest_share_links_and_expiration(self):
        # 1. Expired guest token is rejected
        expired_tok = vod_addons.create_guest_share_token("Movies/AllowedFilm.mp4", hours=-1)
        self.assertIsNone(vod_addons.verify_guest_share_token(expired_tok))

        # 2. HTTP integration test: admin generates 24h link, guest watches single video without library access
        port = self._free_port()
        orig_srv = _RealThreadingServer
        def test_srv(addr, handler):
            return orig_srv(("127.0.0.1", port), handler)

        vod_addons._v15_player_started = False
        mock_proc = MagicMock(stdout="")
        with patch.object(socketserver, "ThreadingTCPServer", side_effect=test_srv), patch.object(subprocess, "run", return_value=mock_proc):
            vod_addons.start_pro_cinema_player("127.0.0.1", lambda m: None)
            time.sleep(0.35)

            base = f"http://127.0.0.1:{port}"
            cj = http.cookiejar.CookieJar()
            op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
            op.open(f"{base}/?u=admin&p=secret123").read()

            res = json.loads(op.open(f"{base}/api/share?rel=Movies/AllowedFilm.mp4&hrs=24").read().decode("utf-8"))
            self.assertTrue(len(res["token"]) > 8)

            # Unauthenticated guest opens /?guest=<token>
            guest_html = urllib.request.urlopen(f"{base}/?guest={res['token']}").read().decode("utf-8")
            self.assertIn("Guest Screening: AllowedFilm.mp4", guest_html)
            self.assertNotIn("RestrictedShow", guest_html)

            # Expired guest link returns HTTP 403
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(f"{base}/?guest={expired_tok}")
            self.assertEqual(ctx.exception.code, 403)


    def test_9_kick_stream_evicts_session_and_blocks_reconnect(self):
        # Seed active session & live watching entry for IP 10.55.55.9
        vod_addons.check_web_conn_limit("one_dev", "10.55.55.9")
        self.assertTrue(vod_addons.kick_client_ip("10.55.55.9"))
        self.assertTrue(vod_addons.is_ip_kicked("10.55.55.9"))

        # Verify session slot was freed immediately so another IP can connect
        ok_new, _ = vod_addons.check_web_conn_limit("one_dev", "10.55.55.10")
        self.assertTrue(ok_new)

        # Verify kicked IP receives HTTP 403 on Cinema Pro (:8093)
        port = self._free_port()
        orig_srv = _RealThreadingServer
        def test_srv(addr, handler):
            return orig_srv(("127.0.0.1", port), handler)

        vod_addons._v15_player_started = False
        mock_proc = MagicMock(stdout="")
        with patch.object(socketserver, "ThreadingTCPServer", side_effect=test_srv), patch.object(subprocess, "run", return_value=mock_proc):
            vod_addons.start_pro_cinema_player("127.0.0.1", lambda m: None)
            time.sleep(0.35)

            base = f"http://127.0.0.1:{port}"
            cj = http.cookiejar.CookieJar()
            op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
            op.open(f"{base}/?u=admin&p=secret123").read()

            req_kicked = urllib.request.Request(f"{base}/", headers={"X-Forwarded-For": "10.55.55.9"})
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                op.open(req_kicked)
            self.assertEqual(ctx.exception.code, 403)


    def test_10_watch_history_and_analytics(self):
        # 1. Unit test: record events & verify top-watched ranking
        vod_addons.record_watch_event("ali", "10.0.0.5", "Movies/AllowedFilm.mp4", "VOD")
        vod_addons.record_watch_event("sara", "10.0.0.6", "Movies/AllowedFilm.mp4", "VOD")
        vod_addons.record_watch_event("ali", "10.0.0.5", "Al Jazeera Live", "LIVE")

        rows, top = vod_addons.get_watch_analytics(10)
        self.assertEqual(len(rows), 3)
        self.assertEqual(top[0], ("AllowedFilm.mp4", 2))

        # 2. HTTP integration test: playing video on Cinema Pro logs event & Web Admin renders & clears it
        port = self._free_port()
        orig_srv = _RealThreadingServer
        def test_srv(addr, handler):
            return orig_srv(("127.0.0.1", port), handler)

        vod_addons._v15_player_started = False
        mock_proc = MagicMock(stdout="")
        with patch.object(socketserver, "ThreadingTCPServer", side_effect=test_srv), patch.object(subprocess, "run", return_value=mock_proc):
            vod_addons.start_pro_cinema_player("127.0.0.1", lambda m: None)
            time.sleep(0.35)

            base = f"http://127.0.0.1:{port}"
            cj = http.cookiejar.CookieJar()
            op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
            op.open(f"{base}/?u=one_dev&p=123").read()
            op.open(f"{base}/?play=Movies/AllowedFilm.mp4").read()

            rows_after, _ = vod_addons.get_watch_analytics(10)
            self.assertEqual(rows_after[0]["user"], "one_dev")
            self.assertEqual(rows_after[0]["title"], "AllowedFilm.mp4")


    def test_11_parental_pin_folder_lock(self):
        # 1. Configure PIN 4321 for 'Series' folder
        vod_addons.set_parental_cfg("4321", ["Series"])
        self.assertTrue(vod_addons.is_path_pin_locked("Series/RestrictedShow.mp4"))
        self.assertFalse(vod_addons.is_path_pin_locked("Movies/AllowedFilm.mp4"))

        # 2. HTTP integration test: playing locked folder prompts for PIN until unlocked
        port = self._free_port()
        orig_srv = _RealThreadingServer
        def test_srv(addr, handler):
            return orig_srv(("127.0.0.1", port), handler)

        vod_addons._v15_player_started = False
        mock_proc = MagicMock(stdout="")
        with patch.object(socketserver, "ThreadingTCPServer", side_effect=test_srv), patch.object(subprocess, "run", return_value=mock_proc):
            vod_addons.start_pro_cinema_player("127.0.0.1", lambda m: None)
            time.sleep(0.35)

            base = f"http://127.0.0.1:{port}"
            cj = http.cookiejar.CookieJar()
            op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
            op.open(f"{base}/?u=admin&p=secret123").read()

            locked_html = op.open(f"{base}/?play=Series/RestrictedShow.mp4").read().decode("utf-8")
            self.assertIn("Parental PIN Required", locked_html)
            self.assertNotIn('<video id="vp"', locked_html)

            unlocked_html = op.open(f"{base}/?play=Series/RestrictedShow.mp4&pin=4321").read().decode("utf-8")
            self.assertIn('<video id="vp"', unlocked_html)


    def test_12_watch_party_sync(self):
        # 1. Unit test: host updates party room timestamp & pause state
        st = vod_addons.update_watch_party("room88", "Movies/AllowedFilm.mp4", 315.4, True, "abbas")
        self.assertEqual(st["rel"], "Movies/AllowedFilm.mp4")
        self.assertAlmostEqual(st["pos"], 315.4)
        self.assertTrue(st["paused"])

        fetched = vod_addons.get_watch_party("room88")
        self.assertEqual(fetched["host"], "abbas")

        # 2. HTTP integration test: host posts position via /api/party and guest receives synced state
        port = self._free_port()
        orig_srv = _RealThreadingServer
        def test_srv(addr, handler):
            return orig_srv(("127.0.0.1", port), handler)

        vod_addons._v15_player_started = False
        mock_proc = MagicMock(stdout="")
        with patch.object(socketserver, "ThreadingTCPServer", side_effect=test_srv), patch.object(subprocess, "run", return_value=mock_proc):
            vod_addons.start_pro_cinema_player("127.0.0.1", lambda m: None)
            time.sleep(0.35)

            base = f"http://127.0.0.1:{port}"
            cj = http.cookiejar.CookieJar()
            op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
            op.open(f"{base}/?u=unlim_dev&p=123").read()

            op.open(f"{base}/api/party?room=live42&rel=Movies/AllowedFilm.mp4&pos=88.5&paused=0").read()
            guest_sync = json.loads(op.open(f"{base}/api/party?room=live42").read().decode("utf-8"))
            self.assertAlmostEqual(guest_sync["pos"], 88.5)
            self.assertFalse(guest_sync["paused"])


    def test_12_watch_party_sync(self):
        st = vod_addons.update_watch_party("room88", "Movies/AllowedFilm.mp4", 315.4, True, "abbas")
        self.assertEqual(st["rel"], "Movies/AllowedFilm.mp4")
        self.assertAlmostEqual(st["pos"], 315.4)
        self.assertTrue(st["paused"])

        fetched = vod_addons.get_watch_party("room88")
        self.assertEqual(fetched["host"], "abbas")

        port = self._free_port()
        orig_srv = _RealThreadingServer
        def test_srv(addr, handler):
            return orig_srv(("127.0.0.1", port), handler)

        vod_addons._v15_player_started = False
        mock_proc = MagicMock(stdout="")
        with patch.object(socketserver, "ThreadingTCPServer", side_effect=test_srv), patch.object(subprocess, "run", return_value=mock_proc):
            vod_addons.start_pro_cinema_player("127.0.0.1", lambda m: None)
            time.sleep(0.35)

            base = f"http://127.0.0.1:{port}"
            cj = http.cookiejar.CookieJar()
            op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
            op.open(f"{base}/?u=unlim_dev&p=123").read()

            op.open(f"{base}/api/party?room=live42&rel=Movies/AllowedFilm.mp4&pos=88.5&paused=0").read()
            guest_sync = json.loads(op.open(f"{base}/api/party?room=live42").read().decode("utf-8"))
            self.assertAlmostEqual(guest_sync["pos"], 88.5)
            self.assertFalse(guest_sync["paused"])

    def test_13_next_episode_resolver(self):
        show_dir = os.path.join(vod_addons.MEDIA_DIR, "Series", "DesertStorm")
        os.makedirs(show_dir, exist_ok=True)
        open(os.path.join(show_dir, "S01E01.mp4"), "wb").write(b"00")
        open(os.path.join(show_dir, "S01E02.mp4"), "wb").write(b"00")

        self.assertEqual(vod_addons.get_next_episode_rel("Series/DesertStorm/S01E01.mp4"), "Series/DesertStorm/S01E02.mp4")
        self.assertIsNone(vod_addons.get_next_episode_rel("Series/DesertStorm/S01E02.mp4"))

        port = self._free_port()
        orig_srv = _RealThreadingServer
        def test_srv(addr, handler):
            return orig_srv(("127.0.0.1", port), handler)

        vod_addons._v15_player_started = False
        mock_proc = MagicMock(stdout="")
        with patch.object(socketserver, "ThreadingTCPServer", side_effect=test_srv), patch.object(subprocess, "run", return_value=mock_proc):
            vod_addons.start_pro_cinema_player("127.0.0.1", lambda m: None)
            time.sleep(0.35)

            base = f"http://127.0.0.1:{port}"
            cj = http.cookiejar.CookieJar()
            op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
            op.open(f"{base}/?u=admin&p=secret123").read()

            ep1_html = op.open(f"{base}/?play=Series/DesertStorm/S01E01.mp4").read().decode("utf-8")
            self.assertIn("⏭ Next: S01E02", ep1_html)


    def test_14_live_tv_health_and_cleaner(self):
        m3u_p = os.path.join(self.tmp.name, "live_channels.m3u")
        u_good = "http://good.test"
        u_dead = "http://dead.test"
        open(m3u_p, "w", encoding="utf-8").write(
            f"#EXTM3U\n#EXTINF:-1,Working News HD\n{u_good}\n#EXTINF:-1,Dead Sports Feed\n{u_dead}\n"
        )

        class FakeResp:
            def __init__(self, code): self.status = code
            def __enter__(self): return self
            def __exit__(self, *a): pass

        def fake_urlopen(req, timeout=3.0):
            u = req.full_url if hasattr(req, "full_url") else str(req)
            if "good.test" in u:
                return FakeResp(200)
            raise urllib.error.URLError("Connection timed out")

        with patch.object(vod_addons.urllib.request, "urlopen", side_effect=fake_urlopen):
            res = vod_addons.probe_live_channels_sync(timeout_sec=1.0)
            self.assertTrue(res[u_good])
            self.assertFalse(res[u_dead])

        port = self._free_port()
        orig_srv = _RealThreadingServer
        def test_srv(addr, handler):
            return orig_srv(("127.0.0.1", port), handler)

        vod_addons._v15_player_started = False
        mock_proc = MagicMock(stdout="")
        with patch.object(socketserver, "ThreadingTCPServer", side_effect=test_srv), patch.object(subprocess, "run", return_value=mock_proc):
            vod_addons.start_pro_cinema_player("127.0.0.1", lambda m: None)
            time.sleep(0.35)

            base = f"http://127.0.0.1:{port}"
            cj = http.cookiejar.CookieJar()
            op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
            html = op.open(f"{base}/?u=admin&p=secret123").read().decode("utf-8")
            self.assertIn("Working News HD", html)
            self.assertNotIn("Dead Sports Feed", html)

        removed = vod_addons.remove_offline_live_channels()
        self.assertEqual(removed, 1)
        m3u_after = open(m3u_p, "r", encoding="utf-8").read()
        self.assertIn("Working News HD", m3u_after)
        self.assertNotIn("Dead Sports Feed", m3u_after)


    def test_15_disk_quota_and_cleanup(self):
        json.dump({"min_free_gb": 999999.0}, open(os.path.join(self.tmp.name, ".vod_disk_quota.json"), "w"))
        st_low = vod_addons.get_disk_quota_status()
        self.assertTrue(st_low["low"])

        json.dump({"min_free_gb": 0.01}, open(os.path.join(self.tmp.name, ".vod_disk_quota.json"), "w"))
        st_ok = vod_addons.get_disk_quota_status()
        self.assertFalse(st_ok["low"])

        big_f = os.path.join(vod_addons.MEDIA_DIR, "Movies", "HugeBlockbuster.mp4")
        open(big_f, "wb").write(b"0" * 50000)
        largest = vod_addons.get_largest_media_files(5)
        self.assertEqual(largest[0][0], "Movies/HugeBlockbuster.mp4")

        port = self._free_port()
        orig_tcp = socketserver.TCPServer
        orig_ttcp = _RealThreadingServer
        def test_tcp(addr, handler): return orig_tcp(("127.0.0.1", port), handler)
        def test_ttcp(addr, handler): return orig_ttcp(("127.0.0.1", port), handler)

        vod_addons._admin_web_started = False
        mock_proc = MagicMock(stdout="", returncode=0)
        with patch.object(socketserver, "TCPServer", side_effect=test_tcp), \
             patch.object(socketserver, "ThreadingTCPServer", side_effect=test_ttcp), \
             patch.object(subprocess, "run", return_value=mock_proc):
            vod_addons.start_mobile_admin_dashboard(lambda m: None)
            time.sleep(0.35)

            base = f"http://127.0.0.1:{port}"
            cj = http.cookiejar.CookieJar()
            op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
            op.open(f"{base}/?u=admin&p=secret123").read()
            dash = op.open(f"{base}/?act=save_quota&min_gb=25").read().decode("utf-8")
            self.assertIn("Disk Quota & Largest Files", dash)
            self.assertIn("HugeBlockbuster.mp4", dash)

    def test_16_desktop_disk_quota_card_and_sync(self):
        src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "vod_addons.py"), "r", encoding="utf-8").read()
        self.assertIn("Disk Storage Quota & Largest Media Files", src)
        self.assertIn("save_desktop_disk_quota", src)

        json.dump({"min_free_gb": 50.0}, open(os.path.join(self.tmp.name, ".vod_disk_quota.json"), "w"))
        st = vod_addons.get_disk_quota_status()
        self.assertEqual(st["min_free_gb"], 50.0)

    def test_17_instant_logout_clears_session_and_cookie(self):
        port = self._free_port()
        orig_srv = _RealThreadingServer
        def test_srv(addr, handler):
            return orig_srv(("127.0.0.1", port), handler)

        vod_addons._v15_player_started = False
        mock_proc = MagicMock(stdout="")
        with patch.object(socketserver, "ThreadingTCPServer", side_effect=test_srv), patch.object(subprocess, "run", return_value=mock_proc):
            vod_addons.start_pro_cinema_player("127.0.0.1", lambda m: None)
            time.sleep(0.35)

            base = f"http://127.0.0.1:{port}"
            cj = http.cookiejar.CookieJar()
            op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
            op.open(f"{base}/?u=one_dev&p=123").read()

            # Verify slot is occupied by 127.0.0.1 before logout
            self.assertFalse(vod_addons.check_web_conn_limit("one_dev", "10.88.88.5")[0])

            # Hit /logout and verify session slot is freed immediately
            after_lo = op.open(f"{base}/logout").read().decode("utf-8")
            self.assertIn("Home VOD Login", after_lo)
            self.assertTrue(vod_addons.check_web_conn_limit("one_dev", "10.88.88.5")[0])


    def test_18_login_failure_reason_messages(self):
        port = self._free_port()
        orig_srv = _RealThreadingServer
        def test_srv(addr, handler):
            return orig_srv(("127.0.0.1", port), handler)

        vod_addons._v15_player_started = False
        mock_proc = MagicMock(stdout="")
        with patch.object(socketserver, "ThreadingTCPServer", side_effect=test_srv), patch.object(subprocess, "run", return_value=mock_proc):
            vod_addons.start_pro_cinema_player("127.0.0.1", lambda m: None)
            time.sleep(0.35)

            base = f"http://127.0.0.1:{port}"
            exp_html = urllib.request.urlopen(f"{base}/?u=expired_u&p=123").read().decode("utf-8")
            self.assertIn("Account expired on 2020-01-01", exp_html)

            bad_html = urllib.request.urlopen(f"{base}/?u=one_dev&p=wrongpass").read().decode("utf-8")
            self.assertIn("Invalid username or password", bad_html)


    def test_19_web_admin_local_qr_endpoint(self):
        port = self._free_port()
        orig_tcp = socketserver.TCPServer
        orig_ttcp = _RealThreadingServer
        def test_tcp(addr, handler): return orig_tcp(("127.0.0.1", port), handler)
        def test_ttcp(addr, handler): return orig_ttcp(("127.0.0.1", port), handler)

        vod_addons._admin_web_started = False
        mock_proc = MagicMock(stdout="", returncode=0)
        with patch.object(socketserver, "TCPServer", side_effect=test_tcp), \
             patch.object(socketserver, "ThreadingTCPServer", side_effect=test_ttcp), \
             patch.object(subprocess, "run", return_value=mock_proc):
            vod_addons.start_mobile_admin_dashboard(lambda m: None)
            time.sleep(0.35)

            base = f"http://127.0.0.1:{port}"
            cj = http.cookiejar.CookieJar()
            op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
            dash = op.open(f"{base}/?u=admin&p=secret123").read().decode("utf-8")
            self.assertIn("showUserQR(", dash)
            self.assertNotIn("qrserver.com", dash)

            qr_resp = op.open(f"{base}/qr.png?data=http://127.0.0")
            self.assertEqual(qr_resp.status, 200)
            self.assertEqual(qr_resp.headers.get("Content-Type"), "image/png")
            self.assertTrue(qr_resp.read().startswith(b"\x89PNG"))


    def test_20_folder_dropdown_discovery(self):
        # Verify get_available_media_folders discovers real folders and ignores hidden .posters
        f_list = vod_addons.get_available_media_folders()
        self.assertEqual(f_list, ["Movies", "Series"])

        # Verify Web Admin (:8095) renders folder dropdown options
        port = self._free_port()
        orig_tcp = socketserver.TCPServer
        orig_ttcp = _RealThreadingServer
        def test_tcp(addr, handler): return orig_tcp(("127.0.0.1", port), handler)
        def test_ttcp(addr, handler): return orig_ttcp(("127.0.0.1", port), handler)

        vod_addons._admin_web_started = False
        mock_proc = MagicMock(stdout="", returncode=0)
        with patch.object(socketserver, "TCPServer", side_effect=test_tcp), \
             patch.object(socketserver, "ThreadingTCPServer", side_effect=test_ttcp), \
             patch.object(subprocess, "run", return_value=mock_proc):
            vod_addons.start_mobile_admin_dashboard(lambda m: None)
            time.sleep(0.35)

            base = f"http://127.0.0.1:{port}"
            cj = http.cookiejar.CookieJar()
            op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
            dash = op.open(f"{base}/?u=admin&p=secret123").read().decode("utf-8")
            self.assertIn('name="iall" value="Movies"', dash)
            self.assertIn('name="iall" value="Series"', dash)


    def test_21_multi_folder_subset_selection(self):
        port = self._free_port()
        orig_tcp = socketserver.TCPServer
        orig_ttcp = _RealThreadingServer
        def test_tcp(addr, handler): return orig_tcp(("127.0.0.1", port), handler)
        def test_ttcp(addr, handler): return orig_ttcp(("127.0.0.1", port), handler)

        vod_addons._admin_web_started = False
        mock_proc = MagicMock(stdout="", returncode=0)
        with patch.object(socketserver, "TCPServer", side_effect=test_tcp), \
             patch.object(socketserver, "ThreadingTCPServer", side_effect=test_ttcp), \
             patch.object(subprocess, "run", return_value=mock_proc):
            vod_addons.start_mobile_admin_dashboard(lambda m: None)
            time.sleep(0.35)

            base = f"http://127.0.0.1:{port}"
            cj = http.cookiejar.CookieJar()
            op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
            op.open(f"{base}/?u=admin&p=secret123").read()
            op.open(f"{base}/?act=addiptv&iu=subset_u&ipw=999&iall=Movies&iall=Series").read()

            users = json.load(open(os.path.join(self.tmp.name, ".vod_iptv_users.json")))
            sub_acc = next(u for u in users if u["user"] == "subset_u")
            self.assertEqual(sub_acc["allowed"], "Movies, Series")


    def test_22_iptv_password_change_and_reset_request(self):
        # 1. Unit test: wrong old password rejected, valid old password updates .vod_iptv_users.json
        ok_bad, _ = vod_addons.change_iptv_user_password("one_dev", "wrong", "newpass9")
        self.assertFalse(ok_bad)

        ok_good, _ = vod_addons.change_iptv_user_password("one_dev", "123", "newpass9")
        self.assertTrue(ok_good)
        users = json.load(open(os.path.join(self.tmp.name, ".vod_iptv_users.json")))
        self.assertEqual(next(u for u in users if u["user"] == "one_dev")["pass"], "newpass9")

        # 2. HTTP integration test: user submits /?forgot=one_dev and logs in with new password via /api/chpw
        port = self._free_port()
        orig_srv = _RealThreadingServer
        def test_srv(addr, handler):
            return orig_srv(("127.0.0.1", port), handler)

        vod_addons._v15_player_started = False
        mock_proc = MagicMock(stdout="")
        with patch.object(socketserver, "ThreadingTCPServer", side_effect=test_srv), patch.object(subprocess, "run", return_value=mock_proc):
            vod_addons.start_pro_cinema_player("127.0.0.1", lambda m: None)
            time.sleep(0.35)

            base = f"http://127.0.0.1:{port}"
            forgot_html = urllib.request.urlopen(f"{base}/?forgot=one_dev").read().decode("utf-8")
            self.assertIn("Password reset request sent to Admin", forgot_html)

            cj = http.cookiejar.CookieJar()
            op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
            op.open(f"{base}/?u=one_dev&p=newpass9").read()
            ch_res = json.loads(op.open(f"{base}/api/chpw?old=newpass9&new=finalpass77").read().decode("utf-8"))
            self.assertTrue(ch_res["ok"])


    def test_23_desktop_pw_reset_alert_and_clear(self):
        # Verify Desktop UI contains live Password Reset Request banner & clear_password_reset_request works
        src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "vod_addons.py"), "r", encoding="utf-8").read()
        self.assertIn("Password Reset Request (", src)
        self.assertIn("apply_desktop_pw_reset", src)

        vod_addons.submit_password_reset_request("one_dev", "192.168.3.50")
        rf = os.path.join(self.tmp.name, ".vod_pw_requests.json")
        self.assertEqual(len(json.load(open(rf))), 1)

        self.assertTrue(vod_addons.clear_password_reset_request("one_dev"))
        self.assertEqual(len(json.load(open(rf))), 0)


    def test_24_phone_push_notifications(self):
        # 1. Configure ntfy.sh topic & Telegram bot credentials
        vod_addons.save_push_cfg(ntfy_topic="homevod-secret-test", tg_token="123:ABC", tg_chat="999888")
        sent_urls = []

        class FakePushResp:
            def __enter__(self): return self
            def __exit__(self, *a): pass

        def fake_push_open(req, timeout=5):
            sent_urls.append(req.full_url)
            return FakePushResp()

        with patch.object(vod_addons.urllib.request, "urlopen", side_effect=fake_push_open):
            ok = vod_addons.send_admin_push_notification("Reset Alert", "User m3 requested reset", async_send=False)
            self.assertTrue(ok)
            self.assertTrue(any("ntfy.sh/homevod-secret-test" in u for u in sent_urls))
            self.assertTrue(any("api.telegram.org/bot123:ABC/sendMessage" in u for u in sent_urls))


    def test_25_security_and_disk_push_alerts(self):
        vod_addons.save_push_cfg(ntfy_topic="homevod-sec-test")
        alerts = []

        def fake_push(title, msg, async_send=True):
            alerts.append((title, msg))
            return True

        with patch.object(vod_addons, "send_admin_push_notification", side_effect=fake_push):
            # 1. 5 failed login strikes trigger a Security Lockout push alert
            for _ in range(5):
                vod_addons.check_login_guard("203.0.113.77", "CinemaPro", "intruder", success=False)
            self.assertTrue(any("Security Lockout" in t for t, _ in alerts))

            # 2. Low disk space triggers a Low Disk Space Alert once (and throttles repeat checks)
            alerts.clear()
            json.dump({"min_free_gb": 999999.0}, open(os.path.join(self.tmp.name, ".vod_disk_quota.json"), "w"))
            vod_addons.get_disk_quota_status()
            vod_addons.get_disk_quota_status()
            self.assertEqual(len(alerts), 1)
            self.assertIn("Low Disk Space", alerts[0][0])


    def test_26_multi_language_subtitles(self):
        ar_srt = os.path.join(vod_addons.MEDIA_DIR, "Movies", "AllowedFilm.ar.srt")
        en_srt = os.path.join(vod_addons.MEDIA_DIR, "Movies", "AllowedFilm.en.srt")
        open(ar_srt, "w", encoding="utf-8").write("1\n00:00:01,000 --> 00:00:03,000\nمرحبا بكم\n")
        open(en_srt, "w", encoding="utf-8").write("1\n00:00:01,000 --> 00:00:03,000\nWelcome everyone\n")

        tracks = vod_addons.find_movie_subtitles("Movies/AllowedFilm.mp4")
        langs = [t["lang"] for t in tracks]
        self.assertIn("ar", langs)
        self.assertIn("en", langs)

        port = self._free_port()
        orig_srv = _RealThreadingServer
        def test_srv(addr, handler):
            return orig_srv(("127.0.0.1", port), handler)

        vod_addons._v15_player_started = False
        mock_proc = MagicMock(stdout="")
        with patch.object(socketserver, "ThreadingTCPServer", side_effect=test_srv), patch.object(subprocess, "run", return_value=mock_proc):
            vod_addons.start_pro_cinema_player("127.0.0.1", lambda m: None)
            time.sleep(0.35)

            base = f"http://127.0.0.1:{port}"
            cj = http.cookiejar.CookieJar()
            op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
            op.open(f"{base}/?u=admin&p=secret123").read()

            play_html = op.open(f"{base}/?play=Movies/AllowedFilm.mp4").read().decode("utf-8")
            self.assertIn('srclang="ar"', play_html)
            self.assertIn('srclang="en"', play_html)

            vtt_txt = op.open(f"{base}/sub.vtt?f=Movies/AllowedFilm.ar.srt").read().decode("utf-8")
            self.assertIn("WEBVTT", vtt_txt)
            self.assertIn("مرحبا بكم", vtt_txt)


    def test_27_admin_login_protection(self):
        port = self._free_port()
        orig_tcp = socketserver.TCPServer
        orig_ttcp = _RealThreadingServer
        def test_tcp(addr, handler): return orig_tcp(("127.0.0.1", port), handler)
        def test_ttcp(addr, handler): return orig_ttcp(("127.0.0.1", port), handler)

        vod_addons._admin_web_started = False
        mock_proc = MagicMock(stdout="", returncode=0)
        with patch.object(socketserver, "TCPServer", side_effect=test_tcp), \
             patch.object(socketserver, "ThreadingTCPServer", side_effect=test_ttcp), \
             patch.object(subprocess, "run", return_value=mock_proc):
            vod_addons.start_mobile_admin_dashboard(lambda m: None)
            time.sleep(0.35)

            base = f"http://127.0.0.1:{port}"
            iptv_try = urllib.request.urlopen(f"{base}/?u=one_dev&p=123").read().decode("utf-8")
            self.assertIn("Invalid System Admin credentials", iptv_try)

            cj = http.cookiejar.CookieJar()
            op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
            post_data = urllib.parse.urlencode({"u": "admin", "p": "secret123"}).encode("utf-8")
            dash = op.open(f"{base}/", data=post_data).read().decode("utf-8")
            self.assertIn("IPTV-Only Viewer Accounts", dash)

            for _ in range(5):
                req_bad = urllib.request.Request(f"{base}/?u=admin&p=wrong", headers={"X-Forwarded-For": "198.51.100.42"})
                urllib.request.urlopen(req_bad).read()
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                req_ban = urllib.request.Request(f"{base}/?u=admin&p=wrong", headers={"X-Forwarded-For": "198.51.100.42"})
                urllib.request.urlopen(req_ban)
            self.assertEqual(ctx.exception.code, 429)


    def test_28_subtitle_fetcher_ar_en(self):
        import gzip
        sample_srt = "1\n00:00:01,000 --> 00:00:03,000\nترجمة عربية تلقائية\n".encode("utf-8")
        gz_payload = gzip.compress(sample_srt)

        class FakeSubResp:
            def __init__(self, raw): self.raw = raw
            def read(self): return self.raw
            def __enter__(self): return self
            def __exit__(self, *a): pass

        def fake_sub_open(req, timeout=8):
            if "rest.opensubtitles.org" in req.full_url:
                return FakeSubResp(json.dumps([{"SubDownloadLink": "https://opensubtitles.org"}]).encode("utf-8"))
            return FakeSubResp(gz_payload)

        with patch.object(vod_addons.urllib.request, "urlopen", side_effect=fake_sub_open):
            ok, msg = vod_addons.fetch_online_subtitle("Movies/AllowedFilm.mp4", "ar")
            self.assertTrue(ok)
            self.assertIn("AllowedFilm.ar.srt", msg)

        ar_file = os.path.join(vod_addons.MEDIA_DIR, "Movies", "AllowedFilm.ar.srt")
        self.assertTrue(os.path.exists(ar_file))
        self.assertIn("ترجمة عربية تلقائية", open(ar_file, encoding="utf-8").read())


    def test_29_media_request_workflow(self):
        # 1. HTTP test on Cinema Pro (:8093): viewer submits a movie request
        port = self._free_port()
        orig_srv = _RealThreadingServer
        def test_srv(addr, handler):
            return orig_srv(("127.0.0.1", port), handler)

        vod_addons._v15_player_started = False
        mock_proc = MagicMock(stdout="")
        with patch.object(socketserver, "ThreadingTCPServer", side_effect=test_srv), patch.object(subprocess, "run", return_value=mock_proc):
            vod_addons.start_pro_cinema_player("127.0.0.1", lambda m: None)
            time.sleep(0.35)

            base = f"http://127.0.0.1:{port}"
            cj = http.cookiejar.CookieJar()
            op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
            op.open(f"{base}/?u=one_dev&p=123").read()

            res = json.loads(op.open(f"{base}/api/request_media?title=Dune+Part+Two&note=Arabic+Subs").read().decode("utf-8"))
            self.assertTrue(res["ok"])

        rf = os.path.join(self.tmp.name, ".vod_media_requests.json")
        reqs = json.load(open(rf, encoding="utf-8"))
        self.assertEqual(len(reqs), 1)
        self.assertEqual(reqs[0]["title"], "Dune Part Two")
        self.assertEqual(reqs[0]["user"], "one_dev")

        # 2. Clear request helper removes it cleanly
        self.assertTrue(vod_addons.clear_media_request(reqs[0]["id"]))
        self.assertEqual(len(json.load(open(rf, encoding="utf-8"))), 0)


    def test_30_quick_account_renewal(self):
        import datetime as _dt
        today = _dt.date.today()

        # 1. Expired account (expired_u = 2020-01-01) renews from today + 30 days
        ok, new_e = vod_addons.extend_iptv_user_expiry("expired_u", 30)
        self.assertTrue(ok)
        self.assertEqual(new_e, (today + _dt.timedelta(days=30)).isoformat())

        # 2. Stacking another +365 days extends from the active future date (+395 days total)
        ok2, stacked_e = vod_addons.extend_iptv_user_expiry("expired_u", 365)
        self.assertTrue(ok2)
        self.assertEqual(stacked_e, (today + _dt.timedelta(days=395)).isoformat())

        # 3. Setting days=0 clears expiration to unlimited (Never)
        ok3, inf_e = vod_addons.extend_iptv_user_expiry("expired_u", 0)
        self.assertTrue(ok3)
        self.assertEqual(inf_e, "")


    def test_32_one_tap_media_request_download(self):
        vod_addons.submit_media_request("Inception 4K Trailer", requester="one_dev")
        rf = os.path.join(self.tmp.name, ".vod_media_requests.json")
        reqs = json.load(open(rf, encoding="utf-8"))
        rid = reqs[0]["id"]

        with patch.object(subprocess, "Popen") as mock_popen:
            ok, msg = vod_addons.start_media_request_download(rid)
            self.assertTrue(ok)
            self.assertIn("Inception 4K Trailer", msg)
            mock_popen.assert_called_once()
            cmd_args = mock_popen.call_args[0][0]
            self.assertEqual(cmd_args[0], "yt-dlp")
            self.assertIn("ytsearch1:Inception 4K Trailer", cmd_args)

        # Request should be automatically cleared from pending queue once started
        self.assertEqual(len(json.load(open(rf, encoding="utf-8"))), 0)


    def test_33_subtitle_timing_sync(self):
        sample_vtt = "WEBVTT\n\n1\n00:00:02.000 --> 00:00:04.500\nHello World\n"
        shifted_plus = vod_addons.shift_vtt_timestamps(sample_vtt, 1.5)
        self.assertIn("00:00:03.500 --> 00:00:06.000", shifted_plus)

        shifted_minus = vod_addons.shift_vtt_timestamps(sample_vtt, -3.0)
        self.assertIn("00:00:00.000 --> 00:00:01.500", shifted_minus)

        # HTTP integration test: /sub.vtt?f=...&offset=2.0 shifts timestamps on the fly
        port = self._free_port()
        orig_srv = _RealThreadingServer
        def test_srv(addr, handler):
            return orig_srv(("127.0.0.1", port), handler)

        vod_addons._v15_player_started = False
        mock_proc = MagicMock(stdout="")
        with patch.object(socketserver, "ThreadingTCPServer", side_effect=test_srv), patch.object(subprocess, "run", return_value=mock_proc):
            vod_addons.start_pro_cinema_player("127.0.0.1", lambda m: None)
            time.sleep(0.35)

            base = f"http://127.0.0.1:{port}"
            cj = http.cookiejar.CookieJar()
            op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
            op.open(f"{base}/?u=admin&p=secret123").read()

            vtt_out = op.open(f"{base}/sub.vtt?f=Movies/AllowedFilm.mp4&offset=2.0").read().decode("utf-8")
            self.assertIn("00:00:03.500 --> 00:00:06.000", vtt_out)


    def test_34_auto_poster_and_metadata_fetcher(self):
        fake_itunes = json.dumps({
            "results": [{
                "trackName": "Allowed Film",
                "releaseDate": "2024-05-10T07:00:00Z",
                "primaryGenreName": "Sci-Fi",
                "longDescription": "An exciting futuristic adventure.",
                "artworkUrl100": "https://example.com"
            }]
        }).encode("utf-8")
        fake_jpg = b"\xff\xd8\xff\xe0" + (b"0" * 800)

        class FakeResp:
            def __init__(self, raw): self.raw = raw
            def read(self): return self.raw
            def __enter__(self): return self
            def __exit__(self, *a): pass

        def fake_open(req, timeout=8):
            if "://apple.com" in req.full_url:
                return FakeResp(fake_itunes)
            return FakeResp(fake_jpg)

        with patch.object(vod_addons.urllib.request, "urlopen", side_effect=fake_open):
            cnt = vod_addons.auto_fetch_missing_posters(max_items=5)
            self.assertGreaterEqual(cnt, 1)

        md = vod_addons.get_media_metadata("Movies/AllowedFilm.mp4")
        self.assertEqual(md.get("title"), "Allowed Film")
        self.assertEqual(md.get("year"), "2024")
        self.assertEqual(md.get("genre"), "Sci-Fi")


    def test_36_desktop_media_requests_banner(self):
        src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "vod_addons.py"), "r", encoding="utf-8").read()
        self.assertIn("Family Media Requests (", src)
        self.assertIn("download_selected_media_req", src)

if __name__ == "__main__":
    unittest.main(verbosity=2)
