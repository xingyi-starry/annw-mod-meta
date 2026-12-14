# 发布一个 Mod 版本

## 1. 先制作标准安装 ZIP

标准 ZIP 的根直接对应游戏根目录。普通 Mod 的**每一个文件条目**只能位于：

```text
BepInEx/plugins/<你的目录>/...
BepInEx/patchers/<你的目录>/...
BepInEx/config/<你的配置>.cfg
```

ZIP 文件路径使用 `/`，不要额外包一层 `XingyiStarry-MP-1.2.3/`。普通 Mod 不允许：

- `BepInEx/core/`、`winhttp.dll`、`doorstop_config.ini`、`.doorstop_version`；它们属于独立 runtime；
- 游戏根或其他目录的 BAT/CMD/EXE/PS1/sh、卸载器或启动器；
- README、LICENSE、截图、源码、构建目录和游戏程序集；
- 绝对路径、盘符、UNC、`..`、反斜杠混淆、ADS、符号链接或 Windows 保留名；
- ZIP 中未在 manifest `files` 登记的文件，包括“只有一个无害说明”的情况。

作者 Release 可以同时提供包含文档和许可的外层归档，但它不是 registry 制品。请把**仅含标准载荷的 ZIP 作为独立 Release asset**，例如 `MyMod-1.2.3-annw.zip`。依赖的第三方许可在 Release 页面或外层文档中提供；不要把外层文档直接解入游戏。

ZIP 一旦上传并用于某个版本就不能替换，即使文件名相同也不行。重新压缩会改变整包 SHA-256；配错文件、路径错误、依赖修正或安全修复都发布新版本。

## 2. 计算制品与逐文件清单

先检查 ZIP 条目，再计算整包和每个条目的字节数、SHA-256。不要用 CRC、文件最后修改时间或 Git commit 代替。下面的 PowerShell 示意只读源 ZIP：

```powershell
$Zip = 'C:\path\MyMod-1.2.3-annw.zip'
Add-Type -AssemblyName System.IO.Compression
$Archive = [IO.Compression.ZipFile]::OpenRead($Zip)
$Sha = [Security.Cryptography.SHA256]::Create()
try {
    Get-FileHash -Algorithm SHA256 -LiteralPath $Zip
    foreach ($Entry in $Archive.Entries | Where-Object Name) {
        $Stream = $Entry.Open()
        try {
            [pscustomobject]@{
                Path = $Entry.FullName
                Size = $Entry.Length
                SHA256 = [BitConverter]::ToString($Sha.ComputeHash($Stream)).Replace('-', '').ToLowerInvariant()
            }
        } finally { $Stream.Dispose() }
    }
} finally { $Sha.Dispose(); $Archive.Dispose() }
```

CI 仍以固定版本的 `annw-mod-tool` 再验一遍，不能因作者提供了列表而跳过。

## 3. 编写版本 manifest

每个 SemVer 版本一个文件：

```text
mods/<mod_id>/<version>.json
```

`mod.id` 匹配 `[a-z0-9][a-z0-9._-]{0,127}`，路径、id 和版本必须一致。`kind` 为 `mod`，`schema_version` 当前为 `1`。`license` 使用 SPDX 表达式，`homepage` 和 artifact URL 必须为 HTTPS；作者数组、名称和描述不能为空。

`files` 逐条包含 `archive_path`、`install_path`、`size` 和小写 `sha256`。普通 Mod 二者通常相同。`plugin_guids` 填真正的 BepInEx GUID，供误装识别；不要把 C# 类名或文件名作为 GUID。

`exclusive_directories` 只声明该 Mod 独占且可清理的子目录，例如 `BepInEx/plugins/XingyiStarry.Mp`。不能声明整个 `BepInEx/plugins` 或共享 `BepInEx/config`。

依赖与可选依赖：

```json
"dependencies": [
  { "mod_id": "example.library", "version": ">=1.2.0, <2" },
  { "mod_id": "example.integration", "version": "^1.0", "optional": true }
]
```

同一个依赖 id 只能出现一次。需要时用 `conflicts` 表示明确不兼容范围，不要将可选依赖伪装成可跳过校验的必需依赖。

`game.assembly_sha256` 填写实际适配验证的 Assembly 哈希，`display_version` 只是显示文字。BepInEx 5 示例版本范围写为 `>=5.4.23.5, <6.0.0`，运行时实际需要 x64 官方包。`mod.version` 和普通依赖使用 SemVer；runtime 版本及范围使用独立的 RuntimeVersion 规则，接受三段或四段纯数字版本，四段版本不能强行截成 SemVer。

## XingyiStarry MP 0.11.3 的复现步骤

旧标准候选包包含根 BAT，不能直接提交。以下步骤从该 ZIP 提取**已核实的 8 个载荷**并重打标准 asset；不修改 DLL/cfg 字节，也不复制 ZIP 到本仓库。调整为你本机实际路径：

```powershell
$Source = 'D:\code\annw-lan\annw-mp\releases\0.11.3\installers\XingyiStarry-MP-0.11.3.zip'
$Stage = Join-Path $env:TEMP 'XingyiStarry-MP-0.11.3-annw-staging'
$Asset = Join-Path $env:TEMP 'XingyiStarry-MP-0.11.3-annw.zip'
$Allowed = @(
    'BepInEx/config/xingyistarry.mp.cfg',
    'BepInEx/plugins/XingyiStarry.Mp/Google.Protobuf.dll',
    'BepInEx/plugins/XingyiStarry.Mp/System.Buffers.dll',
    'BepInEx/plugins/XingyiStarry.Mp/System.Memory.dll',
    'BepInEx/plugins/XingyiStarry.Mp/System.Numerics.Vectors.dll',
    'BepInEx/plugins/XingyiStarry.Mp/System.Runtime.CompilerServices.Unsafe.dll',
    'BepInEx/plugins/XingyiStarry.Mp/XingyiStarry.Mp.dll',
    'BepInEx/plugins/XingyiStarry.Mp/XingyiStarry.Mp.Protocol.dll'
)
if (Test-Path -LiteralPath $Stage) { Remove-Item -Recurse -Force -LiteralPath $Stage }
New-Item -ItemType Directory -Path $Stage | Out-Null
Add-Type -AssemblyName System.IO.Compression
$Zip = [IO.Compression.ZipFile]::OpenRead($Source)
try {
    foreach ($Relative in $Allowed) {
        $Entry = $Zip.GetEntry($Relative)
        if ($null -eq $Entry) { throw "缺少 $Relative" }
        $Target = Join-Path $Stage ($Relative.Replace('/', '\'))
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Target) | Out-Null
        [IO.Compression.ZipFileExtensions]::ExtractToFile($Entry, $Target)
    }
} finally { $Zip.Dispose() }
if (Test-Path -LiteralPath $Asset) { Remove-Item -Force -LiteralPath $Asset }
Compress-Archive -Path (Join-Path $Stage '*') -DestinationPath $Asset -CompressionLevel Optimal
Get-FileHash -Algorithm SHA256 -LiteralPath $Asset
```

重新计算输出 ZIP 的整包大小/哈希，并逐项对照 `examples/xingyistarry.mp/0.11.3.json`。只有作者把此 `*-annw.zip` 上传 Release 后才可激活；当前 `examples` 的内容清单状态仍是“待作者发布标准 asset”。

## 4. 提 PR 与审阅

PR 应包含来源 Release、标准 asset URL、整包哈希、兼容性测试说明，以及是否有依赖变化。审阅者需检查作者身份、许可证、实际 ZIP，而不只看 JSON 格式。

CI 固定 `annw-mod-manager` 的 `v0.1.0`，运行 Schema、基础安全策略和本地合成 fixture。远程网络验包仅在仓库变量 `ANNW_VALIDATE_REMOTE_ARTIFACTS=true` 时启用；它绝不自动把 MP 旧 ZIP 当作合规 asset。

合并后才由 main 上受保护 workflow 生成新索引。generation 必须比 registry 分支已有值大，索引必须 minisign 签名。若 Secrets、私钥/公钥匹配、generation 或验证失败，发布会停止，不上传 unsigned 结果。

## 5. 修复、下架与回滚

- 修复：发布新版本，保留旧 `id@version` 和包字节。
- 用户回滚：选择仍兼容的旧版本；管理器重新执行下载/缓存校验和部署事务。
- 紧急下架：在后续 generation 的索引中省略受影响版本并附审阅记录；不修改旧 manifest。撤销密钥或处理恶意已签内容按 `trust/README.md` 执行。
- 不允许 force-push registry 分支来“重写历史”或降低 generation。
