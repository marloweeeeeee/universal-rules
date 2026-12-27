"""Round-trip both text encodings independently; verify MRS in the core."""

from pathlib import Path
import json
from build import check, groups, out, hit, check_ai_backends, subscription_digest
from ipaddress import ip_network

import base64
import hashlib
from zipfile import ZipFile
def check_icons(rows, group):
    check(rows[1]=="name = "+group,group)
    for i,theme in enumerate(("light","dark"),2):
        prefix="icon-"+theme+" = "
        check(rows[i].startswith(prefix),group)
        png=base64.b64decode(rows[i][len(prefix):],validate=True)
        check(png.startswith(bytes.fromhex("89504e470d0a1a0a")) and png[16:24]==bytes.fromhex("0000007800000078") and len(png)<256*1024,group)
    return rows[:2]+rows[4:]

owners = {}
prefixes = []
for group in groups:
    expected = set()
    for f in (out / "text").glob(group + ".*"):
        kind = f.suffix[1:]
        for item in f.read_text().splitlines():
            expected.add((kind, item))
            if kind == "suffix":
                check(item not in owners, item)
                owners[item] = group
            elif kind.startswith("ipv"):
                net = ip_network(item)
                prefixes.append(
                    (net.version, int(net.network_address), int(net.broadcast_address))
                )
    rows = (out / f"anywhere/{group}.arrs").read_text().splitlines()
    rows=check_icons(rows,group)
    if group == "ChinaDomain":
        second = (out / "anywhere/ChinaDomain-2.arrs").read_text().splitlines()
        second=check_icons(second,"ChinaDomain-2")
        check(
            second[1] == "name = ChinaDomain-2"
            and max(len(rows), len(second)) <= 100002,
            group,
        )
        rows += second[2:]
        full = (out / "anywhere/ChinaDomain-Full.arrs").read_text().splitlines()
        full = check_icons(full, "ChinaDomain-Full")
        check(full[2:] == sorted(rows[2:]) and len(set(full[2:])) == len(full)-2,
              "combined subscription must equal both shards without duplicates")
    arr = [
        (("ipv4", "ipv6", "suffix", "keyword")[int(c)], x)
        for c, x in (r.split(", ", 1) for r in rows[2:])
    ]
    yaml = []
    for f in (out / "mihomo").glob(group + "-*.yaml"):
        for line in f.read_text().splitlines()[1:]:
            x = json.loads(line.removeprefix("  - "))
            if x.startswith("+."):
                yaml.append(("suffix", x[2:]))
            elif x.startswith("DOMAIN-KEYWORD,"):
                yaml.append(("keyword", x.split(",")[1]))
            else:
                yaml.append(("ipv" + str(ip_network(x).version), x))
    check(
        set(yaml) == set(arr) == expected and len(yaml) == len(arr) == len(expected),
        group,
    )
for x, g in owners.items():
    ancestor = hit(x.split(".", 1)[1], owners)
    if ancestor:
        check((g, owners[ancestor]) == ("Reject", "ChinaDomain"), (x, ancestor))
prefixes.sort()
for a, b in zip(prefixes, prefixes[1:]):
    check(a[0] != b[0] or a[2] < b[1], (a, b))
print("Verified", len(owners), "suffixes,", len(prefixes), "networks")
check_ai_backends(owners)

# Verify the offline guards independently of the generator and normal HTTP matches.
guard_sets = {
    "Guard-hosts": {"+." + x for x, g in owners.items() if g in {"AI", "Meta"}},
    "Guard-voice": set((out / "text/AI.ipv4").read_text().splitlines()),
    "Guard-meta": {v for f in (out / "text").glob("Meta.ipv*") for v in f.read_text().splitlines()},
}
for name in ("example-mrs", "example-yaml", "remote-mrs", "remote-yaml"):
    entries = json.loads((out / (name + ".yaml")).read_text())["rule-providers"]
    for key, expected in guard_sets.items():
        check(entries[key] == dict(type="inline", payload=sorted(expected),
              behavior="domain" if key == "Guard-hosts" else "ipcidr"), (name, key))

import subprocess, os, tempfile

with tempfile.TemporaryDirectory() as d:
    for binary in (out / "mihomo").glob("*.mrs"):
        kind = binary.stem.split("-")[-1]
        result = Path(d) / "restored"
        subprocess.run(
            [
                os.getenv("MIHOMO", "mihomo"),
                "convert-ruleset",
                kind,
                "mrs",
                str(binary),
                str(result),
            ],
            check=True,
        )
        raw = {
            json.loads(line[4:])
            for line in binary.with_suffix(".yaml").read_text().splitlines()[1:]
        }
        restored = set(result.read_text().splitlines())
        check(raw == restored, (binary, list(raw ^ restored)[:3]))

# Check the compiled output after the format equivalence checks.
from build import safe_hosts

for name in safe_hosts:
    for test in (name, "probe." + name):
        check(owners.get(hit(test, owners)) != "Reject", test)

# Verify membership, including any /31 or wider collapsed output, independently.
from ipaddress import ip_address
official = {ip_address(row["ipv4Prefix"].split("/")[0])
            for row in json.loads((out / "voice-source.json").read_text())["prefixes"]}
voice = [ip_network(row) for row in (out / "text/AI.ipv4").read_text().splitlines()]
check(sum(n.num_addresses for n in voice) == len(official), "voice size")
check(all(any(x in net for net in voice) for x in official), "voice membership")
check(len(list((out / "anywhere").glob("*.arrs"))) == 11, "subscription count")
check((out / "anywhere.sha256").read_text().splitlines() == [
    subscription_digest(f.read_bytes()) + "  anywhere/" + f.name
    for f in sorted((out / "anywhere").glob("*.arrs"))
], "subscription manifest")

with ZipFile(out / "bootstrap-mrs.zip") as z:
    cfg = json.loads(z.read("remote-mrs.yaml"))
    required = {info["path"][2:] for info in cfg["rule-providers"].values()
                if info["type"] == "http"}
    check(required == {f.relative_to(out).as_posix() for f in (out / "mihomo").glob("*.mrs")},
          "incomplete bootstrap providers")
    required.update({"remote-mrs.yaml", "example-mrs.yaml", "counts.json", "NOTICE.md"})
    required.update(f.relative_to(out).as_posix() for f in (out / "licenses").glob("*"))
    check(sorted(z.namelist()) == sorted(required | {"SHA256SUMS"}), "bootstrap file list")
    sums = []
    for name in sorted(required):
        data = z.read(name)
        check(data == (out / name).read_bytes(), "stale bootstrap " + name)
        sums.append(hashlib.sha256(data).hexdigest() + "  " + name)
    check(sorted(z.read("SHA256SUMS").decode().splitlines()) == sorted(sums), "bootstrap hashes")
