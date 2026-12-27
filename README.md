# Universal Rules · v1.3.0

Anywhere 与 mihomo 共用的分流数据。节点只在客户端选择。每天北京时间 09:17 构建，全部检查通过才将同一提交原子推送至 dist 与 live。订阅使用 live，dist 用于对照审计。

**Anywhere**　现有订阅刷新即可，名称、图标和分组不变。AI 和 Meta 选同一住宅出口，内置 ChatGPT、Claude 若已指定出口也要与它们一致。AI 的语音 IP 匹配所有端口。新订阅首选 GitHub Raw。切换时避免启用两份同名订阅。[当前条数](https://github.com/marloweeeeeee/universal-rules/blob/live/counts.json) 中 AI 的域名数与 IPv4 网段数相加即为手机条数。

**mihomo**　v1.3.0 在住宅出口保护基础上补齐默认组的 UDP 兜底。默认节点不支持 UDP 时，默认组流量会拒绝该次 UDP 请求。国内直连照常。远程规则失效且缓存缺失时，片段内已知的 AI、Meta 域名、Meta 双栈 IP 和语音 UDP 3478 请求会被拒绝，避免走默认组。正常命中仍按原五组分流。升级需要合并整份新版片段的 `rule-providers` 和 `rules`，只刷新旧 provider 无法添加保护。手机升级与家庭网关切换互相独立。[设计与验证](DESIGN.md) · [发布差异](https://github.com/marloweeeeeee/universal-rules/blob/live/changes.txt)

## [在 Anywhere 中导入规则 ↗](https://marloweeeeeee.github.io/universal-rules/index.html)

在 iPhone 或 iPad 上用 Safari 打开导入页，点所需规则右侧的「导入」，在 Anywhere 预览并确认。每次一份。已订阅的规则直接刷新，避免重复添加。AI、Meta 需手动选住宅出口，Reject 选拒绝。若无法唤起 App，可点「复制」后手动添加。

十一份 Anywhere 订阅均内置透明背景的布偶猫图标，浅色与深色共用。已有订阅刷新后即可更新，原有名称与策略保留。

## 国内直连与去广告

**单文件试用**　[导入 ChinaDomain-Full](https://marloweeeeeee.github.io/universal-rules/index.html#ChinaDomain-Full) · [Raw 订阅](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/anywhere/ChinaDomain-Full.arrs)。内容等于下面两份 ChinaDomain 的并集，使用单猫图标，选直连。超过官方文档的十万条上限，请先核对导入和刷新后的条数。完整单集与双分片二选一，ChinaIP 保留。
 
版本 v1.0 增补 Apple 与微软下载主机，收窄 Unity Ads 拒绝范围。已有订阅刷新后生效。手机使用内置国家分流时，如需新增下载规则，请同时启用下面两份 ChinaDomain。核验 Reject 时请检查 adserver.unityads.unity3d.com 已收录、unityads.unity3d.com 整域已移除，不能只看总数。

Reject 在 2026-12-26 扩展了开屏、广告投放和追踪规则，新增的正常业务保护涵盖微信、购物、播放、投屏和设备更新。[筛选方法与首批差异](DESIGN.md#reject-扩容)列出了收录依据和限制。路由器使用 live 远程 provider 时自动拉取，固定快照需另行更新。不要同时叠加旧广告库。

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

### mihomo 首次接入或迁移

1. 下载 [同一版 MRS 首次加载包](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/bootstrap-mrs.zip)，在临时目录解压，在解压目录执行 `sha256sum -c SHA256SUMS` 或 macOS 的 `shasum -a 256 -c SHA256SUMS`。任何文件缺失或失败都保留原配置。
2. 在候选配置目录保留包内 `mihomo/` 的相对路径。自动更新用 `remote-mrs.yaml`，固定快照用 `example-mrs.yaml`，二选一。它们都是片段，保留原 LAN、本机保护、DNS、节点和五个策略组。三份 `Guard-*` 是自动生成的内联规则，无需单独订阅或选节点。
3. 切换前核对实际加载结果。四个住宅 provider 的条数须与包内 `counts.json` 一致，Meta IP 取双栈之和。检查 ChatGPT 上传、Muse、语音 UDP 3478 均命中 AI，GitHub API 走默认，国内支付直连。只通过 `mihomo -t` 无法证明规则已加载。未通过时不要让候选配置接管。

日常仍由 HTTP provider 自动更新。内联保护覆盖导入片段时的快照，日后新增或退役的域名和地址需同步更新片段才能改变保护范围。包内校验用于发现缺件和混版，不能代替来源验证。

### Guard 与发布监测

[查看当前差异](https://github.com/marloweeeeeee/universal-rules/tree/guard-status) · [机器可读报告](https://github.com/marloweeeeeee/universal-rules/blob/guard-status/status.json)

Actions 每天对照已登记的 Guard 和实际发布的 live。AI 与 Meta 域名覆盖变化当次提醒。语音和 Meta 双栈地址的普通变化每三个月集中复核。没有差异不提醒。报告独立保存，不访问设备，不会触发路由器重载。

报告还记录构建、发布、下载验证的结果，以及同一镜像同一路径连续异常至少 20 小时的项目。检查时间取自工作流，规则无变化也会更新。最近七天新增、尚无住宅覆盖的 AI 与 Meta 候选只供复核，详见 [审计方法](DESIGN.md#v130)。

确认已换用完整片段后，只需把 [guard-base.json](guard-base.json) 的 `snapshot` 更新为所用 **live 产物的 40 位提交 SHA**，`confirmed` 填确认日期（北京时间）。版本标签和 main 指向源码，不能作为基准。只刷新 HTTP provider 或 Anywhere 订阅时不改此文件。不要上传路由器配置。

[原始产物与审计](https://github.com/marloweeeeeee/universal-rules/tree/dist) · [设计](DESIGN.md) · [来源与许可](NOTICE.md) · [构建记录](https://github.com/marloweeeeeee/universal-rules/actions)

新订阅优先 GitHub Raw，备用前缀为 `https://cdn.jsdelivr.net/gh/marloweeeeeee/universal-rules@live/` 和 `https://fastly.jsdelivr.net/gh/marloweeeeeee/universal-rules@live/`，保留后面的文件路径。已导入的 URL 不会自动变更。回退时将 Raw 路径中的 live 替换为历史产物提交 SHA，配置内部的每个 provider 也要固定同一 SHA。

发布后的 delivery 任务逐字节核对 Raw 的订阅、provider、远程片段和首次加载包。两个备用 CDN 单独复查订阅、provider 和远程片段，只有 arrs 的生成时间可忽略。差异会触发刷新并在 15 秒、再 45 秒后复查。主源异常标记失败，备用源异常告警，均保留已发布版本。检查仅代表执行节点。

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

每日与 main 推送触发。按分类和类型比较上次成功数量，变化超过 5% 告警，超过 15% 且多于一条阻断，缺类型也阻断。唯一的数量例外是通过双向重叠、地址增减与条目变动三项检查的国内 IPv6 重聚合。语音地址另按单个 IP 比较，损失超过 5% 时复取一次，仍异常就保留旧版。首次使用 baseline.json。检查关键域名、双栈、冲突、格式回读、内核加载和订阅故障。构建失败保留旧版。手机任一分片的名称、图标或内容变化都会触发发布，只有生成时间变化时跳过。

## 误拦处理

[功能保护表](protect-reject.txt) 每行一个公开域名。受保护后缀、它的子域以及可能误拦它的父域不能出现在 Reject。仅解除拦截，正常分流仍然生效。若手工增补与保护冲突，构建将失败。Reject 仅接受域名后缀，避免共享 IP 或关键词扩大拦截范围。内置广告拦截、MITM 和其他规则集需分别核查。
