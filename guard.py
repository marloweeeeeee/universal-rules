"""Compare two published Guard snapshots. No upstream downloads or device access."""
import calendar
import ipaddress as ip
import json
import os
import re
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

LABELS = {"hosts": "AI 与 Meta 域名", "voice4": "语音 IPv4 · UDP 3478",
          "meta4": "Meta IPv4", "meta6": "Meta IPv6"}


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def read_snapshot(sha):
    if not re.fullmatch("[a-f0-9]{40}", sha):
        raise ValueError("Use a full published snapshot SHA")
    snapshots = []
    for fmt in ("mrs", "yaml"):
        providers = json.loads(git("show", f"{sha}:remote-{fmt}.yaml"))["rule-providers"]
        values = {}
        for key, behavior in [("Guard-hosts", "domain"), ("Guard-meta", "ipcidr"),
                              ("Guard-voice", "ipcidr")]:
            entry = providers[key]
            if (entry["type"] != "inline" or entry["behavior"] != behavior
                    or not isinstance(entry["payload"], list) or not entry["payload"]):
                raise ValueError(f"Invalid {key} at {sha}")
            values[key] = set(entry["payload"])
        snapshots.append(values)
    if snapshots[0] != snapshots[1]:
        raise ValueError("MRS and YAML guards differ at " + sha)
    data = snapshots[0]
    if not all(re.fullmatch(r"\+\.[a-z0-9_.-]+", x) for x in data["Guard-hosts"]):
        raise ValueError("Unexpected Guard-hosts syntax")
    meta = {ip.ip_network(x) for x in data["Guard-meta"]}
    result = {"hosts": {x[2:] for x in data["Guard-hosts"]},
              "voice4": {ip.IPv4Network(x) for x in data["Guard-voice"]},
              "meta4": {x for x in meta if x.version == 4},
              "meta6": {x for x in meta if x.version == 6}}
    if not all(result.values()):
        raise ValueError("Incomplete Guard snapshot")
    return result


def uncovered(hosts, covered):
    result = []
    for host in hosts:
        labels = host.split(".")
        if not any(".".join(labels[i:]) in covered for i in range(len(labels))):
            result.append(host)
    return sorted(result)


def remaining(networks, covered):
    # Subtract compressed ranges, never expand IPv6 into individual hosts.
    todo = set(ip.collapse_addresses(networks - covered))
    for cover in ip.collapse_addresses(covered - networks):
        for block in tuple(todo):
            if block.subnet_of(cover):
                todo.remove(block)
            elif cover.subnet_of(block):
                todo.remove(block)
                todo.update(block.address_exclude(cover))
    return sorted(map(str, todo))


def compare(base, current):
    result = {}
    for key in LABELS:
        subtract = uncovered if key == "hosts" else remaining
        result[key] = {"added": subtract(current[key], base[key]),
                       "retired": subtract(base[key], current[key])}
    return result


def review_date(start, period):
    year, month = divmod(start.month - 1 + 3 * period, 12)
    year += start.year
    month += 1
    return date(year, month, min(start.day, calendar.monthrange(year, month)[1]))


def status(base, live, diff, previous, today):
    start = date.fromisoformat(base["confirmed"])
    if start > today:
        raise ValueError("Future confirmation date")
    if previous.get("base") != base:
        previous = {}
    period = ((today.year - start.year) * 12 + today.month - start.month) // 3
    if review_date(start, period) > today:
        period -= 1
    result = dict(base=base, live=live, changes=diff, period=period,
                  next_review=review_date(start, period + 1).isoformat())
    # A notice keeps its ID across unrelated releases and repeat runs.
    if any(diff["hosts"].values()):
        if previous.get("changes", {}).get("hosts") == diff["hosts"]:
            result["domain_notice"] = previous["domain_notice"]
        else:
            result["domain_notice"] = {"date": today.isoformat(), "id": live}
    if any(any(diff[k].values()) for k in LABELS if k != "hosts"):
        if period > previous.get("period", 0):
            result["ip_notice"] = {"date": today.isoformat(), "id": f"{base['snapshot']}-{period}"}
        elif "ip_notice" in previous:
            result["ip_notice"] = previous["ip_notice"]
    return result


def review_targets(audit, coverage):
    """Names only. Never infer that an unreviewed exact host is a safe suffix."""
    found = set()
    for line in audit:
        match = re.fullmatch(r"(?:unsupported (?:AI|Meta) full:|review (?:AI|Meta) )"
                             r"([a-z0-9-]+(?:\.[a-z0-9-]+)+)", line)
        if match:
            found.add(match[1])
    return uncovered(found, coverage)


def pending(previous, old, current, today):
    active = {k: v for k, v in previous.get("pending", {}).items()
              if k in current and (today - date.fromisoformat(v)).days < 7}
    active.update({host: today.isoformat() for host in current - old})
    return active


def health(previous, env, now):
    prior = previous.get("health", {})
    checks = {key: env[key.upper() + "_RESULT"] for key in ("build", "publish", "delivery")}
    stamp = now.isoformat(timespec="seconds")
    result = dict(checked_at=stamp, run=env["GITHUB_RUN_ID"], jobs=checks)
    if any(v != "success" for v in checks.values()):
        result["failed_since"] = prior.get("failed_since", stamp)
    # Track the same path on the same mirror, not just a count of failures.
    mirrors = json.loads(env.get("MIRRORS") or "[]")
    since = prior.get("mirror_since", {})
    if checks["delivery"] != "success" and not env.get("MIRRORS"):
        mirrors = list(since)  # Skipped checks cannot establish recovery.
    result["mirror_since"] = {k: since.get(k, stamp) for k in mirrors}
    result["persistent"] = sorted(k for k, t in result["mirror_since"].items()
                                  if now - datetime.fromisoformat(t) >= timedelta(hours=20))
    return result


def review_snapshot(sha):
    # Older live revisions have audit.txt only.
    if git("ls-tree", "--name-only", sha, "review.txt"):
        return set(git("show", sha + ":review.txt").splitlines())
    return set(review_targets(git("show", sha + ":audit.txt").splitlines(),
                              read_snapshot(sha)["hosts"]))


def markdown(report, repo):
    def link(sha):
        return f"[{sha[:7]}](https://github.com/{repo}/blob/{sha}/remote-mrs.yaml)"

    diff = report["changes"]
    if any(diff["hosts"].values()):
        summary = "住宅域名有变化，建议优先复核。"
    elif any(any(v.values()) for v in diff.values()):
        summary = "仅 IP 覆盖有变化，按季度复核。"
    else:
        summary = "已登记的 Guard 与当前发布版覆盖一致。"
    lines = ["# Guard 覆盖对照", "", summary, "",
             f"登记基准 {link(report['base']['snapshot'])} · 当前发布 {link(report['live'])}",
             "", f"下次 IP 复核 {report['next_review']}（北京时间）。没有差异时不提醒。",
             "", "| 保护范围 | 新增 | 退役 |", "| --- | ---: | ---: |"]
    for key, label in LABELS.items():
        row = diff[key]
        lines.append(f"| {label} | {len(row['added'])} | {len(row['retired'])} |")
    lines += ["", "新增项在旧快照中缺少保护，远程规则失效时可能走默认组。"
              "退役项仍可能被旧快照命中，v1.4 会送至 AI 组，更早版本可能拒绝。域名按后缀、IP 按实际覆盖差集计算，表内 IP 数为合并后的网段数。"]
    for key, label in LABELS.items():
        for kind, title in (("added", "新增"), ("retired", "退役")):
            values = diff[key][kind]
            if values:
                lines += ["", f"### {label} · {title}", "", "```", *values, "```"]
    lines += ["", "仅比较已登记与已发布的公开片段。未连接或修改设备。"]
    if "health" in report:
        info = report["health"]
        lines += ["", "## 发布检查", "", info["checked_at"],
                  f"[Actions](https://github.com/{repo}/actions/runs/{info['run']})",
                  " · ".join(f"{k} {v}" for k, v in info["jobs"].items()),
                  f"镜像待同步 {len(info['mirror_since'])} 项，其中持续至少 20 小时 {len(info['persistent'])} 项。"]
    if report.get("pending"):
        lines += ["", "## 最近七天新增待核对域名", "", "仅提示人工核对，未自动加入住宅出口。", ""]
        lines.extend(f"- {day} `{host}`" for host, day in sorted(report["pending"].items()))
    return "\n".join(lines) + "\n"


def main(dest):
    base = json.loads(Path("guard-base.json").read_text())
    live = git("rev-parse", "refs/remotes/origin/live")
    before = read_snapshot(base["snapshot"])
    git("merge-base", "--is-ancestor", base["snapshot"], live)
    current = read_snapshot(live)
    prior = "refs/remotes/origin/guard-status"
    previous = {}
    if git("branch", "-r", "--list", "origin/guard-status"):
        previous = json.loads(git("show", prior + ":status.json"))
    now = datetime.now(ZoneInfo("Asia/Shanghai"))
    today = now.date()
    result = status(base, live, compare(before, current), previous, today)
    old = previous.get("live", live)
    targets = review_snapshot(live)
    result["pending"] = pending(previous, targets if old == live else review_snapshot(old), targets, today)
    if "BUILD_RESULT" in os.environ:
        result["health"] = health(previous, os.environ, now)
    doc = markdown(result, os.environ.get("GITHUB_REPOSITORY", "marloweeeeeee/universal-rules"))
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "README.md").write_text(doc)
    (dest / "status.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(doc)
    if "GITHUB_STEP_SUMMARY" in os.environ:
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(doc)
    for key, msg in (("domain_notice", "住宅域名变化，请复核 Guard"),
                     ("ip_notice", "季度复核到期，Guard 有 IP 差异")):
        if key in result and result[key] != previous.get(key):
            print("::warning::" + msg)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
