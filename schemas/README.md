# Schema 来源

这三份 Schema 对应 `annw-mod-manager/crates/core` 的 `ModManifest`、`RuntimeManifest` 和 `RegistryIndex`（schema_version=1）。普通 Mod 版本/依赖使用 SemVer，runtime 使用 `RuntimeVersion`/`RuntimeVersionRange`，runtime 索引引用使用 `RuntimeManifestRef`；两者 JSON 仍是字符串，不能据此把四段 runtime 版本交给 SemVer 解析。Schema 只做结构检查；路径、版本范围、SPDX、HTTPS、重复项、ZIP 与实际哈希仍由 core 做语义验证。

**当前状态**：文件按 core 的 serde/schemars 结构建立，本环境尚未成功运行 Rust 生成器，不能宣称已是真实导出结果。整合时必须用固定 manager `v0.1.0` 的 `annw-mod-tool schema export --output-dir` 输出替换并审阅；若生成器随后调整描述、title 或 definitions，以该固定版本为准。CI 负责导出临时的 `mod-manifest.schema.json`、`runtime-manifest.schema.json`、`index.schema.json`，与提交文件做解析后的 JSON 语义比较，不能为维护方便跳过漂移检测。

清单 JSON 不写 `$schema` 字段，因为 core 使用 `deny_unknown_fields`。编辑器可在工作区设置中按路径关联：

- `mods/**/*.json` → `schemas/mod-manifest.schema.json`
- `runtimes/**/*.json` → `schemas/runtime-manifest.schema.json`
- 生成的 `v1/index.json` → `schemas/index.schema.json`

`examples/xingyistarry.mp/0.11.3.json` 是另一种明确命名的待激活审阅记录，不应错误套用 ModManifest。
