# CLI 与元数据开发

`crates/cli` 只依赖独立 `annw-mod-schema` 中的 `annw-mod-core`，不引用管理器或本地部署层。固定依赖提交见根 `Cargo.toml` 的 `workspace.dependencies`，实际依赖图由 `Cargo.lock` 锁定。

```text
cargo build --locked --release -p annw-mod-tool
cargo test --locked --workspace
cargo clippy --locked --workspace --all-targets -- -D warnings
```

Windows 命令使用 `cargo +stable-x86_64-pc-windows-msvc`；Linux 使用原生 Rust。已构建 CLI 位于 `target/release`。

## 更新共用核心与 Schema

1. 在 `annw-mod-schema` 修改模型或规则，运行其测试并推送经过审核的提交。
2. 将本仓库及管理器的核心依赖固定到新提交，更新各自 Cargo.lock；不依赖浮动 main，也不要求先发布桌面程序。
3. 从新 CLI 实际导出 Schema，并审阅 JSON 差异：

```text
annw-mod-tool schema export --output-dir schemas
python tools/validate.py --tool <annw-mod-tool路径> --remote
```

Schema 类型与语义规则由核心维护；本仓库 `schemas/` 是对应固定核心版本的编辑器快照，不手写一份结构去绕过导出检查。API 摘要见 [core-api.md](core-api.md)，协议语义见 [metadata.md](metadata.md)。

## 作者与维护者流程

[releasing-a-mod.md](releasing-a-mod.md) 说明标准载荷与真实制品校验；[../trust/README.md](../trust/README.md) 说明正式签名与轮换；[mirroring.md](mirroring.md) 说明只读静态镜像。`skills/` 提供可调用的 agent 工作流，文档不代替 Skill 入口。

测试使用合成 ZIP 和临时目录，不写真实游戏安装。正式私钥不进入仓库、工具测试或构建产物。
