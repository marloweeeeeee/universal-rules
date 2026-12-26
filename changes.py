"""Compare normalized sets, including replacements hidden by equal counts."""
from pathlib import Path
from ipaddress import ip_network, collapse_addresses
import json
import os
from build import approved_reject_change, check, parents, clean

def risks(name, old, new):
    added = new - old
    if old == new:
        return []
    messages = []
    if name.endswith(".suffix"):
        approved = Path("add") / name
        if approved.exists():
            added -= {clean(x) for x in approved.read_text().splitlines()}
        wider = {p for x in old-new for p in parents(x) if p in added}
        if wider:
            messages.append("expanded suffixes " + ", ".join(sorted(wider)[:10]))
    elif name.endswith((".ipv4", ".ipv6")):
        before, after = [sum(ip_network(x).num_addresses for x in s) for s in (old, new)]
        # Detect pure deletions and swaps of equally large, disjoint networks.
        union = sum(n.num_addresses for n in collapse_addresses(map(ip_network, old | new)))
        lost, gained = union - after, union - before
        if max(lost, gained)*100 > before*15:
            messages.append(f"address volume {before} -> {after}, lost {lost}, gained {gained}")
    return messages

def main():
    prior = Path("previous/text")
    if not prior.exists():
        check(not Path("previous/counts.json").exists(), "missing previous text")
        return
    current = Path("candidate/text")
    report, issues, changes = [], [], []
    old_counts = json.loads(Path("previous/counts.json").read_text())
    if Path("previous/lock.json").exists():
        old_lock = json.loads(Path("previous/lock.json").read_text())
        new_lock = json.loads(Path("candidate/lock.json").read_text())
        check(old_lock.keys() <= new_lock.keys(), "upstream removed")
        for key, record in sorted(new_lock.items()):
            if key not in old_lock or old_lock[key][2] != record[2]:
                report.append(f"source {key} sha256 {record[2][:16]}")
    for name in sorted({p.name for folder in (prior,current) for p in folder.iterdir()}):
        old,new = [set((folder/name).read_text().splitlines()) if (folder/name).exists() else set()
                   for folder in (prior,current)]
        plus,minus = new-old,old-new
        report.append(f"{name}  {len(old)} -> {len(new)}  +{len(plus)} -{len(minus)}")
        changes.extend(f"{sign} {name} {x}" for sign,items in [("+",plus),("-",minus)] for x in sorted(items))
        check(len(old) == old_counts.get(name, 0), "baseline mismatch " + name)
        if name == "AI.ipv4" and name not in old_counts and not old:
            # First adoption only. build.py validates the source independently.
            check(730 <= sum(ip_network(x).num_addresses for x in new) <= 990,
                  "voice onboarding")
            continue
        if max(len(plus),len(minus)) > max(1,len(old)*.15):
            if not minus and approved_reject_change(name, prior, current):
                report.append("Verified exact Reject expansion from reviewed snapshot")
            else:
                issues.append(name+" excessive turnover")
        issues.extend(name+" "+r for r in risks(name,old,new))
    data = "\n".join(report+issues)
    print(data)
    Path("candidate/changes.txt").write_text("\n".join(report+changes)+"\n")
    if "GITHUB_STEP_SUMMARY" in os.environ:
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            print("### Rule changes\n\n```\n"+data+"\n```",file=f)
    check(not issues, issues)

if __name__ == "__main__":
    main()
