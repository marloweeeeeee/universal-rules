"""Check real subscription URLs, without cache-busting the URLs clients use."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen
import os
import time

repo = "marloweeeeeee/universal-rules"
bases = {
    "Raw": f"https://raw.githubusercontent.com/{repo}/live/",
    "jsDelivr": f"https://cdn.jsdelivr.net/gh/{repo}@live/",
    "Fastly": f"https://fastly.jsdelivr.net/gh/{repo}@live/",
}


def check_url(job):
    name, path, digest = job
    try:
        with urlopen(bases[name] + path, timeout=12) as response:
            actual = sha256(response.read(6 * 1024 * 1024)).digest()
        return None if actual == digest else "different digest"
    except OSError as exc:
        return str(exc)[:120]


def refresh(path):
    try:
        with urlopen(f"https://purge.jsdelivr.net/gh/{repo}@live/{path}", timeout=10) as response:
            response.read(4096)
    except OSError:
        pass  # Only the subsequent digest check determines the result.


def main():
    root = Path("published")
    files = {p.relative_to(root).as_posix(): sha256(p.read_bytes()).digest()
             for pattern in ("anywhere/*.arrs", "mihomo/*.mrs", "mihomo/*.yaml", "remote-*.yaml")
             for p in root.glob(pattern)}
    if not files or "mihomo/AI-ipcidr.mrs" not in files:
        raise ValueError("incomplete checkout")
    jobs = [(name, path, digest) for name in bases for path, digest in sorted(files.items())]
    with ThreadPoolExecutor(6) as pool:
        for attempt in range(2):
            failed = {j: error for j, error in zip(jobs, pool.map(check_url, jobs)) if error}
            if not failed or attempt:
                break
            stale = {path for name, path, _ in failed if name != "Raw"}
            list(pool.map(refresh, sorted(stale)))
            time.sleep(15)
            jobs = list(failed)
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as report:
        print("### Subscription checks (SHA-256)", file=report)
        for name in bases:
            missed = [path for key, path, _ in failed if name == key]
            print(f"- {name} {len(files)-len(missed)}/{len(files)}", *missed, file=report)
    for (name, path, _), error in failed.items():
        print(f"::warning::{name} {path} {error}")
    if any(k == "Raw" for k, _, _ in failed):
        raise SystemExit("Published commit retained. Primary delivery could not be verified.")


if __name__ == "__main__":
    main()
