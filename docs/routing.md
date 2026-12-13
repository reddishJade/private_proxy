# 分流设计

[返回项目首页](../README.md) · [默认配置](../Mihomo/Full_Config/mihomo.yaml) · [规则片段](../Mihomo/Rule.yaml)

## 设计原则

规则的价值来自它所实现的策略，而不是收录的域名数量。需要独立出口的服务使用自维护名单；国内 IP、通用代理、下载、广告拦截等基础分类复用上游。共享认证、公共云、CDN 和第三方遥测不因厂商归属自动进入专项组。

不单独设置国内 AI、游戏、网易云音乐或其他流媒体出口。游戏、音乐等可选上游规则仍可独立使用，但不属于默认个人分流配置。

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
| `proxy` / `domestic` | domain | Proxy / DIRECT | Sukka、Dler、DustinWin |
| `domestic@ip` | ipcidr | DIRECT | Sukka、Dler、bett |
| `private` / `private@ip` | domain / ipcidr | DIRECT | Sukka、DustinWin、bett |
| `direct` | classical | DIRECT | Sukka，仅精确域名和后缀 |
| `applications` | classical | LocalSend 直连 | 本地 |
| `reject` / `reject@ip` | domain / ipcidr | REJECT | 多上游合并 |
| `reject-drop` | domain | REJECT-DROP | Sukka 独立导出 |
| `connectivity-check` | domain | 80 端口直连、DNS 过滤 | MetaCubeX 外部规则 |
| `fakeip-filter` | domain | Real-IP 例外 | DustinWin、bett |

实际来源及过滤条件以 [Code/config.yaml](../Code/config.yaml) 为准。Provider 名称 `reject-drop` 引用仓库中的 `skk-reject-drop.mrs`。

域名规则中，`+.example.com` 匹配根域和子域，裸 `example.com` 匹配精确主机。后缀 `@ip` 表示 CIDR 规则；`@cn` 表示面向中国大陆网络环境的业务例外，而非单纯的国家域名后缀。

默认配置有 25 个 Provider：domain、ipcidr 使用 MRS，只有 `direct` 和 `applications` 使用 classical YAML。可读的 YAML 和 sing-box 导出均保留。游戏、流媒体和 `skk-*`、`dler-*` 等独立导出不等于默认启用。

## 匹配顺序

Mihomo 按顺序匹配，命中后停止。以下是默认模板的简化顺序：

```text
协议限制、无效 IP 拒绝
  ↓
已知目标 IP 拒绝（no-resolve）
  ↓
连接检查、私有域名、广告拦截、明确直连
  ↓
Claude 下载例外 → AI → YouTube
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

这不是对最终网络目的地址的全局防火墙：已按域名交给远端代理解析的连接，最终拨号地址可能不受本地 IP 检查。严格的地址隔离需要另外考虑系统及远端出站控制。

广告拦截优先于普通业务规则；Safe Browsing 的四个已确认误拦主机在构建时排除，不豁免整个厂商域名。

## 专项业务

- **AI：** [本地名单](../Code/local/ai.yaml) 覆盖 ChatGPT/Codex、Claude/Claude Code、Gemini/Antigravity、Muse、Grok/Build。登录和 API 保持专用出口，`downloads.claude.ai` 作为精确例外走 CDN。不整体收录共享 Google 登录、公共云或 AI IP。
- **YouTube：** [本地名单](../Code/local/youtube.yaml) 包括网站、专属 API、`googlevideo.com` 和图片域名。优先于 Google 和 CDN。节点地区需要手动选择并实际播放验证，不能仅凭节点名称认定免广告。
- **GitHub：** [本地名单](../Code/local/github.yaml) 覆盖交互、API 和 Git。明确的 Release 资源、Codeload、对象文件及 GHCR 下载优先走 CDN，上传端点回 GitHub。相同域名上的 HTTPS 路径不由域名规则区分。
- **Apple / Google / Microsoft：** Apple 核心服务直连；Google、Microsoft 核心境外业务代理，明确的地区服务、FCM、PKI、Windows 和 Office 更新端点按直连例外处理。共享公共云不按所有者整段归类。
- **Telegram：** [官方 CIDR](https://core.telegram.org/resources/cidr.txt) 的 IP 流量默认 CDN，网页和其他域名交由通用规则，不假定所有 Telegram 流量使用同一节点。

## DNS 与协议

完整模板使用 Fake-IP。按规则选择真实地址或 Fake-IP，随后按照 `nameserver-policy` 决定解析器。AI、YouTube、GitHub 各自使用对应策略组的 DoH；普通境外 DNS 使用 Proxy，国内和明确直连服务使用国内解析器。Download / CDN 当前也使用普通境外解析器，不承诺解析出口与业务出口始终一致。

DNS 策略映射顺序具有语义，不应由格式化工具按字母排序。应用拿到 Fake-IP 不代表请求已经完成真实 DNS 解析，也不代表所有流量都经过同一出口。

默认协议限制：

| 条件 | 动作 |
| --- | --- |
| UDP 443 | REJECT-DROP |
| UDP 3478 / 19302 | REJECT-DROP |
| 目标端口 853 | REJECT |

这些限制可能影响 HTTP/3、STUN、TURN、DoT、DoQ 和实时语音，不能保证阻止所有 WebRTC 或 DoH 流量。ChatGPT Voice 的有限 UDP 3478 例外曾在受控环境验证，但未进入默认模板，也未完成真实通话测试。需要时应重新核对 [OpenAI 官方语音地址](https://openai.com/chatgpt-voice.json) 和节点 UDP 能力。

## 验证边界


发现问题时优先记录具体服务、目标域名、命中的规则、实际策略组和可复现请求，再决定是否补充规则或调整优先级。不要公开订阅链接、认证头、节点凭据或签名下载地址。
