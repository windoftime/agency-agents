# 团队知识库 MCP 服务（局域网部署）

把用 Git 管理的标准、需求、BUG 仓库建成一个检索服务，团队成员在 Cursor 里通过 MCP 调用。

检索引擎用开源的 [gnosis-mcp](https://pypi.org/project/gnosis-mcp/)。这里补充的部分：

- **中文检索**：gnosis-mcp 的全文索引不切分中文，默认语义模型也是英文模型。这里换成中文语义模型 `bge-small-zh-v1.5`（24 MB，CPU 运行），并在构建镜像时打包进去，服务器不需要外网。
- **文档规范**：每篇文档开头有固定字段（编号、状态、适用版本、模块），在 GitLab CI 里检查。
- **按状态过滤**：`deprecated` 的文档留在 Git 里，但不进索引。
- **每条结果带出处**：每个小节都会带上"编号 | 状态 | 适用版本 | 模块"，Agent 拿到任何一个片段都知道它来自哪份文档、是否生效。
- **省 token**：结果中的中文不再转义成 `\uXXXX`，同样内容的长度减少一半以上。
- **验收问题集**：用你们自己的问题测命中率，走的是和 Cursor 相同的 MCP 调用路径。

## 架构

```
GitLab CE（标准仓 / 需求仓 / BUG 仓）
        │  只读 deploy key，每 5 分钟拉取
        ▼
  kb-sync 容器：git pull → 校验、过滤、加出处 → 增量建索引
        │  共享 /data（SQLite + 向量）
        ▼
  kb-server 容器：MCP over HTTP，Bearer Token 鉴权，端口 8000
        ▲
        │  局域网
  团队成员的 Cursor（.cursor/mcp.json）
```

## 在样例数据上的实测结果

用 `samples/` 里的 9 篇文档和 `eval/queries.example.toml` 里的 12 个问题测试：

| 配置 | 结果 |
|---|---|
| gnosis-mcp 默认配置（只有全文检索） | "链路聚合""快速超时""端口震荡"等中文查询无结果 |
| 默认英文语义模型 | 不同问题返回的排序几乎一样，基本无效 |
| 本方案（中文语义模型） | 第一条命中 11/12，前三条命中 12/12 |

唯一没排第一的是"LACP 能不能配置快速超时"：BUG-3301 排第一，STD-0012 排第二，因为那条 BUG 也在讲快速超时。`cursor/team-kb.mdc` 里的规则会让 Agent 查规范时带上 `category: "standards"`，这时会直接命中 STD-0012。

样例只有 9 篇文档，换成你们的真实文档后，一定要用自己的问题集重新测。

## 部署

需要一台局域网服务器，装好 Docker 和 Docker Compose。2 核 CPU、2 GB 内存足够几千篇文档的规模。

### 1. 构建镜像

```bash
cd integrations/team-kb-mcp
docker compose build
```

构建时会从 huggingface.co 下载中文模型。如果构建机访问不了：

- **方法一**：从镜像站手动下载下面 4 个文件，放到 `models/gnosis-mcp/models/Xenova--bge-small-zh-v1.5/` 下面，保持相同的相对路径，然后再构建：

  ```
  https://hf-mirror.com/Xenova/bge-small-zh-v1.5/resolve/main/tokenizer.json
  https://hf-mirror.com/Xenova/bge-small-zh-v1.5/resolve/main/tokenizer_config.json
  https://hf-mirror.com/Xenova/bge-small-zh-v1.5/resolve/main/special_tokens_map.json
  https://hf-mirror.com/Xenova/bge-small-zh-v1.5/resolve/main/onnx/model_quantized.onnx
  ```

- **方法二**：在能上网的机器上构建，然后导出镜像带到内网：
  `docker save team-kb-mcp:latest | gzip > team-kb-mcp.tar.gz`，在服务器上执行 `docker load < team-kb-mcp.tar.gz`。

### 2. 配置

```bash
cp .env.example .env              # 把 GNOSIS_MCP_API_KEY 改成 openssl rand -hex 32 的输出
cp repos.conf.example repos.conf  # 填三个仓库的地址
```

GitLab 访问用只读的 deploy key（GitLab CE 支持）：

```bash
ssh-keygen -t ed25519 -N "" -f deploy_key      # 把 deploy_key.pub 加到三个仓库的 Settings > Repository > Deploy keys
chmod 600 deploy_key
ssh-keyscan gitlab.intra.example > known_hosts
```

如果用 HTTPS 地址加 deploy token，`repos.conf` 里写 `https://<用户名>:<token>@gitlab.intra.example/...`，`deploy_key` 和 `known_hosts` 建成空文件即可（`touch deploy_key known_hosts`）。

### 3. 启动和检查

```bash
docker compose up -d
docker compose logs -f kb-sync     # 应该看到每个仓库 "N indexed"，以及 "Done: ..."
curl http://localhost:8000/health
```

## 团队成员接入 Cursor

1. 把 `cursor/mcp.json.example` 复制到产品代码仓的 `.cursor/mcp.json`，改成服务器地址，提交到仓库。
2. 每人在自己的环境变量里设置 `TEAM_KB_TOKEN`，值就是 `.env` 里的 `GNOSIS_MCP_API_KEY`。
3. 把 `cursor/team-kb.mdc` 复制到产品代码仓的 `.cursor/rules/`。它告诉 Agent 什么时候查知识库，以及标准、需求、BUG 的优先级。
4. 在 Cursor 设置的 MCP 页面确认 `team-kb` 已连接，能看到 `search_docs`、`get_doc` 等工具。

## 知识库仓库的约定

- 每个仓库只放一类文档（standards、requirements 或 bugs），文件名以编号开头，例如 `STD-0012-lacp.md`。
- 新文档从 `templates/` 里的模板复制。文档开头的字段只能写单行的 `key: value`。
- 每个 `##` 小节会被单独检索，小节内容要能独立读懂。
- 废弃的文档把 `status` 改成 `deprecated`，下一次同步就会从索引中删除，Git 里仍保留历史。
- 不符合规范的文档会被跳过，不会被索引，同步日志里会写明原因。为了避免这种情况，在每个仓库加上 CI 检查：把 `scripts/kb_common.py` 和 `scripts/kb_lint.py` 复制到仓库的 `ci/` 目录，再参考 `gitlab-ci/kb-lint.gitlab-ci.yml` 配置。

本地检查：

```bash
python3 scripts/kb_lint.py <仓库目录> --category standards
```

## 日常运维

```bash
# 用你们自己的问题集测命中率（建议 20 到 30 个真实问题）
cp eval/queries.example.toml eval/queries.toml   # 改成你们的问题
KB_TOKEN=<token> python3 scripts/kb_eval.py eval/queries.toml --url http://kb-server:8000/mcp --min-hit 0.9

# 谁在用、哪些文档被读、哪些问题没查到
docker compose exec kb-server gnosis-mcp usage

# 立即同步一次，不等定时
docker compose exec kb-sync /app/scripts/kb_sync.sh --once
```

`kb_eval.py` 需要在装有 `mcp` Python 包的环境里运行，最方便的是直接在容器里执行：
`docker compose exec kb-server python /app/scripts/kb_eval.py ...`。

## 已知限制

- **中文主要靠语义检索**：全文索引对中文无效，"STD-0012"、"LACP"、"BPDU" 这类英文和编号仍然能精确匹配。如果以后发现中文专有名词查不准，可以考虑在建索引前做中文分词，这需要改 gnosis-mcp。
- **只有一个共享 Token**：所有人看到的内容相同。如果有资料只能给部分人看，要拆成单独的实例。
- **资料会进入云端模型**：服务部署在局域网，但 Cursor 使用的模型在云端，检索到的片段会发送给模型。接入前先确认哪些资料允许这样使用。
- **gnosis-mcp 版本固定为 0.17.5**：`kb_serve.py` 依赖它的内部实现。升级版本后要重新跑一遍问题集。
