import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import sync


class Recovery(unittest.TestCase):
    def setUp(self):
        # Simulated outages must not emit real Actions annotations.
        self.enterContext(patch("sync.print", create=True))
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for name in ("previous", "cache", "backup"):
            self.enterContext(patch.object(sync, name, root / name))
            (root / name).mkdir()
        self.stamp = "2027-01-01T10:00:00Z"
        self.keys = ["china", "china6"]
        self.item = (sync.sources["china"][:2], self.keys)
        self.error = sync.subprocess.CalledProcessError(128, "git")
        self.lock = {}
        for key in self.keys:
            data = key.encode()
            (sync.backup / key).write_bytes(data)
            self.lock[key] = ["b"*40, "2026-12-31T10:00:00Z", hashlib.sha256(data).hexdigest()]
        (sync.previous / "lock.json").write_text(json.dumps(self.lock))

    def test_git_to_api(self):
        with patch.dict(sync.os.environ, GITHUB_ACTIONS="true"), \
                patch.object(sync.time, "sleep") as sleep, \
                patch.object(sync.subprocess, "check_output", side_effect=self.error), \
                patch.object(sync, "get", return_value=json.dumps({"sha": "a"*40})) as api:
            self.assertEqual(sync.ref(self.item[0])[1], "a"*40)
            self.assertEqual([c.args[0] for c in sleep.call_args_list], [5, 15])
            self.assertIn("/commits/ip-lists", api.call_args.args[0])

    def test_pair_rollback(self):
        with patch.object(sync, "ref", return_value=(self.item[0], "a"*40)), \
                patch.object(sync, "github_file", side_effect=[b"new", self.error]):
            self.assertEqual(sync.sync_group(self.item, self.stamp), self.lock)
            for key in self.keys:
                self.assertEqual((sync.cache / key).read_bytes(), key.encode())

    def test_expired_and_corrupt(self):
        with self.assertRaises(ValueError):
            sync.recover(self.keys, "2027-01-03T10:00:01Z")
        (sync.backup / "china").write_bytes(b"bad")
        with patch.object(sync, "github_file", return_value=b"wrong"), self.assertRaises(ValueError):
            sync.recover(self.keys, self.stamp)

    def test_no_fallback_for_invalid_data(self):
        with patch.object(sync, "ref", side_effect=ValueError), self.assertRaises(ValueError):
            sync.sync_group(self.item, self.stamp)

    def test_external_archive(self):
        key = "official"
        row = ["live", self.stamp, hashlib.sha256(b"old").hexdigest()]
        (sync.previous / "lock.json").write_text(json.dumps({key: row}))
        (sync.previous / sync.archives[key]).write_bytes(b"old")
        with patch.object(sync, "get", side_effect=self.error):
            self.assertEqual(sync.sync_group((key, [key]), self.stamp), {key: row})
        self.assertEqual((sync.cache / key).read_bytes(), b"old")
