# 规则来源与更新审计

这是来源重构的第一阶段。现有路由、DNS、Provider 内容和各客户端生成格式保持不变，
不以减少本地条目数量为目标。

## 来源选择

优先使用厂商发布的网络端点文档、机器可读接口和实际业务说明。社区原始数据是
补充和发现候选的来源，不把上游的服务归属直接解释为流量用途、地域可达性或
出口策略。二次编译项目的修正也需要分别评估。

`Code/source_evidence.yaml` 记录本地规则文件的参考来源、分流意图和审核状态。
`baseline` 表示保留旧名单、尚未逐条复核来源；**引用官方文档不等于名单中每条规则都由
该文档证实**。来源登记仅用于审计，绝不自动扩展路由范围。

- AI：按产品和业务依赖评估。遥测、认证、风控、安全检查和 CDN 是不同用途；
  第三方身份本身既不是接受也不是排除的依据。保留必要的精确端点和业务例外。
  不将任何规则集合表述为账号安全或地域合规的保证。
- YouTube：检查区域别名及专属媒体端点，避免吞入 Google 共用图片、认证或 CDN
  域名。Google Maps 的官方端点文档可作为共享域名的反例。
- Google / Microsoft 的 @cn：审核明确的区域、推送、PKI 和系统更新例外。
  官方企业放行文档本身不能证明某地域能够可靠直连。
- 文档无法证实的候选可来自 DLC、Sukka、Dler 等社区，必须明确其用途和适用范围。
  DLC 的 include、attribute、affiliation 与正则不能用简单逐行拼接替代编译语义。

## 自动检查

更新规则的 Actions 正常构建前检查来源登记。主配置合并时生成
`source-inputs.json`，记录每个输入的路径/URL、规则行为、解析及转换后的条目数量与
SHA-256、补充规则的对照和接受结果、显式排除及最终输出摘要。
哈希是按排序去重后的规则文本计算，不是 HTTP 原始响应字节，也不证明每条规则的
真实业务归属。Sukka 和 Dler 独立导出的所有分类不是该主配置来源报告的范围。

构建后、发布前生成 `semantic-diff.json`。PR 使用目标分支的基线提交；正常定时构建使用
检出的提交。报告提供默认模板本地 Provider 的增删、精确域名及后缀覆盖变化，
并模拟有限的 TCP/443 域名见证样本在旧、新模板下的路由、DNS 和 Fake-IP 匹配。
这有助于发现一个更宽的共享域名吞掉原有业务规则。报告明确标记采样上限、未模拟的
外部 Provider 与范围限制；IP、进程、端口、DNS 实际解析及内核行为不由该模型证明。
报告保留为 Actions artifact；原有单元测试和 Mihomo/Sing-box 校验仍是发布门禁。
差分在第一阶段是供审查的证据，而非禁止一切合规的上游变更。

`Monitor official rule evidence` workflow 每周检查登记的官方页面，提取域名样式候选，
与最近成功的快照对比，保留报告和缓存。网页导航、示例和第三方域名也可能出现在候选
列表中，故不直接生成规则；文档获取失败会标记 unavailable 并保留最后成功结果。
缓存若过期或不存在，本轮建立新基线而不是声称没有变更。此监控不写主分支、不阻断
现有规则更新。

本地使用：

```sh
python Code/source_audit.py --validate-catalog
# 先构建，再对照 git 中的基线
python Code/source_audit.py --base-ref HEAD --output /tmp/semantic-diff.json
python Code/reference_snapshot.py --previous /tmp/references.json --output /tmp/references.json
# 可选：在主规则构建时保留输入摘要
(cd Code && PRIVATE_PROXY_SOURCE_AUDIT=/tmp/source-inputs.json python rule_merger.py config.yaml)
```

## 后续迁移

按 AI、YouTube、Apple、Google、Microsoft 的顺序独立审核来源，不一次性替换所有规则。
新增、缺漏、匹配范围扩大、地域标签及遥测/认证等依赖的处理应独立记录。
仅在解释并验证行为差异后，才替换本地载荷或修改出口策略。现有声明的
Claude 支持范围不因为维护者不用该产品而自动删除。
