# PopCat 模块

由 [Code/popcat_converter.py](../Code/popcat_converter.py) 从 `Mihomo/Provider` 的 YAML 和 MetaCubeX `connectivity-check` 自动生成，对应 FlClash `meta.yaml` 的规则顺序与 `Proxy`、`AI`、`CDN`、`Final` 策略组（非 Shadowrocket/Sukka 规则）。

`update-rules` 工作流在规则更新后会自动重新生成并提交 `PopCat/generated/`；PopCat 客户端内需手动更新模块。

## 导入方式

1. 若之前导入过旧的 `meta-*-static.sgmodule` 静态模块，请先全部移除，避免重复规则。
2. 按文件名升序导入 `PopCat/generated/` 下的**全部**模块，并保持此顺序（`meta-01.sgmodule` 定义策略组）。
3. 更新后检查各策略组选择：`AI` 包含 `Proxy` 和匹配 `家宽` 的节点，`CDN` 包含 `Proxy` 和排除 `家宽` 的节点，`Final` 可选 `Proxy` / `CDN` / `DIRECT`。

模块链接前缀：

```text
https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/
```

将前缀与 `PopCat/generated/` 下的文件名拼接即可（例如 `meta-01.sgmodule`）。大规则会按字节动态拆分，分片数量可能随上游规则增减而变化（生成时会自动清理旧分片），导入或升级时请以当前目录中的文件列表为准。此次广告规则精简发布后，旧的 `meta-02b.sgmodule` 将不再生成；已导入的用户请移除此模块，保留并更新 `meta-02a.sgmodule`。

## 规则顺序

1. `meta-01`：策略组、`UDP 443` / `DST-PORT 853`、无效 IP、`reject@ip`、`connectivity-check`（80 端口）、`private`、`skk-reject-drop`
2. `meta-02*`：`reject` → `REJECT`（按字节拆分，单模块不超过 4 MiB）
3. `meta-03`：`direct` → `DIRECT`
4. `meta-04`：`downloads.claude.ai` / `downloads.cursor.com` → `CDN`，其后 `ai` → `AI`
5. `meta-05`：`apple` / `google@cn` / `microsoft@cn` → `DIRECT`
6. `meta-06`：`download` / `cdn` → `CDN`
7. `meta-07`：`google` / `microsoft` / `proxy` → `Proxy`
8. `meta-08*`：`domestic` → `DIRECT`（按字节拆分，单模块不超过 4 MiB）
9. `meta-09`：`private@ip`、`applications` → `DIRECT`
10. `meta-10`：`telegram@ip` / `download@ip` / `cdn@ip` → `CDN`
11. `meta-11`：`domestic@ip` → `DIRECT`，最后 `FINAL,Final`

## 设计与限制（不等价于 Mihomo/FlClash）

- **为何不使用远程 `RULE-SET`**：PopCat 模块内的远程 `RULE-SET` 会先于手写规则展开，因此全部内联并按模块顺序拆分，以保持规则匹配顺序。
- **单模块 4 MiB 限制**：生成器按 UTF-8 字节数拆分（目标上限 3,500,000 字节），并校验每个生成模块严格小于 4 MiB。
- **省略 `UDP 3478:19302` 端口范围**：PopCat 不支持该端口范围写法，已省略。
- **IP 规则不解析域名**：PopCat 中 IP 规则仅匹配字面 IP，不会对域名做 DNS 解析；因此 `mihomo.yaml` 中位于 `domestic` 之后的第二条 `reject@ip`（用于解析后拦截）在 PopCat 中与 `meta-01` 完全重复，已省略。
- **通配符与不支持的规则类型**：含 `*` 的域名或不支持的 classical 规则类型会在生成日志中打印并跳过；来源格式异常或单条规则/模块超限会导致生成失败。

## 本地运行

安装 `Code/requirements.txt` 后，从仓库根目录执行：

```sh
python Code/popcat_converter.py
```

如需离线运行，可传入本地的 `connectivity-check.yaml` 路径：

```sh
python Code/popcat_converter.py path/to/connectivity-check.yaml
```
