# 规则生成与维护

[项目首页](../README.md) · [分流设计](../docs/routing.md)

## 修改哪里

| 需要修改的内容 | 文件 |
| --- | --- |
| AI、YouTube、GitHub 等专项域名 | [local/](local) |
| CDN、Download 本地补充与 LocalSend | [local/](local) |
| 上游来源、规则类型、过滤及排除项 | [config.yaml](config.yaml) |
| 默认策略顺序 | [Mihomo/Rule.yaml](../Mihomo/Rule.yaml) 和 [完整模板](../Mihomo/Full_Config/mihomo.yaml) |
| DNS、Sniffer、TUN 与策略组 | [完整模板](../Mihomo/Full_Config/mihomo.yaml) |

不要直接维护 `Mihomo/Provider` 和 `SingBox` 下的生成文件，它们会被自动构建覆盖。修改本地规则时记录业务用途和来源；不要因为某域名属于某家公司便将其纳入专项规则。

## 本地构建

需要 Python 3.10+、Git，以及可运行仓库内 Linux 工具二进制的 Linux / WSL 环境。以下命令从仓库根目录运行，建议在独立工作区构建。

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r Code/requirements.txt

# 合并主规则和独立上游规则
(cd Code && python rule_merger.py config.yaml)
python Code/skk_ruleset.py
python Code/dler_ruleset.py

# 编译 MRS 并只读校验模板
python Code/mrs_converter.py
python -m unittest discover -s Code

# Mihomo 配置检查（不是实际业务测试）
.github/bin/mihomo -d "$(mktemp -d)" -f "$PWD/Mihomo/Full_Config/mihomo.yaml" -t
```

生成单个 sing-box 规则集的示例：

```sh
python Code/singbox_converter.py Mihomo/Provider/proxy.yaml SingBox/Source/proxy.json --behavior domain
.github/bin/sing-box rule-set compile --output SingBox/RuleSet/proxy.srs SingBox/Source/proxy.json
```

全量 sing-box 构建由 [update-rules.yml](../.github/workflows/update-rules.yml) 执行，遍历主配置目标，但不转换 `applications`。独立 SKK、Dler 导出不包含在此转换范围内。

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

源可以是本地文件（`type: file`、`path`）或 HTTP（`type: http`、`url`）。源和输出分别声明 `format` 与 `behavior`，behavior 可为 domain、ipcidr 或 classical。主配置的路径相对 Code 目录使用。

常用配置：`include_rule_types` 限定规则类型；`exclude_rules` 排除指定条目；`supplement` 添加经对照分类过滤的补充源。详细实例直接参考 [config.yaml](config.yaml)。

## 构建与发布

```text
config.yaml + local/ + HTTP 上游
  → rule_merger.py / skk_ruleset.py / dler_ruleset.py
  → Mihomo/Provider/*.yaml
  → mrs_converter.py → MRS + 只读模板校验
  → singbox_converter.py + sing-box → JSON / SRS
```

主规则必选输入缺失、读取或解析失败、意外为空时终止构建，不以其他来源非空为理由继续发布。SKK、Dler 的独立拆分允许合法的空半边，并处理明确有替代来源的废弃列表。classical 转 domain 或 ipcidr 无法保留所有语义，不能用转换前的条目数推定覆盖能力。

MRS 按 behavior 编译：domain/ipcidr 使用二进制；classical 保留 YAML。转换器校验两个模板的路由及 Provider 映射、类型、格式、URL、缓存路径和产物存在性，不再自动改写模板。

[GitHub Actions](../.github/workflows/update-rules.yml) 每 12 小时、手动触发或相关代码及模板变更时执行。构建、单元测试与内核配置检查通过后，使用普通 Git 提交发布变化的生成物，不强制推送。

Anywhere 有独立的[构建与发布流程](../.github/workflows/anywhere.yml)，读取仓库 SKK YAML 快照，生成至 `anywhere-published` 分支。

## 回归验收

新增或修改规则时检查域名后缀、首匹配、DNS 策略顺序，以及目标是否落到预期组。构建通过只证明文件与配置满足相应检查，不证明账号业务、媒体或实时连接可用。

