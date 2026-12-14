# Schema 来源

这三份编辑器 Schema 由独立 `annw-mod-schema` 的 Rust 类型真实导出。当前固定依赖见根 Cargo.toml；CLI 位于本仓库 `crates/cli`，协议版本为 1。

```text
annw-mod-tool schema export --output-dir schemas
```

普通 Mod 版本/依赖使用 SemVer，BepInEx 使用独立的三/四段 RuntimeVersion 和范围。Schema 只检查结构；路径、版本范围、SPDX、HTTPS、重复项、ZIP 与实际哈希由同一核心进一步校验。`tools/validate.py` 比较临时导出与提交快照，不能绕过漂移检查。

清单不写 `$schema` 字段，因为核心使用 deny_unknown_fields。编辑器通过 `.vscode/settings.json` 将 mods、runtimes 和生成索引关联到对应 Schema。真实示例见 `mods/xingyistarry.mp/0.11.3.json`。

Schema 源于 MIT 核心，按 MIT 提供；许可文本见 `../LICENSES/MIT.txt`。
