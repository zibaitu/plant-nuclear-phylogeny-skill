# Plant Nuclear Phylogeny Skill · v5.3.0

用核基因文献为自己的植物材料构建系统发育综合树，也可以把这些材料放到 Kew 被子植物总树中，查看亲缘关系和有文献依据的多倍化事件。

[下载 v5.3.0 完整包](https://github.com/zibaitu/plant-nuclear-phylogeny-skill/archive/refs/tags/v5.3.0.zip) · [使用教程](docs/使用教程.md) · [Skill 说明](docs/Skill说明.md) · [更新记录](CHANGELOG.md) · [历史版本](https://github.com/zibaitu/plant-nuclear-phylogeny-skill/tags)

![Kew 4.0 被子植物环形总树，左侧按目和科导航，右侧查看多倍化事件](docs/images/kew.png)

**64 目 · 417 科 · 20,375 个物种级末端 · 49 个公共事件**。图中展示 Kew 4.0 的核基因取样，含仅鉴定到属的记录。多倍化事件由本项目另据文献整理。[数据来源及证据等级](database/README.md)

## 选择工作方式

| 选择 | 需要提供 | 可以得到 |
| --- | --- | --- |
| **两者同时执行（推荐）** | 目名和项目目录 | 项目树、Kew 交互总树中的项目高亮、匹配表和事件定位表 |
| 仅项目树 | 目名和项目目录 | 按项目清单绘制的 PDF、SVG，附文献、节点和事件审核记录 |
| 仅 Kew 总树 | 无需项目数据 | 目、科、物种三级图，每级有 PDF、SVG 和 Newick，另有交互式 `species.html` |

把完整目录安装为 `plant-nuclear-phylogeny`，向能访问项目文件和终端的 AI 发送下面这段话。将示例路径替换为自己的项目目录。

```text
$plant-nuclear-phylogeny
两者同时执行。我的项目是檀香目，目录为 D:\我的项目\檀香目。
请先核对取样，在 Kew 中标出匹配物种，再继续项目树八阶段。
分别播报进度，交付时列出未匹配材料和待核事件。
```

**只想看总树？** 解压后在含 `SKILL.md` 的目录运行下方命令。使用 Python 3 和本机浏览器即可离线查看随包提供的图。首次运行在本机解包，之后可以复用。

```powershell
python -X utf8 scripts/kew_browser.py --open
```

## 查看覆盖率和事件库

点击 **数据概览**，按目、科筛选覆盖率，点击分类名直达分支。比例按去重的项目匹配种数除以本图相应范围内的已定名种数计算。公共事件库页面列出版本、更新日期、去重文献和证据分级。输入中文属名、俗名或异名可查找对应学名。[查看统计口径和名称来源](kew.md#数据概览与分类检索)

12,239 个属均保留拉丁名。其中 11,948 个中文属名有资料来源，291 个音译标注为“暂译”，仅供检索和导航。可搜索“镰南芥属”或“凯塔属”试用。[查看中拉名称表](database/taxonomy.tsv)

## 从整棵树查到一篇论文

按 `/` 搜索中文目名、科名、拉丁学名或事件编号。试试输入 `LUPI`，查看羽扇豆属祖先的三倍化。右栏将分支覆盖的 10 个末端与审核摘要里明确取样的材料分列，可继续查看证据、年代、Ks 和文献。点选两个物种可以比较它们到最近共同祖先的路径。

![LUPI 的落枝、后代范围与文献证据](docs/images/lupi.png)

公共库的 **44 个 WGD 和 5 个 WGT** 位于 46 条分支。只显示通过本版审核的 A、B 级事件。分支上没有标记时，不能据此排除多倍化。项目物种的绿色标记表示学名匹配，材料身份仍需单独核实。

## 查看共同祖先

在分支图选中一个物种，点“与另一物种比较”，再选择第二个物种。点金色圆环或“共同祖先”查看两侧谱系、后代数量、原树 LPP、两套定年、共享多倍化事件和文献。[了解节点信息和缺失原因](kew.md#共同祖先信息卡)

## 项目树怎样验收

项目树只保留项目清单内的材料。每个目标种至少要有一篇完成精读且直接取样的核基因原树论文。逐图核对取样、支持度与冲突，再整合分支和多倍化事件。证据不足的关系保留多叉。右侧可列出 WGDI 自比统计、文献倍性或染色体数，缺失项显示为 `—`。

**断点续跑**　项目树使用 `scripts/project.py`。同一结果目录保存八阶段进度、待补证据和本轮输出。调用 Skill 的 AI 每批补证后复审，遇到受阻论文时继续其他任务。中断后指定原结果目录即可恢复。程序自动验图后还需执行者核对原文、拓扑与图面。[查看续跑说明](docs/Skill说明.md#五验收暂停和续跑)

![五个模拟材料的项目树](examples/Demo/Demo_project.svg)

[演示输入](examples/Demo) · [演示 PDF](examples/Demo/Demo_project.pdf) 中的材料、事件和数值均为模拟数据。运行演示、正式审查和续跑步骤见[使用教程](docs/使用教程.md)。

## 版本与回溯

| 标签 | 内容 |
| --- | --- |
| [v5.3.0](https://github.com/zibaitu/plant-nuclear-phylogeny-skill/tree/v5.3.0) | 共同祖先信息卡、核基因树分支支持、两套分化年代与祖先路径事件 |
| [v5.2.0](https://github.com/zibaitu/plant-nuclear-phylogeny-skill/tree/v5.2.0) | 项目树断点续跑、逐批复审、受阻项跟踪与本轮图件核验 |
| [v5.1.1](https://github.com/zibaitu/plant-nuclear-phylogeny-skill/tree/v5.1.1) | 新增全属中文导航、异名检索、项目覆盖率和事件库信息 |
| [v5.0.0](https://github.com/zibaitu/plant-nuclear-phylogeny-skill/tree/v5.0.0) | 项目树八阶段、Kew 交互总树、公共多倍化事件库。程序位于 `scripts/` |
| [v3.0.1](https://github.com/zibaitu/plant-nuclear-phylogeny-skill/tree/v3.0.1) | 升级前的 GitHub 原版。保留 `pipeline/`、文献扩展版和旧教程，供复现历史结果。[下载旧版](https://github.com/zibaitu/plant-nuclear-phylogeny-skill/archive/refs/tags/v3.0.1.zip) |

请将不同版本分别解压到独立目录，复现时使用对应版本的说明。新版不再提供文献扩展版。项目树和 Kew 总树各自保留自己的取样范围。

[执行规范](SKILL.md) · [Kew 操作与引用](kew.md) · [事件库维护](events.md) · [贡献说明](CONTRIBUTING.md)

## 来源与授权

Kew 树源自 Royal Botanic Gardens, Kew 的 Tree of Life Explorer 4.0（Angiosperms353），按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 使用。已移除外群、去除重复样本、规范名称并重绘。附加事件的论文依据和筛选方法见[数据库说明](database/README.md)。交互图所含第三方程序和字体的许可见 [HTML 模板](scripts/kew_view.html)。

Copyright © 2026 zibaitu。作者原创内容沿用原仓库的授权范围，未授予额外开源许可。
