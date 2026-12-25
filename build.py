import tarfile, re, json, ipaddress as ip, subprocess, shutil, os
from pathlib import Path as P
from collections import defaultdict

cache = P(".cache")
out = P("candidate")
groups = dict(
    AI="anthropic openai google-deepmind xai perplexity cursor",
    Meta="meta",
    Telegram="telegram",
    Streaming="netflix youtube spotify disney",
    Gaming="steam xbox playstation nintendo",
    Reject="category-ads",
    ChinaDomain="geolocation-cn",
    Protect="",
    ChinaIP="",
)
rules = defaultdict(set)
audit = set()


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def clean(s):
    return s.split("#")[0].strip().lower()


def domain(x):
    x = x.rstrip(".").encode("idna").decode().lower()
    check(len(x) <= 253 and re.fullmatch(r"[a-z0-9_-]+(?:\.[a-z0-9_-]+)+", x), x)
    return x


def expand(name, stack=()):
    check(name not in stack, name)
    for line in files[name].splitlines():
        parts = clean(line).split()
        if not parts:
            continue
        item, *attrs = parts
        if item.startswith("include:"):
            for d, tags in expand(item[8:], stack + (name,)):
                if all(
                    ("@" + a[2:] not in tags if a.startswith("@-") else a in tags)
                    for a in attrs
                ):
                    yield d, tags
        else:
            yield item, attrs


def parents(x):
    while "." in x:
        yield x
        x = x.split(".", 1)[1]


def hit(x, S):
    return next((p for p in parents(x) if p in S), None)


# Only admit operational service families from broad brand catalogs.
families = {
    "Meta": r"(?:facebook\.(?:com|net|org)|fb\.(?:com|me|gg|watch)|(?:fbcdn|fbsbx|facebookconnect|fbmessenger|workplace|facebookwork|accountkit|igcdn|igsonar|igtv|instagram|cdninstagram|messenger|meta|atmeta|metaaiusercontent|metaaivm|llama|oculus|oculuscdn|oculusvr|threads|whatsapp|tfbnw)\.(?:com|net)|(?:wa|m|ig)\.me|(?:meta|muse|vibes)\.ai|ocul\.us)",
    "Gaming": r"(?:steam.*|edge\.steam-dns\..*|xbox.*|nintendo\..*|nintendoswitch\..*|playstation.*|sonyentertainmentnetwork\..*|valve.*|gamepass\..*|minecraft.*|mojang\..*|bethesda\..*|forza\..*)",
}


def load():
    global files
    with tarfile.open(cache / "dlc") as tar:
        files = {
            m.name.split("/")[-1]: tar.extractfile(m).read().decode()
            for m in tar
            if m.isfile() and "/data/" in m.name
        }
    for g, names in groups.items():
        for n in names.split():
            for item, tags in expand(n):
                if item.startswith(("regexp:", "keyword:", "full:")):
                    audit.add(f"unsupported {g} {item}")
                    continue
                if g != "Reject" and ("@ads" in tags or "@telemetry" in tags):
                    continue
                if g == "ChinaDomain" and "@!cn" in tags:
                    continue
                x = item.removeprefix("domain:")
                if "." not in x:
                    audit.add(f"tld {g} {x}")
                    continue
                if g in ("Gaming", "Streaming") and "@cn" in tags:
                    g2 = "ChinaDomain"
                else:
                    g2 = g
                if g2 in families and not re.fullmatch(families[g2], x):
                    audit.add(f"review {g2} {x}")
                    continue
                if n == "disney" and not re.match(
                    r"^(disneyplus\.|disney-plus\.|disneystreaming\.|dssott\.|bamgrid\.|bamtech\.|disney\.com$|disneycdn\.|dilcdn\.)",
                    x,
                ):
                    audit.add(f"review Streaming {x}")
                    continue
                rules[g2, "suffix"].add(domain(x))
    for key, g in [
        ("official", "Telegram"),
        ("facebook", "Meta"),
        ("china", "ChinaIP"),
        ("china6", "ChinaIP"),
    ]:
        for line in (cache / key).read_text().splitlines():
            net = ip.ip_network(line.strip())
            check(
                net.is_global and net.prefixlen >= (8 if net.version == 4 else 16), line
            )
            rules[g, "ipv" + str(net.version)].add(str(net))
    peer = [
        ip.ip_network(line) for line in (cache / "telegram").read_text().splitlines()
    ]
    for v in (4, 6):
        reference = set(ip.collapse_addresses(n for n in peer if n.version == v))
        actual = set(
            ip.collapse_addresses(map(ip.ip_network, rules["Telegram", "ipv" + str(v)]))
        )
        check(reference and actual, "missing Telegram IP family")
        for network in reference ^ actual:
            audit.add(
                ("official-only " if network in actual else "comparison-only ")
                + str(network)
            )
    for action in ["add", "remove"]:
        for p in sorted(P(action).glob("*.*")):
            if p.name.startswith("."):
                continue
            g, k = p.name.split(".")
            check(g in groups and k in ["suffix", "ipv4", "ipv6", "keyword"], p)
            for x in map(clean, p.read_text().splitlines()):
                if not x:
                    continue
                if k == "suffix":
                    x = domain(x)
                elif k == "keyword":
                    check(re.fullmatch("[a-z0-9.-]{6,}", x), x)
                else:
                    net = ip.ip_network(x)
                    check(
                        k == "ipv" + str(net.version)
                        and net.is_global
                        and net.prefixlen >= (8 if net.version == 4 else 16),
                        x,
                    )
                    x = str(net)
                if action == "add":
                    rules[g, k].add(x)
                else:
                    rules[g, k].discard(x)
                    removed.append((g, k, x))


removed = []
guard = "google.com googleapis.com googleusercontent.com gstatic.com youtube.com googlevideo.com github.com githubusercontent.com openai.com chatgpt.com workers.dev cloudfront.net azureedge.net".split()


def resolve():
    taken = {}
    ancestors = set()
    for g in (
        "AI",
        "Meta",
        "Telegram",
        "Streaming",
        "Gaming",
        "Protect",
        "Reject",
        "ChinaDomain",
    ):
        S = rules[g, "suffix"]
        for x in sorted(S, key=lambda x: (x.count("."), x)):
            p = hit(x, taken)
            if (
                g == "ChinaDomain"
                and x in ancestors
                and not p
                and not hit(x, guard)
                and all(v == "Reject" for d, v in taken.items() if d.endswith("." + x))
            ):
                audit.add("exception Reject before ChinaDomain " + x)
                ancestors.discard(x)
            if (
                p
                or x in ancestors
                or (g == "ChinaDomain" and hit(x, guard))
                or x
                in (
                    "workers.dev",
                    "google.com",
                    "googleapis.com",
                    "cloudfront.net",
                    "azureedge.net",
                    "amazonaws.com",
                    "github.io",
                    "azure.com",
                )
            ):
                S.remove(x)
                audit.add(f'drop {g} {x} {taken.get(p,"protected/child")} {p}')
            else:
                taken[x] = g
                ancestors.update(parents(x))
    for k in ["ipv4", "ipv6"]:
        nets = []
        for g in groups:
            ns = list(ip.collapse_addresses(map(ip.ip_network, rules[g, k])))
            rules[g, k] = set(map(str, ns))
            nets.extend(
                (int(n.network_address), int(n.broadcast_address), g) for n in ns
            )
        nets.sort()
        for a, b in zip(nets, nets[1:]):
            check(a[1] < b[0], (a, b))
    keywords = []
    for g in groups:
        for kw in sorted(rules[g, "keyword"]):
            check(
                not any(kw in x for x in [*taken, *guard])
                and not any(kw in x or x in kw for x in keywords),
                kw,
            )
            keywords.append(kw)
    for g, k, x in removed:
        S = rules[g, k]
        if k == "suffix":
            check(not hit(x, S) and not any(w in x for w in rules[g, "keyword"]), x)
        if k.startswith("ipv"):
            check(not any(ip.ip_network(x).overlaps(ip.ip_network(y)) for y in S), x)
    return taken


def validate(taken):
    tests = {
        "AI": "chatgpt.com openai.com claude.ai gemini.google.com generativelanguage.googleapis.com grok.com x.ai perplexity.ai cursor.com sora.com",
        "Meta": "muse.ai production.museai.com hatch.ecto1.ai meta-agents-apps.workers.dev meta.ai facebook.com instagram.com fbcdn.net cdninstagram.com whatsapp.com whatsapp.net threads.net threads.com messenger.com",
        "Streaming": "youtube.com googlevideo.com netflix.com spotify.com disneyplus.com",
        "Gaming": "steampowered.com xbox.com playstation.com nintendo.com",
        "Telegram": "telegram.org t.me",
        "Reject": "doubleclick.net google-analytics.com pcdn.xmcdn.com",
        "ChinaDomain": "baidu.com 12306.cn qq.com steamchina.com alibaba.cdn.steampipe.steamcontent.com",
        "Protect": "github.com api.github.com",
    }
    for g, items in {
        "AI": "chatgpt.com claude.ai",
        "Meta": "muse.ai production.museai.com hatch.ecto1.ai meta-agents-apps.workers.dev meta.ai",
    }.items():
        check(set(items.split()) <= rules[g, "suffix"], g + " required suffix missing")
    for g, items in tests.items():
        for x in items.split():
            check(taken.get(hit(x, taken)) == g, (x, g))
    for x in "google.com youtube.com github.com api.github.com openai.com".split():
        check(not hit(x, rules["ChinaDomain", "suffix"]), x)
    for x in "notmuse.ai other.workers.dev api.github.com google.com".split():
        check(not hit(x, rules["Meta", "suffix"] | rules["AI", "suffix"]), x)
    for g, addresses in [
        ("Meta", "31.13.64.1 2a03:2880::1"),
        ("Telegram", "149.154.160.1 2001:b28:f23d::1"),
        ("ChinaIP", "223.5.5.5 2400:3200::1"),
    ]:
        for x in map(ip.ip_address, addresses.split()):
            check(
                any(x in ip.ip_network(y) for y in rules[g, "ipv" + str(x.version)]), x
            )
    check(not hit("api.github.com", rules["AI", "suffix"]), "github")
    check(
        not any(
            ip.ip_network(x).overlaps(ip.ip_network("198.18.0.0/15"))
            for x in rules["ChinaIP", "ipv4"]
        ),
        "fake-ip",
    )


def write(path, lines):
    p = out / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(lines) + "\n")


def emit():
    lock = json.loads((cache / "lock.json").read_text())
    counts = {}
    cmds = []
    core = os.getenv("MIHOMO", "mihomo")
    for g in groups:
        rows = []
        providers = defaultdict(list)
        for code, k in enumerate(["ipv4", "ipv6", "suffix", "keyword"]):
            S = sorted(rules[g, k])
            if not S:
                continue
            counts[g + "." + k] = len(S)
            write(f"text/{g}.{k}", S)
            for x in S:
                rows.append(f"{code}, {x}")
                if code < 2:
                    providers["ipcidr"].append(x)
                if code == 2:
                    providers["domain"].append("+." + x)
                if code == 3:
                    providers["classical"].append("DOMAIN-KEYWORD," + x)
        check(0 < len(rows) <= 100000, g)
        src = {
            "Meta": "v2fly/DLC + Loyalsoldier/geoip CC BY-SA 4.0",
            "Telegram": "v2fly/DLC + core.telegram.org",
            "ChinaIP": "gaoyifan/china-operator-ip",
            "Protect": "local policy",
        }.get(g, "v2fly/DLC")
        write(
            f"anywhere/{g}.arrs",
            [
                f"# {lock['dlc'][1]} | {src} | overrides | {len(rows)}",
                f"name = {g}",
                *rows,
            ],
        )
        for behavior, items in providers.items():
            stem = f"mihomo/{g}-{behavior}"
            write(
                stem + ".yaml", ["payload:", *["  - " + json.dumps(x) for x in items]]
            )
            if behavior != "classical":
                subprocess.run(
                    [
                        core,
                        "convert-ruleset",
                        behavior,
                        "yaml",
                        str(out / (stem + ".yaml")),
                        str(out / (stem + ".mrs")),
                    ],
                    check=True,
                    stdout=subprocess.DEVNULL,
                )
                check((out / (stem + ".mrs")).stat().st_size > 10, stem)
            cmds.append((g, behavior, stem))
    print(counts)
    base = P("previous/counts.json")
    old = json.loads((base if base.exists() else P("baseline.json")).read_text())
    # Reviewed one-time transition from brand lists to operational services.
    if (
        old.get("Meta.suffix"),
        old.get("Gaming.suffix"),
        old.get("Streaming.suffix"),
    ) == (554, 182, 434):
        old.update(
            {
                k: v
                for k, v in json.loads(P("baseline.json").read_text()).items()
                if k in ("Meta.suffix", "Gaming.suffix", "Streaming.suffix")
            }
        )
    for name, n in old.items():
        diff = abs(counts.get(name, 0) - n)
        if diff > n * 0.05:
            print("::warning::", name, n, counts.get(name))
        check(name in counts and diff <= max(1, n * 0.15), (name, n, counts.get(name)))
    for filename, data in [("counts.json", counts), ("lock.json", lock)]:
        write(filename, [json.dumps(data, indent=2, sort_keys=True)])
    write("audit.txt", sorted(audit))
    shutil.copytree("licenses", out / "licenses")
    shutil.copy("NOTICE.md", out)
    config(cmds, core)


def config(cmds, core):
    names = dict(
        AI="🤖 AI",
        Meta="🤖 AI",
        Streaming="🎬 流媒体",
        Gaming="🎮 游戏",
        Telegram="📲 Telegram",
        Reject="REJECT",
        Protect="🚀 默认",
        ChinaDomain="DIRECT",
        ChinaIP="DIRECT",
    )
    order = (
        "AI Meta Telegram Streaming Gaming Protect Reject ChinaDomain ChinaIP".split()
    )
    cmds.sort(key=lambda c: (c[1] == "ipcidr", order.index(c[0])))
    for fmt in ["yaml", "mrs"]:
        providers = {}
        routing = []
        for g, b, stem in cmds:
            key = P(stem).name
            ext = "yaml" if b == "classical" else fmt
            providers[key] = dict(
                type="file", behavior=b, format=ext, path="./" + stem + "." + ext
            )
            routing.append(
                "RULE-SET,"
                + key
                + ","
                + names[g]
                + (",no-resolve" if b == "ipcidr" else "")
            )
        routing.insert(0, "DOMAIN,google.com,🚀 默认")
        routing.append("MATCH,🚀 默认")
        cfg = {"rule-providers": providers, "rules": routing}
        write(
            "example-" + fmt + ".yaml", [json.dumps(cfg, ensure_ascii=False, indent=2)]
        )
        remote = {}
        for key, info in providers.items():
            remote[key] = dict(
                info,
                type="http",
                interval=86400,
                url="https://fastly.jsdelivr.net/gh/marloweeeeeee/universal-rules@dist/"
                + info["path"][2:],
            )
        write(
            "remote-" + fmt + ".yaml",
            [
                json.dumps(
                    {"rule-providers": remote, "rules": routing},
                    ensure_ascii=False,
                    indent=2,
                )
            ],
        )
        cfg["proxy-groups"] = [
            dict(name=n, type="select", proxies=["DIRECT"])
            for n in sorted(set(names.values()) - {"DIRECT", "REJECT"})
        ]
        test = out / "test.yaml"
        test.write_text(json.dumps(cfg, ensure_ascii=False))
        subprocess.run(
            [core, "-t", "-d", str(out.resolve()), "-f", str(test.resolve())],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        test.unlink()


if __name__ == "__main__":
    import hashlib

    for k, record in json.loads((cache / "lock.json").read_text()).items():
        check(
            hashlib.sha256((cache / k).read_bytes()).hexdigest() == record[2],
            k + " digest mismatch",
        )
    load()
    validate(resolve())
    if out.exists():
        shutil.rmtree(out)
    emit()
