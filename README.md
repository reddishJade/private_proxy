# Private Proxy

个人使用的代理规则与配置，主要面向 Mihomo，同时提供 sing-box 规则集、Shadowrocket 配置和 Anywhere 订阅。

AI 和 YouTube 使用独立的策略组，下载及 CDN 使用低成本节点，国内服务默认直连。专项规则由本仓库维护，基础规则来自公开上游。

## Mihomo / FlClash

[完整配置](Mihomo/Full_Config/mihomo.yaml) · [下载 YAML](https://raw.githubusercontent.com/reddishJade/private_proxy/main/Mihomo/Full_Config/mihomo.yaml) · [规则片段](Mihomo/Rule.yaml) · [全部规则集](Mihomo/Provider)

1. 在完整配置的 `proxy-providers.provider1.url` 中填入订阅地址。
2. 导入客户端，更新节点和规则集。
3. 选择各策略组使用的节点。

| 策略组 | 流量 | 节点建议 |
| --- | --- | --- |
| `Proxy` | 普通境外网站、Google 搜索、Gmail、Microsoft 登录、GitHub 网页 / API / Git、Telegram Web | 日常代理节点 |
| `AI` | ChatGPT / Codex、Claude / Claude Code、Gemini / Antigravity、Muse、Grok / Build | 稳定的 AI 节点 |
| `YouTube` | 网页、API、视频 | 澳门节点 |
| `CDN` | Claude Code 安装更新、GitHub Raw、Release 资源下载、Codeload、GHCR、通用 CDN、Telegram IP | 低成本、大流量节点 |
| `Final` | 其余连接 | Proxy、CDN 或 DIRECT |

国内服务、Apple 核心服务、Windows 和 Office 更新，以及指定的 Google FCM / PKI 服务直连。广告、跟踪域名及已知受阻 IP 由 Reject 规则处理。

完整配置使用 TUN、Fake-IP DNS 和规则模式，mixed-port 为 7890，DNS 监听 53。仅在本机使用时，建议关闭 `allow-lan` 并限制监听范围。

已有配置可以合并 [Rule.yaml](Mihomo/Rule.yaml)，策略组、DNS 和 Sniffer 设置参照完整配置。YouTube 需要手动选节点；澳门节点的广告表现取决于实际出口与 YouTube 的地区识别。

## 其他客户端

| 客户端 | 配置与规则 |
| --- | --- |
| sing-box | [Source JSON](SingBox/Source) · [SRS](SingBox/RuleSet)，自行配置 DNS、出站和路由。 |
| Shadowrocket | [配置](Shadowrocket/config.conf)，使用 Sukka 规则。 |
| Anywhere | [使用说明](Anywhere/README.md) · [订阅目录](https://github.com/reddishJade/private_proxy/blob/anywhere-published/README.md)，Sukka + 本地专项补充。 |
| PopCat | [使用说明](PopCat/README.md) · [模块](PopCat/generated) · [规则集](PopCat/generated/ruleset)，由 Mihomo Provider 自动生成。 |

## 规则与维护

- [分流设计](docs/routing.md)：规则来源、匹配顺序、DNS 和协议。
- [构建与维护](Code/README.md)：如何修改、生成规则。

本地规则位于 [Code/local](Code/local)，上游来源见 [Code/config.yaml](Code/config.yaml)。GitHub Actions 每 12 小时更新一次，相关代码或配置变更时也会触发构建。

## 致谢

感谢 [Sukka](https://github.com/SukkaW/Surge)、[Dler](https://github.com/dler-io/Rules)、[DustinWin](https://github.com/DustinWin/ruleset_geodata)、[bett-rules](https://github.com/appshubcc/bett-rules)、[MetaCubeX](https://github.com/MetaCubeX/meta-rules-dat)、[ACL4SSR](https://github.com/ACL4SSR/ACL4SSR)、[AWAvenue](https://github.com/TG-Twilight/AWAvenue-Ads-Rule)、[ConnersHua](https://github.com/ConnersHua/RuleGo)、[Repcz](https://github.com/Repcz/Tool)、[Loyalsoldier](https://github.com/Loyalsoldier/clash-rules)、[blackmatrix7](https://github.com/blackmatrix7/ios_rule_script) 与 [rule-merger](https://github.com/xndeye/rule-merger) 等上游项目。另感谢 [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community)。规则数据遵循各自的许可与条款。
