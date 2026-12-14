# ANNW Mod 元数据与工具

《湮灭之战》（Tactical Annihilation）的公共 Mod/runtime 清单、作者与维护者 CLI、配套 Skills 和开发文档。这里不保存游戏程序集、大体积制品或正式签名私钥。

- [`annw-mod-schema`](https://github.com/xingyi-starry/annw-mod-schema)：独立 Rust 核心，提供模型、JSON Schema 导出、验包、依赖解析和验签。
- 本仓库：`annw-mod-tool` CLI、公开元数据、Skills 与作者/维护者文档。
- [`annw-mod-manager`](https://github.com/xingyi-starry/annw-mod-manager)：Windows 桌面客户端、发现、账本与事务安装。

## 开发与使用 CLI

需要 Rust 1.100.1 或更新版本。CLI 独立于桌面程序：

```text
cargo build --locked --release -p annw-mod-tool
cargo test --locked --workspace
cargo install --locked --path crates/cli
```

Windows 使用 MSVC 工具链，将命令的 `cargo` 改为 `cargo +stable-x86_64-pc-windows-msvc`。完整命令见 [crates/cli/README.md](crates/cli/README.md)，开发与核心版本更新见 [docs/development.md](docs/development.md)。

## 作者接入

阅读 [发布一个 Mod 版本](docs/releasing-a-mod.md)，将只含安装载荷的标准 ZIP 发布到自己的 Release，再提交 `mods/<mod_id>/<version>.json`。普通 Mod 只写入批准的 BepInEx 子目录；BepInEx core、Doorstop 和根卸载脚本不属于普通 Mod。

当前收录：

- [XingyiStarry MP 0.11.3](mods/xingyistarry.mp/0.11.3.json)：多人联机。
- [XingyiStarry Minimap 1.0.0](mods/xingyistarry.minimap/1.0.0.json)：独立战斗小地图。
- [XingyiStarry Model Zoom 0.1.0](mods/xingyistarry.modelzoom/0.1.0.json)：提高模型切换为兵牌的相机高度阈值。

各 Mod 使用独立的 `-annw.zip` 标准包。BepInEx 5.4.23.5 由 [runtime 清单](runtimes/bepinex/5.4.23.5.json) 单独管理。

## 配套 Skills

每个目录包含真正的 `SKILL.md` 入口，可由支持 Skills 的 agent 按其加载机制使用。向 agent 提供本仓库路径及作者项目或部署目标：

| Skill | 工作范围 |
|---|---|
| [annw-mod-author](skills/annw-mod-author/SKILL.md) | 制作标准 ZIP、版本清单与真实制品校验 |
| [annw-mod-registry](skills/annw-mod-registry/SKILL.md) | 审核收录、Schema 校验、签名索引发布与验证 |
| [annw-mod-mirror](skills/annw-mod-mirror/SKILL.md) | 按签名和内容哈希生成静态镜像并同步 |

Skills 调用同一个 CLI，不维护另一套安全规则；普通开发文档是它们的参考资料。

## 元数据与镜像

默认 API Host：`https://raw.githubusercontent.com/xingyi-starry/annw-mod-meta/registry`。

```text
/v1/index.json
/v1/index.json.minisig
/v1/manifests/{mod_id}/{version}.json
/v1/artifacts/sha256/{archive_sha256}
```

公钥与签名运维见 [trust/README.md](trust/README.md)，协议见 [docs/metadata.md](docs/metadata.md)，镜像见 [docs/mirroring.md](docs/mirroring.md)。Host 不建立新的信任根；索引签名、清单和制品哈希必须全部验证。同一已发布 `mod_id@version` 不可变，任何修复发新版本。

本地完整校验：

```text
python tools/validate.py --tool <annw-mod-tool路径> --remote
```

元数据使用 CC0-1.0；CLI、脚本、Skills、开发文档和由 MIT 核心导出的 Schema 使用 MIT。每个 Mod 的许可由其清单单独声明。
