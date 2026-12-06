# Anywhere

基于 [Sukka](https://github.com/SukkaW/Surge) 的 Apple 平台分流体系，结合 [Anywhere Hub](https://github.com/chikacya/anywhere-rules) 的专项订阅。

## 使用

复制表格中的订阅链接，在 Anywhere 的 Routing 中添加订阅；或复制导入地址到 Safari 地址栏打开。

路由模式选择 Rule，默认出口选择代理。基础规则设为 DIRECT，专项规则按表中策略分配。内置同名服务设为 Default；自定义规则采用最长后缀匹配，相同模式按 Routing 列表顺序确定优先级。订阅更新保留本地策略。Grok、OneDrive 优先测试直连。

## 推荐规则

### 基础直连

| 规则 | 策略 | 订阅 | 导入地址 |
| --- | --- | --- | --- |
| LAN | DIRECT | [订阅](https://raw.githubusercontent.com/reddishJade/private_proxy/anywhere-published/Rules/LAN.arrs) | `anywhere://add-rule-set?link=https://raw.githubusercontent.com/reddishJade/private_proxy/anywhere-published/Rules/LAN.arrs` |
| ChinaDomain | DIRECT | [订阅](https://raw.githubusercontent.com/reddishJade/private_proxy/anywhere-published/Rules/ChinaDomain.arrs) | `anywhere://add-rule-set?link=https://raw.githubusercontent.com/reddishJade/private_proxy/anywhere-published/Rules/ChinaDomain.arrs` |
| ChinaIP | DIRECT | [订阅](https://raw.githubusercontent.com/reddishJade/private_proxy/anywhere-published/Rules/ChinaIP.arrs) | `anywhere://add-rule-set?link=https://raw.githubusercontent.com/reddishJade/private_proxy/anywhere-published/Rules/ChinaIP.arrs` |
| direct | DIRECT | [订阅](https://raw.githubusercontent.com/reddishJade/private_proxy/anywhere-published/Rules/direct.arrs) | `anywhere://add-rule-set?link=https://raw.githubusercontent.com/reddishJade/private_proxy/anywhere-published/Rules/direct.arrs` |
| domestic_cdn | DIRECT | [订阅](https://raw.githubusercontent.com/reddishJade/private_proxy/anywhere-published/Rules/domestic_cdn.arrs) | `anywhere://add-rule-set?link=https://raw.githubusercontent.com/reddishJade/private_proxy/anywhere-published/Rules/domestic_cdn.arrs` |

### Apple 与 Microsoft

| 规则 | 策略 | 订阅 | 导入地址 |
| --- | --- | --- | --- |
| AppleCN | DIRECT | [订阅](https://raw.githubusercontent.com/reddishJade/private_proxy/anywhere-published/Rules/AppleCN.arrs) | `anywhere://add-rule-set?link=https://raw.githubusercontent.com/reddishJade/private_proxy/anywhere-published/Rules/AppleCN.arrs` |
| AppleCDN | DIRECT | [订阅](https://raw.githubusercontent.com/reddishJade/private_proxy/anywhere-published/Rules/AppleCDN.arrs) | `anywhere://add-rule-set?link=https://raw.githubusercontent.com/reddishJade/private_proxy/anywhere-published/Rules/AppleCDN.arrs` |
| AppleServices | DIRECT（按需） | [订阅](https://raw.githubusercontent.com/reddishJade/private_proxy/anywhere-published/Rules/AppleServices.arrs) | `anywhere://add-rule-set?link=https://raw.githubusercontent.com/reddishJade/private_proxy/anywhere-published/Rules/AppleServices.arrs` |
| MicrosoftCDN | DIRECT | [订阅](https://raw.githubusercontent.com/reddishJade/private_proxy/anywhere-published/Rules/MicrosoftCDN.arrs) | `anywhere://add-rule-set?link=https://raw.githubusercontent.com/reddishJade/private_proxy/anywhere-published/Rules/MicrosoftCDN.arrs` |
| OneDrive | 直连优先 | [订阅](https://raw.githubusercontent.com/chikacya/anywhere-rules/main/rules/common/OneDrive.arrs) | `anywhere://add-rule-set?link=https://raw.githubusercontent.com/chikacya/anywhere-rules/main/rules/common/OneDrive.arrs` |

### AI 专项

| 规则 | 策略 | 订阅 | 导入地址 |
| --- | --- | --- | --- |
| ChatGPT | PROXY | [订阅](https://raw.githubusercontent.com/chikacya/anywhere-rules/main/rules/common/ChatGPT.arrs) | `anywhere://add-rule-set?link=https://raw.githubusercontent.com/chikacya/anywhere-rules/main/rules/common/ChatGPT.arrs` |
| Claude | PROXY | [订阅](https://raw.githubusercontent.com/chikacya/anywhere-rules/main/rules/common/Claude.arrs) | `anywhere://add-rule-set?link=https://raw.githubusercontent.com/chikacya/anywhere-rules/main/rules/common/Claude.arrs` |
| Gemini | PROXY | [订阅](https://raw.githubusercontent.com/chikacya/anywhere-rules/main/rules/common/Gemini.arrs) | `anywhere://add-rule-set?link=https://raw.githubusercontent.com/chikacya/anywhere-rules/main/rules/common/Gemini.arrs` |
| Grok | 直连优先 | [订阅](https://raw.githubusercontent.com/chikacya/anywhere-rules/main/rules/common/Grok.arrs) | `anywhere://add-rule-set?link=https://raw.githubusercontent.com/chikacya/anywhere-rules/main/rules/common/Grok.arrs` |
| Muse | PROXY（按需） | [订阅](https://raw.githubusercontent.com/chikacya/anywhere-rules/main/rules/common/Muse.arrs) | `anywhere://add-rule-set?link=https://raw.githubusercontent.com/chikacya/anywhere-rules/main/rules/common/Muse.arrs` |
| AppleIntelligence | PROXY（按需） | [订阅](https://raw.githubusercontent.com/reddishJade/private_proxy/anywhere-published/Rules/AppleIntelligence.arrs) | `anywhere://add-rule-set?link=https://raw.githubusercontent.com/reddishJade/private_proxy/anywhere-published/Rules/AppleIntelligence.arrs` |

### 开发、通信与视频

| 规则 | 策略 | 订阅 | 导入地址 |
| --- | --- | --- | --- |
| GitHub | PROXY | [订阅](https://raw.githubusercontent.com/chikacya/anywhere-rules/main/rules/common/GitHub.arrs) | `anywhere://add-rule-set?link=https://raw.githubusercontent.com/chikacya/anywhere-rules/main/rules/common/GitHub.arrs` |
| Telegram | PROXY | [订阅](https://raw.githubusercontent.com/reddishJade/private_proxy/anywhere-published/Rules/Telegram.arrs) | `anywhere://add-rule-set?link=https://raw.githubusercontent.com/reddishJade/private_proxy/anywhere-published/Rules/Telegram.arrs` |
| YouTube | PROXY | [订阅](https://raw.githubusercontent.com/chikacya/anywhere-rules/main/rules/common/YouTube.arrs) | `anywhere://add-rule-set?link=https://raw.githubusercontent.com/chikacya/anywhere-rules/main/rules/common/YouTube.arrs` |

## 完整目录

[全部规则与实时条数](https://github.com/reddishJade/private_proxy/blob/anywhere-published/README.md) · [规则文件](https://github.com/reddishJade/private_proxy/tree/anywhere-published/Rules) · [来源与转换报告](https://github.com/reddishJade/private_proxy/blob/anywhere-published/catalog.json) · [规则审计](https://github.com/reddishJade/private_proxy/blob/anywhere-published/audit.json)

## 构建

Node.js 22+：

```sh
node Anywhere/build.mjs --test
node Anywhere/build.mjs /tmp/anywhere
```

GitHub Actions 每 12 小时更新 `anywhere-published` 分支。规则目录与条数随构建生成。Sukka 分类从现有 `Mihomo/Provider/skk-*.yaml` 发现，专项订阅直接引用上游。规则数据沿用各自上游许可。

[Anywhere 路由文档](https://github.com/NodePassProject/Anywhere/blob/main/Documentations/Routing.md)
