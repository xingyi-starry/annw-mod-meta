# Registry 信任与签名运维

## 密钥边界

客户端信任根是维护者发布的 **Ed25519 minisign 公钥**；索引还固定每个版本清单的 SHA-256，清单再固定 ZIP 与载荷哈希。普通 raw Host 和镜像不是信任根。

本仓库不生成、不提交正式私钥，也不提供网关让 PR 间接取得私钥。正式自动化签名使以下对象共同进入信任边界：仓库与维护者账号、默认分支保护、workflow 内容、环境审批、GitHub Actions 及 Actions Secrets。自动签名不等同于离线或门限签名。

### 文件与 Secret

- 正式公钥应在首次发布时由维护者经独立带外核对后写入 `trust/annw-registry.pub`，并与客户端内置公钥比对。当前该文件**尚未建立**，不能拿测试公钥占位。
- `ANNW_REGISTRY_MINISIGN_PRIVATE_KEY`：Actions Secret，值为正式 Ed25519 minisign 私钥文件的完整文本（含 `untrusted comment` 与 base64 行），不是口令。
- `ANNW_REGISTRY_MINISIGN_PASSWORD`：Actions Secret，值为解密上述私钥的密码。若该私钥加密，则此 Secret 是必需的；不要为了方便在正式私钥上去掉密码。
- publish workflow 会把私钥写入运行器临时目录、限制文件权限、使用后删除，且永不上传 artifact 或日志。
- 管理器仓库的 Actions **Variable** `ANNW_REGISTRY_PUBLIC_KEY` 填同一公钥文件的完整文本或 base64 公钥行；客户端发布时将其编译进 Release 程序。它是公开值，不放私钥，也不是 Windows 代码签名证书。具体构建步骤见管理器仓库的 `docs/releasing.md`。

正式 key 与 core 固定 test fixture key 必须完全不同。正式密钥生成应在维护者受控的离线环境完成，例如兼容客户端的 minisign `minisign -G -E`；生成命令属于离线运维，不在本仓库或 CI 中执行。只将公钥提交本仓库和客户端，私钥备份交给受控密钥保管流程。

使用 minisign 2.x 时必须用 `-G -E` 生成 Ed25519 密钥；0.11/0.12 默认生成 Ed25519，使用 `-G`。客户端当前不支持 minisign 2.x 默认的 SLH-DSA 密钥。发布 workflow 使用 Ubuntu 24.04 提供的 Ed25519 minisign，并通过标准输入向公钥恢复与索引签名命令分别传入密码；仅设置 `MINISIGN_PASSWORD` 环境变量不能让该版本读取密码。

core 的 `signature.rs` 单元测试使用内存中的固定测试 seed 和测试 key id，并由测试代码计算对应公钥；本仓库不另造 minisign 测试私钥文件，也不把测试公钥登记到 `trust/annw-registry.pub`。元数据 PR 只构建本地索引，不依赖这个测试 key 进行正式签名。真正 CLI 的 minisign 签名只接受维护者提供的 Ed25519 私钥文件。

## 首次启用

1. 两名维护者带外确认新 Ed25519 公钥的完整 base64 与 key id，再提交公钥文件。
2. 在受保护环境设置两个 Secret 并配置 required reviewers；仅允许本仓库 `main` push 和指定维护者 `workflow_dispatch`。
3. 先运行无 Secrets 的 PR 校验，再手动触发发布；临时诊断输出只能检查是否存在，不能打印值。
4. 下载 registry 分支的索引后用正式公钥独立执行 `minisign -Vm v1/index.json -p trust/annw-registry.pub`，再让客户端做端到端验证。

## 轮换、撤销与泄露

密钥轮换不是替换 registry 分支上的一个文件。客户端已内置旧信任根，因此需要协调客户端升级、overlap 期和索引升级策略；未经客户端支持的“双签”不能假装向后兼容。

1. **计划轮换**：离线生成新 Ed25519 key；先发布内置新公钥且仍保留必要旧信任过渡策略的客户端。**当前 publish workflow 只用同一公钥验证 previous index，尚不具备双公钥轮换能力**；必须先审阅并部署专门的旧/新公钥过渡验证和客户端撤销支持，再按该方案更新 Secrets、仓库公钥并发布 generation+1，最后撤销不再用的 Secrets。没有这套过渡实现前禁止只替换 Secrets。
2. **疑似泄露**：立即撤销 GitHub Secret、暂停 publish workflow/环境保护和仓库写入，保留受影响索引和日志证据。不要继续用泄露密钥“最后签一次”。
3. 判断攻击者可签内容的影响范围，在独立可信环境生成新密钥；通过带外渠道和客户端安全更新分发新公钥及撤销说明。旧公钥验签成功不代表仍可信。
4. 若需要撤销某个已签名 Mod 版本，发布一个 generation 更高、明确移除或标记该版本的新索引；不要重写旧清单或旧 generation。已经被客户端接受的旧缓存需最高 generation/撤销信息与新客户端策略共同处理。

具体跨版本撤销格式必须由 core/client 明确支持后补充，不能在本仓库私造字段。
