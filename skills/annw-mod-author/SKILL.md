---
name: annw-mod-author
description: 为 Tactical Annihilation Mod 制作管理器标准 ZIP 和版本清单，适配已有发布包，核对插件身份、兼容性与逐文件哈希；用于作者接入或发布新 Mod 版本。
---

# ANNW Mod 制作

产出真实可验证的标准 ZIP 与 `mods/<mod_id>/<version>.json`。定位作者项目和 `annw-mod-meta` 检出目录；CLI 源码位于元数据仓库 `crates/cli`，共用规则来自独立 `annw-mod-schema`。

## 制作与校验

1. 阅读元数据仓库 `docs/releasing-a-mod.md`，核对作者的现有打包入口、真实 Release 与已有清单。需要字段解释时读 `docs/metadata.md`；不要凭旧示例猜字段。
2. 固定稳定小写 `mod_id`、SPDX 许可、依赖与插件声明版本。BepInEx 插件以 `BepInPlugin` 的 GUID/version 为准；.NET AssemblyVersion/FileVersion 可能仍是 `1.0.0`，不能直接当作 Mod 版本。
3. ZIP 根直接对应安装路径。普通 Mod 载荷只允许 `BepInEx/plugins/<子目录>/...`、`BepInEx/patchers/<子目录>/...`、`BepInEx/config/...`。BepInEx core、Doorstop、根卸载 BAT、原游戏程序集和发布文档不进入此 ZIP；许可证由同一 Release 页面或外层下载提供。
4. 配置文件使用正式默认值，不从开发游戏目录收集产物。需要 BepInEx 时写 `runtime.bepinex_version`，使用独立 runtime 版本范围；不要夹带运行时或当作普通 Mod 依赖。
5. 在隔离暂存目录逐项计算实际文件大小、SHA-256，写入 core 模型清单。记录实际适配的 `Assembly-CSharp.dll` SHA-256，游戏显示版本只辅助；兼容性不匹配由客户端警告，不伪造兼容哈希。
6. 优先使用 CLI 制作与验证包：

```text
annw-mod-tool manifest pack <payload_dir> <draft.json> <asset.zip> --manifest-out <manifest.json>
annw-mod-tool manifest validate <manifest.json>
annw-mod-tool archive verify <asset.zip> <manifest.json>
```

CLI 可在元数据仓库用 `cargo build --locked --release -p annw-mod-tool` 构建；Windows 使用 `cargo +stable-x86_64-pc-windows-msvc`。CLI 不要求安装桌面管理器。

## 发布边界

- 同一已收录 `mod_id@version` 的清单和制品不可替换；内容变更创建新版本。首次适配旧 Release 可以去掉外层包装或根 BAT，但要保持声明版本对应的 DLL/配置原始字节，并重新计算新 ZIP 哈希。
- 用户授权发布时，上传独立标准 asset，再从真实 HTTPS URL 下载验包。没有实际可下载的 asset 时保留草稿，不激活清单、不编造 URL。
- 用户只要求制作或校验时，交付本地包、清单和验证结果；不要据此推送仓库或发布 Release。授权已覆盖的发布步骤直接完成，不新增确认流程。
- 测试只使用暂存目录和合成游戏根，不安装到真实游戏目录。正式签名私钥不属于作者交付物。

交付时说明 Mod ID/版本、包与清单位置、实际验证结果，以及仍未完成的发布步骤。正式已收录示例为元数据仓库 `mods/xingyistarry.mp/0.11.3.json`。
