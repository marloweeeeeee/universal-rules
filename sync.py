import os, datetime, hashlib, json, re, subprocess, sys, concurrent.futures, time
from pathlib import Path
from build import validate_voice

external = {
    "official": "https://core.telegram.org/resources/cidr.txt",
    "voice": "https://openai.com/chatgpt-voice.json",
}
sources = {
    "light": ("hagezi/dns-blocklists", "main", "adblock/light.txt"),
    "accelerated": (
        "felixonmars/dnsmasq-china-list",
        "master",
        "accelerated-domains.china.conf",
    ),
    "lite": ("217heidai/adblockfilters", "dist", "adblockdomainlite.txt"),
    "awa": ("TG-Twilight/AWAvenue-Ads-Rule", "main", "AWAvenue-Ads-Rule.txt"),
    "anti": ("privacy-protection-tools/anti-AD", "master", "anti-ad-domains.txt"),
    "psl": ("publicsuffix/list", "main", "public_suffix_list.dat"),
    "dlc": ("v2fly/domain-list-community", "master", ""),
    "facebook": ("Loyalsoldier/geoip", "release", "text/facebook.txt"),
    "telegram": ("Loyalsoldier/geoip", "release", "text/telegram.txt"),
    "china": ("gaoyifan/china-operator-ip", "ip-lists", "china.txt"),
    "china6": ("gaoyifan/china-operator-ip", "ip-lists", "china6.txt"),
}


def get(url, *, revalidate=False, raw_api=False):
    return subprocess.check_output(
        [
            "curl",
            "--retry",
            "3",
            "--retry-all-errors",
            "--max-time",
            "90",
            "--max-filesize",
            "12000000",
            "-fsSL",
            *(["-H", "Cache-Control: no-cache"] if revalidate else []),
            *(["-H", "Accept: application/vnd.github.raw+json"] if raw_api else []),
            url,
        ]
    )


def github_file(repo, sha, path):
    if not re.fullmatch("[0-9a-f]{40}", sha):
        raise ValueError("GitHub input must be pinned to a full commit")
    if not path:
        return get(f"https://codeload.github.com/{repo}/tar.gz/{sha}")
    try:
        return get(f"https://raw.githubusercontent.com/{repo}/{sha}/{path}")
    except subprocess.CalledProcessError:
        print(f"::warning::Raw unavailable for {repo}, retry via GitHub Contents at {sha}")
        return get(f"https://api.github.com/repos/{repo}/contents/{path}?ref={sha}", raw_api=True)


cache = Path(".cache")


def ref(pair):
    repo, branch = pair
    if os.environ.get("GITHUB_ACTIONS") == "true":
        for attempt in range(3):
            try:
                sha = subprocess.check_output(
                    [
                        "git",
                        "ls-remote",
                        "--exit-code",
                        "https://github.com/" + repo + ".git",
                        "refs/heads/" + branch,
                    ],
                    text=True,
                    timeout=40,
                ).split()[0]
                break
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                if attempt == 2:
                    raise
                time.sleep(2**attempt)
    else:
        sha = json.loads(get(f"https://api.github.com/repos/{repo}/commits/{branch}"))[
            "sha"
        ]
    return pair, sha


def reviewed_refs(refs):
    # 2026-12-26: quarantine one specific operator snapshot (1658 -> 1305
    # IPv6 prefixes). Keep both families at the last verified commit together.
    # New upstream commits go through normal validation, including the 15% gate.
    pair = sources["china6"][:2]
    if refs.get(pair) == "d3b9d8d54f1394aa66e73f422cb9a2cb6e1c8687":
        print("::warning::ChinaIP d3b9d8d5 quarantined; using verified dual-stack 47dc9c6d")
        return {**refs, pair: "47dc9c6d76780205b0d7d15523dbe87527b78cc1"}
    return refs


def fetch(key, lock, refs, stamp):
    locked = lock is not None
    if key in external:
        sha, date = "live", lock[key][1] if locked else stamp
    else:
        repo, branch, path = sources[key]
        sha, date = lock[key][:2] if locked else (refs[repo, branch], stamp)
    target = cache / key
    if (
        locked
        and target.exists()
        and hashlib.sha256(target.read_bytes()).hexdigest() != lock[key][2]
    ):
        target.unlink()
    if locked and target.exists():
        data = target.read_bytes()
    elif key in external:
        data = get(external[key])
    else:
        data = github_file(repo, sha, path)
    if key == "voice" and not locked:
        try:
            validate_voice(json.loads(data), date)
        except (ValueError, KeyError, TypeError) as exc:
            print(f"::warning::voice source rejected, retrying once: {exc}")
            time.sleep(3)
            data = get(external[key], revalidate=True)
            validate_voice(json.loads(data), date)
    record = [sha, date, hashlib.sha256(data).hexdigest()]
    if locked and record != lock[key]:
        raise ValueError(key)
    target.write_bytes(data)
    return key, record


if __name__ == "__main__":
    cache.mkdir(exist_ok=True)
    lock = json.loads(Path(sys.argv[1]).read_text()) if "--locked" in sys.argv else None
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        refs = {} if lock is not None else dict(pool.map(ref, {v[:2] for v in sources.values()}))
        if lock is None:
            refs = reviewed_refs(refs)
        result = dict(pool.map(lambda k: fetch(k, lock, refs, stamp), [*sources, *external]))
    (cache / "lock.json").write_text(json.dumps(result, indent=2) + "\n")
