# 规则生成与维护

[项目首页](../README.md) · [分流设计](../docs/routing.md)

## 修改哪里

| 需要修改的内容 | 文件 |
| --- | --- |
| AI、YouTube 等专项域名 | [local/](local) |
| CDN、Download 本地补充与 LocalSend | [local/](local) |
| 上游来源、规则类型、过滤及排除项 | [config.yaml](config.yaml) |
| 默认策略顺序 | [Mihomo/Rule.yaml](../Mihomo/Rule.yaml) 和 [完整模板](../Mihomo/Full_Config/mihomo.yaml) |
| DNS、Sniffer、TUN 与策略组 | [完整模板](../Mihomo/Full_Config/mihomo.yaml) |

在 `local/` 或 `config.yaml` 修改规则，构建程序会更新 `Mihomo/Provider` 和 `SingBox` 下的文件。新增域名时记录用途与来源。

## 本地构建

环境：Python 3.10+、Git、Linux 或 WSL（运行仓库内的二进制工具）。从仓库根目录执行：

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r Code/requirements.txt

# 合并主规则和独立上游规则
python Code/rule_merger.py
python Code/skk_ruleset.py
python Code/dler_ruleset.py

# 编译 MRS 并只读校验模板
python Code/mrs_converter.py

# Mihomo 配置检查（不是实际业务测试）
.github/bin/mihomo -d "$(mktemp -d)" -f "$PWD/Mihomo/Full_Config/mihomo.yaml" -t
```

生成单个 sing-box 规则集的示例：

```sh
python Code/singbox_converter.py Mihomo/Provider/proxy.yaml SingBox/Source/proxy.json --behavior domain
.github/bin/sing-box rule-set compile --output SingBox/RuleSet/proxy.srs SingBox/Source/proxy.json
```

`python Code/singbox_converter.py --all` 批量转换并编译 `config.yaml` 中除 `applications` 外的主规则。

PopCat / Shadowrocket：`python Code/popcat_converter.py`（可传入本地 `connectivity-check.yaml`）。两者共用 `PopCat/generated/ruleset/*.list`；Shadowrocket 保留 PROXY / DIRECT 出口及原有客户端设置。

## 配置格式

```yaml
- path: output/example.yaml
  format: yaml
  behavior: domain
  upstream:
    local_example:
      type: file
      path: local/example.yaml
      format: yaml
      behavior: domain
```

源可以是本地文件（`type: file`、`path`）或 HTTP（`type: http`、`url`）。源和输出分别声明 `format` 与 `behavior`，behavior 可为 domain、ipcidr 或 classical。主配置的路径相对 Code 目录使用。先生成单服务的 `output/*.yaml`，后面的聚合集可直接引用它。DLC 叶子文件使用 `format: dlc`，精简版可通过 `exclude_attributes` 排除指定属性，完整版保留遥测。

常用配置：`include_rule_types` 限定规则类型；`exclude_rules` 排除指定条目；`exclude_against` 复用域名重叠过滤以保护已生成的业务集合；`exclude_against_except` 仅保留已在上游中声明、经本地文件显式审核的精确域名，不影响其他重叠过滤或 `exclude_rules`；`supplement` 添加经对照分类过滤的补充源。详细实例直接参考 [config.yaml](config.yaml)。

## 构建与发布

```text
config.yaml + local/ + HTTP 上游
  → rule_merger.py / skk_ruleset.py / dler_ruleset.py
  → Mihomo/Provider/*.yaml
  → mrs_converter.py → MRS + 只读模板校验
  → singbox_converter.py + sing-box → JSON / SRS
  → popcat_converter.py → PopCat/generated/*.sgmodule + 共享 ruleset/*.list
```

主规则逐个检查必选输入，缺失、读取或解析失败、意外为空时终止构建。SKK、Dler 的独立导出允许域名或 IP 拆分为空，并检查废弃列表的替代来源。classical 转换时只保留目标类型支持的规则。

MRS 按 behavior 编译：domain/ipcidr 使用 MRS，classical 保留 YAML。转换器只读校验两份模板的路由、Provider 映射、类型、格式、URL、缓存路径和生成文件。

[GitHub Actions](../.github/workflows/update-rules.yml) 每 12 小时、手动触发或相关代码及模板变更时执行。相关 PR 也执行同样的构建与内核配置检查，但不发布生成物。仅 main 的非 PR 构建通过后，将变化的生成物提交至 main。Python 依赖版本固定在 requirements.txt。

Anywhere 的[发布流程](../.github/workflows/anywhere.yml) 在 main 主规则构建成功后执行，也可手动触发。它读取最新的 Provider YAML 及 `Anywhere/catalog.yaml` 声明的补充来源，生成至 `anywhere-published` 分支。

## 回归验收

修改路由时检查域名后缀、首匹配、DNS 策略顺序和实际出口。在隔离实例使用真实节点测试受影响的业务，再更新日常配置。

规则来源选择、共享域名例外及迁移边界见 [规则来源与迁移](../docs/source-policy.md)。
