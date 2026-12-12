# Plant Nuclear Phylogeny Skill

面向植物比较基因组学的 AI Skill。按目整理核基因文献，记录分支依据，将已审核的系统树、全基因组加倍事件与 WGDI 自比统计绘制在一张图中。

当前版本 **3.0.1**。第一次使用可以把教程和提示词发给常用的 AI。教程说明如何在 Codex、WorkBuddy 等客户端调用 Skill，以及如何用豆包、DeepSeek 等聊天客户端辅助操作。[使用教程](docs/使用教程.md) · [Skill 说明](docs/Skill说明.md)

~~~text
核对物种和外群
  → 筛选核基因系统树
  → 对照文献整合分支
  → 标注 WGD / WGT 和文献 Ks
  → 匹配 WGDI 共线性块与去重基因数
  → 导出 SVG、PDF 并检查
~~~

![五个模拟物种的项目树](pipeline/examples/Demo/Demo_project.svg)

图中物种、数值和事件均为模拟数据。[查看 PDF](pipeline/examples/Demo/Demo_project.pdf)

## 3.0.0 的新增能力

逐页索引、逐图登记、检索追踪、节点复查和共同取样的有根树冲突检测。按 [V3 审核步骤](SKILL.md#v3-逐篇阅读和拓扑复核) 先运行以下命令。首次检查会生成缺失的登记表和待办清单。人工或 AI 负责实际阅读和检索。

~~~bash
python pipeline/index_papers.py results results/pdf
Rscript --vanilla pipeline/plot.R results Rosales project --audit-only
~~~


支持项目版和文献扩展版。树宽、图高随取样调整，短 Ks 标签在空间足够时显示于枝上。多倍化图例使用六边形 WGT ×3、方形 WGD ×2、有色实心圆 WGDE ×5。其他已核实倍数用数字标记，古八倍化历史用紫色三角形。相应事件出现时自动加入图例。分支状态和项目版倍性或起源色块独立显示。

## 适用场景

多个成员分别负责不同的目，希望统一图形格式并保留每个分支的出处。文献判断由使用者与 AI 共同完成。R 程序读取审核后的 Newick，不从序列估计物种树。枝长仅用于排版。

## 安装

可从 GitHub 下载 ZIP，解压后按客户端方式导入 Skill，或保存在本机以便手动运行。软件环境需要支持 Cairo 的 R、`ape`、`svglite`、Python 3 和 PyMuPDF。教程包含无需 Git 的安装步骤和模拟项目验证。[查看安装教程](docs/使用教程.md)

## 快速开始

### 1. 验证模拟项目

在仓库根目录运行。命令把演示输入复制到临时目录并在其中生成图。

~~~powershell
$demo = Join-Path $env:TEMP ('plant-phylogeny-demo-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $demo | Out-Null
Copy-Item -Path pipeline/examples/Demo/*.tsv,pipeline/examples/Demo/tree.nwk -Destination $demo
Rscript --vanilla pipeline/plot.R $demo Demo project --example
python -X utf8 pipeline/check.py $demo Demo project
~~~

### 2. 在新对话中分析一个目

~~~text
使用 $plant-nuclear-phylogeny 分析 Rosales，项目目录为 E:/Rosales。
先核对物种与外群，优先检索近五年、重点核对近两年的核基因研究。
逐篇记录发表年份、DOI、图号和分支依据。
保留证据不足的多叉关系，排除叶绿体和线粒体证据。
将已核实的 WGDI 自比结果和文献加倍事件绘成项目版，并提交核查报告。
~~~

### 3. 只重画已审核的树

~~~bash
Rscript --vanilla pipeline/plot.R results Rosales expanded
python pipeline/check.py results Rosales expanded
~~~

expanded 隐藏右侧数据列。新增物种必须事先写入树和表格，并重新核实事件对应的后代集合。

## 输入与输出

| 文件 | 说明 |
|---|---|
| [tree.nwk](pipeline/examples/Demo/tree.nwk) | 有根树，末端 ID 与物种表一一对应 |
| [species.tsv](pipeline/examples/Demo/species.tsv) | 学名、分类组、块数、去重共线性基因数、倍性，缺失填 — |
| [events.tsv](pipeline/examples/Demo/events.tsv) | 事件、完整后代 ID、证据类别、文献 Ks、来源及可选的文献事件倍数，无事件只留表头 |
| tentative.txt | 可选，每行写一个暂定分支的后代 ID，以逗号分隔 |
| 结果目录下的 pdf/ | 下载并核验通过的论文正文。来源和核阅状态见 papers.tsv |
| 目名_模式.svg / .pdf | 输出到结果目录的矢量树图及打印版 |

## WGDI 和多倍化证据

可从 R 加载 [基因统计函数](pipeline/read_wgdi_gene_count.R)，对同一归档的自比结果调用 read_wgdi_syntenic_gene_count(block_file)。两端锚点基因按 ID 去重。自比峰本身不能确定多个物种共享的加倍事件。

## 验证与故障排查

检查程序核对 SVG 中的物种、项目行和事件编号以及 PDF 文字边界。仍需人工核实拓扑、文献和标签遮挡。出现 Non-clade 时检查后代集合。相同分支存在多个事件时需人工复核，当前脚本会停止。

## 项目结构

~~~text
SKILL.md
pipeline/
  plot.R
  review.R
  index_papers.py
  check.py
  read_wgdi_gene_count.R
  examples/Demo/
docs/
  使用教程.md
  Skill说明.md
~~~

## 文档

[使用教程](docs/使用教程.md) · [Skill 说明](docs/Skill说明.md) · [完整操作规范](SKILL.md) · [更新记录](CHANGELOG.md) · [贡献说明](CONTRIBUTING.md)

## 授权

Copyright © 2026 zibaitu。当前未授予额外开源许可。

## 正式绘图审核

正式出图前请按 [审核表规范](SKILL.md#正式绘图检查) 准备 papers.tsv、coverage.tsv 和 evidence.tsv。树已通过且还有待核事件时，Skill 会询问一起验收或分开验收。命令行可用 `--audit-mode=joint` 等所有事件通过，或用 `--audit-mode=split` 先输出带 `_CONFIRMED_EVENTS` 的已核实版。检查该版时使用同样的目名后缀。待核事项留在 `event_audit.tsv`，后续全部通过即输出正常文件名。用户明确需要预览时可用 `--draft --preview-only`，检查命令中的目名加 `_DRAFT`。
本版增加替代文献检索及 replacements.tsv 逐项审核，详见 SKILL.md。
每个物种至少需要一篇完成全文精读且核树直接取样的论文。所有纳入论文均需精读。审核输出 species_reading.tsv，逐种列出合格来源及数量。
