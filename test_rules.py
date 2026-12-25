import unittest
from unittest.mock import patch
from collections import defaultdict
import build as b


class Routing(unittest.TestCase):
    def setUp(self):
        patcher = patch.multiple(b, rules=defaultdict(set), audit=set(), removed=[])
        patcher.start()
        self.addCleanup(patcher.stop)

    def put(self, g, x, k="suffix"):
        b.rules[g, k].add(x)

    def test_parent(self):
        self.put("Reject", "ads.example.cn")
        self.put("ChinaDomain", "example.cn")
        self.put("ChinaDomain", "www.example.cn")
        t = b.resolve()
        self.assertEqual(t[b.hit("ads.example.cn", t)], "Reject")
        self.assertEqual(t[b.hit("www.example.cn", t)], "ChinaDomain")
        self.assertEqual(len(t), 2)

    def test_shared(self):
        for d in ["workers.dev", "googleapis.com", "cloudfront.net"]:
            self.put("Meta", d)
        self.assertFalse(b.resolve())

    def test_guard(self):
        for d in ["api.github.com", "a.google.com", "youtube.com", "openai.com"]:
            self.put("ChinaDomain", d)
        self.assertFalse(b.resolve())

    def test_tombstone(self):
        self.put("AI", "example.com")
        b.removed.append(("AI", "suffix", "test.example.com"))
        with self.assertRaises(ValueError):
            b.resolve()

    def test_dual(self):
        self.put("Telegram", "2001:b28:f23d::/48", "ipv6")
        self.put("ChinaIP", "2001:b28:f23c::/47", "ipv6")
        with self.assertRaises(ValueError):
            b.resolve()

    def test_keyword(self):
        self.put("Reject", "github", "keyword")
        with self.assertRaises(ValueError):
            b.resolve()

    def test_muse(self):
        self.put("Meta", "muse.ai")
        self.put("Reject", "muse.ai")
        t = b.resolve()
        self.assertEqual(t, {"muse.ai": "Meta"})
        self.assertIsNone(b.hit("notmuse.ai", t))

    def test_public_services(self):
        for d in [
            "foo.githubusercontent.com",
            "api.openai.com",
            "foo.workers.dev",
            "youtube.com",
            "gemini.google.com",
        ]:
            self.put("ChinaDomain", d)
        self.assertFalse(b.resolve())

    def test_nested_ad(self):
        self.put("ChinaDomain", "baidustatic.com")
        self.put("Reject", "cpro.baidustatic.com")
        t = b.resolve()
        self.assertEqual(t[b.hit("cpro.baidustatic.com", t)], "Reject")
        self.assertEqual(t[b.hit("image.baidustatic.com", t)], "ChinaDomain")

    def test_protected_parent_and_child(self):
        for name in (
            "qq.com",
            "push.qq.com",
            "api.push.qq.com",
            "12306.cn",
            "pay.example.org",
            "login.example.org",
            "captcha.example.org",
            "unpkg.com",
            "cloudpush.iqiyi.com",
            "mapi.m.jd.com",
            "mpush.qq.com",
        ):
            self.assertTrue(b.protected_block(name), name)
        self.assertFalse(b.protected_block("ads.example.org"))
        self.assertFalse(b.protected_block("ad.qq.com"))

    def test_manual_bypass(self):
        for kind, value in [
            ("suffix", "apple.com"),
            ("keyword", "tracking"),
            ("ipv4", "8.8.8.0/24"),
            ("ipv6", "2606:4700::/32"),
        ]:
            b.rules.clear()
            self.put("Reject", value, kind)
            with self.assertRaises(ValueError):
                b.final_block_check()

    def test_no_route_override(self):
        self.put("AI", "chatgpt.com")
        self.put("ChinaDomain", "qq.com")
        t = b.resolve()
        self.assertEqual(t[b.hit("push.qq.com", t)], "ChinaDomain")
        self.assertEqual(t[b.hit("login.chatgpt.com", t)], "AI")

    def test_unity_ads_and_configuration(self):
        for name in ("unityads.unity.cn","unityads.unitychina.cn","unityads.unity3d.com","config.unityads.unity3d.com","webview.unityads.unity3d.com"):
            self.assertTrue(b.protected_block(name), name)
        for name in b.verified_sdk:
            self.assertFalse(b.protected_block(name),name)

    def test_download_scope(self):
        for x in ("dl.delivery.mp.microsoft.com","download.windowsupdate.com","swcdn.apple.com","xboxlive.cn"):
            self.put("ChinaDomain",x)
        self.put("Gaming","xboxlive.com")
        t=b.resolve()
        self.assertEqual(t[b.hit("assets1.xboxlive.cn",t)],"ChinaDomain")
        self.assertEqual(t[b.hit("assets1.xboxlive.com",t)],"Gaming")
        for name in ("copilot.microsoft.com","login.live.com","appleid.apple.com","apple-relay.apple.com"):
            self.assertIsNone(b.hit(name,t))

class DriftTests(unittest.TestCase):
    def test_broader_parent(self):
        from changes import risks
        self.assertTrue(risks("Reject.suffix", {"ads.example.org"}, {"example.org"}))
        self.assertFalse(risks("Reject.suffix", {"ads.example.org"}, {"ads2.example.org"}))

    def test_address_count(self):
        from changes import risks
        self.assertTrue(risks("ChinaIP.ipv6", {"2400::/48"}, {"2400::/20"}))
