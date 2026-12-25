"""Compare normalized sets, including replacements hidden by equal counts."""
from pathlib import Path
from ipaddress import ip_network
import os
from build import check, parents, clean

def risks(name, old, new):
    added = new - old
    if not added:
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
        if abs(after-before)*100 > before*15:
            messages.append(f"address volume {before} -> {after}")
    return messages

def main():
    prior = Path("previous/text")
    if not prior.exists():
        check(not Path("previous/counts.json").exists(), "missing previous text")
        return
    current = Path("candidate/text")
    report, issues, changes = [], [], []
    for name in sorted({p.name for folder in (prior,current) for p in folder.iterdir()}):
        old,new = [set((folder/name).read_text().splitlines()) if (folder/name).exists() else set()
                   for folder in (prior,current)]
        plus,minus = new-old,old-new
        report.append(f"{name}  {len(old)} -> {len(new)}  +{len(plus)} -{len(minus)}")
        changes.extend(f"{sign} {name} {x}" for sign,items in [("+",plus),("-",minus)] for x in sorted(items))
        if max(len(plus),len(minus)) > max(1,len(old)*.15):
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
