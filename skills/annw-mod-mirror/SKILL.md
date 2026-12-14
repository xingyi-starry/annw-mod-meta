---
name: annw-mod-mirror
description: 用 annw-mod-tool 构建并维护 ANNW 的签名静态镜像，核验索引、公钥与内容哈希，生成 R2/S3/Nginx 同步目录；不用于通用 GitHub 反向代理。
---

# ANNW 静态镜像

定位 `annw-mod-meta`，读取 `docs/mirroring.md`。CLI 在本仓库 `crates/cli`；Windows 构建时使用 `cargo +stable-x86_64-pc-windows-msvc`，其他平台使用仓库指定 Rust 工具链。

## 同步

1. 确认用户指定的源索引、独立可信公钥、输出目录及部署目标。正式公钥通常为 `trust/annw-registry.pub`，不能从待信任的 API Host 学习或替换公钥。
2. 用 CLI 校验签名及清单摘要后，按可达且已审核的制品生成标准静态目录：

```text
annw-mod-tool mirror sync <index> <public_key> <output> [--signature <path_or_url>] [--artifact-host <host>]
```

路径结构为：

```text
/v1/index.json
/v1/index.json.minisig
/v1/manifests/{mod_id}/{version}.json
/v1/artifacts/sha256/{archive_sha256}
```

3. 保留签名的原始字节，不重签、不更改清单 URL 字段或 digest。每个 ZIP 候选都须通过已签大小和 SHA-256；按内容哈希缓存，同名版本不能替换。
4. 用户只要求生成镜像时交付本地目录。用户授权部署后才使用其现有 R2/S3/Nginx 同步方式上传；不创建通用代理，也不将任意用户 URL 变成可下载的 GitHub 转发入口。
5. 部署后从目标 Host 取回实际索引/签名和代表性制品，使用原公钥与 CLI 验证。客户端选择镜像后优先走按 SHA-256 的路径，失败可回退已签清单中的作者 HTTPS URL，所有候选保留相同校验要求。

密钥轮换与撤销是独立的信任根维护操作；镜像同步不能自行执行。只在本地合成 fixture 上使用 CLI 的 file/loopback 测试开关，不将其用于正式源。
