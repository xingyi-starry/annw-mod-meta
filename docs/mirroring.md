# 选择性内容寻址镜像

## 明确不是反向代理

镜像只复制**已签名 registry 明确收录的具体对象**，不是 GitHub、作者站点或任意域名的全域名反代。HTTP Host 不提供代理参数，也不把玩家输入的 URL 转发到内网或第三方域名。默认 GitHub raw Host 只提供元数据，不必代理作者 Release asset。

## 静态输出

```text
/v1/index.json
/v1/index.json.minisig
/v1/manifests/<mod_id>/<version>.json
/v1/runtimes/<runtime_id>/<version>.json
/v1/artifacts/sha256/<lowercase-archive-sha256>   # 可选的对象缓存
```

最终路径以 core 的 RegistryIndex manifest 引用为准。镜像维护者读取已经验签的索引，只处理其中固定的 manifest 哈希和 artifact URL。每个制品在复制前验证整包 SHA-256、字节数、ZIP 安全规则和逐文件 SHA-256；有效原始 ZIP 字节写入内容寻址路径，不能重压缩。

用现有 `annw-mod-tool mirror sync` 生成普通输出目录，再用维护者已有的 R2/S3/Nginx/对象存储部署工具上传。CLI 不绑定云厂商，本仓库发布 workflow 也不上传云。

CLI 源码在本仓库 `crates/cli`；它使用独立 `annw-mod-schema` 的共用验签与归档规则：

```text
annw-mod-tool mirror sync <index> <public_key> <output> [--signature <path_or_url>] [--artifact-host <host>]
```

制品不可变，可以设置长期 immutable 缓存；索引和签名应及时刷新。方案应先发布新 manifest/制品，再原子替换 `index.json` 与 `index.json.minisig`；客户端只接受验签、清单哈希和 generation 检查全部成功的新索引。

## 候选与回退

客户端可对单个制品依次尝试 `{api_host}/v1/artifacts/sha256/{sha256}` 和签名清单中的作者 URL。每个候选必须满足同一个已签名大小和 SHA-256；404、网络中断、大小或哈希不符都不能降低要求。

成功文件按内容哈希缓存到本地 `cache/artifacts/sha256/<hash>`，后续命中不依赖原始 URL 或文件名。

运维边界：

- 同步任务只允许写暂存区，全部验证后再原子发布；失败不得留下可见半包。
- 限制下载字节、重定向、文件数、解压大小与压缩比，不用镜像服务探测任意地址。
- 存储账号最小授权，公开端只读；损坏对象从镜像撤下，不修改已发布清单迁就它。
- 监控下载失败、哈希失败和存储量，并设置合理限流与重试上限。
