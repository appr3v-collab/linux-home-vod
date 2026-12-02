#!/usr/bin/env python3
import os, json, tempfile, unittest
from unittest.mock import patch
import vod_addons

class TestVODSecurityAndLimits(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.orig_home = vod_addons.HOME
        vod_addons.HOME = self.tmp.name

    def tearDown(self):
        vod_addons.HOME = self.orig_home
        self.tmp.cleanup()

    def test_bruteforce_lockout_and_reset(self):
        ip = "10.0.0.99"
        for _ in range(4):
            ok, wait = vod_addons.check_login_guard(ip, "TestSvc", "baduser", False)
            self.assertTrue(ok)
        ok, wait = vod_addons.check_login_guard(ip, "TestSvc", "baduser", False)
        self.assertTrue(ok)
        ok_blocked, wait_sec = vod_addons.check_login_guard(ip, "TestSvc", "baduser")
        self.assertFalse(ok_blocked)
        self.assertGreater(wait_sec, 0)
        ok_reset, _ = vod_addons.check_login_guard(ip, "TestSvc", "gooduser", True)
        self.assertTrue(ok_reset)

    def test_concurrent_device_limit(self):
        users_f = os.path.join(self.tmp.name, ".vod_iptv_users.json")
        json.dump([
            {"user": "one_dev", "pass": "123", "max_conn": 1},
            {"user": "unlim_dev", "pass": "123", "max_conn": 0},
        ], open(users_f, "w", encoding="utf-8"))

        ok1, m1 = vod_addons.check_web_conn_limit("one_dev", "192.168.1.10")
        self.assertTrue(ok1)
        self.assertEqual(m1, 1)

        # Same IP stays allowed
        ok1_same, _ = vod_addons.check_web_conn_limit("one_dev", "192.168.1.10")
        self.assertTrue(ok1_same)

        # Second IP is blocked
        ok2, _ = vod_addons.check_web_conn_limit("one_dev", "192.168.1.11")
        self.assertFalse(ok2)

        # Unlimited (max_conn=0) allows multiple IPs
        self.assertTrue(vod_addons.check_web_conn_limit("unlim_dev", "192.168.1.10")[0])
        self.assertTrue(vod_addons.check_web_conn_limit("unlim_dev", "192.168.1.11")[0])

if __name__ == "__main__":
    unittest.main(verbosity=2)
