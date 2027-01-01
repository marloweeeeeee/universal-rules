# Universal Rules · v1.5.1

Anywhere、mihomo 和 sing-box 共用的分流数据。节点只在客户端选择。每天北京时间 09:17 构建，全部检查通过才将同一提交原子推送至 dist 与 live。订阅使用 live，dist 用于对照审计。

**v1.5.1**　YouTube 的五个服务主机在 mihomo 和 sing-box 中精确匹配，Anywhere 仍按原后缀匹配。地址、策略组不变，已订阅 Streaming 的客户端正常刷新即可。[查看精确主机审计](https://github.com/marloweeeeeee/universal-rules/blob/live/exact-audit.txt) · [变更说明](DESIGN.md#v151)

**Anywhere**　国内域名已合并，已使用 ChinaDomain-Full 的用户刷新即可。AI 和 Meta 选同一住宅出口，内置 ChatGPT、Claude 若已指定出口也要与它们一致。AI 的语音 IP 匹配所有端口。新订阅首选 GitHub Raw。切换时避免启用两份同名订阅。[当前条数](https://github.com/marloweeeeeee/universal-rules/blob/live/counts.json) 中 AI 的域名数与 IPv4 网段数相加即为手机条数。

**mihomo**　v1.4.0 保留五个手选组。AI、Meta 优先使用 AI 组。远程条目缺失时，内联 Guard 为已知目标继续选择 AI 组。专用组不支持 UDP 时，仅该 UDP 请求转交默认组。默认组也不支持时拒绝该请求，避免落入国内直连。升级需把新片段的 `rules`、`rule-providers` 一起合并，刷新旧订阅不会改变路由顺序。[设计与验证](DESIGN.md) · [发布差异](https://github.com/marloweeeeeee/universal-rules/blob/live/changes.txt)

## [打开规则集订阅页 ↗](https://marloweeeeeee.github.io/universal-rules/index.html)

[Anywhere](https://marloweeeeeee.github.io/universal-rules/index.html#anywhere) · [mihomo](https://marloweeeeeee.github.io/universal-rules/index.html#mihomo) · [sing-box](https://marloweeeeeee.github.io/universal-rules/index.html#sing-box)。选择客户端、格式与来源，复制所需订阅。已有 Anywhere 和 mihomo 用户无需迁移。

在 iPhone 或 iPad 上用 Safari 打开 Anywhere 页签，点所需规则右侧的「导入」，在 Anywhere 预览并确认。每次一份。已订阅的规则直接刷新，避免重复添加。AI、Meta 需手动选住宅出口，Reject 选拒绝。若无法唤起 App，可点「复制」后手动添加。

九份 Anywhere 订阅均内置透明背景的布偶猫图标，浅色与深色共用。已有订阅刷新后即可更新，原有名称与策略保留。

## 国内直连与去广告

**旧订阅迁移**　ChinaDomain 与 ChinaDomain-2 已停止发布。请导入 ChinaDomain-Full，选择直连，核对导入和手动刷新后的条数，再删除旧分片。保留 ChinaIP。完整域名集超过官方文档的十万条上限，旧客户端可能拒绝导入。
 
版本 v1.0 增补 Apple 与微软下载主机，收窄 Unity Ads 拒绝范围。已有订阅刷新后生效。手机使用内置国家分流时，如需新增下载规则，请启用 ChinaDomain-Full。核验 Reject 时请检查 adserver.unityads.unity3d.com 已收录、unityads.unity3d.com 整域已移除，不能只看总数。

Reject 在 2026-12-26 扩展了开屏、广告投放和追踪规则，新增的正常业务保护涵盖微信、购物、播放、投屏和设备更新。[筛选方法与首批差异](DESIGN.md#reject-扩容)列出了收录依据和限制。路由器使用 live 远程 provider 时自动拉取，固定快照需另行更新。不要同时叠加旧广告库。

手机只要增强去广告，刷新原有 Reject 即可。国内长尾直连为可选增强，保留内置中国分流，额外启用 ChinaDomain-Full 并指定 DIRECT。不要和其他完整国内列表重复订阅。已明确指定动作的内置服务仍优先。广告子域在同一自定义层按更具体后缀匹配。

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
|ChinaDomain|[导入](https://marloweeeeeee.github.io/universal-rules/index.html#ChinaDomain-Full) · [原文件](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/anywhere/ChinaDomain-Full.arrs)|[domain](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/ChinaDomain-domain.yaml)|[domain](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/ChinaDomain-domain.mrs)|DIRECT|
|ChinaIP|[导入](https://marloweeeeeee.github.io/universal-rules/index.html#ChinaIP) · [原文件](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/anywhere/ChinaIP.arrs)|[ipcidr](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/ChinaIP-ipcidr.yaml)|[ipcidr](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/ChinaIP-ipcidr.mrs)|DIRECT|
|Protect|[导入](https://marloweeeeeee.github.io/universal-rules/index.html#Protect) · [原文件](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/anywhere/Protect.arrs)|[domain](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/Protect-domain.yaml)|[domain](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/mihomo/Protect-domain.mrs)|默认|

配置片段含全部 provider 和引用顺序。 [MRS 示例](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/remote-mrs.yaml) [YAML 示例](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/remote-yaml.yaml)

### sing-box 远程规则集

点「添加自定义远程规则集」，粘贴单个 SRS 地址，支持 source 格式时也可选 JSON。同一分类只选一种。建议更新周期设为每天，首次立即更新。导入后在策略里引用，确认新规则生效后停用重复的内置分流。下表为建议匹配顺序，保留局域网直连，最后未命中的流量走默认代理。

|分类|二进制|源文件|建议策略|
|---|---|---|---|
|AI|[SRS](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/sing-box/AI.srs)|[JSON](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/sing-box/AI.json)|AI（住宅优先）|
|Meta|[SRS](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/sing-box/Meta.srs)|[JSON](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/sing-box/Meta.json)|AI（含 Muse）|
|Telegram|[SRS](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/sing-box/Telegram.srs)|[JSON](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/sing-box/Telegram.json)|Telegram|
|Streaming|[SRS](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/sing-box/Streaming.srs)|[JSON](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/sing-box/Streaming.json)|流媒体|
|Gaming|[SRS](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/sing-box/Gaming.srs)|[JSON](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/sing-box/Gaming.json)|游戏|
|Protect|[SRS](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/sing-box/Protect.srs)|[JSON](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/sing-box/Protect.json)|默认代理|
|Reject|[SRS](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/sing-box/Reject.srs)|[JSON](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/sing-box/Reject.json)|拒绝|
|ChinaDomain|[SRS](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/sing-box/ChinaDomain.srs)|[JSON](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/sing-box/ChinaDomain.json)|直连|
|ChinaIP|[SRS](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/sing-box/ChinaIP.srs)|[JSON](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/sing-box/ChinaIP.json)|直连|

AI 的语音网段只匹配 UDP 3478。Meta、Telegram 各自包含域名和双栈 IP。若客户端仅支持域名分流或无法设置优先级，需通过活动日志核对实际匹配。远程规则集只提供匹配条件，mihomo 的 Guard、UDP 回落和手选组不会随文件导入。

### mihomo 首次接入或迁移

1. 下载 [同一版 MRS 首次加载包](https://raw.githubusercontent.com/marloweeeeeee/universal-rules/live/bootstrap-mrs.zip)，在临时目录解压，在解压目录执行 `sha256sum -c SHA256SUMS` 或 macOS 的 `shasum -a 256 -c SHA256SUMS`。任何文件缺失或失败都保留原配置。
2. 在候选配置目录保留包内 `mihomo/` 的相对路径。自动更新用 `remote-mrs.yaml`，固定快照用 `example-mrs.yaml`，二选一。它们都是片段，保留原 LAN、本机保护、DNS、节点和五个策略组。三份 `Guard-*` 是自动生成的内联规则，无需单独订阅或选节点。
3. 切换前核对实际加载结果。四个住宅 provider 的条数须与包内 `counts.json` 一致，Meta IP 取双栈之和。检查 ChatGPT 上传、Muse、语音 UDP 3478 均命中 AI，GitHub API 走默认，国内支付直连。只通过 `mihomo -t` 无法证明规则已加载。未通过时不要让候选配置接管。

日常仍由 HTTP provider 自动更新。内联保护覆盖导入片段时的快照，日后新增或退役的域名和地址需同步更新片段才能改变保护范围。包内校验用于发现缺件和混版，不能代替来源验证。

### UDP 与手动切换

- AI 组平时选固定出口，默认组选可用的代理。不要将这些组指向 DIRECT。UDP 回落不改变组内选择，TCP 仍走原组，同一应用可能同时使用两个出口。
- mihomo 报告节点不支持 UDP 或组设置了 `disable-udp: true` 时，才会继续匹配。声明支持但链路丢包、节点失联、出口被服务拒绝时，需要在对应组手动切换备用节点并重连。默认组和专用组选中同一故障节点时也要另选节点。
- Guard 按目标逐条匹配，无法区分下载失败和上游主动删除。退役目标可能继续命中 AI，需根据差异更新快照。Guard-voice 仅作用于命中语音地址的 UDP 3478。

### Guard 与发布监测

[查看当前差异](https://github.com/marloweeeeeee/universal-rules/tree/guard-status) · [机器可读报告](https://github.com/marloweeeeeee/universal-rules/blob/guard-status/status.json)

Actions 每天对照已登记的 Guard 和实际发布的 live。AI 与 Meta 域名覆盖变化当次提醒。语音和 Meta 双栈地址的普通变化每三个月集中复核。没有差异不提醒。报告独立保存，不访问设备，不会触发路由器重载。

报告还记录构建、发布、下载验证的结果，以及同一镜像同一路径连续异常至少 20 小时的项目。检查时间取自工作流，规则无变化也会更新。最近七天新增、尚无住宅覆盖的 AI 与 Meta 候选只供复核，详见 [审计方法](DESIGN.md#v130)。

确认已换用完整片段后，只需把 [guard-base.json](guard-base.json) 的 `snapshot` 更新为所用 **live 产物的 40 位提交 SHA**，`confirmed` 填确认日期（北京时间）。版本标签和 main 指向源码，不能作为基准。只刷新 HTTP provider 或 Anywhere 订阅时不改此文件。不要上传路由器配置。

[原始产物与审计](https://github.com/marloweeeeeee/universal-rules/tree/dist) · [设计](DESIGN.md) · [来源与许可](NOTICE.md) · [构建记录](https://github.com/marloweeeeeee/universal-rules/actions)

新订阅优先 GitHub Raw，备用前缀为 `https://cdn.jsdelivr.net/gh/marloweeeeeee/universal-rules@live/` 和 `https://fastly.jsdelivr.net/gh/marloweeeeeee/universal-rules@live/`，保留后面的文件路径。已导入的 URL 不会自动变更。回退时将 Raw 路径中的 live 替换为历史产物提交 SHA，配置内部的每个 provider 也要固定同一 SHA。

发布后的 delivery 任务逐字节核对 Raw 的订阅、provider、远程片段和首次加载包。两个备用 CDN 单独复查订阅、provider 和远程片段，只有 arrs 的生成时间可忽略。差异会触发刷新并在 15 秒、再 45 秒后复查。主源异常标记失败，备用源异常告警，均保留已发布版本。检查仅代表执行节点。

## 维护

常规增补只编辑 add 或 remove。AI 的 IP 专用于官方语音清单，禁止手工拓宽。文件名为 分类.类型，例如 add/Meta.suffix 和 remove/AI.suffix。每行一条，可用 # 注释。类型支持 suffix、ipv4、ipv6、keyword。Streaming、Gaming、Telegram 另支持 exact，仅用于已核实业务归属、也可安全兼容 Anywhere 后缀匹配的主机。关键词会匹配任意子串，默认不用。墓碑按同类同值删除，父域或更宽 CIDR 仍覆盖时构建失败。不要提交私人域名、账号、节点、日志或 token。

Linux x86_64，Python 3.12+、curl、gzip、tar、sha256sum。运行以下命令。

```sh
set -e
bash core.sh
export MIHOMO=.cache/mihomo
python3 -m unittest
python3 sync.py
python3 build.py
python3 verify.py
python3 singbox.py
python3 changes.py
python3 replay.py
```

candidate/ 包含可读 text、anywhere、mihomo、sing-box、counts.json、audit.txt 和 lock.json。复现某次产物时检出当次发布说明中的源提交，把该 dist 快照的 telegram-source.txt 与 voice-source.json 分别复制到 .cache/official 与 .cache/voice，改用 python3 sync.py 路径/lock.json --locked。输入摘要不一致会停止。编译器固定版本与 SHA-256。

**发布前验证**　改脚本或规则时先推送到 `preflight/主题名` 分支。查看该提交的 Daily rules，build 必须成功，publish、delivery、Guard 应跳过。检查差异和回放结果，确认后将已验证提交快进到 main。预检不会改订阅或 Guard。正式运行会重新拉取上游，仍需检查交付结果。

每日与 main 推送触发。按分类和类型比较上次成功数量，变化超过 5% 告警，超过 15% 且多于一条阻断，缺类型也阻断。唯一的数量例外是通过双向重叠、地址增减与条目变动三项检查的国内 IPv6 重聚合。语音地址另按单个 IP 比较，损失超过 5% 时复取一次，仍异常就保留旧版。首次使用 baseline.json。检查关键域名、双栈、冲突、格式回读、内核加载和订阅故障。构建失败保留旧版。手机任一订阅的名称、图标或内容变化都会触发发布，只有生成时间变化时跳过。

## 误拦处理

[功能保护表](protect-reject.txt) 每行一个公开域名。受保护后缀、它的子域以及可能误拦它的父域不能出现在 Reject。仅解除拦截，正常分流仍然生效。若手工增补与保护冲突，构建将失败。Reject 仅接受域名后缀，避免共享 IP 或关键词扩大拦截范围。内置广告拦截、MITM 和其他规则集需分别核查。

### 上游暂时不可用时

Actions 查询 Git 分支失败后间隔 5 秒、15 秒重试，再用 GitHub API 查询提交。下载单文件优先 Raw，失败改用 Contents API。

网络请求最终失败时，按来源整体回退，沿用已发布 dist/lock.json 内的原始版本、时间和 SHA-256。GitHub 输入优先从 Actions 缓存恢复，缓存不可用时按旧提交重新下载。Telegram 官方和语音源使用 dist 存档。每项都要与原摘要一致，最多沿用 72 小时，回退会在构建日志中告警。首次部署或缓存缺失且旧提交也不可访问时，构建仍可能失败。

全部来源不可用、旧数据过期、校验失败或内容异常时停止发布。所有产物仍须通过完整检查。锁定复现模式不自动切换版本。
