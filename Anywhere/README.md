# Anywhere · Private Proxy

基于 [Sukka](https://github.com/SukkaW/Surge) 的 Apple 平台分流体系，结合 [Anywhere Hub](https://github.com/chikacya/anywhere-rules) 的专项订阅。

## 规则目录

| 分类 | 规则 |
| --- | --- |
| 基础与地区 | LAN、ChinaDomain、ChinaIP、direct、domestic_cdn、global |
| Apple | AppleCN、AppleCDN、AppleServices、AppleIntelligence、icloud_private_relay |
| Microsoft | MicrosoftServices、MicrosoftCDN、OneDrive |
| 网络 | cdn、download、speedtest、cloudmounter |
| 开发与通信 | GitHub、gitlab、Telegram、Teleproto |
| AI | ChatGPT、Claude、Gemini、Grok、Muse |
| 其他 | Google、YouTube、game-download |

Sukka 分类从现有 `Mihomo/Provider/skk-*.yaml` 产物自动发现；域名与 IP 规则按分类合并，中国 IPv4 和 IPv6 合并为 ChinaIP。专项订阅直接使用原 Hub 地址。

## 使用

访问 [Anywhere Hub](https://reddishjade.github.io/private_proxy/)，按需选择规则，点击「导入 Anywhere」。

推荐基础直连：LAN、ChinaDomain、ChinaIP、direct、domestic_cdn、AppleCN、AppleCDN、MicrosoftCDN。专项服务根据地区和网络质量选择出口；Grok 优先测试直连。Telegram 与 Teleproto 分别提供完整服务规则和 IP 专项，可任选其一。

内置同名服务设置为 Default，自定义代理规则设置为 PROXY 或指定节点。Anywhere 同层规则采用最长后缀匹配，相同模式按 Routing 列表顺序决定优先级。订阅更新保留本地策略配置。大型集合按 100,000 条上限分片，完整使用时导入各分片。

## 构建与发布

Node.js 22+。运行：

```sh
node Anywhere/build.mjs --test
node Anywhere/build.mjs /tmp/anywhere
```

GitHub Actions 每 12 小时构建一次，发布至 `anywhere-published` 分支。GitHub Pages 使用 GitHub Actions 发布源。

- [规则文件](https://github.com/reddishJade/private_proxy/tree/anywhere-published/Rules)
- [来源与转换报告](https://github.com/reddishJade/private_proxy/blob/anywhere-published/catalog.json)
- [规则审计](https://github.com/reddishJade/private_proxy/blob/anywhere-published/audit.json)

转换报告记录来源、规则数及格式转换统计；规则审计统计相同模式和跨策略域名后缀覆盖。

## 上游

- [SukkaW/Surge](https://github.com/SukkaW/Surge)
- [chikacya/anywhere-rules](https://github.com/chikacya/anywhere-rules)
- [Anywhere 路由文档](https://github.com/NodePassProject/Anywhere/blob/main/Documentations/Routing.md)

规则数据沿用各自上游的许可。
