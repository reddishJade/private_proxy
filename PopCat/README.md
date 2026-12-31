# PopCat

移除旧的 `meta-*.sgmodule`，选择一种导入方式：

- 完整模式： [Base](https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/base.sgmodule) → [Routing](https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/routing.sgmodule)。
- 拆分模式（如 iOS 加载完整 Routing 失败）： [Base](https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/base.sgmodule) → [Routing Domain](https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/routing-domain.sgmodule) → [Routing IP](https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/routing-ip.sgmodule)。

按上述顺序从上到下排列模块。两种模式规则相同，不要同时启用完整 Routing 和拆分 Routing。

选择 Proxy、AI、CDN、Final 的节点。AI 筛选家宽，CDN 排除家宽。规则更新后，在客户端更新模块。

## 独立规则集

可用以下规则集替代完整或拆分 Routing，保留 Base。按表中顺序导入并指定出口，不要与 Routing 模块同时启用。

| 规则集（从上到下、从左到右） | 出口 |
| --- | --- |
| [private](https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/ruleset/private.list) | DIRECT |
| [skk-reject-drop](https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/ruleset/skk-reject-drop.list) | REJECT-DROP |
| [reject](https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/ruleset/reject.list) | REJECT |
| [direct](https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/ruleset/direct.list) · [apple](https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/ruleset/apple.list) · [google@cn](https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/ruleset/google@cn.list) · [microsoft@cn](https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/ruleset/microsoft@cn.list) | DIRECT |
| [download](https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/ruleset/download.list) | CDN |
| [ai](https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/ruleset/ai.list) | AI |
| [cdn](https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/ruleset/cdn.list) | CDN |
| [google](https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/ruleset/google.list) · [microsoft](https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/ruleset/microsoft.list) · [proxy](https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/ruleset/proxy.list) | Proxy |
| [domestic](https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/ruleset/domestic.list) · [private@ip](https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/ruleset/private@ip.list) · [applications](https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/ruleset/applications.list) | DIRECT |
| [telegram@ip](https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/ruleset/telegram@ip.list) · [download@ip](https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/ruleset/download@ip.list) · [cdn@ip](https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/ruleset/cdn@ip.list) | CDN |
| [domestic@ip](https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/ruleset/domestic@ip.list) | DIRECT |

## 注意

- 不支持 UDP 端口区间；IP 规则仅匹配目标 IP。
- 远程规则集下载失败会被跳过；应用内更新模块后检查结果。
- [PopCat 官方文档](https://pop-cat.com/docs/routing.html) · [生成器](../Code/popcat_converter.py)
