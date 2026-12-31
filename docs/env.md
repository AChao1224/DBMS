# 环境记录（T6，B）

- 记录日期：2026-12-31
- 负责人：B
- 状态：T6 环境与数据准备已完成（bioacoustics 社区镜像已下载并校验）；正式验收是否使用官方 Archive.org 原包待确认

## 1. 验收对照

| T6 B1 完成标准 | 状态 | 说明 |
|---|---|---|
| 空库可连 | 已通过 | PostgreSQL 16.10，数据库 `sedb`，用户 `sedb`，端口 5432 |
| `python etl/import_dump.py --help` 可运行 | 已通过 | 已实现 CLI 骨架，`--dry-run` 也可用 |
| 版本、磁盘信息写入 `docs/env.md` | 已通过 | 本文件 |
| 安装 PostgreSQL 16 | 已通过（便携版） | 官方 Windows 二进制包解压到 `D:/tools/postgresql-16.10/pgsql` |
| 安装 Python 3.13 | 未按 3.13，使用 3.12.10 | 本机未装 3.13；脚本未使用 3.13 专有语法，后续可升级 |
| 安装 lxml、psycopg | 已通过 | lxml 6.1.0，psycopg 3.3.11 |
| 验证 COPY | 已通过 | 服务端 COPY 临时表 2 行；psycopg 连接查询通过 |
| 建 `sql/`、`etl/`、`tests/` 目录 | 已通过 | `sql/README.md`、`etl/import_dump.py`、`tests/README.md` |
| 站点与 dump 版本确认 | 已下载并校验（待最终确认） | `bioacoustics.stackexchange.com`，2026-03-31 社区镜像，SHA256 校验通过；详见 `docs/data.md` |

## 2. 主机与磁盘

- 系统：Windows NT 10.0.26300.0
- C: 可用约 74.2 GB（仓库 + 当前开发用 bioacoustics 小站点 dump）
- D: 可用约 253.5 GB（PostgreSQL 数据目录；如换大数据放这里）
- 不使用 U 盘；原始数据与数据库数据不放在 FAT32 移动盘上
- 实际路径：
  - 当前开发用小站点 dump：`data/bioacoustics.stackexchange.com/`（仓库内，已被 `.gitignore` 忽略）
  - 如换用更大站点：`D:/data/stackexchange/<site>/`
  - PostgreSQL 数据目录：`D:/pgdata/sedb/`
  - PostgreSQL 日志：`D:/pgdata/sedb.log`
  - 便携版二进制：`D:/tools/postgresql-16.10/pgsql/`
  - 7-Zip 独立解压器：`D:/tools/7zr.exe`

## 3. Python

- Python：3.12.10（`C:\Users\25613\AppData\Local\Programs\Python\Python312\python.exe`）
- 可执行命令：`python` 与 `py` 均可
- 已安装：
  - lxml 6.1.0
  - psycopg 3.3.11（`psycopg[binary]`）
  - Flask 3.1.3
  - python-docx 1.2.0（文档生成用）
  - matplotlib 3.11.1（图件生成用）

依赖文件：

- `requirements.txt`：lxml、psycopg、Flask
- `requirements-dev.txt`：python-docx、matplotlib

备注：设计文档原计划 Python 3.13；本机暂用 3.12.10。当前脚本只依赖标准库 + lxml/psycopg，不依赖 3.13 新特性；如后续要统一到 3.13，需重装依赖并复跑 `etl/import_dump.py --help` 和连接测试。

## 4. PostgreSQL

- 版本：PostgreSQL 16.10（Visual C++ build 1944，64-bit）
- 安装方式：官方 Windows 二进制包（便携版，非 Windows 服务）
- 二进制目录：`D:/tools/postgresql-16.10/pgsql/bin/`
- 数据目录：`D:/pgdata/sedb/`
- 端口：5432
- 数据库：`sedb`
- 用户：`sedb`（superuser，仅本地开发用）
- 认证：`scram-sha-256`（local 与 host）
- 编码：UTF8
- locale：C
- 时区：Asia/Shanghai
- 当前状态：已初始化、已启动；`pg_ctl status` 显示 server is running
- 已建空库：`sedb`；当前没有业务表

### 启动/停止/连接

`psql` 未加入 PATH，使用完整路径：

```powershell
$bin = 'D:\tools\postgresql-16.10\pgsql\bin'

# 启动（-w 等待就绪）
& "$bin\pg_ctl.exe" -D 'D:\pgdata\sedb' -l 'D:\pgdata\sedb.log' -o '-p 5432' -w start

# 状态
& "$bin\pg_ctl.exe" -D 'D:\pgdata\sedb' status

# 停止
& "$bin\pg_ctl.exe" -D 'D:\pgdata\sedb' -m fast stop

# 连接（密码从本地密码文件读取，不写入仓库）
$env:PGPASSWORD = (Get-Content 'D:\tools\sedb_pwfile.txt' -Raw).Trim()
& "$bin\psql.exe" -h localhost -p 5432 -U sedb -d sedb
```

- 本地开发密码保存在 `D:\tools\sedb_pwfile.txt`，**不纳入 Git**。
- `DBMS/.env` 含实际 `SEDB_DSN`，已被 `.gitignore` 忽略；模板见 `.env.example`。
- 便携版不是 Windows 服务，机器重启后需要手动 `pg_ctl start`。

### 已验证

```text
PostgreSQL 16.10, compiled by Visual C++ build 1944, 64-bit
current_database()=sedb, current_user=sedb, encoding=UTF8, TimeZone=Asia/Shanghai
COPY 2（临时表 2 行）
psycopg connect + SELECT current_database(), current_user, version() 通过
C 的 tests/fixtures/run_c_local.sh sedb_c_test 在 PostgreSQL 16.10 上 exit 0 通过
（030/080、安全测试、RQ1–RQ3；测试库 sedb_c_test，使用合成夹具数据）
B 的 sedb_b4_test：真实 bioacoustics 建库/导入/security/RQ/web 通过；sedb_c_test 完成 B6 合成夹具复跑
C 的 sedb_c_real：WSL PostgreSQL 14.25，使用 A/B/C 正式脚本 + 真实数据；security/B6/RQ/web 全部通过
```

联调记录：[`docs/test-results/b-t6-pg16-integration.md`](test-results/b-t6-pg16-integration.md)。

注意：测试库 `sedb_c_test` 保留在本机，`sedb` 主库仍为空库；测试过程中创建了集群级角色 `db_owner`、`etl_writer`、`analyst_ro`、`web_ro`、`auditor`（后续 `080` 会复用）。

## 5. 7-Zip / Docker / 其他工具

- 7-Zip：`D:/tools/7zr.exe`，7-Zip 26.04，可解压 7z（公开 dump 的压缩格式）
- Docker：已安装 Docker Desktop，但 `com.docker.service` 无法启动，未使用 Docker
- Git：已配置，仓库当前分支 `main`
- psql：未加入 PATH；如需要可临时加入：
  ```powershell
  $env:Path = "D:\tools\postgresql-16.10\pgsql\bin;$env:Path"
  ```

## 6. ETL 骨架

- 文件：`etl/import_dump.py`
- 当前能力：
  - `--help`、`--version`
  - `--site-dir`、`--dsn`、`--batch-size`、`--dry-run`、`--files`、`--log-level`
  - `--dry-run` 会检查核心 8 文件与可选查找/审核文件是否存在，不连接数据库
- 当前限制：实际流式解析、暂存表、COPY、`import_batch`、幂等重跑在 T-3（B4）实现
- 已验证命令：
  ```powershell
  python etl/import_dump.py --help
  python etl/import_dump.py --site-dir data/bioacoustics.stackexchange.com --dry-run
  ```

## 7. 数据（T6，已下载并校验）

- 站点：`bioacoustics.stackexchange.com`
- 数据版本：2026-03-31 社区镜像（`flymin/stackexchange_20260331`）
- 压缩包：`data/bioacoustics.stackexchange.com.7z`，1,893,635 字节
- SHA256：`8cfd761b903981f755742539352c53d401e4b30be177c96ba37f083b83557000`
- 解压目录：`data/bioacoustics.stackexchange.com/`
- 实测文件：8 个核心 XML + `license.txt` + `sede-and-data-dump-schema.md`；无查找表/审核公告 XML
- 行数：Posts 1,859；Users 3,874；Comments 1,700；Votes 11,069；Badges 4,786；PostHistory 4,688；PostLinks 112；Tags 206
- Tags 编码：`<tag1><tag2>`（583/583 个带 Tags 的帖子）；B 的 `post_tag` 拆分必须兼容 `|` 与 angle 两种格式
- 该站点很小（约 1.86k 帖子），适合流程验证和 C1 剖析；B5 的 EXPLAIN 对比可能差异不明显，是否换中等站点或写成“样本案例分析”待小组决定
- 详细记录：[`docs/data.md`](data.md)；C 的 `c-deliver` 分支已用同一份数据完成 C1 剖析
- 合并提示：`c-deliver` 分支也修改了 `README.md` 和 `docs/data.md`，合并时需按真实数据结论处理冲突

## 8. 待办

- [x] 下载、SHA256 校验、解压 bioacoustics dump
- [x] 把 SHA256、文件清单、大小、行数写入 `docs/data.md`
- [x] 用 `--dry-run` 确认 8 个核心 XML；按该数据锁定 22 张基线
- [ ] 小组确认：正式验收是否允许社区镜像，还是必须换官方 Archive.org 原包/中等站点
- [ ] 若要换站点，重新下载、校验、更新 `docs/data.md` 和 B 的剖析结论
- [ ] 合并 C 的 `c-deliver` 分支，处理 `README.md`、`docs/data.md` 等冲突
- [ ] 若需要，升级到 Python 3.13 并复跑依赖与连接验证
- [ ] T-5 开始 B2 数据剖析（Users / Badges / Votes）
