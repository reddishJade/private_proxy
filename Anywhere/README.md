# Anywhere · Private Proxy

以仓库已有 Sukka 全量归一化路由产物（Mihomo/Provider/skk-*.yaml）为基本盘。自动发现新分类，不重复建设现成专项规则。以 Sukka 面向 Apple 平台的整体分流体系为参考，而非仅采用 Apple 公司相关规则。

- 排除 sogouinput、neteasemusic、clash_fake_ip_filter 、聚合 ai、全部 stream/streaming 系列，以及全部 reject 系列（含广告、钓鱼、DROP/no-drop、URL Regex）；不将 DNS/URL 正则伪装成路由规则。无可表示条目的集合跳过并记录。没有独立 Copilot、AppleTV、AppleNews 规则；仅保留指定 AI 专项和 YouTube，其他通用规则可能含相关域名。
- 合并同名域名/IP 产物，China IPv4/IPv6 合并。保留 Sukka 规则类别，精确域名转换为后缀时记录扩展，剔除水印。既有 merger 已丢弃的原始规则类型无法恢复。
- 超过 100,000 条自动按排序分片；完整集合须导入所有分片，分片数变化时需调整订阅。本 Hub 不发布任何拦截、聚合 AI 或聚合/地区流媒体规则。
- 基础推荐 LAN、ChinaDomain（纯 Sukka domestic）、ChinaIP、direct、domestic_cdn、AppleCN、AppleCDN、MicrosoftCDN。Telegram 直接使用 Sukka，Teleproto 可能重叠，二选一。其他分类可选。
- GitHub、YouTube、ChatGPT、Claude、Gemini、Grok、Muse、Google、OneDrive 直接链接原 [Anywhere Hub](https://github.com/chikacya/anywhere-rules) 成品订阅，不重新发布。Grok 先测直连，必要时代理。外部规则会独立更新，可能含共享依赖，需自行验证。旧 v1 自建专项订阅应替换为新 Hub 显示的链接，已删除旧自建版本。
- 内置同名服务设为 Default；代理类首次导入为 Default，需要显式 PROXY 或节点时在 App 选择。相同模式以 Routing 列表上方优先，同层最长后缀优先。不要把所有可选规则一起导入。
- audit.json 审计相同模式和域名后缀交叉，不等价于实际流量测试。
- Sukka 原始规则及许可：[SukkaW/Surge](https://github.com/SukkaW/Surge)。外部专项的版权与上游归属见原 Hub 的文件。独立转换和页面代码不复制原站源码。

## 发布

生成物独立发布到 anywhere-published 分支，原三个客户端不变。GitHub Pages 地址：https://reddishjade.github.io/private_proxy/ 。若尚未启用 Pages，在 Settings → Pages 中将 Source 设为 GitHub Actions，再运行 Anywhere rules and Hub。每 12 小时更新。Node 22+，运行 node Anywhere/build.mjs --test 测试、node Anywhere/build.mjs /tmp/anywhere 构建。
