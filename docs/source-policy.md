# 规则来源与迁移

- 优先使用厂商机器可读数据，按官方文档核对功能依赖；DLC 原始分类为社区补充。
- 使用已有格式的编译产物时注明原始上游。独立 `skk-*`、`dler-*` 输出保留上游语义。
- 域名归属、功能依赖和代理策略不是同一件事。区域标签和第三方共享服务不能自动决定出口。
- 构建日志记录规则来源及处理前后的条目数；必选源失败阻止发布。集合差分仅作为 CI 摘要。
- 不维护独立单元/集成测试套件；保留生成文件、内核编译及配置自身的校验。

## 规则集

`claude`、`openai` 为服务精简版（不主动接入 DLC 独立标记的遥测条目）；`claude@full`、`openai@full` 增加官方文档或上游明确的认证、验证及遥测端点。`ai` 使用完整版，并聚合 Gemini、Grok、Cursor 等服务。精简版不是遥测阻断列表，第一方后缀可能已经包含遥测子域。第三方共享主机进入完整版后，其他业务对它的访问也可能被同样分流；通用下载源、支付与公共云不整体纳入。

DLC 叶子文件直接使用：`anthropic`、`openai`、`google-deepmind`、`xai`、`cursor`。不自建递归分类数据库；`include:` 需改为明确的叶子文件，正则/关键词在域名型产物中不支持并记录警告。Anywhere 的 AI 补充消费生成的 `ai.yaml`，仍受其原生后缀语义限制。

YouTube 使用 DLC 的 MetaCubeX YAML 投影：保留封闭品牌 .youtube TLD，排除共享 ggpht 父域，使用精确的 Google API/负载均衡端点。连接检测统一使用 MetaCubeX。

默认广告域名集收敛为 Bett category-ads-all、AWAvenue、原有 Sukka no-drop（PCDN/HTTPDNS）。明确业务例外和 AI 集合重叠优先于广告拦截；独立上游订阅及 reject@ip 不随之缩减。更具体的非 AI 广告域仍可拦截。

Google、Apple 的核心域稳定且原始分类包含多租户或无关品牌域，暂保留小型本地集。Microsoft 官方 M365 API 和地区服务策略待单独迁移；不自动将 `@cn` 解释为可直连。Apple Intelligence / Private Relay 暂不改变现有策略。

`.` / `*.` 型通配符暂不扩大接入范围，现有多客户端导出语义不一致。
