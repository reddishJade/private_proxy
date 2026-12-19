# Anywhere

[项目首页](../README.md) · [订阅目录](https://github.com/reddishJade/private_proxy/blob/anywhere-published/README.md)

Anywhere 订阅以 [Sukka](https://github.com/SukkaW/Surge) 为基础，`ai`、`download` 和 `global` 额外合并本仓库对应的专项域名。

## 如何使用

打开[订阅目录](https://github.com/reddishJade/private_proxy/blob/anywhere-published/README.md)，复制需要的订阅链接至 Anywhere 的 Routing，或将导入地址粘贴到 Safari 打开。

首次导入时使用 Default。在客户端设置各规则集的策略和顺序，刷新订阅会保留本地设置。建议将 `download`（CDN）放在 `ai`（AI）之前，将 `ai` 放在 `cdn` 与 `global` 之前；这样 AI 域名与子域命中 AI，但 Claude、Grok Build 等下载仍走 CDN。

| 分类 | 可用规则 |
| --- | --- |
| 基础与地区 | LAN、ChinaDomain、ChinaIP、direct、domestic_cdn、global |
| AI | ai、AppleIntelligence |
| Apple | AppleCN、AppleCDN、AppleServices |
| Microsoft | MicrosoftServices、MicrosoftCDN |
| 通信 | Telegram |
| 网络 | cdn、download |

## 规则来源

构建器读取 `Mihomo/Provider/skk-*.yaml`，根据 [catalog.yaml](catalog.yaml) 筛选分类，合并同类域名与 IP，ChinaIP 包含 IPv4 和 IPv6。其中 `ai`、`download`、`global` 分别读取 `Code/local/ai.yaml`、`Code/local/download.yaml`、`Code/local/proxy.yaml` 作为补充；订阅名称和地址维持不变。

Anywhere 的域名后缀匹配包含子域，精确域名转为后缀时会扩大匹配范围。规则类型及转换情况见 [Anywhere 路由文档](https://github.com/NodePassProject/Anywhere/blob/main/Documentations/Routing.md) 和发布分支的转换报告。

## 构建

Python 3.10+，在仓库根目录执行：

```sh
python -m pip install -r Code/requirements.txt
python Code/anywhere_converter.py
```

默认输出 `Anywhere/dist`。独立的 [GitHub Actions](../.github/workflows/anywhere.yml) 每 12 小时（UTC 01:30、13:30）、手动触发及相关配置变化时构建，发布至 `anywhere-published` 分支。

[规则文件](https://github.com/reddishJade/private_proxy/tree/anywhere-published/Rules) · [来源与转换报告](https://github.com/reddishJade/private_proxy/blob/anywhere-published/catalog.json) · [重复及后缀重叠报告](https://github.com/reddishJade/private_proxy/blob/anywhere-published/audit.json)

规则数据遵循 [Sukka 的许可条款](https://github.com/SukkaW/Surge#条款和协议)。
