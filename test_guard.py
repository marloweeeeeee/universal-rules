from datetime import date
from ipaddress import ip_network
import json
import unittest
from unittest.mock import patch

import guard


class Coverage(unittest.TestCase):
    def setUp(self):
        self.base = {"snapshot": "a" * 40, "confirmed": "2026-12-26"}
        self.empty = {k: set() for k in guard.LABELS}

    def test_parent_coverage_and_boundaries(self):
        self.assertEqual(guard.uncovered({"x.muse.ai", "notmuse.ai"}, {"muse.ai"}), ["notmuse.ai"])
        self.assertEqual(guard.uncovered({"muse.ai"}, {"x.muse.ai"}), ["muse.ai"])

    def test_address_equivalence_and_partial_changes(self):
        for cidr in ("1.1.1.0/24", "2a03:2880::/32"):
            net = ip_network(cidr)
            a, b = net.subnets()
            self.assertEqual(guard.remaining({a, b}, {net}), [])
            self.assertEqual(guard.remaining({net}, {a, b}), [])
            self.assertEqual(guard.remaining({net}, {a}), [str(b)])
            self.assertEqual(guard.remaining({b}, {net}), [])

    def test_equal_size_exchange(self):
        a, b = ip_network("1.1.1.0/31").subnets()
        diff = guard.compare(dict(self.empty, voice4={a}), dict(self.empty, voice4={b}))
        self.assertEqual(diff["voice4"], {"added": [str(b)], "retired": [str(a)]})

    def test_cumulative_not_last_build_and_no_repeat(self):
        def sample(*hosts):
            return guard.compare(self.empty, dict(self.empty, hosts=set(hosts)))
        first = guard.status(self.base, "one", sample("one.test"), {}, date(2026, 12, 26))
        again = guard.status(self.base, "two", sample("one.test"), first, date(2026, 12, 27))
        self.assertEqual(first["domain_notice"], again["domain_notice"])
        later = guard.status(self.base, "three", sample("one.test", "two.test"), again,
                             date(2026, 12, 28))
        self.assertEqual(later["changes"]["hosts"]["added"], ["one.test", "two.test"])
        self.assertNotEqual(first["domain_notice"], later["domain_notice"])
        fixed = guard.status(self.base, "four", sample(), later, date(2026, 12, 29))
        self.assertNotIn("domain_notice", fixed)

    def test_ip_review_after_three_months_not_daily(self):
        diff = guard.compare(self.empty, dict(self.empty, meta6={ip_network("2a03:2880::/32")}))
        before = guard.status(self.base, "one", diff, {}, date(2027, 3, 25))
        self.assertNotIn("ip_notice", before)
        self.assertNotIn("domain_notice", before)
        self.assertEqual(before["next_review"], "2027-03-26")
        due = guard.status(self.base, "two", diff, before, date(2027, 3, 27))
        self.assertEqual(due["ip_notice"]["date"], "2027-03-27")
        repeated = guard.status(self.base, "three", diff, due, date(2027, 4, 25))
        self.assertEqual(repeated["ip_notice"], due["ip_notice"])
        following = guard.status(self.base, "four", diff, repeated, date(2027, 6, 26))
        self.assertNotEqual(following["ip_notice"], due["ip_notice"])
        registered = dict(self.base, snapshot="b"*40, confirmed="2027-06-27")
        reset = guard.status(registered, "five", diff, following, date(2027, 6, 27))
        self.assertNotIn("ip_notice", reset)
        self.assertEqual(reset["next_review"], "2027-09-27")

    def test_no_difference_no_notice(self):
        report = guard.status(self.base, "one", guard.compare(self.empty, self.empty),
                              {}, date(2027, 3, 26))
        self.assertNotIn("ip_notice", report)
        self.assertNotIn("domain_notice", report)
        self.assertEqual(guard.review_date(date(2027, 11, 30), 1), date(2028, 2, 29))

    def test_snapshot_consistency(self):
        with self.assertRaises(ValueError):
            guard.read_snapshot("live")
        def config(host):
            def inline(behavior, *payload):
                return {"type": "inline", "behavior": behavior, "payload": payload}
            return json.dumps({"rule-providers": {
                "Guard-hosts": inline("domain", "+." + host),
                "Guard-voice": inline("ipcidr", "1.1.1.1/32"),
                "Guard-meta": inline("ipcidr", "31.13.64.0/18", "2a03:2880::/32")}})
        with patch.object(guard, "git", side_effect=[config("one.test"), config("two.test")]):
            with self.assertRaisesRegex(ValueError, "differ"):
                guard.read_snapshot("a"*40)

    def test_only_new_uncovered_names(self):
        lines = ["unsupported AI full:chat.test", "unsupported Meta full:a.meta.test",
                 "review Meta candidate.test", "review Streaming media.test",
                 "unsupported AI regexp:.*", "review AI malformed/name"]
        self.assertEqual(guard.review_targets(lines, {"meta.test"}), ["candidate.test", "chat.test"])
        today = date(2026, 12, 26)
        diff = guard.pending({}, {"chat.test"}, {"chat.test", "new.test"}, today)
        self.assertEqual(diff, {"new.test": today.isoformat()})
        prior = {"pending": diff}
        self.assertEqual(guard.pending(prior, {"new.test"}, {"new.test"}, today), diff)
        self.assertFalse(guard.pending(prior, {"new.test"}, set(), today))
        self.assertFalse(guard.pending(prior, {"new.test"}, {"new.test"}, date(2027, 1, 2)))

    def test_health_retries_and_stale_mirrors(self):
        from datetime import datetime, timedelta
        now = datetime.fromisoformat("2026-12-26T10:30:00+08:00")
        env = dict(GITHUB_RUN_ID="1", BUILD_RESULT="success", PUBLISH_RESULT="success",
                   DELIVERY_RESULT="success", MIRRORS='["Fastly/AI"]')
        one = guard.health({}, env, now)
        self.assertFalse(one["persistent"])
        two = guard.health({"health": one}, env, now + timedelta(hours=21))
        self.assertEqual(two["persistent"], ["Fastly/AI"])
        failed = dict(env, BUILD_RESULT="failure", PUBLISH_RESULT="skipped", DELIVERY_RESULT="skipped", MIRRORS="")
        three = guard.health({"health": two}, failed, now + timedelta(days=1))
        self.assertIn("failed_since", three)
        self.assertEqual(three["mirror_since"], one["mirror_since"])
        ok = guard.health({"health": three}, dict(env, MIRRORS="[]"), now + timedelta(days=2))
        self.assertFalse(ok["mirror_since"])
        self.assertNotIn("failed_since", ok)
