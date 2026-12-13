# Private Proxy

面向个人日常使用的代理分流规则。以 Mihomo 为主，同时提供 sing-box 规则集、Shadowrocket 配置和 Anywhere 订阅。

**按实际用途分流，而不是按厂商归属收集域名。** 需要独立出口的服务使用精简的自维护规则，通用代理、国内网络、下载和广告拦截等基础规则由公开上游提供。

## 快速开始

### Mihomo / FlClash

- [完整配置](Mihomo/Full_Config/mihomo.yaml) · [下载 YAML](https://raw.githubusercontent.com/reddishJade/private_proxy/main/Mihomo/Full_Config/mihomo.yaml)
- [规则片段](Mihomo/Rule.yaml)：适合已经有自己配置的用户。
- [全部规则集](Mihomo/Provider)：可单独订阅。

首次使用完整配置：

1. 在 `proxy-providers.provider1.url` 填入自己的节点订阅地址。
2. 导入客户端，更新节点及规则集。
3. 根据下表选择各策略组的节点。

| 策略组 | 用途 | 节点选择 |
| --- | --- | --- |
| `Proxy` | 普通境外网站与应用 | 日常代理节点 |
| `AI` | ChatGPT、Claude、Gemini、Muse、Grok 及相关 Coding Agent | 稳定、支持所用服务的节点 |
| `YouTube` | YouTube 网页、API 与视频 | 可手动选择澳门节点 |
| `GitHub` | GitHub 网页、API、Git 操作与上传 | 默认可跟随 Proxy |
| `CDN` | 明确的下载端点、通用 CDN、Telegram IP | 低成本、大流量节点 |
| `Final` | 未被其他规则覆盖的连接 | 按需选择 Proxy、CDN 或 DIRECT |

国内服务、Apple 核心服务、Windows 和 Office 更新等明确的直连流量不需要另选节点。

完整模板采用 TUN、Fake-IP DNS 和规则模式，默认 mixed-port 为 7890，DNS 监听 53，允许局域网访问。如果仅在本机使用，建议关闭 `allow-lan` 并限制监听范围；端口、权限和 TUN 设置请按客户端及系统环境调整。

已有配置的用户可合并规则片段，但还应参照完整模板同步策略组、DNS 和 Sniffer 设置。仅复制 `rules` 不会获得完整的分流行为。

## 实际分流

| 使用场景 | 默认出口 |
| --- | --- |
| ChatGPT / Codex、Claude / Claude Code、Gemini / Antigravity、Muse、Grok / Build | AI |
| Claude Code 安装更新、GitHub Release 资源下载、Codeload、GHCR | CDN |
| GitHub 网页、API、Git、Release 上传 | GitHub |
| YouTube 视频、网页、专属 API | YouTube |
| Apple / iCloud / App Store 核心服务 | DIRECT |
| Google 搜索、Gmail、Microsoft 登录等核心境外服务 | Proxy |
| 国内服务、指定 Google FCM / PKI 与 Microsoft 更新端点 | DIRECT |
| Telegram 官方数据中心 IP / Telegram Web | CDN / Proxy |
| 广告、跟踪及已知受阻 IP | REJECT 或 REJECT-DROP |

以上是默认模板的设计，具体以首条匹配规则和实际连接为准。Git clone 与网页可能共享域名，无法单靠域名区分；CDN 也不等同于所有大流量。

澳门节点已在隔离测试中正常播放 YouTube，但地区识别和广告表现可能变化，不保证免广告。默认限制 UDP 3478，ChatGPT Voice 可能受影响。更多边界和实验结果见[分流设计](docs/routing.md)。

## 其他客户端

| 客户端 | 提供内容 |
| --- | --- |
| sing-box | [Source JSON](SingBox/Source) · [SRS 规则集](SingBox/RuleSet)。需自行配置 DNS、出站和路由顺序。 |
| Shadowrocket | [配置](Shadowrocket/config.conf)。独立的 Sukka 预设，并非 Mihomo 的等效移植。 |
| Anywhere | [使用说明](Anywhere/README.md) · [订阅目录](https://github.com/reddishJade/private_proxy/blob/anywhere-published/README.md)。基于 Sukka，不使用本仓库的专项 AI 白名单。 |

## 文档与维护

- [分流设计与规则目录](docs/routing.md)：规则来源、匹配优先级、DNS、协议限制。
- [生成与维护](Code/README.md)：编辑规则、构建、测试、自动更新。

自维护规则位于 [Code/local](Code/local)，上游来源由 [Code/config.yaml](Code/config.yaml) 定义。GitHub Actions 每 12 小时及相关代码变更时构建规则，校验通过后发布生成物。规则文件仍会随上游更新；历史测试不代表每一版都完成全部真实业务验收。

## 致谢

规则数据及工具参考 [Sukka](https://github.com/SukkaW/Surge)、[Dler](https://github.com/dler-io/Rules)、[DustinWin](https://github.com/DustinWin/ruleset_geodata)、[bett-rules](https://github.com/appshubcc/bett-rules)、[MetaCubeX](https://github.com/MetaCubeX/meta-rules-dat)、[ACL4SSR](https://github.com/ACL4SSR/ACL4SSR)、[AWAvenue](https://github.com/TG-Twilight/AWAvenue-Ads-Rule)、[ConnersHua](https://github.com/ConnersHua/RuleGo)、[Repcz](https://github.com/Repcz/Tool)、[Loyalsoldier](https://github.com/Loyalsoldier/clash-rules)、[blackmatrix7](https://github.com/blackmatrix7/ios_rule_script) 与 [rule-merger](https://github.com/xndeye/rule-merger) 等项目。具体来源见构建配置，各上游规则适用其原有许可与条款。

本项目不提供节点或代理服务。请遵守适用法律及服务条款，根据实际网络环境调整配置。
