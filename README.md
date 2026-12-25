# Universal Rules · v1.2

Anywhere 与 mihomo 共用的分流数据。节点只在客户端选择。每天北京时间 09:17 构建，全部检查通过才将同一提交原子推送至 dist 与 live。订阅使用 live，dist 用于对照审计。

**v1.2** 现有 Anywhere 订阅直接刷新。AI 加入 ChatGPT 官方语音地址，继续和 Meta 选择同一住宅出口。手机的 IP 规则覆盖该地址全部端口。Apple 中国区、商户入口、Rockstar 与 YouTube 头像也已调整。[设计与验证](DESIGN.md) · [本次变更](https://github.com/marloweeeeeee/universal-rules/blob/live/changes.txt)

**mihomo 用户** 新版片段增加 AI-ipcidr 和两条仅限 UDP 3478 的组合规则，需同时合并 provider 和 rules。不要把语音 IP 列表直接用作全端口规则。仅更新原有 provider 无法启用新条件。保留现有五组选择、DNS 与局域网配置。

## [在 Anywhere 中导入规则 ↗](https://marloweeeeeee.github.io/universal-rules/index.html)

在 iPhone 或 iPad 上用 Safari 打开导入页，点所需规则右侧的「导入」，在 Anywhere 预览并确认。每次一份。已订阅的规则直接刷新，避免重复添加。AI、Meta 需手动选住宅出口，Reject 选拒绝。若无法唤起 App，可点「复制」后手动添加。

十份 Anywhere 订阅均内置透明背景的布偶猫图标，浅色与深色共用。已有订阅刷新后即可更新，原有名称与策略保留。

## 国内直连与去广告
 
版本 v1.0 增补 Apple 与微软下载主机，收窄 Unity Ads 拒绝范围。已有订阅刷新后生效。手机使用内置国家分流时，如需新增下载规则，请同时启用下面两份 ChinaDomain。核验 Reject 时请检查 adserver.unityads.unity3d.com 已收录、unityads.unity3d.com 整域已移除，不能只看总数。

手机只要增强去广告，刷新原有 Reject 即可。国内长尾直连为可选增强，保留内置中国分流，额外启用 ChinaDomain 与 ChinaDomain-2 并都指定 DIRECT。两份合起来才是完整的自维护域名集。第一份包含原核心域名及部分新增域名，第二份按新增域名首字符分流。不要和其他完整国内列表重复订阅。已明确指定动作的内置服务仍优先。广告子域在同一自定义层按更具体后缀匹配。

路由器继续引用一份 ChinaDomain-domain.mrs 和一份 ChinaIP-ipcidr.mrs。优先使用 MRS 节省设备空间。默认没有修改任何客户端设置。

## 订阅

手机初次只添加 AI、Meta、Reject。前两项绑定同一住宅出口，拒绝集选 REJECT。保留内置国家分流、Telegram 和 YouTube 原选择。其余按需，勿同时叠加旧同类订阅。路由器使用对应策略组，两个格式选一个。

|分类|Anywhere|mihomo YAML|mihomo MRS|路由器|
|---|---|---|---|---|
|AI|[导入](https://marloweeeeeee.github.io/universal-rules/index.html#AI) · [原文件](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/anywhere/AI.arrs)|[domain](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/AI-domain.yaml) / [语音 IP](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/AI-ipcidr.yaml)|[domain](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/AI-domain.mrs) / [语音 IP](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/AI-ipcidr.mrs)|AI|
|Meta|[导入](https://marloweeeeeee.github.io/universal-rules/index.html#Meta) · [原文件](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/anywhere/Meta.arrs)|[domain](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/Meta-domain.yaml) / [ipcidr](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/Meta-ipcidr.yaml)|[domain](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/Meta-domain.mrs) / [ipcidr](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/Meta-ipcidr.mrs)|AI|
|Reject|[导入](https://marloweeeeeee.github.io/universal-rules/index.html#Reject) · [原文件](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/anywhere/Reject.arrs)|[domain](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/Reject-domain.yaml)|[domain](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/Reject-domain.mrs)|REJECT|
|Streaming|[导入](https://marloweeeeeee.github.io/universal-rules/index.html#Streaming) · [原文件](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/anywhere/Streaming.arrs)|[domain](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/Streaming-domain.yaml)|[domain](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/Streaming-domain.mrs)|流媒体|
|Telegram|[导入](https://marloweeeeeee.github.io/universal-rules/index.html#Telegram) · [原文件](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/anywhere/Telegram.arrs)|[domain](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/Telegram-domain.yaml) / [ipcidr](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/Telegram-ipcidr.yaml)|[domain](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/Telegram-domain.mrs) / [ipcidr](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/Telegram-ipcidr.mrs)|Telegram|
|Gaming|[导入](https://marloweeeeeee.github.io/universal-rules/index.html#Gaming) · [原文件](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/anywhere/Gaming.arrs)|[domain](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/Gaming-domain.yaml)|[domain](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/Gaming-domain.mrs)|游戏|
|ChinaDomain|[第一份导入](https://marloweeeeeee.github.io/universal-rules/index.html#ChinaDomain) · [原文件](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/anywhere/ChinaDomain.arrs) / [第二份导入](https://marloweeeeeee.github.io/universal-rules/index.html#ChinaDomain-2) · [原文件](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/anywhere/ChinaDomain-2.arrs)|[domain](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/ChinaDomain-domain.yaml)|[domain](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/ChinaDomain-domain.mrs)|DIRECT|
|ChinaIP|[导入](https://marloweeeeeee.github.io/universal-rules/index.html#ChinaIP) · [原文件](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/anywhere/ChinaIP.arrs)|[ipcidr](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/ChinaIP-ipcidr.yaml)|[ipcidr](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/ChinaIP-ipcidr.mrs)|DIRECT|
|Protect|[导入](https://marloweeeeeee.github.io/universal-rules/index.html#Protect) · [原文件](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/anywhere/Protect.arrs)|[domain](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/Protect-domain.yaml)|[domain](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/Protect-domain.mrs)|默认|

配置片段含全部 provider 和引用顺序。 [MRS 示例](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/remote-mrs.yaml) [YAML 示例](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/remote-yaml.yaml)

合并前保留现有 LAN、本机保护、DNS、节点与策略组，核对组名。示例采用 JSON 兼容 YAML。Protect 是小型例外集，普通海外流量靠 MATCH。局域网和客户端内置分流均不写入订阅。

[原始产物与审计](https://github.com/marloweeeeeee/universal-rules/tree/dist) · [设计](DESIGN.md) · [来源与许可](NOTICE.md) · [构建记录](https://github.com/marloweeeeeee/universal-rules/actions)

新订阅优先 GitHub Raw，备用前缀为 `https://cdn.jsdelivr.net/gh/marloweeeeeee/universal-rules@live/` 和 `https://fastly.jsdelivr.net/gh/marloweeeeeee/universal-rules@live/`，保留后面的文件路径。已导入的 URL 不会自动变更。回退时将 Raw 路径中的 live 替换为历史产物提交 SHA，配置内部的每个 provider 也要固定同一 SHA。

发布后的 delivery 任务对照 GitHub live 检查三个渠道的订阅、provider 和远程片段，按文件验证 SHA-256。CDN 不一致会尝试刷新一次并复查，仍不一致会告警。主源验证失败时单独标记分发异常，已发布版本仍保留。详情见 Actions 摘要，检查仅代表执行节点。

## 维护

常规增补只编辑 add 或 remove。AI 的 IP 专用于官方语音清单，禁止手工拓宽。文件名为 分类.类型，例如 add/Meta.suffix 和 remove/AI.suffix。每行一条，可用 # 注释。类型支持 suffix、ipv4、ipv6、keyword。关键词会匹配任意子串，默认不用。墓碑按同类同值删除，父域或更宽 CIDR 仍覆盖时构建失败。不要提交私人域名、账号、节点、日志或 token。

Linux x86_64，Python 3.12+、curl、gzip。运行以下命令。

```sh
set -e
bash core.sh
export MIHOMO=.cache/mihomo
python3 -m unittest
python3 sync.py
python3 build.py
python3 verify.py
python3 changes.py
python3 replay.py
```

candidate/ 包含可读 text、anywhere、mihomo、counts.json、audit.txt 和 lock.json。复现某次产物时检出当次发布说明中的源提交，把该 dist 快照的 telegram-source.txt 与 voice-source.json 分别复制到 .cache/official 与 .cache/voice，改用 python3 sync.py 路径/lock.json --locked。输入摘要不一致会停止。编译器固定版本与 SHA-256。

每日与 main 推送触发。按分类和类型比较上次成功数量，变化超过 5% 告警，超过 15% 且多于一条阻断，缺类型也阻断。首次使用 baseline.json。检查关键域名、双栈、冲突、格式回读及内核加载。构建失败保留旧 dist。只在输出发生有效变化时提交。若上游改版，先核查差异，避免直接放宽阈值。

## 误拦处理

[功能保护表](protect-reject.txt) 每行一个公开域名。受保护后缀、它的子域以及可能误拦它的父域不能出现在 Reject。仅解除拦截，正常分流仍然生效。若手工增补与保护冲突，构建将失败。Reject 仅接受域名后缀，避免共享 IP 或关键词扩大拦截范围。内置广告拦截、MITM 和其他规则集需分别核查。
