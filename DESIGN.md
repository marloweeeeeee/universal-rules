# 设计与取舍

## 两种客户端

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
|[217heidai](https://github.com/217heidai/adblockfilters)|每 8 小时。2026-12-25 样本 Lite 6223 条仅国内，全量 283476 条。均不默认接入|
|[blackmatrix7](https://github.com/blackmatrix7/ios_rule_script) / [ACL4SSR](https://github.com/ACL4SSR/ACL4SSR)|只作交叉核查。Facebook 样本含 ASN，部分服务条目陈旧。ProxyLite 与默认兜底重叠|
|[PCDN 参考](https://github.com/uselibrary/PCDN)|只增补 pcdn.xmcdn.com。共享 CDN、通用 P2P、直播域名与宽泛正则暂缓。此项需真机回放验证|

抽样时间为 2026-12-25。没有同一真实流量样本下的误伤率。拒绝清单优先保守，特别是登录、附件、消息和视频服务。

## 冲突与待核实范围

- 同组后缀被父域覆盖则删子项。跨组优先保留核心应用，冲突写 audit。唯一允许的跨组后缀嵌套是广告子域与国内父域，两个引擎分别由最长后缀和规则顺序保证结果。IP 同组无损聚合，跨组相交即失败。
- Protect 仅是 GitHub 等显式兜底例外。Google 主域通过 mihomo 精确规则保护，Google 子服务先独立分类。手机默认依赖内置 Google，Protect 不能覆盖显式内置策略。
- full、regexp、上游 keyword 不自动扩大成后缀。少量确认的服务主机以窄后缀增补。audit 的 unsupported 指原始表达式未转换，同主机可能已由另一条覆盖。全域 Apple/Microsoft、共享 Gemini/Chrome 接口、未知 Meta 第三方依赖暂缓。
- 游戏下载保留 @cn 例外。steamcontent.com 不整域强制代理，未识别 CDN 依然可能走默认组。剩余候选需请求日志核实。新域名覆盖率和第三方服务器的业务用途无法由静态校验保证。
- 手机首测先停用旧的同类自定义订阅，保留回退配置。Muse 冷启动、后台恢复、切换网络并重连、持续对话和上传附件，核对四个后端入口及 Meta AI。另测 Gemini、GitHub API、国内视频和支付。仅在本地看日志，不提交个人配置。
