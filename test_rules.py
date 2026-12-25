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
