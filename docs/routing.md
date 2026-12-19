# 分流设计

[返回项目首页](../README.md) · [默认配置](../Mihomo/Full_Config/mihomo.yaml) · [规则片段](../Mihomo/Rule.yaml)

## 设计原则

AI、YouTube、GitHub 等专项服务使用本地名单。国内 IP、通用代理、下载和广告拦截复用上游。共享认证、公共云、CDN 和第三方遥测按实际用途分流。

游戏、网易云音乐等服务使用通用策略，独立的上游规则可按需订阅。

## 默认规则目录

| Provider | 类型 | 默认用途 | 来源 |
| --- | --- | --- | --- |
| `ai` | domain | AI | 本地 |
| `youtube` | domain | YouTube | 本地 |
| `github` | domain | GitHub | 本地 |
| `apple` | domain | DIRECT | 本地 |
| `google` / `microsoft` | domain | Proxy | 本地 |
| `google@cn` / `microsoft@cn` | domain | DIRECT | 本地 |
| `download` / `cdn` | domain | CDN | Sukka + 本地补充 |
| `download@ip` / `cdn@ip` | ipcidr | CDN | Sukka |
| `telegram@ip` | ipcidr | CDN | Telegram 官方 CIDR |
| `proxy` / `domestic` | domain | Proxy / DIRECT | Sukka、Dler、DustinWin；Proxy 含本地共享认证补充 |
| `domestic@ip` | ipcidr | DIRECT | Sukka、Dler、bett |
| `private` / `private@ip` | domain / ipcidr | DIRECT | Sukka、DustinWin、bett |
| `direct` | classical | DIRECT | Sukka，仅精确域名和后缀 |
| `applications` | classical | LocalSend 直连 | 本地 |
| `reject` / `reject@ip` | domain / ipcidr | REJECT | 多上游合并 |
| `reject-drop` | domain | REJECT-DROP | Sukka 独立导出 |
| `connectivity-check` | domain | 80 端口直连、DNS 过滤 | MetaCubeX 外部规则 |
| `fakeip-filter` | domain | Real-IP 例外 | DustinWin、bett |

[Code/config.yaml](../Code/config.yaml) 定义上游及过滤条件。`reject-drop` 引用 `skk-reject-drop.mrs`。

`+.example.com` 匹配根域和子域，`example.com` 匹配精确主机。`@ip` 表示 CIDR 规则，`@cn` 表示中国大陆网络环境下的业务例外。

默认配置有 25 个 Provider，其中 23 个使用 MRS，`direct` 和 `applications` 使用 classical YAML。规则目录还提供可读 YAML，以及游戏、流媒体、`skk-*` 和 `dler-*` 等可选规则。

## 匹配顺序

Mihomo 按顺序匹配，命中后停止。以下是默认模板的简化顺序：

```text
协议限制、无效 IP 拒绝
  ↓
已知目标 IP 拒绝（no-resolve）
  ↓
连接检查、私有域名、广告拦截、明确直连
  ↓
Claude/Grok Build 下载例外 → AI → YouTube
  ↓
Apple → Google/Microsoft 国内例外
  ↓
Download → GitHub → CDN
  ↓
Google → Microsoft → Proxy → Domestic
  ↓
未分类目标解析并再次检查拒绝 IP
  ↓
私网 IP → LocalSend → Telegram IP → 下载/CDN IP → 国内 IP
  ↓
Final
```

两份模板的 Provider 映射和路由顺序相同。完整模板额外通过 Sniffer 的 `skip-dst-address` 避免已知受阻 IP 被 SNI 覆盖。IP 拒绝分两次检查，以免为已分类域名强制提前解析。

远端代理解析域名时，最终目标 IP 由远端决定。需要严格限制目标地址时，应配合系统和远端的出站策略。

广告拦截优先于普通业务规则。构建时排除四个 Safe Browsing 安全检查主机。

## 专项业务

[AI](../Code/local/ai.yaml) 覆盖 ChatGPT/Codex、Claude/Claude Code、Gemini/Antigravity、Muse 和 Grok/Build。登录和 API 使用 AI；Claude 与 Grok Build 的专用下载主机和 Antigravity 自动更新端点走 CDN。共享 Google 登录、WorkOS 认证和公共云由通用规则处理。

[YouTube](../Code/local/youtube.yaml) 包括网站、专属 API、`googlevideo.com` 和图片域名，优先于 Google 与 CDN。

[GitHub](../Code/local/github.yaml) 处理网页、API、Git 和上传。Release 资源、Codeload、对象文件及 GHCR 优先走 CDN。Git clone 可能与网页共用 `github.com`，域名规则无法进一步区分 HTTPS 路径。

Apple 核心服务直连。Google、Microsoft 的境外核心服务走 Proxy，明确的地区服务、FCM、PKI、Windows 和 Office 更新直连。

Telegram 的 [官方 CIDR](https://core.telegram.org/resources/cidr.txt) 走 CDN，网页及其他域名按通用规则分流。

## DNS 与协议

完整模板通过 `fake-ip-filter` 选择真实地址或 Fake-IP，通过 `nameserver-policy` 选择解析器。AI、YouTube、GitHub 的 DoH 使用对应策略组；普通境外流量、Download 和 CDN 的境外 DNS 查询走 Proxy；国内及明确直连服务使用国内解析器。

`nameserver-policy` 按顺序匹配，编辑时保留键的顺序。

默认协议限制：

| 条件 | 动作 |
| --- | --- |
| UDP 443 | REJECT-DROP |
| UDP 3478 / 19302 | REJECT-DROP |
| 目标端口 853 | REJECT |

UDP 443 限制影响 HTTP/3，3478 / 19302 限制影响 STUN、TURN 和部分实时语音，853 限制影响 DoT 和 DoQ。使用 ChatGPT Voice 时，可根据 [OpenAI 官方语音地址](https://openai.com/chatgpt-voice.json) 设置 UDP 3478 例外，并选择支持 UDP 的 AI 节点。
