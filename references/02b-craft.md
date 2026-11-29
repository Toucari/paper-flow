# 02b · 加工机械手册（段 ② 动手时才加载）

`02-read.md` §A 给**标准**，本文件给**做法与坑**。

只在真的要跑 PDF → 精读稿时读；答疑（段 ③）不要加载本文件。

条目全部来自 30+ 篇的真实加工记录（NeurIPS / ICLR / ICML / ACL / TPAMI / 预印本 survey 都踩过）。**每条后面括号里是那次踩的坑**——没有坑的规则不会写进来。

---

## 0. 一页流程（与 `02-read.md` §A3 同一套六步）

**每步"完成"的判据不是"文件存在"**：

| 步 | 动作 | 产物 | 判据 |
|---|---|---|---|
| ① | 分块通读 PDF + 译稿（含附录） | 缺陷清单 | 每条能指到页码/节号；附录也过了 |
| ② | dump 含表页文本层 | `_tables.txt` | 每张要引的表都能在 dump 里找到；找不到 → 走 §2 的退路 |
| ③ | **跨表审计**（`assets/table-audit.md`）**← 写稿之前做完** | 矛盾清单 | 六个动作全过；每条两处出处 + 一个判定 |
| ④ | 修译稿（就地改，不重写） | 译稿 | 无占位表 / 脚注粘连 / 图表引用错 |
| ⑤ | 抽图 4× → 逐张目检 → 手工重裁 | `figures/figNN.png` | PNG 数 == PDF 里 Figure 数；**每张都 Read 目检过** |
| ⑥ | 写精读 md → 分片填 HTML → validate → 清理 | md + html | 五件套 + 四件附加物齐；`RESULT OK`；§6 五项自检全过 |

**脚本（本 skill 的 `scripts/`，只依赖 pymupdf）**：

| 脚本 | 用法 | 干什么 |
|---|---|---|
| `dump_pdf_text.py` | `<PYTHON> scripts/dump_pdf_text.py <pdf> 7-10,19 _tables.txt` | 指定页（1-based，逗号混写区间）文本层 dump |
| `extract_figures.py` | `<PYTHON> scripts/extract_figures.py <pdf> figures/ 4` | 按 `Figure N:` / `Fig. N.` 题注抽图，默认 4× |
| `validate_html.py` | `<PYTHON> scripts/validate_html.py <xxx_中文精读_图文版.html>` | 未闭合 / 错配 / 图缺失 / 锚点断裂，末行 `RESULT OK\|FAIL` |

实测（2026-11-29，DITA-IMVC 12 页）：三个脚本都能直接跑通。`extract_figures.py` 抽 7 张，其中 **fig05 只有 232×33 px —— 只截到子图标签和图注，图形本体没进画面**，而脚本照常打印 `ok figures=7`。这就是 §3 那条"exit 0 ≠ 图对"的现场。

---

## 1. 环境坑（先排掉，否则后面全白跑）

| 坑 | 症状 | 修法 |
|---|---|---|
| Windows 控制台 GBK | `UnicodeEncodeError` 打断脚本，或输出一屏乱码 | 脚本只 `print` ASCII；中文结果一律**写文件**再 Read |
| 解释器路径过期 | `exit 127` | 127 = 路径不对，**不是脚本坏**。盘符会迁移（实测 M: → D:），路径从 `profile.md` 读，每轮先跑一次 `import pymupdf` 自检 |
| 一次写不下大文件 | 图文 HTML 超 ~50 KB 时报 `JSON_PARSE: Tool arguments are not valid JSON` | 分 4–6 片写 `_<tag>_html_p1..pN.html`，按序 `cat`；**每片以换行结尾**；拼完用 `grep -n "</table><h\|</div><h2"` 验边界没吞标签 |
| 改既有文件被守卫拦 | Edit/Write 报"必须先 Read" | 带 `limit`/`offset` 的**部分读不算**。要么完整 Read，要么先把旧文件 `mv` 成快照，让目标路径变新 |
| 读 PDF 一次读不完 | 工具报错或静默截断 | >10 页必须带 `pages`，每次 ≤20 页，**分块读全**。附录不能跳——超参、显著性检验、勘误、数据构成表都在附录 |
| 相对路径层级数错 | `mv ../../../../_快照/` 落空或 overshoot | 库内论文目录实际是 **5 段**（如 `CCF-A/人工智能/CVPR/CVPR 2026/<论文>`），**别去数层级**；快照一律用绝对路径 |
| 用无头浏览器验 HTML | 超时、白屏、拿不到结论 | 只用 `validate_html.py`（本机实测 browser 类 MCP 不可靠） |

---

## 2. 表格真值：三层法

> **铁律**：文本层给得出**准确数字**，给不出**正确列归属**。
> 顺序反了（先认列再填数）会把语义指标写进像素指标列，**成品看不出破绽**。

### Layer 1 · dump 数字

```bash
<PYTHON> <skill>/scripts/dump_pdf_text.py <pdf> 7-10,19 _tables.txt
```

页码给"含表页 + 附录表页"。dump 出来先数一遍：**要引的表有几张，dump 里有几张**。

### Layer 2 · 认列

渲染该页（3–5×），肉眼确认列头与列的对应，**再**往 GFM 表里填。两级表头（"Model Setups" 横跨 3 列那种）必须在这一步定下来。

### Layer 3 · 文本层失效时的四条退路

| 失效场景 | 症状 | 退路 |
|---|---|---|
| **无边框表**（ICML/PMLR 常见） | `page.find_tables()` 返回 0 张 | 用 `page.get_text('words')`，按 `round(y0/2.0)` 聚行、每词带 `x0` 还原列归属（实测靠这个解出 Table 11 的两级表头） |
| **纯矢量描边表** | 文本层顺序错乱、数字与列错位 | 5× 裁剪该表区域，肉眼转写，并在稿里注明"转写自渲染图，存在偏差风险" |
| **数字正则吃掉 `%`** | 整行静默消失（实测三行 Accuracy 全丢，dump 看起来"正常"） | 正则加 `%?`：`^([-−]?\d+\.?\d*%?|−|-)$`；稀疏附录页把"≥3 个数字 token"阈值降到 ≥2 |
| **行标是 emoji / 符号位图**（❄ / 🔥 / 🧠） | 文本层**完全丢弃**，两行行名一模一样 | 把标签列 **10–12× 渲染**出来读图；照抄字形 + 明写"原文无图例"；候选解读标【笔者按，非论文表述】，**绝不断言**（实测先猜"多源 vs 单源"，被数字推翻） |

words 还原列归属的骨架：

```python
import pymupdf
d = pymupdf.open(PDF)
out = open('_words.txt', 'w', encoding='utf-8')
for pno in PAGES:                       # 0-based
    for w in d[pno].get_text('words'):  # x0,y0,x1,y1,word,block,line,word_no
        out.write('%d\t%d\t%.1f\t%.1f\t%s\n' % (pno, round(w[1]/2.0), w[0], w[1], w[4]))
out.close()                             # 只写文件，不 print 中文
```

---

## 3. 抽图：脚本 → 目检 → 手工重裁

### 3.1 脚本层两个常改点

主命令：`<PYTHON> scripts/extract_figures.py <pdf> figures/ 4`。下面两条是它最容易改错的地方。

- **题注标点因会议而异**：NeurIPS/ICLR 用冒号 `Figure 3:`，ICML/ACL 用句点 `Figure 3.`。正则要写成 `r'\s*(?:Figure|Fig\.)\s*(\d+)\s*[:.\uFF0E]'`。
  **图数返回 0，先查题注标点**，别怀疑 PDF（实测 ICML 那篇直接 `ok figures=0`）。
- **分辨率默认 4×**，不是 3×。实测原话：「你裁剪的图片分辨率高点，别的 ai 看错了都」——这些图下游会被别的模型读，3× 会被读错。

### 3.2 自动裁切的三种污染（都只能靠目检发现）

| 污染 | 长什么样 | 常见于 |
|---|---|---|
| 吞掉同页上方的表 | 图里带半张表 | 图在页底、表在页顶（实测 fig03 吞了 Table 5） |
| 吞掉邻栏 | 图左右多出一栏正文 | 双栏页，图在右栏（实测一篇里 figs 1/3/4/6/7 全中） |
| 截断题注 / 子图 | 少一行小标题，或半个 panel | 题注跨行；panel 画到列宽之外 |

> **脚本 exit 0 ≠ 图对。每张 PNG 都要 Read 目检一遍**，看两件事：有没有裁进正文/表格，有没有切掉子图或题注。

### 3.3 手工重裁配方（列感知，八条要素）

每条对应一个踩过的坑，**少一条就会出一种畸形图**。

> ⚠️ 附带脚本是**基线版**：a（列边界取页面几何）、b（题注续行同栏）、d（页眉排除首页脚注）、g（子图标题抬高）都**没有**实现，它只做 c/e/f/h 的近似。所以脚本跑完必须目检；一旦发现吞表、吞邻栏、切子图，就按本表手工重裁，别指望改脚本一次覆盖全部会议版式。

| # | 要素 | 不加会怎样（实测） |
|---|---|---|
| a | 列边界取自**页面几何**，不取题注 bbox：题注宽 >400 → 整幅 `(45,600)`；否则左栏 `(45,296)` / 右栏 `(296,600)` | teaser 的 panel 画到 x=582，用题注 bbox 当边界会被切掉 |
| b | 题注**续行只在同栏内**收集：`abs(x0-capx0)<30`，再按该栏 `y0` 排序，`next.y0 - cur.y1 < 5.0` 才算续行 | 全局按 y 排序会把另一栏的行插进来，续行链断掉 → 题注少一行 |
| c | 裁切**上边界只由图形定**：`get_drawings()` + `get_image_info()`；文本行只用来放宽 x，且要求 `y0 >= top-2` | 让文本定上边界，裁出 248×302 的畸形图 |
| d | 页眉判定要**排除首页版权脚注**：加 `if b[1] < 100 and ('Published as a conference paper' in b[4] or 'Proceedings of' in b[4])` | 脚注被当页眉，`prev_bottom=719.2`，图形池被清空 → 裁不出东西 |
| e | `prev_bottom` = **同栏**其他题注块的底 + 4 | 跨栏取会把上边界压到另一栏的表下面 |
| f | 跳过高度 < 20 pt 的 `get_image_info()` 条目 | 作者行里的 🧠 emoji 位图被当图形，fig01 上边界跑到标题行 |
| g | 子图小标题在图形上边界 45 pt 内时允许抬高裁切（`raise_txt=True`） | 子图的 (a)(b)(c) 标题被切掉 |
| h | `Matrix(4,4)` 渲染，clip 用 `pymupdf.Rect(...)`，**出图后再目检一次** | 重裁本身也会裁错 |

先量后裁（探测脚本只输出 ASCII 到文件）：

```python
import pymupdf
d = pymupdf.open(PDF); pg = d[PAGE]          # 0-based
out = open('_probe.txt', 'w', encoding='utf-8')
out.write('page rect %s\n' % (pg.rect,))
for b in pg.get_text('blocks'):              # 题注 / 子图标题在哪
    out.write('BLK y %.1f-%.1f x %.1f-%.1f | %s\n' % (b[1], b[3], b[0], b[2], b[4][:60].replace('\n',' ')))
ys = [dr['rect'] for dr in pg.get_drawings()]
out.write('drawings y %.1f-%.1f  n=%d\n' % (min(r.y0 for r in ys), max(r.y1 for r in ys), len(ys)))
out.close()
```

再按探测结果裁：

```python
import pymupdf
d = pymupdf.open(PDF)
d[PAGE].get_pixmap(matrix=pymupdf.Matrix(4,4),
                   clip=pymupdf.Rect(104, 556, 508, 683)).save('figures/fig03.png')
```

---

## 4. 公式渲染：两套载体，两种写法

| 载体 | 写法 | 禁止 |
|---|---|---|
| 精读 md | `$$<latex> \quad (n)$$`，编号**与原文一致** | 自己重编号 |
| 图文 HTML | `.eq` div 内 **Unicode 数学式 + `<sub>`/`<sup>`** | ⛔ MathJax / 任何 CDN |

**为什么禁 CDN**：图文版是离线交付物，会被拷到别的机器、被别的 AI 读。引了 MathJax，断网就是一屏 `$\frac{\partial L}{\partial z}$` 字面文本。

**失败模式**（实测两篇 survey 都中过；换别的 agent 修没修好，最后返工重转）：

- md 的 `$$...$$` 被原样搬进 HTML → 浏览器显示字面 LaTeX
- **半转换**：`\frac` 转了、下标没转
- 希腊字母下标漏网：`K_\gamma` 需要单独规则 → `K<sub>γ</sub>`（通用 `_x` 规则匹配不到）

半 LaTeX → Unicode 映射（够用的一份）：

```
\frac{a}{b} → a/b（多层嵌套改上下标或加括号）   ^\top → ᵀ      _i → <sub>i</sub>
_X → <sub>X</sub>（大写同样）   _{ij} → <sub>ij</sub>   _\mathrm{xx} → <sub>xx</sub>
\sum_{v=1}^{V} → Σ<sub>v=1..V</sub>            \prod → Π       \sqrt{x} → √(x)
\mathcal{L} → ℒ    \bar{x} → x̄    \hat{y} → ŷ    \tilde{} → 组合用 ~ 或改文字
\|X\|_F → ‖X‖<sub>F</sub>    \odot → ⊙    \otimes → ⊗    \cdot → ·    \times → ×
\le ≤   \ge ≥   \neq ≠   \approx ≈   \in ∈   \to →   \infty ∞   \partial ∂
\alpha α \beta β \gamma γ \lambda λ \sigma σ \theta θ \mu μ \eta η \Delta Δ \Sigma Σ
\arg\min → argmin（下面挂条件用 <sub>）        \text{...} → 直接中文/英文
```

> **通配规则必须覆盖三类下标签**：小写字母、大写字母、`{…}` / `\mathrm{}` 包裹。只写 `_i` 一条会漏掉 `‖X‖_F`、`w_{ij}`、`\sigma_{\mathrm{noise}}` 这类，而它们在精读稿里到处都是。

转完自检：

```bash
grep -n '\$\$\|\\frac\|\\mathcal\|\\sum\|\\top' <html>   # 期望 0 命中
```

---

## 5. 稿件内容：五件套之外的四件附加物

`02-read.md` §A2 的五件套（符号表 / 数据流 / 模块四件套 / token 轴 / 公式读法）是**下限**。另外四件实测会被用户点名要，且事后补代价极大：

| 附加物 | 放哪 | 判据 |
|---|---|---|
| **指标速查表（6 列）** | 实验节开头 | 指标｜方向（越高/越低越好）｜上限·理想｜随机基底·经验下限｜本文水平｜解读。**建稿时就写**——实测 18 篇事后补，靠 6 个并行子代理才追平 |
| **上限/随机基底两列的免责** | 表下一行 | 标【笔者补注，非论文数值】：这两列是指标的通用数学性质，不是论文主张 |
| **术语中英对照表** | **页靠前**：md 在元信息之后、摘要之前；HTML `#terms` 在 `#meta` 之后，`nav.toc` 顺序同步 | 不放文末（用户明确要求过，已写进 skill） |
| **矛盾清单 / 证伪式读表清单** | 实验节末，或 HTML 独立 `#issues` 节 | 见 `assets/table-audit.md`。实测一篇 12 条、一篇 18 条 |

**【笔者按，非论文表述】标注**：任何自推、类比、馆内脉络串联都要逐处标。
实测事故：把论文的重建目标描述成"自蒸馏式"，没标注 → 下游另一个 AI 当论文事实答给用户，还写进了总结文件。**论文里最多说到 reconstruction target，没有 teacher、没有 distillation。**

**术语口径**：有通行中文译法的用中文（反向传播、层归一化、蒸馏）；中文实在难译且有专业术语的**保留原术语**（goodness、peer normalization、mortal computation），首次出现括注一句中文，之后直接用。对照表中文列不许造译法，可写"保留原文"。**既往产物不回头改。**

**体量口径**：`02-read.md` §A1 的 50–66 KB 是长文（survey / TPAMI / 20+ 页）的口径。10 页会议正文 + 附录，实测 38–55 KB 就够。判据不是字节数，是**五件套 + 四件附加物齐不齐、每节展开到能不能复述**。低于 30 KB 一律不合格（实测被退回两次，原话：「你让我看你这精读还不如让我看原文」）。

**判断句禁令**：精读稿只写事实（"未开源"/"无显著性检验"/"仅 1 个数据集"），不写"值不值得读"、不打等级分——那是段 ⑤ 的事。

---

## 6. 交付前自检（按顺序，别只看 validate）

```bash
# 1 结构 + 图 + 锚点
<PYTHON> <skill>/scripts/validate_html.py <论文目录>/<short>_中文精读_图文版.html
#   期望：unclosed_tags=0  mismatch_errors=0  imgs=N  missing=0  anchors_broken=0  RESULT OK

# 2 图数三方对齐：figures/ 里的 PNG 数 == HTML 里 <img> 数 == PDF 里的 Figure 数
ls figures/*.png | wc -l ; grep -o "<img" <html> | wc -l   # ⚠️ 必须 -o：grep -c 计行不计次，一行两个 <img> 会误判通过

# 3 LaTeX 残留
grep -n '\$\$\|\\frac\|\\mathcal' <html>          # 期望 0 命中

# 4 数值回查：从成品随机抽 7–10 个数字，grep 回文本层 dump（dump 别急着清理）
grep -c "0.7068" _tables.txt

# 5 四件附加物在位
grep -c "指标速查表\|随机基底\|矛盾清单\|笔者按" <md>
```

⚠️ **"文件存在"不是判据**：实测有一个 HTML 文件名不带"图文版"三个字，盘点脚本直接漏数那一篇。命名要跟库内 glob 对齐。

⚠️ **子代理报的"完成"要自己复验**：实测 17 篇外包给并行子代理补表，回来自己重跑 validate + 抽查 48 个数字是否都在各自精读里出现过（防编造），才发现两处表头位置偏差。

---

## 7. 清理（禁 rm）

临时产物（`_tables.txt`、探测/重裁脚本与日志、分片 HTML、words dump）**`mv` 进快照目录，不删**：

```bash
SNAP="<库根>/工具与备份/_废弃快照_<日期>"      # 目录名跟库内既有约定走
mkdir -p "$SNAP" && mv _<tag>_* "$SNAP/"
```

改既有产物**之前**先做一份快照（同样禁 rm），快照名带日期。

论文目录最终只剩：`*.pdf` / `info.md` / 用户译稿（如有，是 provenance，留着）/ `<short>_中文翻译精读.md` / `<short>_中文精读_图文版.html` / `figures/`。
