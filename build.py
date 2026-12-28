import tarfile, re, json, ipaddress as ip, subprocess, shutil, os
import hashlib
from zipfile import ZipFile, ZipInfo
from datetime import datetime, timedelta
from pathlib import Path as P
from collections import defaultdict

cache = P(".cache")
out = P("candidate")
groups = dict(
    AI="anthropic openai google-deepmind xai perplexity cursor",
    Meta="meta",
    Telegram="telegram",
    Streaming="netflix youtube spotify disney",
    Gaming="steam xbox playstation nintendo rockstar",
    Reject="category-ads",
    ChinaDomain="geolocation-cn",
    Protect="",
    ChinaIP="",
)
rules = defaultdict(set)
audit = set()
full_hosts = set()
# Only services whose providers can be narrowed without changing inline Guard.
exact_groups = {"Streaming", "Telegram", "Gaming"}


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
    "Gaming": r"(?:rockstargames\.com|rockstarnorth\.com|rsg\.(?:ms|sc)|steam.*|edge\.steam-dns\..*|xbox.*|nintendo\..*|nintendoswitch\..*|playstation.*|sonyentertainmentnetwork\..*|valve.*|gamepass\..*|minecraft.*|mojang\..*|bethesda\..*|forza\..*)",
}


# Lite aggregates other lists. List counts alone do not establish safety.
sensitive = re.compile(
    r"(login|oauth|passport|captcha|payment|wallet|verify|download|update|bank|security|push|auth|qrcode|weixin|wechat|alipay|unionpay|safebrowsing|riskcontrol|safecenter|bootcdn|bootcss|baidustatic|publicsuffix|jsdelivr)"
)
adlabel = re.compile(
    r"(^|[.-])(ad|ads|adx|adservice|adserver|adlog|adtrack|adpush|adstat|adapi|admob|adnet|advert|advertising|advertisement|analytics|telemetry|tracking|tracker|clicktrack|appsflyer|beacon|doubleclick|umeng|tanx|mobads|gdt|admaster|adsdk|adsystem|adunion|adview|adclick|adtech|adsmind|adstatic|appads|adimg|adshow|admedia|adcdn|adn|adxlog)([0-9]*[.-]|$)"
)
pcdn = {"pcdn.xmcdn.com", "pcdn.yximgs.com", "tpa-hcdn.iqiyi.com"}
protected = "github.io githubassets.com github.dev jsdelivr.net google.cn googleapis.cn youtube-nocookie.com ytimg.com ggpht.com gmail.com android.com gvt1.com openai.org oaistatic.com oaiusercontent.com bing.com microsoft.com apple.com icloud.com office.com azure.com office.net windows.net aws.amazon.com amazonaws.com fastly.net akamaihd.net cloudflare.com cloudflare.net netlify.app vercel.app".split()


# Route protection only removes blocks. It never chooses an exit.
safe_hosts = {
    domain(clean(x))
    for x in P("protect-reject.txt").read_text().splitlines()
    if clean(x)
}
safe_parents = {p for x in safe_hosts for p in parents(x)}
reviewed_ads = set(
    "mobilead.kuwo.cn adxstatic.vivo.com.cn brandadsstatic.vivo.com.cn adsfs.oppomobile.com smartad.10010.com cdn.iads.unitychina.cn adsmartget.datads.cn".split()
)
functional = re.compile(
    r"^(api[0-9]*|auth|sso|oauth|token|login|captcha|pay|checkout|cashier|sms|otp|notify|notification|push|sign|passport|account|accounts|upgrade|download|update|firmware|wallet|verify|onelink|deeplink|payment|config|appcfg|live|support|static|assets|images|img|www|cdn|sdk|video|files|service|open|web|app)\."
)


verified_sdk = {
    "auction.unityads.unity3d.com",
    "adserver.unityads.unity3d.com",
    "pgdt.ugdtimg.com",
}

# Only these individual ad delivery hosts can use the two-list exception.
# Do not infer authorization from a parent suffix or count sibling hosts.
mobile_ad_hosts = frozenset("""
    splash-online-decision.xiaohongshu.com
    ads-splash-i1.xhscdn.com ads-splash-i2.xhscdn.com
    ads-splash-v1.xhscdn.com ads-splash-v2.xhscdn.com
    ads-i8.xhscdn.com ads-i10.xhscdn.com ads-v1.xhscdn.com
    splashimgbssdl.yun.kugou.com adservice.kugou.com
    adsebs.ximalaya.com adexpo.tencentmusic.com nadvideo.baidu.com
    p1-lm.adkwai.com p2-lm.adkwai.com p3-lm.adkwai.com
    openadapi.fancydsp.com adv-api.shenshiads.com xadsmartget.adgain.cn
    rtb.voiceads.cn rtb.adxsenmeng.com rtb.julang.taobao.com
""".split())


def mobile_ads(anti, awa, lite, light):
    sources = {"anti": anti, "awa": awa, "lite": lite, "light": light}
    approved = set()
    for host in mobile_ad_hosts:
        evidence = [key for key, source in sources.items() if host in source]
        if len(evidence) >= 2:
            approved.add(host)
        audit.add(f"mobile {'candidate' if host in approved else 'hold'} {host} {','.join(evidence) or '-'}")
    return approved


def protected_block(x):
    return (
        x in safe_parents
        or bool(hit(x, safe_hosts))
        or bool(sensitive.search(x))
        # Applies to DLC, intersections, SDK lists and manual additions alike.
        or (x not in pcdn and x != "ad.browser.qq.com" and bool(unsafe_extra.search(x)))
        or bool(hit(x, guard + protected))
        or (x not in reviewed_ads and bool(functional.search(x)))
    )


reject_exclusions = set()


def final_block_check():
    for k in ("ipv4", "ipv6", "keyword"):
        check(not rules["Reject", k], "Reject must use scoped domain suffixes")
    for x in rules["Reject", "suffix"]:
        check(
            not protected_block(x) and x not in reject_exclusions, "unsafe reject " + x
        )


# Additional mobile coverage. Shared product domains require clear ad or
# telemetry labels even when all four lists contain the same hostname.
shared_services = set("""
    qq.com qq.com.cn gtimg.com qcloud.com tencent.com wxamedia.com
    baidu.com bdstatic.com bdimg.com amap.com jd.com 360buyimg.com
    alicdn.com 1688.com taobao.com alibaba.com ele.me meituan.com
    dianping.com weidian.com xiaohongshu.com weibo.com weibo.cn
    126.net 126.com 163.com 163yun.com netease.com 10010.com
    kugou.com kuwo.cn ximalaya.com iqiyi.com bilibili.com biliapi.com
    huya.com mgtv.com youku.com miguvideo.com atianqi.com qy.net
    qiyi.com gitv.tv cibntv.net letvimg.com pptv.com funshion.com
    sohu.com doubao.com chatglm.cn xunlei.com sandai.net
    ixigua.com bytedance.com snssdk.com zijieapi.com toutiaoapi.com
    yximgs.com tiktok.com douyin.com douyucdn.cn toutiao.com
    xiaomi.com mi.com miui.com wps.cn kingsoft.com meizu.com
    heytapmobi.com vivo.com.cn hicloud.com 360.cn ucweb.com uc.cn
    sogou.com smart-tv.cn hismarttv.com hpplay.cn hpplay.com.cn
    aliyuncs.com bcebos.com myqcloud.com 71edge.com hubcloud.com.cn
    avlyun.com globalsources.com airwallex.com sina.cn lenovo.com smart.com
    ctyun.cn acs.org 56.com aliexpress.com duokan.com volces.com
    baofeng.com qingting.fm letv.com vivo.com 360safe.com le.com
    ganjing.world zhuanzhuan.com iqiyipic.com 360tpcdn.com todesk.com
    algolianet.com amazonaws.com.cn sinaapp.com xmcimg.com gov.cn edu.cn
    alibabachengdun.com wechat.com taobaocdn.com mi.com.cn joybuy.com
    pospal.cn qunar.com suning.com suning.cn dangdang.com fkw.com
    moomoo.com gtimg.cn sm.cn vip.com feishu.cn douyinpic.com
    didiglobal.com xiaojukeji.com dongqiudi.com 58.com
""".split())
delivery_label = re.compile(
    r"(^|[.-])(dsp|ssp|rtb|bid|bidder|adexp|adimage|adstore|adtracker|adsapi|"
    r"appadapi|adproxy|adsmart|adlink|adshow|adtrack|adim|dspsdk|adwbs|"
    r"adbehavior|mvads|ykad|adse|adsmind|mqqad|adsgroup|adsrich|adui|adsfs|"
    r"webstat|tongji|count|counter|logs?|applog|stat|stats|smetrics|tracklog|"
    r"track|metrics|logreport|statistic|statistics|webanalytics)[0-9]*[.-]"
)
mixed_label = re.compile(
    r"(^|[.-])(cdn|images?|img|pic|pics|js|jquery|static|statics|res|resource|"
    r"assets|files?|icons|font|app|game|vpic|wximg|www|m|mail|news|store|"
    r"search|media|play|player|vod|live|music|video|audio|vodplayer|drm|"
    r"launcher|browser|miniapp|api|dns|httpdns|hdns|gslb|doh|stun|ntp|"
    r"account|device|identity|safe|verify|upgrade|install|dl|down|"
    r"msg|im|policy|pay|sec|vip|chat|share|redirect|link|open|go|"
    r"cfg|conf|config|sdkconfig|sdkinit|init|p2p|pcdn|admin|portal|"
    r"notify|oss|svc|support|help|shop|docs|member|order|forms|click|widgets|"
    r"email|dispatcher|corp|market|alert|bill|manage|message|list|feedback|info|"
    r"goto|solutions|sso|trade|ent|dynamic|cms|data|appstore)[0-9]*[.-]"
)
unsafe_extra = re.compile(
    r"config|sdkinit|admin|passport|captcha|secure|verify|safety|cloudscan|p2p|pcdn|"
    r"upgrade|mssdk|tpns|httpdns|apidns|notification|browser|softdl|"
    r"(^|[.-])(cfg|mpcfg|alert|forms|dns|down[0-9]*[a-z]?|driver|test|"
    r"startup|conf|auth|sso|launch(er)?|docs|otp|identity|cdnjs|callback|"
    r"login|session|pay|payment|checkout|passport|sms|captcha|push|account|"
    r"license|token|redirect|signin|oauth|wallet|support|verification|orders?)[.-]"
)


def extra_ads(awa, lite, anti, light, public, existing):
    # Existing narrower entries must not be widened by a new parent.
    parents_in_use = {p for h in existing for p in parents(h)}
    # Explicit analytics subdomains only. No parent promotion.
    tracking = {x for x in anti & light if x.startswith(("smetrics.", "webanalytics."))}
    pool = awa | (lite & (anti | light)) | tracking
    chosen = set()
    for host in pool:
        if hit(host, existing):
            continue
        parent = host.partition(".")[2]
        marked = delivery_label.search(host) or adlabel.search(host)
        if ("." not in parent or parent in public or "*." + parent in public
                or host in parents_in_use or host in reject_exclusions
                or host in public
                or not re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", host)
                or protected_block(host) or host in verified_sdk
                or host in reviewed_ads or host in mobile_ad_hosts
                or host in pcdn or host.startswith(("public.", "review.", "qzs."))):
            audit.add("hold expansion " + host)
            continue
        # A generic short prefix is weak evidence on ordinary sites.
        short = len(host.split(".", 1)[0]) <= 2
        if not marked and (
            mixed_label.search(host) or hit(host, shared_services)
            or (host not in awa and host not in anti)
            or (host in awa and host not in anti and host not in light)
            or (short and host not in awa and host not in light)
        ):
            audit.add("hold mixed " + host)
            continue
        audit.discard("hold ambiguous " + host)
        chosen.add(domain(host))
    return chosen


def enrich():
    def lines(key):
        return (cache / key).read_text().splitlines()

    public = {
        x.encode("idna").decode() for x in lines("psl") if x and not x.startswith("//")
    }
    check(
        len(public) > 9000 and {"cn", "com.cn", "github.io", "co.uk"} <= public,
        "public suffix reference",
    )

    def unsafe(x):
        return "." not in x or x in public or "*." + x.split(".", 1)[1] in public

    cn = rules["ChinaDomain", "suffix"]
    foreign = set()
    for raw, tags in expand("geolocation-!cn"):
        if "@cn" in tags or raw.startswith(("keyword:", "regexp:")):
            continue
        root = raw.removeprefix("domain:").removeprefix("full:")
        if "." in root:
            foreign.add(root)
    foreign_parents = {p for x in foreign for p in parents(x)}
    accelerated = set()
    for row in lines("accelerated"):
        row = clean(row)
        if not row:
            continue
        m = re.fullmatch(r"server=/([a-z0-9.-]+)/[0-9.]+", row)
        check(m, row)
        x = m[1]
        if re.search(
            r"(chatgpt|openai|claude|google|youtube|whatsapp|github|facebook|instagram|telegram|jsdelivr)",
            x,
        ):
            audit.add("hold brand " + x)
            continue
        if (
            unsafe(x)
            or hit(x, protected + guard)
            or hit(x, foreign)
            or x in foreign_parents
        ):
            audit.add("hold accelerated " + x)
            continue
        accelerated.add(domain(x))
    check(90000 <= len(accelerated) < 160000, "accelerated source size")
    cn.update(accelerated)
    for x in cn.copy():
        if (unsafe(x) and x not in {"edu.cn", "gov.cn", "mil.cn"}) or hit(
            x, guard + protected
        ):
            cn.remove(x)
            audit.add("hold direct " + x)
    anti = lines("anti")
    lite = lines("lite")
    awa = lines("awa")

    def checked(rows, marker, comment):
        data = {
            x.strip().lower() for x in rows if x.strip() and not x.startswith(comment)
        }
        total = next(int(x[len(marker) :]) for x in rows if x.startswith(marker))
        check(
            sum(1 for x in rows if x.strip() and not x.startswith(comment)) == total,
            (marker, len(data), total),
        )
        return data

    anti = checked(anti, "#TOTAL_LINES=", "#")
    lite = checked(lite, "! Blocked domains:", "!")
    awa = checked(awa, "!Total lines:", "!")
    awa = {x[2:-1] for x in awa if re.fullmatch(r"\|\|[a-z0-9.-]+\^", x)}
    check(
        len(anti) > 70000 and len(awa) > 600 and len(lite) > 3500,
        "truncated ad sources",
    )
    light = lines("light")
    check(not any(x.startswith("@@") for x in light), "review new exceptions")
    records = checked(
        [x for x in light if not x.startswith("[")], "! Number of entries:", "!"
    )
    light = {x[2:-1] for x in records if re.fullmatch(r"\|\|[a-z0-9.-]+\^", x)}
    check(len(light) > 70000, "truncated Light")
    mobile = mobile_ads(anti, awa, lite, light)
    candidates = (anti & (lite | awa | light)) | mobile
    existing = rules["Reject", "suffix"]
    cn_parents = {p for x in cn for p in parents(x)}
    reject_exclusions.update(cn_parents)
    reject_exclusions.update(public)
    for x in existing.copy():
        if (
            unsafe(x)
            or (x in verified_sdk and not (x in anti and x in awa))
            or protected_block(x)
            or x in cn_parents
            or not (hit(x, anti) or hit(x, light) or hit(x, awa) or hit(x, lite))
        ):
            existing.remove(x)
            audit.add("hold base " + x)
    # Explicit ad-serving hosts only. SDK bootstrap and shared CDNs stay protected.
    confirmed = (reviewed_ads & anti & light & awa & lite) | mobile
    confirmed.update(verified_sdk & anti & awa)
    # Individually reviewed ad assets. Do not generalize to the CDN parent.
    assets = set("adsfile.bssdlbig.kugou.com adsfilebssdlbig.ali.kugou.com adsfileretry.service.kugou.com adsfs.heytapimage.com nadvideo2.baidu.com".split())
    launches = {"adlaunch.moji.com", "adpublish.ydstatic.com"}
    confirmed.update(assets & anti & lite & awa)
    confirmed.update(launches & anti & lite & light)
    # Keep only individually corroborated requests when the CDN root is shared.
    confirmed.update(
        x
        for x in candidates
        if re.fullmatch(
            r"(?:api-access|gromore|log-api)\.pangolin-sdk-toutiao(?:-b|[1-5])?\.com", x
        )
    )
    for x in sorted(candidates):
        if x in verified_sdk and x not in confirmed:
            audit.add("hold sdk " + x)
            continue
        if x in existing:
            continue
        if unsafe(x) or protected_block(x) or x in cn_parents:
            audit.add("hold risk " + x)
            continue
        signal = adlabel.search(x) or re.search(
            r"(^|[.-])(adreq|adload|adtrack|adks|adstextview|addata|adsconfig|adstats|admgr|adpush|adsrv|adserv|adreport|appsflyersdk|applog|appmeasurement|logreport|umengacs|umengjmacs|applovin|growingio|bugly|splashad|commercial|clicktrack|gdtimg|trace|metrics|analysis|tracing|crashreport|statistic|statistics|datacollection|adsmogo|adsp|adslot|adunion|adsense|adchoice|admob|mobads|adsdata)([0-9]*[.-]|$)",
            x,
        )
        if (
            x not in pcdn
            and x not in confirmed
            and (not signal or x.startswith(("public.", "review.", "qzs.")))
        ):
            if x in lite or x in awa:
                audit.add("hold ambiguous " + x)
            continue
        existing.add(domain(x))
    extra = extra_ads(awa, lite, anti, light, public, existing)
    existing.update(extra)
    for host in extra:
        sources = ",".join(k for k, src in (("awa", awa), ("anti", anti),
                           ("lite", lite), ("light", light)) if host in src)
        audit.add(f"extra candidate {host} {sources}")
    check(pcdn <= existing, "check PCDN sources")
    print("eligible CN", len(accelerated), "ad corroboration", len(candidates), "extra", len(extra))




def voice_time(data):
    raw = data.get("creationTime")
    check(isinstance(raw, str) and "T" in raw, "voice creationTime missing")
    stamp = datetime.fromisoformat(raw)
    check(stamp.utcoffset() == timedelta(0), "voice creationTime must be UTC")
    return stamp


def voice_hosts(data):
    # A wider prefix could route unrelated cloud services through AI on iOS.
    check(isinstance(data, dict), "voice schema")
    voice_time(data)
    rows = data.get("prefixes")
    check(isinstance(rows, list), "voice prefixes")
    hosts = set()
    for item in rows:
        check(set(item) == {"ipv4Prefix"}, "review new voice schema")
        n = ip.IPv4Network(item["ipv4Prefix"])
        check(n.prefixlen == 32 and n.is_global and not n.is_multicast, n)
        hosts.add(str(n))
    check(len(hosts) == len(rows) and 730 <= len(hosts) <= 990,
          ("review voice source", len(hosts), len(rows)))
    return hosts


def validate_voice(data, fetched, prior=P("previous")):
    new = voice_hosts(data)
    stamp = voice_time(data)
    check(stamp <= datetime.fromisoformat(fetched) + timedelta(minutes=5),
          "voice creationTime later than fetch")
    archive = prior / "voice-source.json"
    if not archive.exists():
        counts = prior / "counts.json"
        check(not counts.exists() or "AI.ipv4" not in json.loads(counts.read_text()),
              "missing prior voice source")
        return new
    previous = json.loads(archive.read_text())
    old = voice_hosts(previous)
    before = voice_time(previous)
    check(stamp >= before, "voice source rolled back")
    check(stamp != before or new == old, "voice members changed without a new timestamp")
    # A small net change can hide a large replacement. Compare individual hosts.
    lost = len(old - new)
    check(100 * lost <= 5 * len(old), f"review voice loss: {lost}/{len(old)} hosts")
    return new


def subscription_digest(data):
    # Only the generation time is volatile. Keep source, count, icons and file split.
    stable = re.sub(rb"^# \d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z \| ", b"# ", data, count=1)
    return hashlib.sha256(stable).hexdigest()


ai_backends = {
    "cloudcode-pa.googleapis.com": "cloudcode-pa.googleapis.com",
    "cloudaicompanion.googleapis.com": "cloudaicompanion.googleapis.com",
    "files.oaiusercontent.com": "oaiusercontent.com",
    "cdn.oaistatic.com": "oaistatic.com",
    "ws.chatgpt.com": "chatgpt.com",
    "chatgpt.livekit.cloud": "chatgpt.livekit.cloud",
    "api.openai.com": "openai.com",
    "api.anthropic.com": "anthropic.com",
    "claudeusercontent.com": "claudeusercontent.com",
}


def check_ai_backends(taken):
    for host, suffix in ai_backends.items():
        check(hit(host, taken) == suffix and taken.get(suffix) == "AI",
              "AI backend lost or misrouted: " + host)


def audit_blocks():
    # Classifier decisions about individual hosts do not override parent blocks.
    blocked = rules["Reject", "suffix"]
    dedicated = {
        "static.doubleclick.net": "doubleclick.net",
        "securepubads.g.doubleclick.net": "doubleclick.net",
        "static.ads-twitter.com": "ads-twitter.com",
        "sdk.adx.adwangmai.com": "adx.adwangmai.com",
    }
    for row in sorted(audit):
        if not row.startswith(("hold risk ", "hold ambiguous ", "hold sdk ")):
            continue
        host = row.split()[-1]
        parent = hit(host, blocked)
        if parent:
            audit.add(f"effective reject {host} via {parent}")
            if row.startswith(("hold risk ", "hold sdk ")):
                check(dedicated.get(host) == parent,
                      f"review blocked child {host} via {parent}")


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
                if item.startswith("full:"):
                    # Never turn a new exact match into an unrestricted suffix.
                    host = item[5:].rstrip(".")
                    full_hosts.add((g, host))
                    if g in ("AI", "Meta"):
                        audit.add(f"review {g} {host}")
                    continue
                if item.startswith(("regexp:", "keyword:")):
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
    enrich()
    fetched = json.loads((cache / "lock.json").read_text())["voice"][1]
    rules["AI", "ipv4"].update(validate_voice(json.loads((cache / "voice").read_text()), fetched))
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
            check(g in groups and (k in ["suffix", "ipv4", "ipv6", "keyword"]
                                    or (k == "exact" and g in exact_groups)), p)
            for x in map(clean, p.read_text().splitlines()):
                if not x:
                    continue
                if k in ("suffix", "exact"):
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


def exact_audit(taken):
    """Compare every DLC full: entry to resolved membership, without guessing ownership."""
    rows = []
    for group, host in sorted(full_hosts):
        parent = hit(host, taken)
        owner = taken.get(parent)
        if not owner:
            state = "review"
        elif owner != group:
            state = "other"
        elif parent == host and host in rules[group, "exact"]:
            state = "exact"
        elif parent in rules[group, "exact"]:
            state = "arrs-only"
        else:
            state = "covered"
        rows.append(f"{group} {state} {host} {owner or '-'} {parent or '-'}")
    return rows


def resolve():
    # An upstream reverting full: to suffix must not broaden a reviewed pin.
    for g in exact_groups:
        rules[g, "suffix"].difference_update(rules[g, "exact"])
    taken = {}
    ancestors = set()
    non_ad = set()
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
                and x not in non_ad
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
                if g != "Reject":
                    non_ad.update(parents(x))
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
    # ARRS can only use suffixes. Every approved exact host must be safe even
    # with that broader interpretation. Reject overlaps instead of dropping pins.
    for g in sorted(exact_groups):
        for x in sorted(rules[g, "exact"]):
            check(x.count(".") >= 2 and x not in guard and x not in protected
                  and not hit(x, taken) and x not in ancestors, ("exact conflict", g, x))
            taken[x] = g
            ancestors.update(parents(x))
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
        if k in ("suffix", "exact"):
            check(not hit(x, rules[g, "exact"]), x)
            S = rules[g, "suffix"]
            check(not hit(x, S) and not any(w in x for w in rules[g, "keyword"]), x)
        if k.startswith("ipv"):
            check(not any(ip.ip_network(x).overlaps(ip.ip_network(y)) for y in S), x)
    return taken


def check_downloads(taken):
    # Domain identity is tested separately from client-specific IP fallback.
    targets = "iosapps.itunes.apple.com osxapps.itunes.apple.com swcdn.apple.com oscdn.apple.com updates.cdn-apple.com updates-http.cdn-apple.com apps.mzstatic.com download.windowsupdate.com dl.delivery.mp.microsoft.com download.visualstudio.microsoft.com b.c2r.ts.cdn.office.net f.c2r.ts.cdn.office.net assets1.xboxlive.cn".split()
    targets += [f"is{i}-ssl.mzstatic.com" for i in range(1,6)]
    for host in targets:
        check(taken.get(hit(host,taken))=="ChinaDomain",host)
    for host in "apple.com itunes.apple.com apps.apple.com appleid.apple.com guzzoni.apple.com apple-relay.apple.com apple-relay.cloudflare.com icloud.com apple-cloudkit.com apple-dns.net mzstatic.com cdn-apple.com microsoft.com delivery.mp.microsoft.com office.net windowsupdate.com login.live.com login.microsoftonline.com copilot.microsoft.com copilot.cloud.microsoft bing.com xboxlive.com".split():
        check(taken.get(hit(host,taken)) not in ("Reject","ChinaDomain"),host)
    for host in "config.unityads.unity3d.com config.unityads.unitychina.cn config.unityads.unity.cn webview.unityads.unity3d.com".split():
        check(taken.get(hit(host,taken))!="Reject",host)

def validate(taken):
    check_ai_backends(taken)
    check_downloads(taken)
    for host in ("wide-youtube.l.google.com",
                 "youtube-ui.l.google.com",
                 "youtube.googleapis.com",
                 "youtubeembeddedplayer.googleapis.com",
                 "youtubei.googleapis.com"):
        check(host in rules["Streaming", "exact"], f"missing exact YouTube host {host}")
    final_block_check()
    audit_blocks()
    source = voice_hosts(json.loads((cache / "voice").read_text()))
    check(not rules["AI", "ipv6"] and
          set(map(str, ip.collapse_addresses(map(ip.ip_network, source)))) == rules["AI","ipv4"],
          "AI addresses must exactly equal the official voice list")
    tests = {
        "AI": "chatgpt.com openai.com claude.ai gemini.google.com generativelanguage.googleapis.com grok.com x.ai perplexity.ai cursor.com sora.com",
        "Meta": "muse.ai production.museai.com hatch.ecto1.ai meta-agents-apps.workers.dev meta.ai facebook.com instagram.com fbcdn.net cdninstagram.com whatsapp.com whatsapp.net threads.net threads.com messenger.com",
        "Streaming": "youtube.com googlevideo.com netflix.com spotify.com disneyplus.com",
        "Gaming": "steampowered.com xbox.com playstation.com nintendo.com",
        "Telegram": "telegram.org t.me",
        "Reject": "doubleclick.net google-analytics.com pcdn.xmcdn.com",
        "ChinaDomain": "dpurl.cn shouqianba.com keruyun.com pospal.cn www.95516.com www.unionpay.com pay.weixin.qq.com api.mch.weixin.qq.com baidu.com 12306.cn qq.com steamchina.com alibaba.cdn.steampipe.steamcontent.com",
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
        ("Meta", "31.13.64.1 57.144.0.1 2a03:2880::1"),
        ("Telegram", "149.154.160.1 2001:b28:f23d::1"),
        ("ChinaIP", "223.5.5.5 2400:3200::1"),
    ]:
        for x in map(ip.ip_address, addresses.split()):
            check(
                any(x in ip.ip_network(y) for y in rules[g, "ipv" + str(x.version)]), x
            )
    for (
        x
    ) in "baidustatic.com bootcdn.cn bootcss.com www.12306.cn login.taobao.com mapi.m.jd.com api.github.com weixin.qq.com alipay.com api.mch.weixin.qq.com fastly.jsdelivr.net graph.instagram.com".split():
        check(not hit(x, rules["Reject", "suffix"]), x)
    for (
        x
    ) in "dl.steam.clngaa.com client-update.queniuqe.com bootcdn.cn baidustatic.com bootcss.com".split():
        check(taken.get(hit(x, taken)) == "ChinaDomain", x)
    for x in pcdn:
        check(taken.get(hit(x, taken)) == "Reject", x)
    for x in guard + protected:
        check(not hit(x, rules["ChinaDomain", "suffix"]), x)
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


def ipv6_repack(name, old, new):
    """Permit only bounded CN IPv6 regrouping. Both sets must be canonical."""
    if name != "ChinaIP.ipv6" or not old or not new:
        return False
    if max(len(old - new), len(new - old)) * 100 > 35 * len(old):
        return False
    def ranges(rows):
        return sorted(map(ip.IPv6Network, rows))
    a, b = ranges(old), ranges(new)
    for nets in (a, b):
        if any(not net.is_global for net in nets) or list(ip.collapse_addresses(nets)) != nets:
            return False
    # No disjoint new prefix or wholly missing prefix, even a tiny one.
    for left, right in ((a, b), (b, a)):
        i = 0
        for net in left:
            while i < len(right) and right[i].broadcast_address < net.network_address:
                i += 1
            if i == len(right) or not right[i].overlaps(net):
                return False
    before, after, union = [sum(n.num_addresses for n in group)
                            for group in (a, b, ip.collapse_addresses(a + b))]
    return max(union - before, union - after) * 200 <= before


def emit():
    icon_data=P("icons/icons.json").read_bytes()
    icons=json.loads(icon_data)
    write("icons.sha256",[hashlib.sha256(icon_data).hexdigest()])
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
        exact = sorted(rules[g, "exact"])
        if exact:
            counts[g + ".exact"] = len(exact)
            write(f"text/{g}.exact", exact)
            rows.extend(f"2, {host}" for host in exact)
            providers["domain"].extend(exact)
        check(rows, g)
        src = {
            "AI": "v2fly/DLC + openai.com/chatgpt-voice.json (IP rules apply to all ports)",
            "Meta": "v2fly/DLC + Loyalsoldier/geoip CC BY-SA 4.0",
            "Telegram": "v2fly/DLC + core.telegram.org",
            "ChinaIP": "gaoyifan/china-operator-ip",
            "Protect": "local policy",
            "ChinaDomain": "V2Fly + felixonmars",
            "Reject": "V2Fly + anti-AD + AWAvenue + 217heidai + HaGeZi (GPL-3.0)",
        }.get(g, "v2fly/DLC")
        title = "ChinaDomain-Full" if g == "ChinaDomain" else g
        check(g == "ChinaDomain" or len(rows) <= 100000, title)
        write(
            f"anywhere/{title}.arrs",
            [
                f"# {lock['dlc'][1]} | {src} | overrides | {len(rows)}",
                f"name = {title}",
                f"icon-light = {icons[g]['light']}",
                f"icon-dark = {icons[g]['dark']}",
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
    for name, n in old.items():
        diff = abs(counts.get(name, 0) - n)
        if diff > n * 0.05:
            print("::warning::", name, n, counts.get(name))
        check(name in counts and (
            diff <= max(1, n * 0.15)
            or (name == "ChinaIP.ipv6" and base.exists()
                and ipv6_repack(name, set((base.parent / "text" / name).read_text().splitlines()),
                                set((out / "text" / name).read_text().splitlines())))
        ), (name, n, counts.get(name)))
    for filename, data in [("counts.json", counts), ("lock.json", lock)]:
        write(filename, [json.dumps(data, indent=2, sort_keys=True)])
    write("audit.txt", sorted(audit))
    write("exact-audit.txt", exact_audit({
        x: g for g in groups for k in ("suffix", "exact") for x in rules[g, k]
    }))
    from guard import review_targets
    write("review.txt", review_targets(audit, rules["AI", "suffix"] | rules["Meta", "suffix"]))
    write("anywhere.sha256", [
        subscription_digest(f.read_bytes()) + "  anywhere/" + f.name
        for f in sorted((out / "anywhere").glob("*.arrs"))
    ])
    shutil.copytree("licenses", out / "licenses")
    shutil.copy("NOTICE.md", out)
    config(cmds, core)
    shutil.copy(cache / "voice", out / "voice-source.json")
    shutil.copy(cache / "official", out / "telegram-source.txt")
    bootstrap()


def bootstrap():
    """Bundle first-start files from this build only. No device configuration."""
    files = [out / name for name in ("remote-mrs.yaml", "example-mrs.yaml",
                                     "counts.json", "NOTICE.md")]
    files.extend(sorted((out / "mihomo").glob("*.mrs")))
    files.extend(sorted((out / "licenses").glob("*")))
    sums = []
    # Explicit ZipInfo keeps timestamps and permissions independent of the runner.
    with ZipFile(out / "bootstrap-mrs.zip", "w") as archive:
        for f in files:
            name = f.relative_to(out).as_posix()
            data = f.read_bytes()
            archive.writestr(ZipInfo(name), data)
            sums.append(hashlib.sha256(data).hexdigest() + "  " + name)
        archive.writestr(ZipInfo("SHA256SUMS"), "\n".join(sums) + "\n")


def residential_guards():
    # Offline copies only deny a miss. Routing and updates stay with the main providers.
    def inline(behavior, values):
        check(values, "empty residential guard")
        return dict(type="inline", behavior=behavior, payload=sorted(values))

    return {
        "Guard-hosts": inline("domain", {
            "+." + x for g in ("AI", "Meta") for x in rules[g, "suffix"]
        }),
        "Guard-voice": inline("ipcidr", rules["AI", "ipv4"]),
        "Guard-meta": inline("ipcidr", rules["Meta", "ipv4"] | rules["Meta", "ipv6"]),
    }


def routing_rules(providers):
    """Keep primary rules individually visible. Share only UDP fallback checks."""
    ruleset = []
    used = set()
    ai, default = "🤖 AI", "🚀 默认"

    def match(key):
        used.add(key)
        suffix = ",no-resolve" if providers[key]["behavior"] == "ipcidr" else ""
        return f"RULE-SET,{key}{suffix}"

    def route(condition, policy):
        # no-resolve goes after the policy in a standalone RULE-SET.
        tail = ",no-resolve" if condition.endswith(",no-resolve") else ""
        ruleset.append(condition.removesuffix(tail) + "," + policy + tail)

    def services(entries, port=None):
        tests = []
        for key, target in entries:
            test = match(key)
            tests.append(test)
            if port:
                test = f"AND,((NETWORK,UDP),(DST-PORT,{port}),({test}))"
            route(test, target)
        # Only matching UDP may switch groups. Never fall through to ChinaIP.
        scope = "OR,((" + "),(".join(tests) + "))" if len(tests) > 1 else tests[0]
        limit = f",(DST-PORT,{port})" if port else ""
        fallback = f"AND,((NETWORK,UDP){limit},({scope}))"
        route(fallback, default)
        route(fallback, "REJECT")

    services([("AI-domain", ai), ("Meta-domain", ai), ("Guard-hosts", ai)])
    services([("Telegram-domain", "📲 Telegram"), ("Streaming-domain", "🎬 流媒体"),
              ("Gaming-domain", "🎮 游戏")])
    route(match("Protect-domain"), default)
    route(match("Protect-domain"), "REJECT")
    route(match("Reject-domain"), "REJECT")
    for root in ("google.com", "googleapis.com", "googleusercontent.com", "gstatic.com"):
        route("DOMAIN-SUFFIX," + root, default)
        route("DOMAIN-SUFFIX," + root, "REJECT")
    route(match("ChinaDomain-domain"), "DIRECT")
    services([("AI-ipcidr", ai), ("Guard-voice", ai)], port=3478)
    services([("Meta-ipcidr", ai), ("Guard-meta", ai)])
    services([("Telegram-ipcidr", "📲 Telegram")])
    route(match("ChinaIP-ipcidr"), "DIRECT")
    route("MATCH", default)
    route("MATCH", "REJECT")
    check(used == set(providers), ("unrouted provider", set(providers) - used))
    return ruleset


def config(cmds, core):
    for fmt in ["yaml", "mrs"]:
        providers = residential_guards()
        for g, b, stem in cmds:
            key = P(stem).name
            ext = "yaml" if b == "classical" else fmt
            providers[key] = dict(
                type="file", behavior=b, format=ext, path="./" + stem + "." + ext
            )
        routing = routing_rules(providers)
        cfg = {"rule-providers": providers, "rules": routing}
        write(
            "example-" + fmt + ".yaml", [json.dumps(cfg, ensure_ascii=False, indent=2)]
        )
        remote = {}
        for key, info in providers.items():
            if info["type"] == "inline":
                remote[key] = info
                continue
            remote[key] = dict(
                info,
                type="http",
                interval=86400,
                url="https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/"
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
            for n in ("🚀 默认", "🤖 AI", "📲 Telegram", "🎬 流媒体", "🎮 游戏")
        ]
        test = out / "test.yaml"
        test.write_text(json.dumps(cfg, ensure_ascii=False))
        subprocess.run(
            [core, "-t", "-d", str(out.resolve()), "-f", str(test.resolve())],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        test.unlink()
    (out / "cache.db").unlink(missing_ok=True)


if __name__ == "__main__":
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
