---
name: annw-mod-registry
description: 在 annw-mod-meta 审核或收录 Mod/runtime 清单，验证 Schema 与远程制品，构建和发布 minisign 签名索引；用于注册、升级、下架及目录发布维护。
---

# ANNW 元数据维护

在 `annw-mod-meta` 操作。CLI 与开发文档在本仓库；类型、路径、依赖、归档和验签规则来自固定提交的 `annw-mod-schema`，不得复制到脚本中形成另一套标准。

## 收录与审核

1. 核对用户本次授权范围以及现有版本清单。先读 `docs/releasing-a-mod.md`；模型字段有疑问时读 `docs/metadata.md`。新增 Mod 放在 `mods/<mod_id>/<version>.json`，BepInEx 独立放在 `runtimes/bepinex/<version>.json`。
2. 核对真实作者 Release、标准 asset、SPDX、插件身份、依赖/冲突和实际游戏程序集哈希。已有版本不可原地更改；修复发新版本，下架从后续索引省略而不改旧制品。
3. 使用本仓库锁定的 Rust CLI 校验，不用自行实现的 Python/TypeScript 验包替代它：

```text
cargo build --locked --release -p annw-mod-tool
python tools/validate.py --tool <annw-mod-tool路径> --remote
```

Windows Cargo 使用 `+stable-x86_64-pc-windows-msvc`。远程校验会核对实际下载字节、逐文件大小与哈希，同时检查提交的 Schema 快照与核心真实导出一致。合成 fixture 不得进入正式目录。

## 索引与签名

需要签名或信任根操作时才读 `trust/README.md`；镜像任务读 `docs/mirroring.md`。不生成正式私钥，不打印、提交或导出 Actions Secret；公开公钥来自 `trust/annw-registry.pub`。

```text
annw-mod-tool index build <manifest_dir> <output> <api_host> [previous_index]
annw-mod-tool index verify <index.json> <index.json.minisig> <public_key>
```

- 索引固定每个版本清单 SHA-256，清单再固定 ZIP 和安装文件哈希。API Host 不是新的信任根。
- 正式发布由受保护的 main workflow 完成：校验旧签名、生成递增 generation、签名并验签、非强制推送 registry。单纯构建索引不代表已有有效签名。
- 用户要求收录并上线时，在授权范围内提交/推送并跟进发布结果；用户只要求审阅时交付结果，不发布。没有必要时不要求再次批准已授权步骤。
- 发布后下载实际线上索引和签名，以仓库正式公钥用 CLI 独立验签，再核对新 Mod 引用。不要把工作流启动、缓存命中或本地构建当作线上成功。
- 索引 generation 不得降低；保留的已发布版本引用不可变。签名、generation、下载或哈希失败时修复真实原因，不关闭检查、强推目录或制造成功记录。

交付清单/提交位置、CLI 校验结果和实际发布状态；没有完成签名或远程验包时明确说明。
