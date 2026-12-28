from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import build
from changes import scope_migration
from singbox import make_rules


class Exact(unittest.TestCase):
    def setUp(self):
        mock = patch.multiple(build, rules=defaultdict(set), audit=set(), removed=[],
                              full_hosts=set())
        mock.start()
        self.addCleanup(mock.stop)
        self.host = "youtubei.googleapis.com"
        build.rules["Streaming", "exact"].add(self.host)

    def test_non_widening_and_audit(self):
        build.full_hosts.update([("Streaming", self.host), ("Streaming", "x." + self.host),
                                 ("AI", "unreviewed.example.com"), ("Meta", "a.example.org"),
                                 ("Gaming", "a.example.org")])
        build.rules["Meta", "suffix"].add("example.org")
        taken = build.resolve()
        self.assertEqual({row.split()[1] for row in build.exact_audit(taken)},
                         {"exact", "arrs-only", "covered", "other", "review"})
        self.assertNotIn("unreviewed.example.com", taken)
        rules = make_rules("Streaming", dict(suffix=["youtube.com"], exact=[self.host],
                                              ipv4=[], ipv6=[], keyword=[]))
        self.assertEqual(rules["rules"], [{"domain": [self.host]}, {"domain_suffix": ["youtube.com"]}])

    def test_upstream_reverts_to_suffix(self):
        build.rules["Streaming", "suffix"].add(self.host)
        self.assertEqual(build.resolve()[self.host], "Streaming")
        self.assertNotIn(self.host, build.rules["Streaming", "suffix"])
        self.assertIn(self.host, build.rules["Streaming", "exact"])

    def test_conflicts_and_tombstones(self):
        for host in (self.host, "foo." + self.host):
            with patch.dict(build.rules, {("AI", "suffix"): {host}}):
                with self.assertRaises(ValueError):
                    build.resolve()
        for kind in ("suffix", "exact"):
            with patch.object(build, "removed", [("Streaming", kind, self.host)]):
                with self.assertRaises(ValueError):
                    build.resolve()

    def test_first_narrowing_is_not_a_turnover_exemption(self):
        with TemporaryDirectory() as tmp:
            old, new = Path(tmp) / "old", Path(tmp) / "new"
            old.mkdir()
            new.mkdir()
            for d, host in ((old, self.host), (new, "youtube.com")):
                (d / "Streaming.suffix").write_text(host + "\n")
            name = "Streaming.exact"
            self.assertTrue(scope_migration(name, {}, {self.host}, old, new))
            self.assertFalse(scope_migration(name, {}, {"new.example.com"}, old, new))
            self.assertFalse(scope_migration(name, {name: 1}, {self.host}, old, new))
