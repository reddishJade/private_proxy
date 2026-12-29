# PopCat

由 [Code/popcat_converter.py](../Code/popcat_converter.py) 从 Mihomo Provider 生成一份基础模块和可直接订阅的远程规则集。参考 [PopCat 模块格式](https://pop-cat.com/docs/modules.html)、[分流规则](https://pop-cat.com/docs/routing.html) 和 [AI 生成模块指南](https://pop-cat.com/docs/ai.html)。

## 推荐导入方式

先移除旧的 `meta-*.sgmodule` 和 `meta-*-static.sgmodule`，避免重复规则。按以下顺序导入两个模块，在 PopCat 模块列表中保持 Base 在 Routing 上方：

1. [base.sgmodule](https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/base.sgmodule)：策略组、协议限制、无效和已知受阻 IP、连接检测及兜底。
2. [routing.sgmodule](https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/routing.sgmodule)：按顺序引用远程规则集。

选择 `Proxy`、`AI`、`CDN`、`Final` 策略组的实际节点。AI 保持「家宽」筛选，CDN 排除「家宽」。与 Mihomo 一样，下载规则优先于 AI，通用 CDN/共享存储在 AI 之后；没有独立 YouTube 策略组。

## 直接导入规则集（可选）

不使用 Routing 模块时，可以分别导入下表的 [独立规则列表](generated/ruleset)，为每份列表设置表中的出口，并按顺序放在 Base 下方。Base 仍用于定义策略组、组合条件及 FINAL。不要同时启用 Routing 和单独导入的列表。

| 顺序 | 规则集 | 出口 |
| --- | --- | --- |
| 1 | private | DIRECT |
| 2 | skk-reject-drop | REJECT-DROP |
| 3 | reject | REJECT |
| 4 | direct | DIRECT |
| 5 | apple | DIRECT |
| 6 | google@cn | DIRECT |
| 7 | microsoft@cn | DIRECT |
| 8 | download | CDN |
| 9 | ai | AI |
| 10 | cdn | CDN |
| 11 | google | Proxy |
| 12 | microsoft | Proxy |
| 13 | proxy | Proxy |
| 14 | domestic | DIRECT |
| 15 | private@ip | DIRECT |
| 16 | applications | DIRECT |
| 17 | telegram@ip | CDN |
| 18 | download@ip | CDN |
| 19 | cdn@ip | CDN |
| 20 | domestic@ip | DIRECT |

规则集链接前缀：

```text
https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/ruleset/
```

拼接文件名（如 `ai.list`）即可。生成的列表每行是 `类型,值`，无出口列。

## 设计与限制

- PopCat 在同一模块内把远程列表排在手写规则之前，多个列表则保持声明顺序。基础规则独立放在上方模块，避免改变原有匹配顺序。
- 远程列表本身不能表达策略组、AND 或 FINAL，所以不再把大型规则列表做成内联模块，仅保留少量必要基础规则。
- 规则更新后需在客户端更新 Routing（或单独导入的规则集）；远程列表下载失败时 PopCat 会跳过该列表。
- PopCat 不支持 UDP 3478～19302 端口范围，已省略；其 IP 规则只匹配目标 IP，不主动解析域名，因此不重复添加解析后的 reject@ip 检查。
- 不支持的 classical 类型及含 `*` 的域名仍由生成器记录并跳过。基础模块必须小于 4 MiB。

`update-rules` 工作流自动更新生成物。安装 `Code/requirements.txt` 后可运行：

```sh
python Code/popcat_converter.py
# 离线指定连接检测输入：
python Code/popcat_converter.py path/to/connectivity-check.yaml
```
