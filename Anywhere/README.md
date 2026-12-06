# Anywhere · Private Proxy

基于原 [Anywhere Hub](https://github.com/chikacya/anywhere-hub) 的一键导入协议，独立实现轻量目录；没有复制原站代码、图标、MITM、用户统计或隐私报告。规则按网络用途而非公司全量归属分类。

## 使用

- 生成物发布到独立 `anywhere-published` 分支，不修改现有 Mihomo、Shadowrocket、SingBox 工作流。
- GitHub Pages 使用 GitHub Actions 作为发布源；首次需要在仓库 Settings → Pages → Source 选择 GitHub Actions。随后手动运行 `Anywhere rules and Hub` 或等待计划任务。
- Pages 地址：`https://reddishjade.github.io/private_proxy/`（以部署实际成功为准）。
- 订阅稳定地址：`https://raw.githubusercontent.com/reddishJade/private_proxy/anywhere-published/Rules/<name>.arrs`。
- 基线：LAN、ChinaDomain、ChinaIP、AppleCN、AppleCDN、MicrosoftCN、MicrosoftCDN；专项服务按实际出口需求导入，optional 不自动导入。国家分流 CN 可作为补充，无法审计内置数据库；阻止 DNS 泄漏时 IP 回退收益有限。
- 内置同名服务保持 Default；代理规则导入时为 Default，需要显式 PROXY/节点时手工选择。不要同时导入原 Hub 的同名规则。
- 自定义同层最长后缀胜出，等长相同规则取 Routing 列表上方。Apple/Microsoft 聚合兜底是可选的，避免把共享 CDN 整体代理。
- AppleCN/CDN 与 MicrosoftCN/CDN 使用仓库已有 Sukka 产物，避免重复抓取；ChinaDomain 以 GEOLOCATION-CN 和 Sukka domestic 为基础。Apple/Microsoft CDN 仍需实际测速，规则无法证明实时 CDN 调度或账号地区。
- 跳过不支持的关键词、正则、进程、include、ASN 等类型；精确域名仅在专项或明确允许的集合中扩大为后缀并计数。跳过 SKK 水印域名。GeoSite 的精确规则不扩大。源数据经既有 merger 转换的损失无法由本次二次转换完全恢复。
- `audit.json` 报告相同规则及跨策略后缀覆盖；它不是实际流量正确率报告。域名和 IP 回退语义按 [官方路由文档](https://github.com/NodePassProject/Anywhere/blob/main/Documentations/Routing.md)。
- AI 专项优先 v2fly 官方社区分类而非混合 AI 规则，不强行纳入 Stripe、Auth0、Sentry、Google Storage 等共享服务；共用身份认证/API 依赖默认出口。手工补充需要实际流量日志验证。

## 构建

Node.js 22+，无额外依赖。`node Anywhere/build.mjs --test` 运行转换及冲突检查的单元测试；`node Anywhere/build.mjs /tmp/anywhere` 生成站点。远程源失败或为空即拒绝发布；检查 CIDR、条数上限和源 SHA-256。生成物保留每项来源及转换统计。

## 来源与许可

生成数据源见 catalog.json 与输出文件头；沿用本仓库已有数据的原始来源见 Code/config.yaml。新增来源分别遵循各自上游许可：SukkaW/Surge AGPL-3.0、v2fly/domain-list-community MIT、blackmatrix7/ios_rule_script GPL-2.0、ACL4SSR CC BY-SA 4.0、MetaCubeX/meta-rules-dat 与 AWAvenue 见其仓库 LICENSE。此处不重授权上游规则。归属和许可链接见 [Sukka](https://github.com/SukkaW/Surge)、[v2fly](https://github.com/v2fly/domain-list-community)、[BK7](https://github.com/blackmatrix7/ios_rule_script)、[ACL4SSR](https://github.com/ACL4SSR/ACL4SSR)、[MetaCubeX](https://github.com/MetaCubeX/meta-rules-dat)、[AWAvenue](https://github.com/TG-Twilight/AWAvenue-Ads-Rule)。本目录的独立转换及页面代码不复制第三方源码。
