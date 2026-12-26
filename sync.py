import os, datetime, hashlib, json, subprocess, sys, concurrent.futures, time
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


def get(url, *, revalidate=False):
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
            url,
        ]
    )


cache = Path(".cache")
cache.mkdir(exist_ok=True)
locked = "--locked" in sys.argv
lock = json.loads(Path(sys.argv[1]).read_text()) if locked else {}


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
    return pair, (sha, stamp)


def fetch(key):
    if key in external:
        sha, date = "live", lock[key][1] if locked else stamp
        url = external[key]
    else:
        repo, branch, path = sources[key]
        sha, date = lock[key][:2] if locked else refs[repo, branch]
        url = (
            f"https://raw.githubusercontent.com/{repo}/{sha}/{path}"
            if path else f"https://codeload.github.com/{repo}/tar.gz/{sha}"
        )
    target = cache / key
    if key == "official":
        url = "https://core.telegram.org/resources/cidr.txt"
    if (
        locked
        and target.exists()
        and hashlib.sha256(target.read_bytes()).hexdigest() != lock[key][2]
    ):
        target.unlink()
    data = target.read_bytes() if locked and target.exists() else get(url)
    if key == "voice" and not locked:
        try:
            validate_voice(json.loads(data), date)
        except (ValueError, KeyError, TypeError) as exc:
            print(f"::warning::voice source rejected, retrying once: {exc}")
            time.sleep(3)
            data = get(url, revalidate=True)
            validate_voice(json.loads(data), date)
    record = [sha, date, hashlib.sha256(data).hexdigest()]
    if locked and record != lock[key]:
        raise ValueError(key)
    target.write_bytes(data)
    return key, record


stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
with concurrent.futures.ThreadPoolExecutor(5) as pool:
    if not locked:
        refs = dict(pool.map(ref, {v[:2] for v in sources.values()}))
    result = dict(pool.map(fetch, [*sources, *external]))
(cache / "lock.json").write_text(json.dumps(result, indent=2) + "\n")
