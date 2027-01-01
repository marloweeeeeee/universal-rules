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
            "--retry-max-time", "60",
            "--connect-timeout", "12",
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
                if not re.fullmatch("[0-9a-f]{40}", sha):
                    raise ValueError(f"Invalid commit for {repo}")
                return pair, sha
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                if attempt == 2:
                    print(f"::warning::Cannot resolve {repo} via git, trying GitHub API")
                    break
                time.sleep((5, 15)[attempt])
    sha = json.loads(get(f"https://api.github.com/repos/{repo}/commits/{branch}"))["sha"]
    if not re.fullmatch("[0-9a-f]{40}", sha):
        raise ValueError(f"Invalid commit for {repo}")
    return pair, sha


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
    if not data:
        raise ValueError(f"Empty input: {key}")
    record = [sha, date, hashlib.sha256(data).hexdigest()]
    if locked and record != lock[key]:
        raise ValueError(key)
    target.write_bytes(data)
    return key, record


previous = Path("previous")
backup = Path(".verified-inputs")
archives = {"official": "telegram-source.txt", "voice": "voice-source.json"}
network_errors = (subprocess.CalledProcessError, subprocess.TimeoutExpired)


def recover(keys, stamp):
    lock = json.loads((previous / "lock.json").read_text())
    if len({lock[k][0] for k in keys}) != 1:
        raise ValueError(f"Inconsistent previous revisions: {keys}")
    for key in keys:
        sha, fetched, digest = lock[key]
        age = datetime.datetime.fromisoformat(stamp) - datetime.datetime.fromisoformat(fetched)
        if not datetime.timedelta() <= age <= datetime.timedelta(days=3):
            raise ValueError(f"{key}: previous input outside 72h recovery window")
        snapshot = previous / archives[key] if key in archives else backup / key
        data = snapshot.read_bytes() if snapshot.is_file() else None
        if key in sources and (not data or hashlib.sha256(data).hexdigest() != digest):
            repo, _, path = sources[key]
            data = github_file(repo, sha, path)
        if not data or hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"{key}: no verified fallback")
        (cache / key).write_bytes(data)
        print(f"::warning::Reusing published {key} from {fetched} ({sha})")
    return {k: lock[k] for k in keys}


def sync_group(item, stamp):
    pair, keys = item
    try:
        refs = {} if isinstance(pair, str) else dict([ref(pair)])
        return dict(fetch(k, None, refs, stamp) for k in keys)
    except network_errors as exc:
        if not (previous / "lock.json").is_file():
            raise
        print(f"::warning::Upstream unavailable: {pair} ({type(exc).__name__})")
        return recover(keys, stamp)


def refresh(pool, stamp):
    groups = {}
    for key, (repo, branch, _) in sources.items():
        groups.setdefault((repo, branch), []).append(key)
    groups.update({key: [key] for key in external})
    rows = {}
    for group in pool.map(lambda item: sync_group(item, stamp), groups.items()):
        rows.update(group)
    if all(row[1] != stamp for row in rows.values()):
        raise ValueError("No fresh upstreams")
    return {key: rows[key] for key in [*sources, *external]}


if __name__ == "__main__":
    cache.mkdir(exist_ok=True)
    lock = json.loads(Path(sys.argv[1]).read_text()) if "--locked" in sys.argv else None
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        if lock is None:
            result = refresh(pool, stamp)
        else:
            result = dict(pool.map(lambda k: fetch(k, lock, {}, stamp), [*sources, *external]))
    (cache / "lock.json").write_text(json.dumps(result, indent=2) + "\n")
