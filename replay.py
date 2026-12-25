"""Exercise actual rule selection in a loopback-only mihomo process."""
import json
import os
import socket
import subprocess
import tempfile
import time
from build import check, out

cases = {
    "🤖 AI": "chatgpt.com api.openai.com cdn.oaistatic.com claude.ai claudeusercontent.com gemini.google.com generativelanguage.googleapis.com grok.x.com perplexity.ai cursor.com sora.com muse.ai production.museai.com hatch.ecto1.ai meta-agents-apps.workers.dev meta.ai graph.facebook.com graph.instagram.com web.whatsapp.com threads.net 31.13.64.1 57.144.0.1 2a03:2880::1",
    "📲 Telegram": "api.telegram.org t.me 149.154.160.1 2001:b28:f23d::1",
    "🎬 流媒体": "www.youtube.com youtubei.googleapis.com yt3.ggpht.com i.ytimg.com r1.googlevideo.com netflix.com spotify.com disneyplus.com",
    "🎮 游戏": "store.steampowered.com socialclub.rockstargames.com rockstargames.com rsg.sc user.auth.xboxlive.com xsts.auth.xboxlive.com xbox.com playstation.com nintendo.com",
    "🚀 默认": "google.com www.google.com api.github.com raw.githubusercontent.com other.workers.dev notmuse.ai login.microsoftonline.com appleid.apple.com www.apple.com lh3.ggpht.com photo.ggpht.com unknown.invalid",
    "测试直连": "www.apple.com.cn www.icloud.com.cn assets1.xboxlive.cn p0.meituan.net e.dianping.com e.meituan.com waimaie.meituan.com www.dpfile.com xhslink.com pgy.xiaohongshu.com ad.xiaohongshu.com ark.xiaohongshu.com ad.weixin.qq.com ad.oceanengine.com ad.qq.com e.qq.com jzt.jd.com e.kuaishou.com open.e.kuaishou.cn g.click.taobao.com baichuan-sdk.alicdn.com sms.ads.oppomobile.com api.ad.xiaomi.com api.cupid.iqiyi.com mmbiz.qpic.cn www.xiaopeng.com wh.gov.cn hust.edu.cn www.12306.cn login.taobao.com mapi.m.jd.com passport.jd.com api.mch.weixin.qq.com weixin.qq.com alipay.com alipayobjects.com tenpay.com www.bilibili.com douyin.com douyinvod.com xiaohongshu.com xhscdn.com qpic.cn baidustatic.com alicdn.com 360buyimg.com amap.com ctrip.com meituan.com dianping.com cnnic.cn aqara.cn ctldl.windowsupdate.com iosapps.itunes.apple.com swcdn.apple.com download.windowsupdate.com alibaba.cdn.steampipe.steamcontent.com 223.5.5.5 2400:3200::1",
    "REJECT": "doubleclick.net google-analytics.com pcdn.xmcdn.com ad.browser.qq.com ads-video-qc.xhscdn.com adserver.unityads.unity3d.com",
}
udp = ["chatgpt.com", "hatch.ecto1.ai", "31.13.64.1", "telegram.org",
       "149.154.160.1", "youtube.com", "xbox.com"]

def port(kind):
    with socket.socket(socket.AF_INET, kind) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]

def replay(fmt):
    cfg = json.loads((out / f"example-{fmt}.yaml").read_text())
    remote = json.loads((out / f"remote-{fmt}.yaml").read_text())
    check(cfg["rules"] == remote["rules"], "remote rule drift")
    for key, info in cfg["rule-providers"].items():
        entry = remote["rule-providers"][key]
        check(entry["path"] == info["path"] and entry["url"].endswith(info["path"][1:]), key)
    tcp = port(socket.SOCK_STREAM)
    cfg["mixed-port"] = tcp
    cfg["proxies"] = [dict(name="tcp-only", type="socks5", server="127.0.0.1", port=9, udp=False)]
    # A TCP-only group member is used in a separate run to prevent real dials.
    cfg["rules"] = [r.replace(",DIRECT", ",测试直连") for r in cfg["rules"]]
    ips = sorted(x["ipv4Prefix"].split("/")[0] for x in
                 json.loads((out / "voice-source.json").read_text())["prefixes"])
    sample = ips[::max(1, len(ips)//6)]
    for scenario in ("TCP", "blocked", "voice", "other-port"):
        mode = "TCP" if scenario == "TCP" else "UDP"
        target_port = 3478 if scenario in ("voice", "blocked") else 443
        cfg["proxy-groups"] = [
            dict(name=k, type="select", proxies=["tcp-only" if scenario == "blocked" and k not in ("🚀 默认","测试直连") else "REJECT"])
            for k in cases if k != "REJECT"]
        targets = {h: k for k,v in cases.items() for h in v.split()}
        targets.update(dict.fromkeys(sample, "🚀 默认"))
        ports = set()
        if mode == "UDP":
            if scenario == "blocked":
                targets = dict.fromkeys(udp + sample, "REJECT")
            else:
                targets = dict.fromkeys(sample, "🤖 AI" if scenario == "voice" else "🚀 默认")
            targets.update({"1.1.1.1": "🚀 默认", "223.5.5.5": "测试直连"})
            while len(ports) < len(targets):
                ports.add(port(socket.SOCK_DGRAM))
            cfg["tunnels"] = [dict(network=["udp"], address=f"127.0.0.1:{p}", target=f"{h}:{target_port}")
                              for p,h in zip(ports,targets)]
        with tempfile.TemporaryDirectory(dir=out) as tmp, tempfile.TemporaryFile() as log:
            path = (out.resolve() / os.path.basename(tmp) / "test.yaml")
            path.write_text(json.dumps(cfg, ensure_ascii=False))
            proc = subprocess.Popen([os.getenv("MIHOMO",".cache/mihomo"), "-d",str(out.resolve()),"-f",str(path)],
                                    stdout=log, stderr=subprocess.STDOUT)
            try:
                for i in range(150):
                    if proc.poll() is not None:
                        break
                    try:
                        with socket.create_connection(("127.0.0.1",tcp), timeout=1):
                            break
                    except OSError:
                        time.sleep(.05)
                for i in range(300):
                    data = os.pread(log.fileno(), 200000, 0)
                    if all(("Start initial provider "+k).encode() in data for k in cfg["rule-providers"]):
                        break
                    time.sleep(.05)
                time.sleep(5 if fmt == "yaml" else 1)
                if mode == "UDP":
                    for p in ports:
                        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                            sock.sendto(b"test",("127.0.0.1",p))
                else:
                    for h in targets:
                        addr = f"[{h}]" if ":" in h else h
                        with socket.create_connection(("127.0.0.1",tcp),timeout=2) as sock:
                            sock.sendall(f"CONNECT {addr}:443 HTTP/1.1\r\nHost: {addr}:443\r\n\r\n".encode())
                            sock.recv(160)
                            # Ensure the CONNECT tunnel has payload.
                            try:
                                sock.sendall(b"test")
                                sock.recv(16)
                            except (ConnectionResetError, BrokenPipeError):
                                pass
                time.sleep(.45)
            finally:
                proc.terminate()
                proc.wait(timeout=5)
            log.seek(0)
            logs = log.read().decode().splitlines()
            for h, policy in targets.items():
                lines = [l for l in logs if f"[{mode}]" in l and f"--> {h}:{target_port} " in l.replace(f"[{h}]",h)]
                token = 'using REJECT"' if policy == "REJECT" else "using "+policy+"[REJECT]"
                check(lines and all(token in l for l in lines), (mode,h,policy,lines or logs[-2:]))
            print(fmt, scenario, len(targets), "passed")

if __name__ == "__main__":
    for fmt in ("mrs","yaml"):
        replay(fmt)
    (out / "cache.db").unlink(missing_ok=True)
