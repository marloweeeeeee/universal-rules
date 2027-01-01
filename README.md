# Guard 覆盖对照

住宅域名有变化，建议优先复核。

登记基准 [b60dd94](https://github.com/marloweeeeeee/universal-rules/blob/b60dd94b7fbd705c320985cf61563f798c0afc5c/remote-mrs.yaml) · 当前发布 [f7117a4](https://github.com/marloweeeeeee/universal-rules/blob/f7117a4cd72cdadecdbc822dea420af0b7238552/remote-mrs.yaml)

下次 IP 复核 2027-03-26（北京时间）。没有差异时不提醒。

| 保护范围 | 新增 | 退役 |
| --- | ---: | ---: |
| AI 与 Meta 域名 | 4 | 0 |
| 语音 IPv4 · UDP 3478 | 0 | 0 |
| Meta IPv4 | 0 | 0 |
| Meta IPv6 | 1 | 0 |

新增项在旧快照中缺少保护，远程规则失效时可能走默认组。退役项仍可能被旧快照命中，v1.4 会送至 AI 组，更早版本可能拒绝。域名按后缀、IP 按实际覆盖差集计算，表内 IP 数为合并后的网段数。

### AI 与 Meta 域名 · 新增

```
cloudaicompanion.googleapis.com
cloudcode-pa.googleapis.com
google.ai
stitch.google.com
```

### Meta IPv6 · 新增

```
2a03:2887:ff04::/48
```

仅比较已登记与已发布的公开片段。未连接或修改设备。

## 发布检查

2027-01-01T14:18:09+08:00
[Actions](https://github.com/marloweeeeeee/universal-rules/actions/runs/53099447223)
build success · publish success · delivery success
镜像待同步 0 项，其中持续至少 20 小时 0 项。

## 最近七天新增待核对域名

仅提示人工核对，未自动加入住宅出口。

- 2026-12-28 `stitch.googleapis.com`
