# profile · 路径配置（示例）

> 复制本文件到**论文库根目录**，改名为 `profile.md`，按自己的情况改。
> **换机器只改这一个文件**，其他文档不出现绝对路径。

```yaml
# ---- 必填 ----
library_root: ~/papers             # 你的论文库根目录（绝对路径）

# ---- 常用 ----
zotero_db: ~/Zotero/zotero.sqlite   # 没有 Zotero 就留空
python: python3                     # 能 import pymupdf 的那个解释器

# ---- 多机（可选，单机留空）----
remote_host: ""                     # 装了配套 skill 的另一台机器，ssh 别名
remote_library: ""                  # 那台机器上的库根
remote_python: ""                   # 那台机器的 python

# ---- 评分口径（可选，不改就用默认六维）----
scoring_weights:
  novelty: 15      # 方法创新
  evidence: 25     # 实证可信度
  repro: 15        # 可复现性
  reuse: 20        # 可搬运性
  honesty: 10      # 严谨与诚实
  cost: 15         # 训练开销
```

---

## 字段说明

| 字段 | 作用 | 不填会怎样 |
|---|---|---|
| `library_root` | 所有产物的落点 | 无法定位论文库 |
| `zotero_db` | 读分类树与条目数 | 维护类任务跳过 Zotero 校验 |
| `python` | 抽 PDF 文本/图 | 需现场试哪个解释器有 pymupdf |
| `remote_host` | 本机缺依赖时去哪找 | 只能就地报"没有" |
| `scoring_weights` | 覆盖默认六维权重 | 用默认值 |

**权重必须加总 100。** 改了等于换口径：要记 changelog、做历史重算判断、新旧分数不可混排。

不要为了让某一维不算数就把权重设 0——那会让该维的缺失变成免费得分。正确做法是留空记 `N/A`，按剩余维度归一化。

---

## 目录约定（跟着 profile 走）

```
<library_root>/
├── README.md              这棵树怎么用
├── INDEX.md               全量索引（脚本生成）
├── CCF-A/<方向>/<会议 年份>/<论文标题>/
├── CCF-B/ · 非CCF目录/ · 预印本/
├── 推荐总览导航/<方向>/*.md
└── 工具与备份/
```

这套目录名可以整个换成你自己的分类法——`references/00-map.md` 里说明哪些地方需要跟着改。
