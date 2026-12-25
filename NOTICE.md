# Sources and attribution

- [V2Fly domain-list-community](https://github.com/v2fly/domain-list-community), MIT. Filtered by service, attributes and domain type.
- [gaoyifan/china-operator-ip](https://github.com/gaoyifan/china-operator-ip), MIT. China BGP v4/v6, normalized.
- [Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Facebook prefixes collapsed and reformatted. The derived Meta data is shared under CC BY-SA 4.0. Telegram list used for comparison only.
- [OpenAI ChatGPT Voice](https://openai.com/chatgpt-voice.json), public service IP addresses. Exact union of published hosts. The original response is archived as voice-source.json for locked builds.
- [Telegram](https://core.telegram.org/resources/cidr.txt), public routing information, aggregated without changing coverage.

License texts in licenses/. Source revisions and checksums in dist/lock.json.

- [felixonmars/dnsmasq-china-list](https://github.com/felixonmars/dnsmasq-china-list), WTFPL v2, enabled accelerated domains only. [Public Suffix List](https://github.com/publicsuffix/list), MPL 2.0, used as a build-time check only.
- [anti-AD](https://github.com/privacy-protection-tools/anti-AD), MIT. [217heidai](https://github.com/217heidai/adblockfilters), [AWAvenue](https://github.com/TG-Twilight/AWAvenue-Ads-Rule) and [HaGeZi](https://github.com/hagezi/dns-blocklists), GPL-3.0. Reject data is filtered, intersected, deduplicated and reformatted, distributed under GPL-3.0 with no warranty. The corresponding editable inputs, revisions and build scripts are available via lock.json, sync.py and the main commit identified in the release commit message. See licenses/GPL-3.0.

Anywhere uses ten custom transparent cat illustrations from icons/icons.json for both appearances. Daily builds embed the PNGs without npm.
