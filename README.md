# Guard 覆盖对照

住宅域名有变化，建议优先复核。

登记基准 [b60dd94](https://github.com/marloweeeeeee/universal-rules/blob/b60dd94b7fbd705c320985cf61563f798c0afc5c/remote-mrs.yaml) · 当前发布 [49bc111](https://github.com/marloweeeeeee/universal-rules/blob/49bc111f44f868f403f9c6b504e1d82ac6b16c17/remote-mrs.yaml)

下次 IP 复核 2027-03-26（北京时间）。没有差异时不提醒。

| 保护范围 | 新增 | 退役 |
| --- | ---: | ---: |
| AI 与 Meta 域名 | 2 | 0 |
| 语音 IPv4 · UDP 3478 | 0 | 0 |
| Meta IPv4 | 0 | 0 |
| Meta IPv6 | 0 | 0 |

新增项在旧快照中缺少保护，远程规则失效时可能走默认组。退役项仍可能被旧快照命中，v1.4 会送至 AI 组，更早版本可能拒绝。域名按后缀、IP 按实际覆盖差集计算，表内 IP 数为合并后的网段数。

### AI 与 Meta 域名 · 新增

```
cloudaicompanion.googleapis.com
cloudcode-pa.googleapis.com
```

仅比较已登记与已发布的公开片段。未连接或修改设备。

## 发布检查

2026-12-28T16:08:56+08:00
[Actions](https://github.com/marloweeeeeee/universal-rules/actions/runs/52253771738)
build failure · publish skipped · delivery skipped
镜像待同步 0 项，其中持续至少 20 小时 0 项。
