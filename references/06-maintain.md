# 06 · 库、Zotero 与跨机维护

资产在三层，**必须同构**。任何一层动了，另外两层要跟。

---

## 一、三层结构

```
论文库（文件系统）              Zotero（元数据）              状态（登记册）
<库根>/大类/方向/会议 年份/论文 ↔ CCF-A/方向/会议/年份/论文   ↔ paper_registry.md
推荐总览导航/<方向>/*.md        ↔ 「导航」分类（LLM4BCI/MVL/未分类）  → case_library.md
```

实测现状（**2026-12-01 20:00 快照，数字会漂，见 §4.3**）：`INDEX.md` 记 61 篇；Zotero 110 分类 / 236 条目 / 82 附件 / 69 笔记。

**Zotero 里有两类非论文分类**：
- `导航`：只放笔记，下分 LLM4BCI / MVL / 未分类
- `待删`：要删的条目先移进来，**不直接删**

---

## 二、改目录 → 必须同步六处

| # | 位置 | 漏了会怎样 |
|---|---|---|
| 1 | `INDEX.md` | 索引与实况不符（需用脚本重生成，不手改） |
| 2 | `推荐总览导航/**/*.md` 里的链接 | 点开 404 |
| 3 | 登记册 `paper_registry.md` 的「总结文件」列 | **存的是完整路径**，改名后匹配不上，已总结篇数假性下跌 |
| 4 | `.workbuddy/memory/MEMORY.md` 的结构口径 | 下次照旧路径找 |
| 5 | Zotero 导航笔记里的「相对路径」行 | 跳转失效 |
| 6 | Zotero 分类树 | 分类链与目录链不一致 |

**别做**：改历史回执文档里的旧路径（那是当时的记录，改了等于篡改）。

---

## 三、Zotero：硬约束、入库与验收

| 约束 | 实情 | 应对 |
|---|---|---|
| **笔记长度上限 ~2500 字符** | 2503 可存，3207 **整篇丢失**（不是截断） | 超长拆份；改完验「做什么：」计数 == 「相对路径：」计数 == 篇数 |
| **`<a href>` 会被剥** | 任何协议都剥，含 https | 只写纯文本路径，不做可点链接 |
| **`write_metadata` 不能改附件** | 报 "is not a regular item" | PDF 文件名只能手动改 |

### 工具不可用时的第一判断

`mcp__zotero-mcp` 返回 0 个 resource / 工具列表空 = **Zotero 客户端没开**，不是能力缺失。让用户打开 Zotero 再试。

**入库后必须查 `get_collection_details` 的 `meta.numItems`**，不能只看分类存在。

> ⚠️ **`numItems` 不能单看** —— 条目挂在「论文名子分类」里，年份分类的 `numItems` 本来就是 0。见 §三之二。

### 入库五步（走通过）

```
create_collection（年份）
→ write_item(action=create) 建条目
→ write_item(action=import, parentItemKey) 把工作区 PDF 挂成附件
→ add_items_to_collection
→ 导航笔记：write_note(action=create, standalone) 再 add_items_to_collection 挂进「导航 > MVL」
```

### 一次完整归档的顺序（工作区 → Zotero）

八步，缺一步就是"半归档"：

1. 建目录 `<库根>/<大类>/<方向>/<会议 年份>/<论文原标题>/`，命名规则见 §01-acquire（非法字符换中文全角）
2. 放 PDF、写 `info.md`（标题 / 会议全称 / DOI / 时间 / 代码实核结论）
3. Zotero 建年份分类，**父链缺哪层补哪层**（如新建 TCSVT 时先建 `CCF-B > 人工智能 > TCSVT`）
4. `write_item(action=create)` 建条目 → `write_item(action=import, parentItemKey)` 把工作区 PDF 挂成附件
5. `add_items_to_collection` 挂进年份分类
6. 导航笔记**新起一份**，别续旧的（旧的接近 2500 上限会整篇丢）→ 挂进「导航 > <方向>」
7. 更新 `推荐总览导航/<方向>/*.md`，并重生成 `INDEX.md`（不手改）
8. 按下面四条验收

### 读库：MCP 优先；直读 sqlite 必须连 WAL

**首选 `mcp__zotero-mcp`**——它是唯一看到内存实时状态的通道。

直读 `zotero.sqlite` 有三个坑，都实测过：

| 坑 | 现象 | 原因 |
|---|---|---|
| 读到旧快照 | 直读 225 条，实际 236 条，差 11 条（正好是刚同步进来的） | Zotero 用 WAL，新数据还在 `zotero.sqlite-wal` 里没 checkpoint；`?immutable=1` 会**忽略 WAL** |
| `sqlite3.backup()` 挂死 | 无报错、无输出、一直等 | 运行中的 Zotero 持有写锁，备份接口拿不到读事务 |
| `database is locked` | 普通只读连接直接报错 | 同一个写锁 |

**正确姿势**：把 `zotero.sqlite` + `zotero.sqlite-wal` + `zotero.sqlite-shm` **三个一起**拷到临时目录，再正常打开（SQLite 会自动重放 WAL），读完即弃。只有"统计全库结构"才值得直读；单条查询一律走 MCP。

### 入库后验收（四条）

1. **每篇论文都有以原文标题命名的子分类**（挂在年份分类下），论文名子分类数 == 本地论文目录数（见 §三之二）
2. 导航笔记「做什么：」计数 == 「相对路径：」计数 == 篇数
3. `INDEX.md` 用**完整标题** grep 才准 —— 简称（CPSPAN/DSIMVC）在索引里搜不到
4. 跨机场景比 **key** 不比标题：同一篇在两台机器上，分类 key、条目 key、笔记 key 都不变，key 一致才算真同步

---

## 三之二、Zotero 分类结构：论文名子分类是**必须的**

### 规矩（2026-12-03 用户明确）

> **每篇论文在 Zotero 里必须有一个「以原文标题命名的子分类」，挂在年份分类下。**

```
CCF-A / 人工智能 / CVPR / CVPR 2026
                                  └── SAM 3D: 3Dfy Anything in Images   ← 论文名子分类（必须）
                                        └── 条目 + PDF 附件
```

**不是 bug，是设计。** 这一层就是**关键词检索层**——Zotero 搜索时靠分类名命中，没有这一层就搜不到。

全库现状（2026-12-03 实核）：**55 篇论文 ↔ 55 个论文名子分类，一一对应，零遗漏**。

### 命名规则：贴**原文标题**，用**半角标点**

| 位置 | 标点 | 例 |
|---|---|---|
| **Zotero 分类名** | **半角**（原文怎么写就怎么贴） | `Deep Safe Incomplete Multi-view Clustering: Theorem and Algorithm` |
| **工作区目录名** | **全角**（Windows Explorer 不支持半角） | `Deep Safe Incomplete Multi-view Clustering： Theorem and Algorithm` |

两者**故意不同**，别去"统一"。Zotero 支持半角，直接贴原文；工作区要跨平台同步，半角标点会被 Windows 拒绝。

映射表：`:` → `：`、`?` → `？`、`!` → `！`、`"` → `”`、`<` → `＜`、`>` → `＞`、`|` → `｜`、`*` → `＊`

### 入库必须做这一步

`add_items_to_collection` 挂到**年份分类**是**错**的——正确做法是：

```
create_collection（年份，如 CVPR 2026）        ← 已存在则复用
→ create_collection（论文原文标题，parent = 年份分类）   ← 这一步不能省
→ write_item(action=create) 建条目
→ write_item(action=import, parentItemKey) 挂 PDF
→ add_items_to_collection（挂到【论文名子分类】，不是年份分类）
```

### 校验：三方对齐

| # | 检查 | 判据 |
|---|---|---|
| 1 | 论文名子分类数 | == 本地论文目录数 |
| 2 | 年份分类**直挂**条目数 | == 0（条目都在论文名子分类里） |
| 3 | 子分类名 vs 原文标题 | 归一化标点后必须完全一致 |

一条 SQL 查全库（Zotero 运行时先 `cp zotero.sqlite* /tmp/` 三件套）：

```sql
-- 论文名子分类清单
SELECT c.collectionID, c.collectionName, p.collectionName AS 年份
FROM collections c JOIN collections p ON c.parentCollectionID = p.collectionID
WHERE p.collectionName LIKE '%20__%'
  AND c.collectionID NOT IN (SELECT collectionID FROM deletedCollections)
ORDER BY p.collectionName;

-- 年份分类直挂的条目（应全为 0）
SELECT p.collectionName, COUNT(ci.itemID)
FROM collections p LEFT JOIN collectionItems ci ON p.collectionID = ci.collectionID
WHERE p.collectionName LIKE '%20__%'
  AND p.collectionID NOT IN (SELECT collectionID FROM deletedCollections)
GROUP BY p.collectionID HAVING COUNT(ci.itemID) > 0;
```

### 读库的坑

- Zotero 运行时 `sqlite3 zotero.sqlite` 报 `database is locked (5)` —— **不要重试**，`cp zotero.sqlite zotero.sqlite-wal zotero.sqlite-shm /tmp/` 三件一起拷再查
- 只拷 `.sqlite` 不拷 `-wal` 会读到**旧快照**（实测差 11 条，正是刚同步进来的）
- 改库前先 `osascript -e 'tell application "Zotero" to quit'`，改完 `open -a Zotero` 让它写回 WAL 并触发同步

---

## 四、多机环境（可选）

论文库在几台机器间同步（Syncthing / 网盘 / 移动硬盘）时，会遇到六个问题。没有多机就跳过本节。

### 4.1 skill 可能不在当前机器上

**遇到"本机没有某个 skill"，先确认，不要就地断言不可用：**

```bash
ls ~/.workbuddy/skills/
```

装了才进列表；**项目级 `.workbuddy/skills/` 不被扫描**，必须装用户级，且新开 session 才生效。

skill 不在本机时两条路：① 按本 skill 的 references 降级执行（本文档自包含）；② ssh 到装了的那台机器跑。

### 4.2 Windows 远端的 shell 陷阱

Windows 的 ssh 默认 shell 常是 **cmd.exe**，`;` 不是命令分隔符：

```bash
ssh host 'echo a; echo b'      # ✗ 被当成一条命令
ssh host 'echo a && echo b'    # ✓
```

含中文路径或引号时转义几乎必错。**用 EncodedCommand 绕开**：

```bash
cat > /tmp/psrun.sh <<'SH'
#!/bin/zsh
HOST=$1; FILE=$2
B64=$(iconv -f UTF-8 -t UTF-16LE "$FILE" | base64 | tr -d '\n')
ssh -o ConnectTimeout=10 "$HOST" "powershell -NoProfile -EncodedCommand $B64"
SH
chmod +x /tmp/psrun.sh
```

把 PowerShell 写进 `.ps1` 再传，**不要在 ssh 参数里拼中文和引号**。

### 4.3 ★ 同步盘上的数字是活的

**库在同步时，"共 N 篇"随时会变。** 实测同一天 20 分钟内从 60 变 63——另一台机器刚同步进来一篇。

三条纪律：

- 任何计数**带时间戳**（"63 篇 @ 13:50"）
- 数的时候排除备份区，否则多数出几篇：
  `find . -name info.md -not -path "*/工具与备份/*"`
- **不要拿两个时刻的数字互相判"谁错了"**——文档、索引、你的临时统计很可能都对，只是快照时间不同

### 4.4 不要做的事

- 别把登记册复制到第二台机器的 skill 目录 —— 会多出分叉副本
- 依赖登记册的脚本，在哪台机器上完整就在哪台跑，产物传回来

### 4.5 Zotero 跨机：条目到了，PDF 没到

**症状**：另一台同步来的论文，条目 / 分类 / 导航笔记全在，但本机 `storage/<attachmentKey>/` 里只有一个 `.zotero-ft-unprocessed`，没有 PDF。表现为**全文搜得到、双击打不开**。

**原因**：Zotero 的「下载文件」默认是**按需**，只有改成「在同步时」才会全量下载。条目和全文文字层走数据同步，PDF 本体走文件同步，是两条通道。

**两条修法**：

| 修法 | 做法 | 适用 |
|---|---|---|
| 官方 | 设置 → 同步 → 下载文件 → 改成「在同步时」，再同步一次 | 缺的多时 |
| 应急（已验证） | 把工作区那份 PDF 按 Zotero 记录的**文件名**复制到 `storage/<attachmentKey>/` | 只缺几篇 |

应急修法的实测细节：

- 文件名必须与条目记录**完全一致**，含全角冒号、空格、大小写
- 复制后 Zotero 直接认，并自动把 `.zotero-ft-unprocessed` 重建为 `.zotero-ft-cache`（实测 44 KB → 43,984 B，`get_content` 能读出正文）
- 复制完用 MD5 比对工作区原件，别只看大小
- 代价：Zotero 存的是自己的副本，同一篇在磁盘上有两份。这是正常行为，**不要删工作区那份**——导航里的「相对路径」靠它

### 4.6 同步通道：数据走官方，数据目录别塞同步盘

| 通道 | 传什么 | 收费 |
|---|---|---|
| 数据同步 | 条目、笔记、标签、分类树、**PDF 抽出的全文文字层** | 免费、不限量 |
| 文件同步 | PDF / 图片 / 网页快照**本体** | Zotero Storage 免费 **300 MB**，超了不再上传 |

三条纪律：

- **数据目录不要放进 Syncthing / OneDrive / 坚果云**：活库带 `-wal`/`-shm`，文件级同步会抓到半个事务，官方明确说会损坏库
- 附件超 300 MB：WebDAV（坚果云一类）只放文件，元数据仍走官方同步
- 配额满了不影响本机使用，只影响**换机器时能不能拿到 PDF**——这条最容易在迁移当天才发现

---

## 五、待删机制

**不删，只搬。** 建 `_待删_<日期>/`，放一份 `待删清单.txt` 说明每项是什么、为什么可删，由用户自己删整个文件夹。

适用于工作区根；`CCF-A/` 内不适用（那里只放论文）。

`.快照备份/` 只做短期安全网（改动前留底）；`*_废弃快照_*` 攒多了归拢进 `_待删_`。

---

## 六、改完怎么验（三条防退化）

1. **别拿代理指标当本体**
   - 文件存在 ≠ 内容对
   - 脚本 exit 0 ≠ 产物对
   - 表结构完整 ≠ 每行有效
   - Zotero "已挂分类" ≠ 真挂上 → 查 `numItems ≥ 1`
   - **`numItems = 0` ≠ 没入库** → 条目应在「论文名子分类」里，年份分类的 numItems 本来就是 0（见 §三之二）
2. **验证要走被验证者真正走的那条路**
   - 改路径 → 重跑存在性检查
   - 改 skill → **新开 session** 看列表（项目级目录不被扫描）
   - 改索引 → 点链接
3. **每条规矩写清适用范围**，否则下一个人一定用过头

---

## 七、常见坑

| 坑 | 症状 | 解法 |
|---|---|---|
| 项目级 `.workbuddy/skills/` | skill 列表里看不到 | 必须装用户级 |
| 测触发前不清 memory | 记忆把答案提前注入，测的不是触发能力 | 先清 `.workbuddy/memory/` |
| Zotero 没开 | mcp 返回 0 个工具 | 让用户打开客户端 |
| **少了论文名子分类** | Zotero 搜不到这篇（分类名是检索层） | 补建子分类，条目挂进去（见 §三之二） |
| 笔记超 2500 字符 | 整篇静默丢失 | 拆份 + 计数校验 |
| 目录改名只改一处 | 已总结篇数假性下跌 | 按 §二 六处全改 |
| 复制登记册到第二台机器 | 分叉副本 | 只在完整的那台上跑 |
| 直读 sqlite 得到旧数字 | 比 MCP 少几条，容易误判"这篇没归档" | 连 `-wal`/`-shm` 一起拷出来再读，或改用 MCP |
| 同步后只有文字层 | 全文搜得到、双击打不开 | 见 §4.5 |
| 用简称查 `INDEX.md` | CPSPAN / DSIMVC 搜不到，误判没收录 | 用完整标题查 |
| Mac 的 `.DS_Store` | 跟着同步盘扩散到每个目录 | 定期清，不影响功能 |
