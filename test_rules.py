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

    def test_mobile_ads_need_two_exact_lists_and_review(self):
        host = "ads-splash-i1.xhscdn.com"
        mixed = {host, "xhscdn.com", "ad.qq.com", "login.xhscdn.com", "ads-splash-i99.xhscdn.com"}
        self.assertEqual(b.mobile_ads(set(), set(), mixed, mixed), {host})
        self.assertEqual(b.mobile_ads(mixed, mixed, set(), set()), {host})
        self.assertFalse(b.mobile_ads(mixed, {"xhscdn.com"}, set(), set()))
        self.assertFalse(b.mobile_ads(set(), set(), set(), set()))

    def test_mobile_ads_protection_has_priority(self):
        host = "adservice.kugou.com"
        self.put("Reject", host)
        with patch.object(b, "safe_hosts", {"kugou.com"}):
            with self.assertRaisesRegex(ValueError, "unsafe reject"):
                b.final_block_check()

    def test_extra_sources_and_signals(self):
        awa = {"ad.example.org", "shared.example.org"}
        lite = {"serve.publisher.test", "adimage.rail.test", "unknown.rail.test"}
        anti = {"serve.publisher.test", "smetrics.example.org", "tracking-only.test"}
        light = {"smetrics.example.org", "adimage.rail.test", "unknown.rail.test"}
        self.assertEqual(b.extra_ads(awa, lite, anti, light, {"org", "test"}, set()),
                         {"ad.example.org", "serve.publisher.test",
                          "adimage.rail.test", "smetrics.example.org"})

    def test_extra_rejects_broad_and_mixed_even_if_unanimous(self):
        hosts = {"ads.com", "ads.com.cn", "ads.example.org", "static.news.test",
                 "ads.login.news.test", "sdkconfig.video.qq.com", "wxa.wxs.qq.com",
                 "feed-image.baidu.com", "hybrid.miniapp.taobao.com",
                 "img2.360buyimg.com", "client-api.ele.me", "search.ixigua.com",
                 "sdkinit.taobao.com", "nonad.jd.com", "launcher.smart-tv.cn",
                 "userimg.qunar.com", "bid.pay.publisher.test", "sensitive.qq.com"}
        self.assertFalse(b.extra_ads(hosts, hosts, hosts, hosts, {"com.cn"},
                                     {"narrow.ads.example.org"}))

    def test_extra_does_not_relax_reviewed_evidence(self):
        hosts = set(b.reviewed_ads) | b.mobile_ad_hosts | b.verified_sdk | b.pcdn
        self.assertFalse(b.extra_ads(hosts, hosts, hosts, hosts, {"cn"}, set()))

    def test_extra_respects_protected_children(self):
        hosts = {"b.tenant.test", "cdn.b.tenant.test", "ad.sub.tenant.test"}
        with patch.multiple(b, safe_hosts={"sub.tenant.test", "shop.b.tenant.test"},
                           safe_parents={"b.tenant.test", "tenant.test"}):
            self.assertFalse(b.extra_ads(hosts, hosts, hosts, hosts, set(), set()))

    def test_final_reject_risk_filter(self):
        for label in ("ads-config", "ads.pay", "ad.otp", "ad.checkout", "ad.payment",
                      "ad.account", "ad.sdkinit", "ads.login", "ads-sdkconfig"):
            host = label + ".probe.example"
            b.rules["Reject", "suffix"] = {host}
            self.assertTrue(b.protected_block(host), host)
            with self.assertRaises(ValueError):
                b.final_block_check()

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
        self.assertTrue(b.protected_block("ad.qq.com"))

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

    def test_pure_deletion(self):
        from changes import risks
        small = {"31.13.64.0/18"}
        self.assertTrue(risks("Meta.ipv4", small | {"57.144.0.0/14"}, small))

    def test_equal_volume_swap_and_split(self):
        from changes import risks
        old = {"2a03:2880::/32"}
        self.assertTrue(risks("Meta.ipv6", old, {"2400:3200::/32"}))
        self.assertFalse(risks("Meta.ipv6", old, {"2a03:2880::/33","2a03:2880:8000::/33"}))

    def test_shadowed_api(self):
        with patch.object(b, "audit", {"hold risk api.shop.test"}), patch.object(
            b, "rules", {("Reject", "suffix"): {"shop.test"}}):
            with self.assertRaises(ValueError):
                b.audit_blocks()

    def test_voice_input(self):
        rows = [{"ipv4Prefix":f"20.0.{x//256}.{x%256}/32"} for x in range(859)]
        def parse(items):
            return b.voice_hosts(dict(creationTime="2026-12-11T18:32:40Z",prefixes=items))
        self.assertEqual(len(parse(rows)), 859)
        for bad in [rows[:100], rows+rows[:1], rows+[{"ipv4Prefix":"10.0.0.1/32"}],
                    rows+[{"ipv4Prefix":"20.1.0.0/16"}], rows+[{"ipv6Prefix":"2606:4700::/32"}]]:
            with self.assertRaises(ValueError):
                parse(bad)


class ReleaseSafety(unittest.TestCase):
    def test_ai_backend_loss(self):
        owners = dict.fromkeys(b.ai_backends.values(), "AI")
        b.check_ai_backends(owners)
        for host, suffix in b.ai_backends.items():
            without = owners.copy()
            del without[suffix]
            for broken in (without, {**owners, suffix: "ChinaDomain"}):
                with self.subTest(host=host), self.assertRaisesRegex(ValueError, "AI backend"):
                    b.check_ai_backends(broken)

    def test_shared_livekit_is_not_a_signal_host(self):
        owners = dict.fromkeys(b.ai_backends.values(), "AI")
        del owners["chatgpt.livekit.cloud"]
        owners["livekit.cloud"] = "AI"
        with self.assertRaises(ValueError):
            b.check_ai_backends(owners)

    def setUp(self):
        import tempfile
        from pathlib import Path
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.prior = Path(tmp.name)
        self.rows = [{"ipv4Prefix": f"20.0.{x//256}.{x%256}/32"} for x in range(859)]
        self.before = "2026-12-11T18:32:40.905095+00:00"
        self.later = "2026-12-12T00:00:00Z"
        self.snapshot = self.prior / "voice-source.json"
        self.snapshot.write_text(b.json.dumps(dict(creationTime=self.before, prefixes=self.rows)))

    def validate(self, stamp, rows):
        return b.validate_voice(dict(creationTime=stamp, prefixes=rows), self.later, self.prior)

    def test_voice_dates(self):
        for stamp in ["not-a-date", "2026-12-12T00:00:00", "2026-12-01T00:00:00Z",
                      "2027-01-01T00:00:00Z", None]:
            with self.subTest(stamp=stamp), self.assertRaises(ValueError):
                self.validate(stamp, self.rows)

    def test_voice_unchanged_timestamp(self):
        self.assertEqual(len(self.validate(self.before, self.rows[::-1])), 859)
        with self.assertRaisesRegex(ValueError, "without a new timestamp"):
            self.validate(self.before, self.rows[1:])

    def test_voice_loss_and_replacement(self):
        self.assertEqual(len(self.validate(self.later, self.rows[42:])), 817)
        replacement = [{"ipv4Prefix": f"20.1.0.{x}/32"} for x in range(100)]
        for rows in (self.rows[43:], self.rows[100:], self.rows[100:] + replacement):
            with self.assertRaisesRegex(ValueError, "voice loss"):
                self.validate(self.later, rows)

    def test_missing_voice_baseline(self):
        self.snapshot.unlink()
        self.assertEqual(len(self.validate(self.later, self.rows)), 859)
        (self.prior / "counts.json").write_text('{"AI.ipv4":853}')
        with self.assertRaisesRegex(ValueError, "missing prior"):
            self.validate(self.later, self.rows)

    def test_subscription_only_change(self):
        from delivery import difference
        row = b"# 2026-12-26T00:00:00Z | source | 1\nname = AI\nicon-light = A\n2, ai.dev\n"
        later = row.replace(b"00:00:00", b"01:02:03")
        self.assertEqual(b.subscription_digest(row), b.subscription_digest(later))
        self.assertIsNone(difference("Fastly", "AI.arrs", later, row))
        self.assertTrue(difference("Raw", "AI.arrs", later, row))
        for key in [b"source", b"name", b"icon-light", b"ai.dev"]:
            change = later.replace(key, b"x")
            self.assertNotEqual(b.subscription_digest(row), b.subscription_digest(change))
            self.assertTrue(difference("jsDelivr", "AI.arrs", change, row))

    def test_offline_guards_generated_from_same_data(self):
        items = {("AI","suffix"): {"chatgpt.com"}, ("Meta","suffix"): {"muse.ai"},
                 ("Meta","ipv4"): {"31.13.64.0/18"}, ("Meta","ipv6"): {"2a03:2880::/32"},
                 ("AI","ipv4"): {"20.0.0.1/32"}}
        with patch.object(b, "rules", items):
            g = b.residential_guards()
            self.assertEqual(g["Guard-hosts"]["payload"], ["+.chatgpt.com", "+.muse.ai"])
            self.assertEqual(g["Guard-voice"]["payload"], ["20.0.0.1/32"])
            self.assertEqual(set(g["Guard-meta"]["payload"]), {"31.13.64.0/18", "2a03:2880::/32"})
            self.assertTrue(all(x["type"] == "inline" for x in g.values()))


class SourceFallback(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("builtins.print"))

    def test_ipv6_regrouping(self):
        old = {f"240e:{i:x}::/32" for i in range(2, 20, 2)} | {"240e::/32"}
        old.add("240e:1::/33")
        new = (old - {"240e::/32", "240e:1::/33"}) | {"240e::/31"}
        # One /33 would be material without a larger, unchanged block.
        key = "ChinaIP.ipv6"
        self.assertFalse(b.ipv6_repack(key, old, new))
        old.add("2408::/24")
        new.add("2408::/24")
        self.assertTrue(b.ipv6_repack(key, old, new))
        self.assertTrue(b.ipv6_repack(key, new, old))
        self.assertFalse(b.ipv6_repack(key, set(), new))
        self.assertFalse(b.ipv6_repack(key, old, new | {"2409::/64"}))
        self.assertFalse(b.ipv6_repack(key, old | {"2409::/64"}, new))
        self.assertFalse(b.ipv6_repack("Meta.ipv6", old, new))
        self.assertFalse(b.ipv6_repack("Reject.suffix", old, new))

    def test_same_commit_and_path(self):
        import sync
        sha = "a" * 40
        fault = sync.subprocess.CalledProcessError(22, "curl")
        with patch.object(sync, "get", side_effect=[fault, b"checked"]) as get:
            self.assertEqual(sync.github_file("owner/repo", sha, "data/list.txt"), b"checked")
            self.assertEqual(get.call_count, 2)
            get.assert_called_with("https://api.github.com/repos/owner/repo/contents/data/list.txt?ref="+sha,
                                   raw_api=True)
        with self.assertRaises(ValueError):
            sync.github_file("owner/repo", "main", "data/list.txt")

    def test_stop_when_both_unavailable(self):
        import sync
        fault = sync.subprocess.CalledProcessError(22, "curl")
        with patch.object(sync, "get", side_effect=fault) as get:
            with self.assertRaises(sync.subprocess.CalledProcessError):
                sync.github_file("owner/repo", "b"*40, "list.txt")
            self.assertEqual(get.call_count, 2)


class Availability(unittest.TestCase):
    def setUp(self):
        domains = "AI-domain Meta-domain Telegram-domain Streaming-domain Gaming-domain Guard-hosts Protect-domain Reject-domain ChinaDomain-domain"
        ips = "AI-ipcidr Meta-ipcidr Telegram-ipcidr Guard-meta Guard-voice ChinaIP-ipcidr"
        self.providers = {k: {"behavior": behavior} for behavior, names in
                          (("domain", domains), ("ipcidr", ips)) for k in names.split()}
        self.routes = b.routing_rules(self.providers)

    def test_guard_uses_selected_ai_group(self):
        for live, guard in [("Meta-domain", "Guard-hosts"), ("Meta-ipcidr", "Guard-meta"),
                            ("AI-ipcidr", "Guard-voice")]:
            indices = [next(i for i, rule in enumerate(self.routes)
                            if key in rule and "🤖 AI" in rule) for key in (live, guard)]
            self.assertLess(*indices)
            rule = self.routes[indices[1]]
            if guard == "Guard-voice":
                self.assertIn("(NETWORK,UDP),(DST-PORT,3478)", rule)
            self.assertEqual("no-resolve" in rule, guard != "Guard-hosts")

    def test_fallback_stops_before_direct(self):
        for key in self.providers:
            if key.startswith(("Reject", "Protect", "China")):
                continue
            stop = "ChinaIP-ipcidr" if self.providers[key]["behavior"] == "ipcidr" else "ChinaDomain-domain"
            first_direct = self.routes.index(next(r for r in self.routes if stop in r))
            hits = [r for r in self.routes[:first_direct] if "RULE-SET," + key in r]
            self.assertEqual(len(hits), 3, key)
            self.assertIn("(NETWORK,UDP)", hits[1])
            self.assertTrue(hits[1].endswith(",🚀 默认"))
            self.assertEqual(hits[2], hits[1].replace(",🚀 默认", ",REJECT"))
        self.assertEqual(self.routes[-2:], ["MATCH,🚀 默认", "MATCH,REJECT"])

    def test_unused_provider_blocks_release(self):
        self.providers["Forgotten-domain"] = {"behavior": "domain"}
        with self.assertRaisesRegex(ValueError, "unrouted provider"):
            b.routing_rules(self.providers)
