# ANNW Mod 公共元数据仓库

本仓库保存《湮灭之战》（Tactical Annihilation）Mod 与 BepInEx 运行时的**版本清单、JSON Schema 和发布流水线**。这里不保存游戏、大体积 ZIP 或正式签名私钥；仓库内容以 CC0-1.0 提供，辅助脚本以 MIT 提供。

## 作者和维护者如何发布

```text
作者构建只含安装载荷的标准 ZIP，并上传到自己的 Release
  → 作者或维护者提交 mods/<mod_id>/<version>.json 的 PR
  → PR CI 校验 JSON Schema、不可变规则、ZIP 条目、逐文件 SHA-256
  → 审阅后合并 main
  → 仅 main 上受保护的 workflow 重建 /v1，generation 加一并 minisign 签名
  → 普通 git 非强制推送到 registry 分支
  → 客户端通过静态 Host 获取已签名索引、清单和作者 Release ZIP
```

默认 raw Host 为：

```text
https://raw.githubusercontent.com/xingyi-starry/annw-mod-meta/registry
```

客户端索引地址是 `<raw Host>/v1/index.json`，签名是 `<raw Host>/v1/index.json.minisig`。registry 分支是生成产物分支，**不要向它提交手写清单或手工改索引**。

`main` 是清单审阅边界，GitHub Actions Secrets 中的签名私钥是信任边界的一部分。只有来自本仓库 `main` 的 `push` 和显式 `workflow_dispatch` 可以发布；fork PR 不会获得正式私钥。没有 Secret 时发布会明确失败，绝不发布未签名索引。维护者务必保护默认分支和 `.github/workflows/`，限制环境审批人与 Actions 写权限。

## 不可变和安全约束

- 已发布的 `id@version` 不可变。不能重传同名 ZIP、覆盖旧清单或修改哈希；任何修复都发新版本。普通 Mod 使用 SemVer；BepInEx runtime 使用独立的三/四段数字版本，不能丢弃第四段。
- 普通 Mod 只能安装到 `BepInEx/plugins`、`BepInEx/patchers`、`BepInEx/config`，不能携带 `BepInEx/core`、Doorstop、游戏根目录 BAT/CMD/EXE/脚本。
- BepInEx core、`winhttp.dll` 和 `doorstop_config.ini` 通过独立的 `runtimes/bepinex/<version>.json` 管理，不塞进普通 Mod。
- 作者 Release 外层的 README、LICENSE、变更记录不直接解入游戏。作者仍应在 Release 页面或外层归档按各依赖许可提供声明。
- 索引签名验证身份，SHA-256 验证制品和每个文件。游戏兼容性以 `Assembly-CSharp.dll` 的 SHA-256 为权威，版本文本只用于显示。
- CI 不自动追随 Mod 作者最新的 GitHub Release；PR 必须固定具体 asset URL、字节数和哈希。

作者步骤和标准包例子见 [docs/releasing-a-mod.md](docs/releasing-a-mod.md)。镜像和游戏兼容规则分别见 [docs/mirroring.md](docs/mirroring.md) 与 [docs/game-compatibility.md](docs/game-compatibility.md)。

## 当前真实样例状态

`examples/xingyistarry.mp/0.11.3.json` 是根据作者本地 ZIP 实际条目计算的**已验证内容清单**，不是可下载的已发布 manifest。原 ZIP 的 7 个 DLL 和 1 个 CFG 已逐项核实，但同时包含新规范禁止的根 `Uninstall-XingyiStarry-MP.bat`，当前 Release 尚无可直接收录的合规标准 asset。

线上 `v0.11.3` Release 的资产列表也已只读确认，没有独立的合规标准 asset。因此该样例明确标为 `publication_status: pending_standard_asset`，不放进会被发布的 `mods/`，没有伪造下载 URL，也不会让 CI 下载旧外层 ZIP 冒充成功。作者发布只含这 8 个载荷的新 asset 后，再计算新 ZIP 的整包大小/SHA-256、写入核心模型清单并由维护者移入 `mods/xingyistarry.mp/0.11.3.json`。

`runtimes/bepinex/5.4.23.5.json` 使用官方 Release 的原始 ZIP，整包哈希已与本地下载归档核对。官方包中的 `.doorstop_version` 和 `changelog.txt` 是运行时专用非安装项，不进入游戏；其余 core 与 Doorstop 文件逐项登记。

## 本地校验和端到端 fixture

不要运行未固定版本的工具。CI 固定 manager 仓库 tag `v0.1.0`：

```bash
cargo install annw-mod-tool --locked \
  --git https://github.com/xingyi-starry/annw-mod-manager \
  --tag v0.1.0
python3 tools/fixture.py build --output .tmp/fixture
annw-mod-tool manifest validate .tmp/fixture/mods/example.text/1.0.0.json --allow-file-urls
annw-mod-tool manifest validate .tmp/fixture/mods/example.text/1.1.0.json --allow-file-urls
annw-mod-tool archive verify .tmp/fixture/artifacts/example.text-1.1.0.zip \
  .tmp/fixture/mods/example.text/1.1.0.json --allow-file-urls
annw-mod-tool index build .tmp/fixture/mods .tmp/fixture/registry \
  https://raw.githubusercontent.com/xingyi-starry/annw-mod-meta/registry \
  --allow-file-urls
```

fixture 完全由本仓库 Python 标准库脚本生成：两个极小纯文本 Mod 版本，含必选依赖、可选依赖和冲突关系，不含可执行文件。ZIP 时间戳固定，测试不需要外网；它们只写入忽略目录，不自动进入正式清单。签名端到端测试应使用 manager/core 自带的固定测试 fixture key，具体命令见 `tools/fixture.py --help` 输出的提示；测试密钥绝不能用于正式发布。

建议本地同时执行：

```bash
python3 tools/check_repository.py
annw-mod-tool schema export --output-dir .tmp/schemas
# 比较导出结果与 schemas/；PR 本地测试只构建索引，不生成正式签名。
```

本仓库创建过程未在本地运行 cargo；core 的固定内存 fixture key 由 manager 自己的签名单元测试覆盖，元数据 PR 不生成签名。CI 配置和待 core 同步位置会在 PR 中如实标注，不能用文档示例冒充测试成功。

## 仓库布局

```text
mods/<mod_id>/<version>.json        已激活、不可变 Mod 版本
runtimes/bepinex/<version>.json     独立运行时版本
schemas/*.schema.json               core 导出的 JSON Schema
examples/                           非激活真实内容清单和说明
tools/                              MIT 许可的确定性校验/fixture 辅助脚本
trust/README.md                     公钥、Secrets、轮换和撤销
.github/workflows/validate.yml      PR/main 校验
.github/workflows/publish-registry.yml  受保护的 main 发布
```
