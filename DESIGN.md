# 设计与取舍

## v1.5.1

上游将五个 YouTube 后缀改成了 `full:`。原生成器跳过了这五个主机，导致 `youtubei.googleapis.com` 落到默认组。mihomo 回放阻止了发布。

- [五个已核实的主机](add/Streaming.exact)由项目显式保留。mihomo 在同一个 domain provider 内使用不带 `+.` 的主机名，sing-box 使用 `domain`。Anywhere 只支持后缀或关键词，沿用这五个主机之前的后缀范围。不会把整个 googleapis.com 纳入流媒体。
- [精确主机审计](https://github.com/marloweeeeeee/universal-rules/blob/live/exact-audit.txt) 按来源分类、状态、主机、实际分类、命中项排列。exact 为精确匹配，covered 为已有后缀覆盖，arrs-only 为只有 Anywhere 的后缀兼容规则覆盖，other 为其他分类命中，review 为未命中。按来源分类和主机去重，含带区域、广告等标签的原始候选，未命中不等同于漏收。AI、Meta 未覆盖的主机继续交给 Guard 候选审核。
- 源数据保留 `.suffix` 和 `.exact` 的区别，分类总数包含两者。仅当首次引入某类 exact 且所有主机均从上版同类后缀退出时，允许这次等主机迁移。原后缀的变化量、每种格式的回读、正反例与真实内核回放仍必须通过。五个专用服务分类原有后缀转成 full 并失去覆盖时，未登记删除的主机将阻止发布。
- `preflight/**` 与 main 走同一份构建脚本。预检分支不发布、不写 Guard，与正式发布独立排队。定时任务继续直接在 main 运行，重新验证当次上游输入。

## v1.5.0 · 三端共用数据

- 每天同一个任务只同步一次上游。singbox.py 读取已校验的 text 和 counts.json，生成九份 [sing-box 规则集](https://sing-box.sagernet.org/configuration/rule-set/source-format/)，每份提供 JSON 与 SRS。只要一种格式验证失败，三端都保留上一版。
- 选择格式版本 2（sing-box 1.10 起），域名后缀、关键词和目标网段分成独立规则，任一命中即可。AI 的语音网段额外限定 UDP 3478，域名不受此限制。Anywhere 不支持相同的端口条件，保持原有语义。
- 固定编译器与摘要。逐份反编译比对域名、端口、网络和完整地址范围，允许等价的网段合并。两种格式还要用内核检查正反例。发布后将 18 个地址纳入 Raw 和两个 CDN 的交付检查。
- 每个分类单独绑定策略。sing-box 的合并文件无法完全复刻 mihomo 中分开排列的域名与 IP 优先级，尤其是目标同时有域名和 IP 时。需检查客户端 DNS、规则顺序及业务日志。保留可以手动切换的 AI 组，住宅优先，故障时可临时换节点。

## v1.4.0 · 专用出口优先，UDP 按需回落

以下策略适用于 mihomo，取代旧版本的专用组拒绝逻辑。Anywhere 沿用现有订阅和绑定。

| 匹配目标 | 正常出口 | 规则缺失时 |
| --- | --- | --- |
| AI、Meta 域名 | AI | Guard-hosts 命中后仍走 AI |
| Meta 双栈地址 | AI | Guard-meta 命中后仍走 AI |
| 语音地址且为 UDP 3478 | AI | Guard-voice 命中后仍走 AI |
| Telegram、流媒体、游戏 | 各自的手选组 | 无内联快照，按后续规则处理 |

1. 常规规则在前。Guard 是常驻备用集合，只能覆盖生成时已知的目标。过期快照可能将退役域名或重新分配的 IP 送往 AI 组，需结合差异及时复核。端口与 no-resolve 条件不放宽。
2. [mihomo 的匹配顺序](https://wiki.metacubex.one/config/rules/)允许不支持 UDP 的节点被跳过。将同类规则的匹配条件用 OR 合并，仅对 UDP 追加默认代理和同范围拒绝。两者均在可能接管目标的直连规则之前。Protect、Google 四个后缀和最终 MATCH 保留原保护。LAN、本机、广告和国内直连策略不变。
3. 此处没有探活或自动改选。节点宣称支持 UDP 却不回包时，连接已选好出口，后续规则不会接管。用户可手动换节点并重连。避免在 AI 和默认组选择 DIRECT。若两组实际上指向同一失效节点，回落无法修复链路。
4. replay.py 对 MRS 和 YAML 分别启动实际内核，覆盖完整规则、专用组仅 TCP、所有组仅 TCP、缺文件、正常 HTTP、无缓存 503、旧缓存 503、损坏更新、无缓存且专用组禁 UDP、无缓存且各组仅 TCP、声明支持 UDP 但丢包。测试把特定地址额外放入模拟直连集，验证两级回落不误直连。丢包场景用临时本机 SS 接收器确认数据已发往指定组，其他回放以本地拒绝节点记录所选策略。测试不访问真实节点，也不代表外部链路可用。

## 客户端差异

[Anywhere 官方说明](https://github.com/NodePassProject/Anywhere/blob/main/Documentations/Routing.md) 的显式内置服务高于显式自定义，随后是默认、国家分流。内置广告拦截更高，同层按最长后缀匹配。MITM 主机可能豁免拒绝。列表位置无法覆盖更高层。以请求日志实际出口为验收依据。若内置 Google 抢走 Gemini 或 X 抢走 Grok，先把对应内置服务改回「默认」。内置 ChatGPT、Claude 保持与自定义 AI 一致。直连模式下分流交回网关。

[mihomo](https://wiki.metacubex.one/config/rules/) 用首条命中。保护本机和局域网的已有配置放在示例前，勿将 fake-ip 池当普通私网。已知域名先判，真实 IP 最后匹配。no-resolve 不主动触发 DNS，导致未收录的国内域名可能走默认代理。五个手选组保留。出口故障策略归客户端管理。

## 上游选择

|候选|判断|
|---|---|
|[V2Fly DLC](https://github.com/v2fly/domain-list-community)|MIT。按服务展开 include、属性和地域。使用 category-ads，避开 category-ads-all 里的公司主站。AI 按服务挑选，排除共享 LiveKit 主机。Meta、游戏、Disney 按业务域筛选，拼写变体及品牌周边留在审计表|
|[gaoyifan](https://github.com/gaoyifan/china-operator-ip)|MIT。每日 BGP 双栈，路由归属不保证物理位置|
|[Loyalsoldier GeoIP](https://github.com/Loyalsoldier/geoip)|每周，数据 CC BY-SA 4.0，仅用 Facebook 服务网段。[Telegram 官方](https://core.telegram.org/resources/cidr.txt) 优先，同族聚合后对比差集，第三方独有网段不并入|
|[MetaCubeX](https://github.com/MetaCubeX/meta-rules-dat) / [Loyalsoldier](https://github.com/Loyalsoldier/clash-rules)|每日自动构建，提供服务及 IP。与 DLC 重叠，避免重复叠加。MetaCubeX CN 抽样约 10.87 万条，超过单个 arrs 上限|
|[chikacya](https://github.com/chikacya/anywhere-rules)|arrs 参考，Geosite_CN 抽样 8597 条，已跳过 3 条正则。无须再转一次|
|[Sukka](https://github.com/SukkaW/Surge)|域名与 IP 拆分值得借鉴。AGPL 与个别文件授权例外分开，未导入|
|[Repcz](https://github.com/Repcz/Tool)|AI.list 样本含 api.github.com，xAI 只有 2 条，不整包导入|
|[217heidai](https://github.com/217heidai/adblockfilters)|每 8 小时。2026-12-25 样本 Lite 6223 条仅国内，全量 283476 条。仅将 Lite 用作交叉参考|
|[blackmatrix7](https://github.com/blackmatrix7/ios_rule_script) / [ACL4SSR](https://github.com/ACL4SSR/ACL4SSR)|只作交叉核查。Facebook 样本含 ASN，部分服务条目陈旧。ProxyLite 与默认兜底重叠|
|[PCDN 参考](https://github.com/uselibrary/PCDN)|仅采用 pcdn.xmcdn.com、pcdn.yximgs.com、tpa-hcdn.iqiyi.com。共享 CDN、通用 P2P、直播域名与宽泛正则暂缓。此项需真机回放验证|

抽样时间为 2026-12-25。没有同一真实流量样本下的误伤率。拒绝清单优先保守，特别是登录、附件、消息和视频服务。

## 冲突与待核实范围

- 同组后缀被父域覆盖则删子项。跨组优先保留核心应用，冲突写 audit。唯一允许的跨组后缀嵌套是广告子域与国内父域，两个引擎分别由最长后缀和规则顺序保证结果。IP 同组无损聚合，跨组相交即失败。
- Protect 仅是 GitHub 等显式兜底例外。Google 常用域通过 mihomo 后缀规则保护，Google 子服务先独立分类。手机默认依赖内置 Google，Protect 不能覆盖显式内置策略。
- full、regexp、上游 keyword 不自动扩大成后缀。少量确认的服务主机以窄后缀增补。audit 的 unsupported 指原始表达式未转换，同主机可能已由另一条覆盖。全域 Apple/Microsoft、共享 Gemini/Chrome 接口、未知 Meta 第三方依赖暂缓。
- 游戏下载保留 @cn 例外。steamcontent.com 不整域强制代理，未识别 CDN 依然可能走默认组。剩余候选需请求日志核实。新域名覆盖率和第三方服务器的业务用途无法由静态校验保证。
- 手机首测先停用旧的同类自定义订阅，保留回退配置。Muse 冷启动、后台恢复、切换网络并重连、持续对话和上传附件，核对四个后端入口及 Meta AI。另测 Gemini、GitHub API、国内视频和支付。仅在本地看日志，不提交个人配置。


## 2026-12-25 第二轮核查

- 直连采用 [felixonmars](https://github.com/felixonmars/dnsmasq-china-list) 的 accelerated-domains.china.conf 加 DLC 核心。只取启用的域名，绝不使用文件中的 DNS 服务器。与 MetaCubeX CN、Loyalsoldier direct-list 的同名交集都超过 10 万，属于高度相关的引用链，不作独立投票。DLC 海外服务、公共后缀、共享云和高风险品牌由过滤及审计处理。保留既有 edu.cn、gov.cn、mil.cn，不整段导入 cn、top、wang。
- 拒绝保留 DLC 基础库，原有通用候选须命中 [anti-AD](https://github.com/privacy-protection-tools/anti-AD) 以及 [HaGeZi Light](https://github.com/hagezi/dns-blocklists)、[AWAvenue](https://github.com/TG-Twilight/AWAvenue-Ads-Rule)、217heidai Lite 中至少一份，并有广告或追踪标识，PCDN 限专用名单。聚合源可能共享输入。抽样对照 Sukka Reject Base、AdGuard DNS，仅作旁证。没有把交集当作无误伤证明。
- 抽样发现多源同时包含 baidustatic.com、bootcss.com、bootcdn.cn 等公共资源域名，以及 mapi.m.jd.com 等功能接口。新增候选如覆盖已知国内主域、有敏感词或无足够业务证据，隔离或忽略。audit.txt 记录 hold risk、hold ambiguous 等，海量海外无信号项直接忽略。保留更具体的已有广告子域。
- 扩容前后分别为 8,105 → 109,824 个直连后缀，691 → 1,646 个拒绝后缀。原始数量变化不等于实际命中率。首次迁移仅识别旧版两个计数同时相等的快照，按新的已审基线检查，之后按上次发布数量判断。Anywhere 仅发布 ChinaDomain-Full.arrs，沿用单猫图标和原完整订阅地址。已实测可导入超过十万条，但仍需核对客户端刷新结果。构建时逐条比对文本和 YAML，另验证 MRS。
- 真机上建议回放微信登录与支付、京东下单、支付宝、12306、视频起播与拖动、应用商店及 Steam 下载。域名规则无法区分同一主机的广告与正文。无业务日志不能承诺零误伤。

## Reject 防误拦复审

2026-12-25 以同一份输入比较。删除 96 条、加入 27 条，16 条是从宽泛父域收窄到专用主机，11 条为原来未覆盖的主机。总数 1646 → 1577。原来被整域拒绝的部分国内域名重新参与直连分类。未在手机回放真实流量，这些数字只表示规则覆盖。

- protect-reject.txt 是独立的功能保护表。拒绝规则若匹配受保护主机、其子域或覆盖它的父域就排除。它不指定节点或直连，不会覆盖其他订阅和内置规则。
- 基础库须有外部名单旁证。原有通用候选要求 anti-AD 与另一个来源交叉命中。移动端补充规则及最新扩容条件见下文。七项额外广告主机需四源精确收录。穿山甲仅对交叉收录的特定接口放行进入候选。多源可能引用相同数据，仍有误判可能。
- 上游和增补统一执行功能保护。Reject 禁止关键词与 IP 规则。保护表适用于本仓库输出，无法限制客户端内置拦截。全域屏蔽会影响同主机正常功能时，保留正常请求优先。
- 真机重点复查 QQ 与微信消息、支付、应用更新、视频拖动和外链跳转。遇到异常先查命中来源。保存必要的公开域名，别提交请求路径、账号或日志。

## v1.0 · 下载与广告 SDK

### 直连边界

在 add/ChinaDomain.suffix 中维护 17 个明确的下载和静态资源后缀。它们在上游筛选之后加入。仅选择应用包、商店图片、系统更新与恢复、Office 安装和 Visual Studio 下载。Apple Intelligence、登录、Copilot 和其他共享入口没有全域加入。规则控制路由，不保证每个运营商或地区都有 CDN 命中。iOS 在家用直连模式时，仍由网关决定路径。

- [Apple 网络需求](https://support.apple.com/101555) 对照 [apple.china.conf](https://github.com/felixonmars/dnsmasq-china-list/blob/master/apple.china.conf)、[DLC Apple](https://github.com/v2fly/domain-list-community/blob/master/data/apple) 和 [App Store 下载样本](https://github.com/iSteal-it/script/blob/main/appleCDN.list)。iosapps 与 osxapps 是分发主机，不涵盖整个 itunes.apple.com。
- [微软分发优化](https://learn.microsoft.com/windows/deployment/do/waas-delivery-optimization-faq)、[DLC Microsoft](https://github.com/v2fly/domain-list-community/blob/master/data/microsoft) 与 [国内加速表](https://github.com/felixonmars/dnsmasq-china-list/blob/master/accelerated-domains.china.conf) 对照。保留特定更新分发后缀，不改变账号路由。
- [Xbox 国内下载](https://github.com/skydevil88/XboxDownload) 的 assets1.xboxlive.cn 已由 xboxlive.cn 覆盖。国际 xboxlive.com 仍属游戏，不改 DNS，不强制重定向。保持原有下载策略。

### SDK 取舍

- 移除 Unity Ads 三个整域拒绝，保护配置、初始化相关入口与 WebView。只收 anti-AD 与 AWAvenue 都列出的 adserver、auction 和腾讯 pgdt.ugdtimg.com，每次构建复查。配置恢复可能使部分广告重新出现。
- 穿山甲、百度、快手、Google 广告已有部分覆盖。未扩大到整家厂商。Mintegral、Mobvista 的共享主域证据不足，暂缓。
- 回归检查验证明确下载主机的归属，确保登录与 AI 样本既没有被直连也没有被拒绝。真实效果需用 Store 下载、系统更新、应用冷启动、游戏登录和激励视频回放确认。广告被应用设为奖励条件时，拦截后奖励可能无法领取。

## v1.1 · 出口和误伤验证

- [mihomo 优先级](https://wiki.metacubex.one/config/rules/)规定不支持 UDP 的代理会被跳过。旧片段在本机用仅 TCP 的节点复现了 chatgpt.com 落到默认组。v1.4 之前的片段让每个专用组匹配后紧接同条件 REJECT，包含 Meta、Telegram 双栈地址。后者只处理前一条被跳过的情况。Google 常用后缀在专用域名和拒绝规则之后、直连之前。此保护依赖 provider 已成功加载，无法识别手选节点的 IP 身份，也无法修复组内回退或客户端删掉节点。住宅组应只用允许的住宅节点。
- replay.py 启动本机 mihomo，使用 HTTP CONNECT 与 UDP tunnel 检查日志。测试组均在本机终止，测试不访问目标站。覆盖 AI、Muse 后端、GitHub API、视频、游戏、双栈 IP、国内业务、广告与未知域名。仅验证分类和 UDP 跳过行为，不模拟透明网关或 iOS。Anywhere 需要保留显式绑定，节点变动后复核。
- 复核 [MetaCubeX CN](https://github.com/MetaCubeX/meta-rules-dat/blob/meta/geo/geosite/cn.yaml)、[Loyalsoldier](https://github.com/Loyalsoldier/v2ray-rules-dat/blob/release/direct-list.txt)、[Sukka](https://ruleset.skk.moe/Clash/non_ip/domestic.txt) 的共同后缀，未自动引入共享云 aliyuncs.com 或跨境证券 futunn.com、futu5.com。仅补 [CNNIC](https://www.cnnic.cn/)、[Aqara 中国](https://www.aqara.cn/) 及[微软证书列表下载](https://learn.microsoft.com/en-us/windows/privacy/windows-11-endpoints-non-enterprise-editions)。不一刀切 .cn，保留 no-resolve，避免为未知域名主动发起 DNS 查询。无已知 IP 的未收录域名仍可能走默认。
- 用 [Sukka Reject](https://ruleset.skk.moe/Clash/domainset/reject.txt) 和 AdGuard DNS 复核广告候选。七个新增主机均命中 Sukka、anti-AD、217 Lite，并命中 AWAvenue 或 HaGeZi Light。列表存在相互引用，只采纳明确广告素材或开屏主机。共享域、登录、支付、更新和推送优先保护。上述额外参考源仅供本轮审阅，不增加每日依赖。
- changes.py 需要 previous/text 才能比较两次发布。单类增或删超过 15% 且超过一条、任一组单地址族覆盖量变动超过 15%、已收录子域变成未审批父域均阻断。确需扩大范围时先审查，再显式写入对应 add 清单。changes.txt 随产物记录与前次发布的差异。

## v1.2 · 语音与高频业务

- [OpenAI 网络要求](https://help.openai.com/en/articles/9247338-network-recommendations-for-chatgpt-errors-on-web-and-apps)列明语音优先走 UDP 3478。每次同步获取[语音 IP](https://openai.com/chatgpt-voice.json)，限定唯一、公开的 IPv4 /32，首版基准 859 个，超出 730–990 或出现新格式须复核。聚合后逐地址验证。清单失败则保留上一版。没有把 Azure 或 LiveKit 整域导入。
- mihomo 仅对命中官方地址的 UDP 3478 使用 AI 组。v1.4 起节点不支持 UDP 时先尝试默认组，其他端口维持原分类。要求网关实际截获目标流量，且 provider 已能加载。域名优先，IP 规则不主动解析。出口策略由客户端选择。Anywhere 没有端口条件，沿用 AI 一份订阅，匹配到这些 IP 时也会影响其他端口。显式内置规则、SNI 和客户端模式可能影响最终动作。在家直连模式由网关决定。回放验证分类，不验证通话质量。
- 补充 [Apple 中国官网](https://www.apple.com.cn/) 和[中国区 iCloud](https://support.apple.com/en-us/101555) 的 apple.com.cn、icloud.com.cn。保留全球账号、共享资源、推送及海外服务原策略。Gaming 按 DLC rockstar 选择四个后缀，不放大 Akamai。Streaming 仅再补 yt3.ggpht.com，不含整个 ggpht.com。PS、Xbox、Steam 国内下载例外不变。
- 商户后台、电商跳转和共享 SDK 优先解封。对被风险筛选排除、最终仍被父域拦截的主机做复查，除三处明列的专用广告父域与子域组合外阻断。歧义候选中的剩余父域命中以 effective reject 记录供复核。仅解除拒绝，不强制指定路由。订阅之外的广告过滤仍可能独立生效。
- 同时按地址集合的新增与损失检查，任一超过上次覆盖量的 15% 即阻断，包括纯删除和等量置换。首次引入 AI.ipv4 由独立输入和完整性校验把关。一旦建立基线，执行同样的增减检查。changes.txt 记录输入摘要变动和发布差异。每日回放加入语音命中、非语音端口、仅 TCP 节点及常用商户、支付和下载主机。

## v1.2.1 · 订阅不完整时保护住宅出口

### 历史行为（v1.2.1 至 v1.3）

[路由顺序](https://wiki.metacubex.one/config/rules/)保持域名优先。每份专用 provider 后仍紧跟同条件 REJECT，防止仅 TCP 的节点使匹配的 UDP 请求继续往下走。若 provider 没有加载，原先两条规则都匹配不到。现在从同一份已验证数据生成三份[内联集合](https://wiki.metacubex.one/config/rule-providers/)，不再依赖下载。它们不增加策略组，也不改变手机订阅。

| 内联集合 | 内容 | 行为 |
| --- | --- | --- |
| Guard-hosts | AI 与 Meta 的域名后缀并集 | 两组常规域名规则都未命中时，拒绝快照内的已知域名 |
| Guard-voice | AI 官方语音 IPv4 | 仅拒绝落空的 UDP 3478，保留其他端口的原策略 |
| Guard-meta | Meta IPv4 与 IPv6 | 在常规 Meta IP 规则之后拒绝落空的已知地址，不主动解析域名 |

选择拒绝能避免过期 IP 被强制送往住宅出口。HTTP provider 正常时仍使用动态内容。内联保护随配置片段更新，不能自动识别快照之后新增又从远端消失的地址，退役条目也可能继续被拒绝。语音若通过无域名信息的 TCP 443 连接，仍可能按默认策略处理。禁止直接扩大到全部共享云地址。

首次加载包包含同次构建的 MRS、两个配置片段、分类计数、校验和与来源说明。只合并一种片段。用完整缓存启动可避免第一次连接依赖网络。远程 provider 分别更新，Git 的原子发布并不保证终端同一时刻完成所有下载。对必须整批切换的环境，可在本地校验包并使用固定快照。仓库没有对网关执行切换或回滚的权限逻辑。

### 自动验收与发布

- GitHub 单文件源先固定提交，再请求 Raw。连续下载失败时通过 [GitHub Contents](https://docs.github.com/en/rest/repos/contents#get-repository-content) 获取同一仓库、路径和提交的原文。两条渠道都失败就停止，不混用历史文件。DLC 整包和两个官方服务地址仍使用各自原始来源。
- [ChatGPT 网络依赖](https://help.openai.com/en/articles/9247338-network-recommendations-for-chatgpt-errors-on-web-and-apps)中的文件上传、静态资源、会话、API 及选定语音信令域名都要求命中对应 AI 后缀。Anthropic API 和用户内容同样检查。共享的 LiveKit 父域不能代替 ChatGPT 专用域名。Muse 的后端断言继续保留。
- [官方语音清单](https://openai.com/chatgpt-voice.json)须包含有效 UTC 时间。与抓取时刻相比最多容忍 5 分钟时钟误差。对照上次成功版，拒绝时间倒退、同一时间出现不同成员和超过 5% 的旧地址消失，新增地址不能抵消损失。正常同步复取一次，仍不合格则停止。锁定重建只使用校验通过的指定输入。长期没有变动的清单仍可用。
- 每次在回环网络启动实际内核，逐个核对加载条数和命中策略。两种格式各测本地完整、节点不支持 UDP、缺文件、HTTP 正常、无缓存 503、有缓存 503 和损坏更新。MRS 模拟截断，YAML 模拟 HTTP 200 却仅返回五条合法规则。所有测试组在本机终止，不连接目标站点。
- `anywhere.sha256` 对每个订阅单独计算摘要，只去掉首行的生成时间。名称、图标、来源、规则变化都会改变摘要，适用于判断发布差异。首次加载包内的 `SHA256SUMS` 则对完整文件计算。分发检查不会修改订阅 URL，也无法控制已有终端缓存。

## Guard 的日常监测

Guard 是配置片段内的静态保护。每天检查最近一次确认使用的公开片段与当前 live 之间的累计差异。登记记录只含公开产物的完整提交 SHA 和确认日期。程序不读取设备信息，无法识别尚未登记的手工修改。

- GitHub Actions 在发布步骤结束后读取 origin/live。若上游失败，仍检查保留下来的正式版本。监测任务仅写 guard-status 分支，检查失败不会改动已发布的订阅。登记提交必须属于正式发布历史。两种格式的内联数据必须一致。
- 域名按后缀边界对照。新后缀已被旧父域覆盖时不重复提示。退役父域可能只剩部分子域仍在使用。语音 IPv4、Meta IPv4 与 IPv6 分别按地址覆盖计算差集，再合并为网段。数量相同但内容置换也能发现。
- 任一住宅域名的净变化都值得复核，防止单个后端被遗漏。域名提醒按差异去重。IP 从登记日算起每满三个月复核一次，按北京时间取日，遇到短月取月末。若到期日没有构建，下一次运行补查。无差异不提醒。
- [状态报告](https://github.com/marloweeeeeee/universal-rules/tree/guard-status)列出新增与退役明细。status.json 中 domain_notice 和 ip_notice 各自保留最近有效的提醒日期与标识，供通知端去重。仅改变普通分流规则不会触发 Guard 提醒。报告更新不代表设备已经换用新片段。

## 开屏与移动广告复核

- 原流程漏掉了未被 anti-AD 收录的小红书开屏素材，也漏掉了名称不符合通用广告标识的酷狗开屏主机。仅对 build.py 的 `mobile_ad_hosts` 逐项核对四份名单。anti-AD、AWAvenue、217heidai Lite、HaGeZi Light 至少两份精确收录相同主机才进入额外候选。父域命中不计票。每次构建重算，audit.txt 的 `mobile candidate` 和 `mobile hold` 记录证据，最终以 text/Reject.suffix 为准。
- 这些来源有重叠。2026-12-26 本地快照中，至少两份精确列出的 34,599 个域名有 30 个也出现在功能保护表中，四份都列出了 mapi.m.jd.com。不能将票数直接用作全库的拦截标准。AdGuard Mobile 和 Chinese 的广告服务器清单列出过 adkwai.com、fancydsp.com，本次只选具体投放主机，保留父域和其他服务。
- 保留公共后缀、功能保护、国内业务子域检查、墓碑和变更阈值。输出仍是后缀匹配，覆盖所选主机的下级域名。回放检查当次产出的移动广告条目以及小红书正文图片、音乐站点、京东、微信支付等对照域名。命中测试无法证明 App 启动速度、广告消失或不存在误伤。手机和路由器沿用原订阅。

## Reject 扩容

2026-12-26 使用同一份上游快照对比，1,606 → 3,021，增 1,415，删 0。其余分类的文本完全一致。新增规则里有 411 条以 `smetrics.` 或 `webanalytics.` 开头，统计追踪覆盖和实际开屏拦截效果需分开看。秋风文件标注的 1,000 行中包含 4 条通配表达式与 5 行重复项。按 991 个不同的域名计算，含父域匹配的覆盖由 386 提高到 559。Lite 的对应数字由 497 提高到 1,432。该统计仅表示名单覆盖。

先构建原有基础库和经过专项复核的主机，再由 build.py 的 extra_ads 补充。每日从同一组上游重新判断，不增加订阅和外部依赖。

- 秋风作为移动候选库。普通主机需 anti-AD 或 HaGeZi Light 旁证，具有明确投放或统计标识的秋风主机可以单源入选。217heidai Lite 聚合了其他名单，不能视为秋风的独立佐证。
- Lite 与 anti-AD 交集可补充不含广告关键词的主机。仅 Lite 与 Light 交叉收录的主机须具备明确标识。另从 anti-AD 和 Light 共同收录的 `smetrics.`、`webanalytics.` 主机补充追踪拦截。
- 共享业务域、短前缀及混合功能名称加严筛选。禁止扩容规则直接拉黑注册根域、替换已有更窄规则、越过功能保护或降低原有专项 SDK 的证据标准。保留有单独证据的穿山甲编号主机，不拦其整个父域。秋风通配表达式不转换成宽泛关键词。
- `splashqqlive.gtimg.com` 和 `adx-core.youku.com` 是本次两条人工增补，依据是 Lite 与 [blackmatrix7 Advertising](https://github.com/blackmatrix7/ios_rule_script/blob/master/rule/Clash/Advertising/Advertising_Domain.yaml) 的交叉检查。后者仅作本次复核。人工项如需退役，先删除增补，再按需加墓碑。
- audit.txt 记录候选证据或搁置原因，去重、冲突处理和墓碑之后，以 [实际域名](https://github.com/marloweeeeeee/universal-rules/blob/live/text/Reject.suffix) 和 [本次发布差异](https://github.com/marloweeeeeee/universal-rules/blob/live/changes.txt) 为准。

首次扩容只认可新旧文本 SHA-256 均与已检查快照一致且没有删除的变更。任何不同内容仍受 15% 限制，后续按上一版实际发布数据比较。配置片段、URL 和图标不变。规则输出是后缀匹配，包含下级域名。离线回放能验证分流结果，不能证明某个 App 的实际体验。重点观察开屏等待、激励视频、微信小程序、京东图片、淘宝跳转、视频起播与投屏。遇到误拦时先在 protect-reject.txt 保护业务主机，再验证正常出口。

## v1.3.0

- **默认出口**　Protect、Google 四个默认后缀和最后的 MATCH 均加同条件 REJECT。仅当该出口被内核跳过时生效，国内直连不变。回放同时检查默认组、四个专用组仅支持 TCP 的情形。额外的本地探针用于等待内核能记录路由决策，实际断言不重试。
- **住宅与国内业务**　[Google 的接口说明](https://docs.cloud.google.com/gemini/docs/codeassist/set-up-gemini)确认 cloudcode-pa.googleapis.com、cloudaicompanion.googleapis.com 用于 Gemini Code Assist。仅加入这两个后缀。[点评页面](https://events.dianping.com/m/index.htm)使用的 dpurl.cn 进入国内直连。支付、收银、商户、运营商、电视服务增加正常分流回放。
- **广告**　所有来源及最终产物统一检查敏感标签，SDK 初始化、配置、验证码、支付和账户等风险规则退出。专用 PCDN 和 ad.browser.qq.com 仅按列出的名字豁免额外标签检查。保护 sdkconfig.ad.intl.xiaomi.com 同时排除其父域拦截。保留开屏专项校验。部分统计也会随过滤放行。
- **国内双栈**　撤销单个历史快照的固定回退。仅 ChinaIP.ipv6 超过 15% 时允许额外判断。要求两版均为已聚合的公网 IPv6 集合，所有网段均有对方重叠，增删条数各不超过旧条数的 35%，按地址并集计算的新增和损失分别不超过旧覆盖的 0.5%。缺历史文本不放行。5% 数量告警保留。上次 Reject 扩容所用的一次性例外已移除。
- **发布与候选**　guard-status 记录实际运行时间和三个阶段状态。同一镜像、同一路径连续复查仍有差异且至少相隔 20 小时才列入 persistent。每次成功发布由 review.txt 记录 DLC 的 AI、Meta 精确主机与服务白名单外域名，先扣除住宅后缀覆盖。相对上次检查新增的项展示七天，已覆盖或已移除的项消失。初次接入以旧 live 的 audit.txt 为基准。不自动接受未经确认的后缀。域名候选可能包含仿冒品牌，不能作为直接导入列表。
