# XingyiStarry MP 0.11.3：待标准 asset 的真实内容样例

这里的 `0.11.3.json` 是 `annw-verified-content-inventory/v1` 审阅记录，**不是** core 的 ModManifest。它存在的目的是避免在没有合规下载地址时编造 URL 或把旧 ZIP 标为可用。

证据来源为本地 `annw-mp/releases/0.11.3/installers/XingyiStarry-MP-0.11.3.zip`，审阅时实际读取 ZIP 条目并对每个文件计算 SHA-256。源 ZIP 为 663500 字节，整包 SHA-256 为 `8d4dcb6b439c6e56e4644ddc9363d2adb5eb64c0d6269d20e94d24cd6e54381c`。

源包的 7 DLL+cfg 内容可以复用；根 `Uninstall-XingyiStarry-MP.bat` 的 3273 字节及其 SHA-256 也记录下来，目的是明确它必须被排除，而不是悄悄忽略。按 [打包步骤](../../docs/releasing-a-mod.md#xingyistarry-mp-0113-的复现步骤) 生成新 asset 后，重新计算新 ZIP 的大小和整包哈希。

另已只读查询 `v0.11.3` Release 资产元数据：只有旧普通包、with-BepInEx 包与 SHA256SUMS，没有独立的合规标准 asset。这里不把旧包线上大小或摘要冒充本地审阅 ZIP 的信息。

激活时需要：

1. 作者把新生成的标准 ZIP 作为独立 asset 上传到 `https://github.com/xingyi-starry/annw-mp` 的 Release；不能复用含 BAT 的旧 asset。
2. 以 core 模型字段建立 `mods/xingyistarry.mp/0.11.3.json`，将本记录的 `files` 原样带入；`runtime_requirement` 对应核心字段 `runtime`，其余 metadata/game/plugin_guids/exclusive_directories 对应同名字段。
3. 为新标准 asset 填写真实 HTTPS URL、大小和 SHA-256，不指向外层文档 ZIP，不写 `pending_standard_asset` 或任何未知字段。
4. 在 PR 中运行远程 artifact 验包并附结果，通过审阅后才合并。
