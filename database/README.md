# Kew 4.0 核基因树与多倍化事件

本版公共图含 49 个事件，涉及 71 条数据库线索及独立文献证据，共 46 条受标记分支。昆栏树目与细辛亚科分别发生两次复制，编号不代表先后。未标注表示没有满足本版条件的事件。干支覆盖范围表示推定继承关系，不能当作每个末端都已测得相同倍性。

树和样本清单来自 Royal Botanic Gardens, Kew，2026 年 4 月发布的 [Kew Tree of Life Explorer 4.0](https://sftp.kew.org/pub/treeoflife/releases/4.0/)，遵循 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。保留核基因树拓扑，移除外群、去除重复样本、标准化名称并重绘。物种级保留 20,375 个末端，含仅定到属的记录。原始文件摘要、筛选规则及更名见 base.zip 内 sources.tsv、review.md 和 samples.tsv。附加事件由本技能依据文献整理，Kew 不负责审定这些标注。

## 共同祖先节点数据

`nodes.json` 单独保存原树支持和外部定年，未改动事件库。`lpp` 按全树内部节点编号减去 20,375 索引，空值表示原树未标注。`dates` 每行依次为全树节点编号、年轻方案 Ma、古老方案 Ma、该分支的共同取样末端数。`sampled` 为纳入对齐的全树末端编号。所有编号从 0 开始。参见[匹配规则及局限](../kew.md#共同祖先信息卡)。

原树来自 Royal Botanic Gardens, Kew 的 [Tree of Life Explorer 4.0](https://treeoflife.kew.org/data-access)。定年数据源自 Zuntini、Carruthers 等（2024）[Phylogenomics and the rise of the angiosperms](https://doi.org/10.1038/s41586-024-07324-0)，使用其 [Zenodo 数据集](https://doi.org/10.5281/zenodo.10778207) 中 Trees.zip 的两棵 `4_*_tree_smoothing_10_pruned_for_diversification_analyses.tre`。两份来源均按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 署名使用。本版从标注和枝长提取对应分支的支持及两套定年，匹配后保留两位小数。原始文件校验值和重建方法见 [build_kew_nodes.R](../scripts/build_kew_nodes.R)。日常使用无需下载原始数据。

## 多倍化事件来源

来源编号来自 [1KP](https://doi.org/10.1038/s41586-019-1693-2) 和 [PGDD PhyloWGD](https://plantgenome.uga.edu/phylowgd)。各事件的原始研究和图号见 evidence.tsv、references.tsv。公开包不含原始论文或完整来源数据库。

pending.tsv 分类中，excluded 表示已复核后排除于本树，pending 表示已有具体争议，outside 表示不属本树范围，taxonomy 表示待核分类，missing 表示无精确匹配，single 表示单个样本，incomplete 表示仅部分匹配，extra 表示共同祖先含额外末端，clade 表示样本恰为单系但仍需原文核验。仅凭样本分布无法证明事件位于哪条分支。

## v4.7 数据说明

在交互树中搜索 WGD、WGT 或事件编号可跳转。物种级有 49 个事件。CUBI、ZEAM 及 ASAR-A、ASAR-B 只覆盖科内的部分支系。目级和科级图仅收录可准确投影的分支。事件编号、论文图号和适用边界见 events.tsv。CHLO、CALY、PROT 等按论文提出的全谱系祖先模型投影，部分后代没有直接采样。细辛亚科的两轮复制来自同一项独立研究，未强行匹配 1KP 单峰。原始线索不能直接视为加倍事件，未完成验证的条目不随图显示。

v4.2 新增 GLYC、SAPI、ZING、SEAG、POZO、CYMO。核心泽泻类群的三倍化与后续两条支系的加倍分开绘制。SEAG 包括 12 科，排除 Araceae 与 Tofieldiaceae。CYMO 依据 Chen 等图 2 的 N22 及 Ma 等图 2 共同推断，其中 [Cymodocea serrulata](https://powo.science.kew.org/taxon/urn%3Alsid%3Aipni.org%3Anames%3A602938-1) 在 Kew 中为 Oceana serrulata。物种级的完整后代名单或分类范围见 events.tsv。科级的祖先模型不意味着逐种都有直接实验证据。

## 文献与分支证据

v4.3 新增 HIPP-A、HIPP-B、SCHA、AESC、PGAL、CYPE、TYPH、ZIZA 和 ZOYS。胡颓子科同一条分支有两轮复制，编号不表示先后。Scα 不含八角属。只在分类群完整且后代名单与底树一致时才将未定种作为推定后代保留。

证据等级由本技能评定。A 表示多项独立研究支持，核基因树和共线性等证据一致。B 表示直接研究支持，范围或时间仍含推断，或主要来自一项研究。C 表示单峰、取样不足或缺外群，D 表示范围、倍数或来源归属存在分歧。公共树只显示 A、B。未进入具体审核的来源不分配等级。点击标记查看证据和引用。

年代以距今百万年（Ma）表示。[PGDD](https://plantgenome.uga.edu/learn/phylowgd-dated-wgds) 年代取自 PhyloWGD 原表 Consensus Peak 和 90% HCR。按来源列出各自的样本 Ks 峰或最小至最大峰，不把跨种差异当成置信区间。不同定年方法不取平均，Ks 不直接换算成年代。

## v4.4 补证

新增苹果族 MALE、秋海棠科 BEGO、报春花科 PRIM 和芒果属 MANG 的 WGD。苹果族的早分化属已核对，部分小属按共同祖先推定。报春花科 Pv-α 独立入库，并保留 PGDD 原峰的轮次问题。不同定年并列显示。公共树沿用 A、B 级证据，原始数据库的逐条结论由本地审核库保存。

## v4.5 有候选全文的来源

本批新增 AGAV、PASS。MALE 更新参考文献并归并 1KP:MADOα，沿用苹果族分支。新增标记采用原研究的属级或核基因祖先模型，B 级证据。AGAV 位于 Hosta 与 Agave 的共同祖先，排除 Chlorophytum。

## v4.6 专项补证

新增 ZANT、ACAN、XERO。花椒属依据跨种核基因组和芸香科外群，按较晚的 η-WGD 投影。芒苞草属和 Xerophyta 的同科两轮复制依据重复定年和外群比较。芒苞草属的单末端是该单种属在 Kew 的完整范围。原研究还提供共线点图。完整证据依据和年龄见 events.tsv、evidence.tsv 与 references.tsv。

## v4.7 争议复核

新增羽扇豆属祖先的 WGT（LUPI）。白羽扇豆祖先染色体重建和新、旧大陆羽扇豆的核共线比较支持三倍化。后续六基因组研究支持属根的共同复制信号。Kew 物种级对应 10 个末端，按属祖先的共享事件标注。相关研究的 Ks 和定年分别登记。见 [Xu 等图 1](https://doi.org/10.1038/s41467-020-14891-z)、[Pancaldi 等图 2](https://doi.org/10.1111/tpj.17021)和[六基因组研究图 5–6](https://doi.org/10.1093/g3journal/jkag171)。
