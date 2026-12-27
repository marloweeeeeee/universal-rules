"""Probe the actual unmodified subscription URLs and recheck stale mirrors."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from http.client import HTTPException
from pathlib import Path
from urllib.request import urlopen
import json
import os
import time

from build import groups, subscription_digest

repo = "marloweeeeeee/universal-rules"
bases = {
    "Raw": f"https://raw.githubusercontent.com/{repo}/live/",
    "jsDelivr": f"https://cdn.jsdelivr.net/gh/{repo}@live/",
    "Fastly": f"https://fastly.jsdelivr.net/gh/{repo}@live/",
}


def difference(name, path, actual, expected):
    if actual == expected:
        return None
    if path.endswith(".arrs"):
        if name != "Raw" and subscription_digest(actual) == subscription_digest(expected):
            return None  # Mirror timestamp only. Names, icons and individual entries match.
        return f"subscription differs ({len(actual.splitlines())} vs {len(expected.splitlines())} lines)"
    return "different digest " + sha256(actual).hexdigest()[:12]


def check_url(job):
    name, path, expected = job
    try:
        with urlopen(bases[name] + path, timeout=10) as response:
            return difference(name, path, response.read(6 * 1024 * 1024), expected)
    except (OSError, HTTPException) as exc:
        return str(exc)[:120]


def refresh(path):
    url = f"https://purge.jsdelivr.net/gh/{repo}@live/{path}"
    try:
        with urlopen(url, timeout=10) as response:
            state = json.loads(response.read(65536))
        print("Purge requested", path, state.get("status") if isinstance(state, dict) else "unknown")
    except (OSError, HTTPException, ValueError) as exc:
        print("Purge unavailable", path, str(exc)[:120])
    # A purge receipt does not guarantee convergence at the client's edge.


def main():
    root = Path("published")
    files = {p.relative_to(root).as_posix(): p.read_bytes()
             for pattern in ("anywhere/*.arrs", "mihomo/*.mrs", "mihomo/*.yaml", "remote-*.yaml",
                             "sing-box/*.srs", "sing-box/*.json")
             for p in root.glob(pattern)}
    if len(list((root / "anywhere").glob("*.arrs"))) != 9 or not (root / "anywhere/ChinaDomain-Full.arrs").is_file() or "mihomo/AI-ipcidr.mrs" not in files:
        raise ValueError("incomplete checkout")
    for group in groups:
        for ext in ("srs", "json"):
            if not files.get(f"sing-box/{group}.{ext}"):
                raise ValueError(f"missing sing-box {group}.{ext}")
    jobs = [(name, path, data) for name in bases for path, data in sorted(files.items())]
    jobs.append(("Raw", "bootstrap-mrs.zip", (root / "bootstrap-mrs.zip").read_bytes()))
    with ThreadPoolExecutor(8) as pool:
        pending = jobs
        for attempt, delay in enumerate((0, 15, 45)):
            time.sleep(delay)
            failed = {(j[0], j[1]): error for j, error in zip(pending, pool.map(check_url, pending)) if error}
            if not failed:
                break
            if attempt == 0:
                stale = {path for name, path in failed if name != "Raw"}
                list(pool.map(refresh, sorted(stale)))
            pending = [j for j in pending if (j[0], j[1]) in failed]
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as report:
        print("### Subscription checks\n\nRaw exact. Mirrors ignore only arrs generation time.\n", file=report)
        for name in bases:
            total = sum(k == name for k, _, _ in jobs)
            missed = [path for k, path in failed if k == name]
            print(f"- {name} {total-len(missed)}/{total}", *missed, file=report)
        if failed and all(k != "Raw" for k, _ in failed):
            print("\nMirrors stale or unavailable. Prefer the verified Raw files.", file=report)
    if "GITHUB_OUTPUT" in os.environ:
        mirrors = sorted(f"{name}/{path}" for name, path in failed if name != "Raw")
        with open(os.environ["GITHUB_OUTPUT"], "a") as output:
            print("mirrors=" + json.dumps(mirrors), file=output)
    for (name, path), error in failed.items():
        print(f"::warning::{name} {path} {error}")
    if any(k == "Raw" for k, _ in failed):
        raise SystemExit("Published commit retained. Primary delivery could not be verified.")


if __name__ == "__main__":
    main()
