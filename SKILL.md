---
name: plant-nuclear-phylogeny
description: 按团队统一版式为不同植物目检索核基因文献、综合系统发育关系、标注多倍化证据并绘制 WGDI 项目树或文献扩展树，输出 SVG 和 PDF。适用于按目建树、复核多叉关系和统一制图。
---

# 团队核基因综合树 v2.0

用户给出目名和项目根目录后按以下顺序工作。默认 project，要求纳入论文额外物种时用 expanded。只需重画时沿用已审核输入。示例仅供格式与测试，禁止将其关系或数值套给新目。

## 调查与证据
1. 只读递归清点项目内物种清单、统计工作簿、PDF、Newick、*.bi.csv、total.conf、*.new.gff 和 *.lens。按学名、异名、材料和编号核对，列出重复、缺项及外群。新建独立结果目录，避免覆盖。清单歧义会改变取样时询问。
2. 阅读本地论文并联网检索目名、科属名及异名组合 nuclear phylogenomics、single-copy nuclear genes、species tree、WGD、synteny。以检索日为基准，先查近五年发表的核基因研究，优先核对近两年的同行评议论文。先找覆盖全目的骨架研究，再补科族属及单个物种。逐条核实首次正式在线发表日期。有更新研究覆盖同一分支时，对照取样、方法和支持度再选择。近期研究缺少关键物种或分支证据时，可补用能直接支持该分支的较早论文，并在证据表中注明年份和采用理由。核对正文方法、图号和补充树，排除叶绿体、线粒体及不能分离的混合证据。全文不可得只登记线索。仅在用户要求时下载合法可得的正文。
3. 在结果目录建立 evidence.tsv，逐条保存 DOI/来源、图页、核数据集、方法、取样、后代ID、支持度原文、矛盾与采纳理由。先定外群和主骨架，再按共有物种对齐各来源，逐层加入兼容的科、族、属内分支。project 剪除额外末端并折叠单子节点，expanded 保留核树中可核实的额外物种并去重。冲突时查独立核证据及取样差异，证据不足保留多叉。杂交材料记录亲本及单树局限。不得按姓氏、名称或排版强制二叉。标明文献综合树，禁止捏造枝长、支持度、时间或冒充序列推断树。
4. 仅凭明确的文献依据定位 WGD/WGT 和文献 Ks，禁止以单物种自比峰直接推断共享事件。扩展取样后重新核实每个事件覆盖集合。缺证据不画。对同枝多事件或非单系集合停止自动定位并报告，不能擅自丢弃。

## 数据接口
复制 pipeline/examples/Demo 中三个文本文件的表头和格式到结果目录，替换全部数据，UTF-8 制表符。不要修改安装目录。
- tree.nwk 使用有根 Newick，末端为唯一 ID 或 ID_学名，ID 仅字母数字。tentative.txt 可选，每行列一组逗号分隔的暂定节点全部后代 ID。
- species.tsv 每个末端一行，组名按树序配色。两个数量字段为整数或 —。先核准同一物种自比归档版本，按 blockinfo CSV 数据行统计块数。在 R 中 source 技能 pipeline/read_wgdi_gene_count.R 后对匹配的文件调用 read_wgdi_syntenic_gene_count(block_file)，按两侧锚点映射去重。配置不匹配时记录原因并留缺，不用全基因数替代。倍性使用如 ALLO 4x、2x*、2n=42*、Variable*、Hybrid、Meso-8x 或 —，星号表示文献材料。扩展版仍需表头，未知项填 —。
- events.tsv 无事件只保留标题。descendant_ids 填完整逗号分隔 ID 集合或 @root。evidence 使用 Nuclear tree + Ks、Nuclear-tree evidence、Synteny + Ks、Comparative genomics 之一。reference 填 DOI 和图号，literature_ks 未知留空。检查事件编号、来源和分支。长 Ks 和引用见图下清单。

## 运行与交付
检查 Rscript、R 包 ape 和 svglite、Python 3 和 PyMuPDF。缺包可用 install.packages(c("ape","svglite")) 和 python -m pip install pymupdf。Windows 先设置 $env:LC_ALL='English_United States.utf8'。从技能根目录执行下列命令，将路径、目名和模式换成真实值。Rscript 不在 PATH 时查找本机安装路径。
    
    Rscript --vanilla pipeline/plot.R "结果目录" Demo project
    python -X utf8 pipeline/check.py "结果目录" Demo project

统一使用内置 R 模板，禁止另写项目专用主题。expanded 仅切换展示，额外末端必须在前面整合。验收脚本检查 SVG 物种行、事件号和 PDF 文字边界。另渲染预览逐区检查符号、组名、长标签、图例、引用及行列遮挡。对照证据表复核拓扑，输出 review.md 列出覆盖率、文献来源、未解析及暂定节点、缺失原因、版本和验收结果。失败时说明限制，不宣称通过。



通用模板固定显示四种 WGD 证据与两种分支状态符号。项目版另显示六种倍性或起源色块。图例用作符号说明，树上和事件清单仅使用项目已核实的记录。
