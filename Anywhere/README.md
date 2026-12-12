# Anywhere

这里只使用 [Sukka 规则](https://github.com/SukkaW/Surge)。[打开订阅目录](https://github.com/reddishJade/private_proxy/blob/anywhere-published/README.md) 查看各分类的条数、订阅链接和导入地址。

## 订阅

在 Anywhere 的 Routing 中添加订阅链接，或把导入地址粘贴到 Safari 地址栏打开。

规则文件不预设分流策略。首次导入时，Anywhere 使用 `Default`。你可以在 Anywhere 中为每个规则集指定策略。刷新订阅会保留本地设置。

## 规则范围

| 分类 | 规则集 |
| --- | --- |
| 基础与地区 | `LAN`、`ChinaDomain`、`ChinaIP`、`direct`、`domestic_cdn`、`global` |
| AI | `ai`（聚合）、`AppleIntelligence` |
| Apple | `AppleCN`、`AppleCDN`、`AppleServices` |
| Microsoft | `MicrosoftServices`、`MicrosoftCDN` |
| 通信 | `Telegram` |
| 网络 | `cdn`、`download` |

构建脚本只读取 `Mihomo/Provider/skk-*.yaml`。[分类配置](catalog.yaml) 列出了排除的规则和分类前缀。同类域名和 IP 合并为一个规则集。`ChinaIP` 同时包含 IPv4 和 IPv6。

Anywhere 的域名后缀规则也匹配子域名。转换精确域名时，匹配范围会扩大。详见 [Anywhere 路由文档](https://github.com/NodePassProject/Anywhere/blob/main/Documentations/Routing.md)。

## 构建

使用 Python 3.10 或更高版本，在仓库根目录运行以下命令。默认输出目录为 `Anywhere/dist`。

```sh
python -m pip install -r Code/requirements.txt
python Code/anywhere_converter.py
```

GitHub Actions 每 12 小时更新 `anywhere-published` 分支。规则数据沿用 [Sukka 的许可条款](https://github.com/SukkaW/Surge#条款和协议)。

[规则文件](https://github.com/reddishJade/private_proxy/tree/anywhere-published/Rules) · [来源与转换报告](https://github.com/reddishJade/private_proxy/blob/anywhere-published/catalog.json) · [重复规则与域名后缀重叠报告](https://github.com/reddishJade/private_proxy/blob/anywhere-published/audit.json)
