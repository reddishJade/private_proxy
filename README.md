# Private Proxy

面向 Mihomo / Clash Meta、Shadowrocket、sing-box 和 Anywhere 的代理规则集合与规则生成工具。

本项目从多个公开规则源获取规则，按用途合并、去重、校验，并输出为不同客户端可以直接使用的格式。

## 特性

- 按 AI、Apple、CDN、国内服务、游戏、流媒体、广告拦截、私有地址等场景维护规则。
- 提供 Mihomo 和 sing-box 规则文件，以及直接引用 Sukka 规则的 Shadowrocket 配置。
- 提供 Mihomo 完整配置模板，也可以只引入单独的规则集。
- 通过 GitHub Actions 每 12 小时自动同步上游规则并更新生成物。
- 提供 Python 规则合并器，可扩展 HTTP 或本地规则源。

## 快速开始

### Mihomo / Clash Meta：使用完整配置

适合希望快速开始的用户：

1. 下载 [Mihomo/Full_Config/mihomo.yaml](https://raw.githubusercontent.com/reddishJade/private_proxy/main/Mihomo/Full_Config/mihomo.yaml)。
2. 编辑 `proxy-providers.provider1.url`，填入自己的代理订阅链接；也可以按需添加更多订阅。
3. 将配置导入 Mihomo 或兼容 Clash Meta 配置格式的客户端。
4. 在客户端中选择代理节点和策略组。

模板默认包含以下设置：

- `mixed-port: 7890`
- TUN 模式
- Fake-IP DNS
- 规则模式（`mode: rule`）
- 自动下载 MRS 域名/IP 规则集及 classical YAML 规则集
- 六个策略组：`Proxy`、`AI`、`YouTube`、`GitHub`、`CDN`、`Final`。在 `YouTube` 中手动选择澳门节点（不保证免广告）

如果客户端没有 TUN、DNS 监听或管理员权限，请根据客户端能力关闭或调整对应配置。

### Mihomo：只使用规则集

如果已经有自己的 Mihomo 配置，可以直接引用 `Mihomo/Provider` 中的 `.mrs` 或 `.yaml` 文件。例如：

```yaml
rule-providers:
  reject:
    type: http
    format: mrs
    behavior: domain
    interval: 43200
    url: https://raw.githubusercontent.com/reddishJade/private_proxy/main/Mihomo/Provider/reject.mrs
    path: ./rules/reject.mrs

  proxy:
    type: http
    format: mrs
    behavior: domain
    interval: 43200
    url: https://raw.githubusercontent.com/reddishJade/private_proxy/main/Mihomo/Provider/proxy.mrs
    path: ./rules/proxy.mrs

rules:
  - RULE-SET,reject,REJECT
  - RULE-SET,proxy,PROXY
  - MATCH,DIRECT
```

也可以直接参考 [Mihomo/Rule.yaml](Mihomo/Rule.yaml) 中的完整 `rule-providers` 与 `rules` 示例。示例与完整模板采用相同的规则顺序和策略组名称。流媒体、测速与 Telegram 域名等专项规则仍可在 Provider 目录按需引用。

### Shadowrocket

导入 [Shadowrocket/config.conf](Shadowrocket/config.conf)，再选择自己的代理节点。配置直接引用 [Sukka 的 Surge 规则](https://ruleset.skk.moe/)，下载和 CDN 流量使用 `PROXY`。

### Anywhere

[推荐规则与订阅地址](Anywhere/README.md) · [完整规则目录](https://github.com/reddishJade/private_proxy/blob/anywhere-published/README.md)

### sing-box

- Source JSON：[SingBox/Source](SingBox/Source)
- 二进制规则集：[SingBox/RuleSet](SingBox/RuleSet)

`.json` 适合查看和进一步编辑，`.srs` 适合在 sing-box 中作为本地二进制规则集使用。仓库不提供完整的 sing-box 出站配置，节点、DNS、路由和策略组需要在自己的 sing-box 配置中定义。

## 规则目录

规则文件都位于 `Mihomo/Provider`，并通常同时提供以下格式：

| 名称 | 用途 |
| --- | --- |
| `ai` | 本仓库维护的五家在线 AI 服务；国内 AI 由通用分流规则处理 |
| `apple` | 自维护核心 Apple 服务，默认直连 |
| `cdn` / `cdn@ip` | CDN 域名与 IP-CIDR |
| `direct` | 精确域名和域名后缀，不接受上游关键词 |
| `applications` | 仅保留 LocalSend 和 Windows 同名进程，在通用域名与 IP 拒绝后匹配 |
| `domestic` / `domestic@ip` | 国内域名与 IP-CIDR |
| `download` / `download@ip` | 下载相关服务与地址 |
| `games` / `games@cn` | 可选上游游戏分类，不用于默认模板 |
| `google` / `google@cn` | 精简 Google 服务 / 国内与 FCM、PKI 直连例外 |
| `microsoft` / `microsoft@cn` | 精简 Microsoft 服务 / 系统更新及国内例外 |
| `youtube` | YouTube 专属域名，独立出口 |
| `github` | GitHub 核心业务，下载优先进入 CDN |
| `private` / `private@ip` | 私有域名与私有地址 |
| `proxy` | 通常需要代理的域名 |
| `reject` / `reject@ip` | 广告、跟踪、恶意地址等拦截规则 |
| `streaming` / `streaming@ip` | 流媒体服务 |
| `telegram@ip` | Telegram 官方 CIDR，默认 CDN |

命名约定：

- `@cn`：面向中国大陆网络环境的域名拆分，通常用于直连。
- `@ip`：IP-CIDR 规则，使用时需要将 `behavior` 设置为 `ipcidr`。
- `.yaml`：可读的 Mihomo YAML 规则集。
- `.mrs`：Mihomo 二进制规则集，体积更小、加载更快。
- `skk-*`、`dler-*`：从对应上游规则目录生成的细分规则，适合需要更细粒度控制的用户。

也可以浏览 [全部 Mihomo 规则文件](https://github.com/reddishJade/private_proxy/tree/main/Mihomo/Provider)。

## 目录结构

```text
.
├── Mihomo/
│   ├── Full_Config/mihomo.yaml  # Mihomo / Clash Meta 完整配置模板
│   ├── Rule.yaml                # 可嵌入已有配置的规则示例
│   └── Provider/                # Mihomo YAML 与 MRS 规则集
├── Shadowrocket/
│   ├── config.conf              # Shadowrocket 配置模板
│   └── ruleset/                 # 历史规则文件
├── SingBox/
│   ├── Source/                  # sing-box source JSON
│   └── RuleSet/                 # sing-box .srs 规则集
├── Code/
│   ├── config.yaml              # Mihomo 规则合并配置
│   ├── rule_merger.py           # Mihomo 规则合并入口
│   ├── skk_ruleset.py           # 生成 ruleset.skk.moe 规则
│   ├── dler_ruleset.py          # 生成 dler-io/Rules 规则
│   └── singbox_converter.py     # Mihomo YAML → sing-box Source JSON
└── .github/workflows/
    └── update-rules.yml         # 自动同步与构建流程
```

## 自维护 AI 规则

[`Code/local/ai.yaml`](Code/local/ai.yaml) 是 `ai` 域名规则的唯一来源，覆盖 ChatGPT/Codex、Claude/Claude Code、Gemini/Antigravity、Muse 和 Grok（含 Build 的专属后端）。不自动合并第三方 AI 大合集、Apple Intelligence 或通用 GitHub/Google 登录与 CDN 域名。共享网络依赖由其他策略处理；第三方遥测不进入 AI 专组。默认 Mihomo 模板不再引用额外的 OpenAI/Anthropic/DeepMind 规则或宽泛的 SKK AI IP 规则；现有 Reject 优先及 UDP 拦截设置保持不变。部分端点依据社区规则，尚需客户端实测；此规则不承诺覆盖所有企业登录及语音 IP。

## 按用途分流


域名分流依次检查拒绝与直连规则、专属服务、下载、GitHub、CDN、Google 和 Microsoft，最后检查通用代理与国内规则。`downloads.claude.ai` 单独走 CDN，Claude 登录和 API 保持 AI 出口。AI、YouTube 和 GitHub 分别用对应组查询 DNS。保留 `nameserver-policy` 顺序，避免宽规则先命中。

已知目标地址在任何放行前检查 `reject@ip`，不触发 DNS。完整模板对这些地址跳过嗅探。只有未分类目标才在 IP 阶段解析并再次检查拒绝，之后才允许私网和 LocalSend 直连。已按域名交给远端代理解析的连接不受本地最终地址检查。单独使用规则片段时，需自行同步完整模板的嗅探配置。

- Apple 核心服务默认直连；地区限定服务未自动添加例外。Apple Intelligence 不属于 AI 组。
- Google 默认代理，FCM 和明确中国地区服务直连；Chrome 等下载走 CDN。Microsoft 更新与明确国内服务直连，其余核心服务走 Proxy；公共云租户不按厂商整段收录。
- GitHub Release 资源下载、codeload、对象下载和 GHCR 走 CDN。网页、API、`uploads.github.com` 和 Git 走 GitHub。同域 HTTPS 路径无法区分，git clone 可能与网页共用出口。
- Telegram IP 自动同步 [官方 CIDR](https://core.telegram.org/resources/cidr.txt)；域名仍走通用规则。
- 网易云音乐、游戏不再参与默认配置；保留可选 SKK / Dler 及 games / games@cn 域名规则，删除无持续更新来源的 games@ip。
- 默认模板使用 MRS 域名和 IP 规则，classical 保留 YAML。构建只读校验两份模板的路由顺序、行为类型、格式、链接和缓存路径。模板不一致会中止发布。

## 本地生成

需要 Python 3.10 或更高版本：

```bash
python -m venv .venv

# macOS / Linux
source .venv/bin/activate

# Windows PowerShell
# .venv\Scripts\Activate.ps1

pip install -r Code/requirements.txt
```

规则合并器的输出路径是相对于 `Code` 目录解析的，因此运行时请先进入该目录：

```bash
cd Code

# 生成并更新 Mihomo Provider
python rule_merger.py config.yaml

# 生成 SKK 与 Dler 的细分规则
python skk_ruleset.py
python dler_ruleset.py
```

将 Mihomo YAML 转换为 sing-box Source JSON：

```bash
# 回到项目根目录后执行
cd ..
python Code/singbox_converter.py \
  Mihomo/Provider/proxy.yaml \
  SingBox/Source/proxy.json \
  --behavior domain
```

MRS 和 SRS 属于客户端使用的二进制格式。本地生成时请使用对应平台的 Mihomo / sing-box 命令行工具。GitHub Actions 会自动生成 Mihomo MRS，以及仓库合并规则和静态规则对应的 sing-box JSON 和 SRS。

## 自动更新

`.github/workflows/update-rules.yml`：

- 每 12 小时运行一次（UTC 00:00 与 12:00，即北京时间 08:00 与 20:00）；本地规则、合并配置或 MRS 构建流程变更时也自动构建。
- 同步多个公开上游规则源。
- 合并并校验 Mihomo YAML 规则。
- 根据 Provider 的 behavior 使用 Mihomo 生成 domain/ipcidr MRS；classical 保留 YAML，并清理其遗留 MRS。
- 只有规则发生变化时才提交更新。

主要上游包括：

- [ruleset.skk.moe](https://ruleset.skk.moe/)
- [SukkaW/Surge](https://github.com/SukkaW/Surge)
- [DustinWin/ruleset_geodata](https://github.com/DustinWin/ruleset_geodata)
- [appshubcc/bett-rules](https://github.com/appshubcc/bett-rules)
- [dler-io/Rules](https://github.com/dler-io/Rules)
- [blackmatrix7/ios_rule_script](https://github.com/blackmatrix7/ios_rule_script)
- [ACL4SSR/ACL4SSR](https://github.com/ACL4SSR/ACL4SSR)

## 免责声明

本项目只提供规则整理、转换和配置示例，不提供代理节点或代理服务。使用前请确认：

1. 你拥有合法有效的代理服务订阅。
2. 你的使用行为符合所在地法律法规和相关服务条款。
3. 你理解规则匹配、DNS、TUN 和 Fake-IP 设置可能影响网络访问。

使用本项目产生的配置、网络行为及相关风险由使用者自行承担。

## 致谢

感谢所有上游规则项目及开源社区贡献者：

- [SukkaW/Surge](https://github.com/SukkaW/Surge)
- [DustinWin/ruleset_geodata](https://github.com/DustinWin/ruleset_geodata)
- [appshubcc/bett-rules](https://github.com/appshubcc/bett-rules)
- [dler-io/Rules](https://github.com/dler-io/Rules)
- [Loyalsoldier/clash-rules](https://github.com/Loyalsoldier/clash-rules)
- [blackmatrix7/ios_rule_script](https://github.com/blackmatrix7/ios_rule_script)
- [xndeye/rule-merger](https://github.com/xndeye/rule-merger)

如果这个项目对你有帮助，欢迎点亮 [Star](https://github.com/reddishJade/private_proxy)。
