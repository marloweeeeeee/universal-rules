"""Exercise actual rule selection in a loopback-only mihomo process."""
import json
import http.client
import http.server
import shutil
import threading
from pathlib import Path
import os
import socket
import secrets
import subprocess
import tempfile
import time
from build import check, out, mobile_ad_hosts

cases = {
    "🤖 AI": "chatgpt.com api.openai.com cdn.oaistatic.com files.oaiusercontent.com ws.chatgpt.com chatgpt.livekit.cloud api.anthropic.com claude.ai claudeusercontent.com gemini.google.com generativelanguage.googleapis.com grok.x.com perplexity.ai cursor.com sora.com muse.ai production.museai.com hatch.ecto1.ai meta-agents-apps.workers.dev meta.ai graph.facebook.com graph.instagram.com web.whatsapp.com threads.net 31.13.64.1 57.144.0.1 2a03:2880::1",
    "📲 Telegram": "api.telegram.org t.me 149.154.160.1 2001:b28:f23d::1",
    "🎬 流媒体": "www.youtube.com youtubei.googleapis.com youtube.googleapis.com youtubeembeddedplayer.googleapis.com wide-youtube.l.google.com youtube-ui.l.google.com yt3.ggpht.com i.ytimg.com r1.googlevideo.com netflix.com spotify.com disneyplus.com",
    "🎮 游戏": "store.steampowered.com socialclub.rockstargames.com rockstargames.com rsg.sc user.auth.xboxlive.com xsts.auth.xboxlive.com xbox.com playstation.com nintendo.com",
    "🚀 默认": "google.com www.google.com probe.youtubei.googleapis.com other.googleapis.com api.github.com raw.githubusercontent.com other.workers.dev other.livekit.cloud notmuse.ai login.microsoftonline.com appleid.apple.com www.apple.com lh3.ggpht.com photo.ggpht.com unknown.invalid",
    "测试直连": "www.apple.com.cn www.icloud.com.cn assets1.xboxlive.cn p0.meituan.net e.dianping.com e.meituan.com waimaie.meituan.com www.dpfile.com xhslink.com pgy.xiaohongshu.com ad.xiaohongshu.com ark.xiaohongshu.com ad.weixin.qq.com ad.oceanengine.com ad.qq.com e.qq.com jzt.jd.com e.kuaishou.com open.e.kuaishou.cn g.click.taobao.com baichuan-sdk.alicdn.com sms.ads.oppomobile.com api.ad.xiaomi.com api.cupid.iqiyi.com mmbiz.qpic.cn www.xiaopeng.com wh.gov.cn hust.edu.cn www.12306.cn login.taobao.com mapi.m.jd.com passport.jd.com api.mch.weixin.qq.com weixin.qq.com alipay.com alipayobjects.com tenpay.com www.bilibili.com douyin.com douyinvod.com xiaohongshu.com xhscdn.com sns-webpic-qc.xhscdn.com edith.xiaohongshu.com www.kugou.com www.ximalaya.com qpic.cn baidustatic.com alicdn.com 360buyimg.com amap.com ctrip.com meituan.com dianping.com cnnic.cn aqara.cn ctldl.windowsupdate.com iosapps.itunes.apple.com swcdn.apple.com download.windowsupdate.com alibaba.cdn.steampipe.steamcontent.com 223.5.5.5 2400:3200::1",
    "REJECT": "doubleclick.net google-analytics.com pcdn.xmcdn.com ad.browser.qq.com ads-video-qc.xhscdn.com adserver.unityads.unity3d.com",
}
cases["🤖 AI"] += " cloudcode-pa.googleapis.com cloudaicompanion.googleapis.com"
cases["测试直连"] += (
    " dpurl.cn www.unionpay.com www.95516.com shouqianba.com keruyun.com pospal.cn"
    " miwifi.com hisense.com hismarttv.com 10086.cn 10010.com"
    " img2.360buyimg.com hybrid.miniapp.taobao.com amdcopen.m.taobao.com"
    " wxa.wxs.qq.com wximg.wxs.qq.com wxsnsdy.tc.qq.com tdc.qq.com"
    " sdkconfig.ad.intl.xiaomi.com sdkconfig.video.qq.com vpic.video.qq.com feed-image.baidu.com"
    " search.ixigua.com client-api.ele.me store.xiaohongshu.com"
    " miniapp.bilibili.com pay.weixin.qq.com pay.jd.com"
)

def port(kind):
    with socket.socket(socket.AF_INET, kind) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]

critical = {"AI-domain", "AI-ipcidr", "Meta-domain", "Meta-ipcidr"}


class Source(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.server.seen.add(self.path)
        body = self.server.responses.get(self.path)
        self.send_response(503 if body is None else 200)
        self.send_header("Content-Length", str(len(body or b"")))
        self.end_headers()
        if body:
            self.wfile.write(body)


def ready(proc, api, tcp, counts, server, requested):
    # A valid config and an open listener do not imply populated rule sets.
    state = {}
    for _ in range(260):
        if proc.poll() is not None:
            break
        conn = http.client.HTTPConnection("127.0.0.1", api, timeout=1)
        try:
            conn.request("GET", "/providers/rules")
            # The controller can respond before the provider registry is populated.
            data = json.loads(conn.getresponse().read()).get("providers") or {}
            state = {k: v["ruleCount"] for k, v in data.items()}
            if counts == state and requested <= server.seen:
                with socket.create_connection(("127.0.0.1", tcp), timeout=1):
                    pass
                return
        except (OSError, http.client.HTTPException):
            pass
        finally:
            conn.close()
        time.sleep(.05)
    raise ValueError(("provider check failed", state, counts, requested-server.seen))


def send_tcp(h, tcp):
    addr = f"[{h}]" if ":" in h else h
    with socket.create_connection(("127.0.0.1", tcp), timeout=2) as sock:
        sock.sendall(f"CONNECT {addr}:443 HTTP/1.1\r\nHost: {addr}:443\r\n\r\n".encode())
        sock.recv(160)
        try:
            sock.sendall(b"test")
            sock.recv(16)
        except (ConnectionResetError, BrokenPipeError):
            pass


def exercise(cfg, root, counts, targets, server, requested):
    tcp = port(socket.SOCK_STREAM)
    api = port(socket.SOCK_STREAM)
    while api == tcp:
        api = port(socket.SOCK_STREAM)
    cfg["mixed-port"] = tcp
    cfg["external-controller"] = f"127.0.0.1:{api}"
    cfg["rules"] = [r.replace(",DIRECT", ",测试直连") for r in cfg["rules"]]
    # Stop a regression here rather than letting an unmatched probe leave the test.
    cfg["proxy-groups"].append(dict(name="unmatched-probe", type="select", proxies=["REJECT"]))
    cfg["rules"].append("MATCH,unmatched-probe")
    cfg["rules"].insert(0, "DOMAIN,replay-ready.invalid,REJECT")
    tunnels = {}
    for mode, h, dest in targets:
        if mode == "UDP":
            p = port(socket.SOCK_DGRAM)
            while p in tunnels or p == tcp:
                p = port(socket.SOCK_DGRAM)
            tunnels[p] = dict(network=["udp"], address=f"127.0.0.1:{p}", target=f"[{h}]:{dest}" if ":" in h else f"{h}:{dest}")
    cfg["tunnels"] = list(tunnels.values())
    path = root / "config.yaml"
    path.write_text(json.dumps(cfg, ensure_ascii=False))
    with tempfile.TemporaryFile() as log:
        proc = subprocess.Popen([os.getenv("MIHOMO", ".cache/mihomo"), "-d", str(root)],
                                stdout=log, stderr=subprocess.STDOUT)
        try:
            ready(proc, api, tcp, counts, server, requested)
            # An open socket can precede the first observable route decision.
            # Only retry this sentinel. Each actual assertion still runs once.
            for _ in range(15):
                send_tcp("replay-ready.invalid", tcp)
                time.sleep(.05)
                if b"--> replay-ready.invalid:443 " in os.pread(log.fileno(), os.fstat(log.fileno()).st_size, 0):
                    break
            else:
                raise ValueError("No routing log after startup")
            for mode, h, dest in targets:
                if mode == "TCP":
                    send_tcp(h, tcp)
            # Keep source ports distinct until all UDP tunnels have been exercised.
            from contextlib import ExitStack
            with ExitStack() as stack:
                for p in tunnels:
                    sock = stack.enter_context(socket.socket(socket.AF_INET, socket.SOCK_DGRAM))
                    sock.sendto(b"test", ("127.0.0.1", p))
                time.sleep(.4)
        except Exception:
            print(os.pread(log.fileno(), 100000, 0).decode()[-1800:])
            raise
        finally:
            proc.terminate()
            proc.wait(timeout=5)
        log.seek(0)
        logs = log.read().decode().splitlines()
    for (mode, h, dest), policy in targets.items():
        lines = [l for l in logs if f"[{mode}]" in l and f"--> {h}:{dest} " in l.replace(f"[{h}]", h)]
        if policy == "silent":
            token = "using 🤖 AI[drop-probe]"
        else:
            token = 'using REJECT"' if policy == "REJECT" else "using "+policy+"[REJECT]"
        check(lines and all(token in l for l in lines), (mode, h, policy, lines or logs[-2:]))


def replay(fmt, server):
    local = json.loads((out / f"example-{fmt}.yaml").read_text())
    remote = json.loads((out / f"remote-{fmt}.yaml").read_text())
    check(local["rules"] == remote["rules"], "remote rule drift")
    providers = local["rule-providers"]
    check(providers.keys() == remote["rule-providers"].keys(), "remote provider drift")
    counts = {}
    for key, info in providers.items():
        entry = remote["rule-providers"][key]
        if info["type"] == "inline":
            check(entry == info, key)
            counts[key] = len(info["payload"])
        else:
            url = "https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/"
            check(entry == dict(info, type="http", interval=86400, url=url+info["path"][2:]), key)
            counts[key] = len((out / "mihomo" / (key+".yaml")).read_text().splitlines()) - 1
    ips = sorted(x["ipv4Prefix"].split("/")[0] for x in
                 json.loads((out / "voice-source.json").read_text())["prefixes"])
    sample = ips[::max(1, len(ips)//6)]
    for scenario in ("file", "fallback", "blocked", "missing", "online", "cold", "warm",
                     "damaged", "cold-fallback", "cold-blocked", "silent"):
        cold = scenario in ("cold", "cold-fallback", "cold-blocked")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            cfg = json.loads(json.dumps(local))
            expected = counts.copy()
            server.responses, server.seen = {}, set()
            requested = set()
            for key, info in providers.items():
                if info["type"] == "inline":
                    continue
                src = out / info["path"]
                dest = root / info["path"]
                dest.parent.mkdir(exist_ok=True)
                if key in critical and (scenario == "missing" or cold):
                    expected[key] = 0
                    if scenario == "missing":
                        continue
                elif scenario != "online":
                    shutil.copyfile(src, dest)
                    os.utime(dest, (1, 1))
                if scenario != "online" and not (key in critical and (cold or scenario in ("warm", "damaged"))):
                    continue
                path = info["path"][1:]
                requested.add(path)
                cfg["rule-providers"][key] = dict(remote["rule-providers"][key], proxy="DIRECT",
                    url=f"http://127.0.0.1:{server.server_port}{path}")
                if scenario == "online":
                    server.responses[path] = src.read_bytes()
                if scenario == "damaged" and key == "Meta-domain":
                    body = src.read_bytes()
                    if fmt == "mrs":
                        server.responses[path] = body[:len(body)//2]
                    else:
                        server.responses[path] = b"\n".join(body.splitlines()[:6])+b"\n"
                        expected[key] = 5

            blocked = scenario in ("blocked", "cold-blocked")
            fallback = scenario in ("fallback", "cold-fallback")
            def selected(group):
                if group == "测试直连":
                    return "REJECT"
                if blocked or (fallback and group != "🚀 默认"):
                    return "tcp-only"
                return "REJECT"

            cfg["proxies"] = [dict(name="tcp-only", type="socks5", server="127.0.0.1", port=9, udp=False)]
            cfg["proxy-groups"] = [dict(name=k, type="select", proxies=[selected(k)])
                                   for k in cases if k != "REJECT"]
            targets = {}
            if scenario == "cold-fallback":
                # A group can disable UDP even when its selected node supports it.
                for group in cfg["proxy-groups"]:
                    if group["name"] not in ("测试直连", "🚀 默认"):
                        group["disable-udp"] = True
                        group["proxies"] = ["REJECT"]
                targets["TCP", "chatgpt.com", 443] = "🤖 AI"
                targets["TCP", "production.museai.com", 443] = "🤖 AI"
            if scenario == "silent":
                # An advertised UDP relay that never responds is still selected.
                # Use an ephemeral loopback receiver. No packets leave the runner.
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sink:
                    sink.bind(("127.0.0.1", 0))
                    sink.settimeout(2)
                    cfg["proxies"].append(dict(name="drop-probe", type="ss", server="127.0.0.1",
                        port=sink.getsockname()[1], udp=True, cipher="aes-128-gcm",
                        password=secrets.token_hex(16)))
                    next(x for x in cfg["proxy-groups"] if x["name"] == "🤖 AI")["proxies"] = ["drop-probe"]
                    targets["UDP", "31.13.64.1", 443] = "silent"
                    exercise(cfg, root, expected, targets, server, requested)
                    check(sink.recvfrom(2048)[0], "relay received no UDP payload")
                print(fmt, scenario, len(targets), "passed", flush=True)
                continue

            default = "REJECT" if blocked else "🚀 默认"
            if not (blocked or fallback):
                for policy, hosts in cases.items():
                    for h in hosts.split():
                        targets["TCP", h, 443] = policy
                targets.update({("TCP", h, 443): "🚀 默认" for h in sample})
                for path in (out / "text").glob("*.exact"):
                    policy = {"Streaming": "🎬 流媒体", "Telegram": "📲 Telegram",
                              "Gaming": "🎮 游戏"}[path.stem]
                    for host in path.read_text().splitlines():
                        targets["TCP", host, 443] = policy
                        targets["TCP", "probe." + host, 443] = "🚀 默认"
            else:
                # A realistic direct overlap must never win when both exits skip UDP.
                cfg["rule-providers"]["direct-probe"] = dict(type="inline", behavior="ipcidr",
                                                              payload=["31.13.64.1/32", "149.154.160.1/32"])
                expected["direct-probe"] = 2
                pos = cfg["rules"].index("RULE-SET,ChinaIP-ipcidr,DIRECT,no-resolve")
                cfg["rules"].insert(pos, "RULE-SET,direct-probe,DIRECT,no-resolve")
            for policy in ("🤖 AI", "📲 Telegram", "🎬 流媒体", "🎮 游戏"):
                for h in cases[policy].split():
                    targets["UDP", h, 443] = default if blocked or fallback else policy
            for h in ("api.github.com", "www.google.com", "unknown.invalid",
                      "other.googleapis.com", "probe.youtubei.googleapis.com", "lh3.googleusercontent.com", "www.gstatic.com"):
                targets["UDP", h, 443] = default
            targets["UDP", "www.12306.cn", 443] = "测试直连"
            targets["UDP", "doubleclick.net", 443] = "REJECT"
            for h in sample:
                targets["UDP", h, 3478] = default if blocked or fallback else "🤖 AI"
                targets["UDP", h, 443] = default
            for dest in (3478, 443):
                targets["UDP", "1.1.1.1", dest] = default
                targets["UDP", "223.5.5.5", dest] = "测试直连"
            exercise(cfg, root, expected, targets, server, requested)
            print(fmt, scenario, len(targets), "passed", flush=True)


if __name__ == "__main__":
    # Upstreams can retire a host. Exercise all reviewed entries actually emitted.
    published = set((out / "text/Reject.suffix").read_text().splitlines())
    sample_ads = set("""
        p1-be-pack-sign.pglstatp-toutiao.com p6-be-pack-sign.pglstatp-toutiao.com
        adstore-1252524079.file.myqcloud.com adstore-index-1252524079.file.myqcloud.com
        adimage.bwton.com adproxy.autohome.com.cn ads-api.vivo.com dsp-x.jd.com
        t-dsp.pinduoduo.com video-dsp.pddpic.com sdk-adx.shanghailingye.cn
        adexp.liftoff.io hc-ssp.sm.cn ad.v6.kuaishou.com ykad-gateway.youku.com
        splashqqlive.gtimg.com adx-core.youku.com
    """.split())
    cases["REJECT"] += " " + " ".join(sorted((mobile_ad_hosts | sample_ads) & published))
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Source) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            for fmt in ("mrs", "yaml"):
                replay(fmt, server)
        finally:
            server.shutdown()
