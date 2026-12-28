"""Generate sing-box subscriptions from the same validated text as the other clients."""
import ipaddress
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from build import check, groups, out

CORE = os.environ.get("SING_BOX", ".cache/sing-box")
VERSION = 2
TYPES = ("exact", "suffix", "keyword", "ipv4", "ipv6")


def make_rules(group, entries):
    rules = []
    if entries.get("exact"):
        rules.append({"domain": entries["exact"]})
    for key in ("suffix", "keyword"):
        if entries[key]:
            rules.append({"domain_" + key: entries[key]})
    networks = entries["ipv4"] + entries["ipv6"]
    if networks:
        rule = {"ip_cidr": networks}
        if group == "AI":
            rule.update(network=["udp"], port=[3478])
        rules.append(rule)
    check(rules, f"empty sing-box {group}")
    return {"version": VERSION, "rules": rules}


def normalize(document):
    # sing-box may serialize singleton lists as scalars and merge adjacent CIDRs.
    check(set(document) == {"version", "rules"} and document["version"] == VERSION, "version")
    result = []
    for rule in document["rules"]:
        row = {}
        for key, value in rule.items():
            values = value if isinstance(value, list) else [value]
            if key == "ip_cidr":
                nets = [ipaddress.ip_network(v) for v in values]
                values = [str(p) for family in (4, 6) for p in ipaddress.collapse_addresses(
                    n for n in nets if n.version == family)]
            row[key] = sorted(values)
        result.append(row)
    return result


def run(*args):
    result = subprocess.run([CORE, "rule-set", *args], stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, timeout=45)
    check(result.returncode == 0, (args, result.stdout[:500]))
    return result.stdout


def probes(group, entries):
    for host in entries["exact"]:
        yield host, True
        yield "probe." + host, False
    if entries["suffix"]:
        yield entries["suffix"][0], True
        yield "test." + entries["suffix"][0], True
    for family in ("ipv4", "ipv6"):
        if entries[family]:
            ip = ipaddress.ip_network(entries[family][0]).network_address
            # The CLI supplies no network or port, so a bare IP must not match AI.
            yield str(ip), group != "AI"
    for host in {
        "AI": ["chatgpt.com", "claude.ai"],
        "Meta": ["muse.ai", "production.museai.com", "hatch.ecto1.ai",
                 "meta-agents-apps.workers.dev", "meta.ai"],
        "ChinaDomain": ["weixin.qq.com", "jd.com"],
        "Protect": ["api.github.com"],
    }.get(group, []):
        yield host, True
    if group in ("AI", "ChinaDomain", "Reject"):
        yield "api.github.com", False
    if group in ("ChinaDomain", "Reject"):
        for host in ("google.com", "youtube.com", "chatgpt.com", "production.museai.com"):
            yield host, False
    if group == "Meta":
        yield "notmuse.ai", False


def main():
    target = out / "sing-box"
    target.mkdir(exist_ok=True)
    counts = json.loads((out / "counts.json").read_text())
    check(set(counts) <= {f"{g}.{k}" for g in groups for k in TYPES}, "unknown input")
    with TemporaryDirectory() as tmp:
        for group in groups:
            entries = {}
            for key in TYPES:
                name = f"{group}.{key}"
                path = out / "text" / name
                rows = path.read_text().splitlines() if path.exists() else []
                check(len(rows) == len(set(rows)) == counts.get(name, 0), name)
                entries[key] = rows
            expected = make_rules(group, entries)
            source, binary = (target / f"{group}.{ext}" for ext in ("json", "srs"))
            source.write_text(json.dumps(expected, indent=2) + "\n")
            check(json.loads(source.read_text()) == expected, group)
            run("compile", "-o", binary, source)
            check(binary.read_bytes()[:4] == b"SRS" + bytes([VERSION]), group)
            back = Path(tmp) / source.name
            run("decompile", "-o", back, binary)
            check(normalize(json.loads(back.read_text())) == normalize(expected),
                  f"{group} round trip changed rules")
            for path in (source, binary):
                check(0 < path.stat().st_size < 6 * 1024 * 1024, path)
                fmt = "binary" if path == binary else "source"
                for host, want in probes(group, entries):
                    output = run("match", "--format", fmt, path, host)
                    check(("match rules.[" in output) == want, (path, host, output[:120]))
            print(group, "verified JSON + SRS", source.stat().st_size, binary.stat().st_size)


if __name__ == "__main__":
    main()
