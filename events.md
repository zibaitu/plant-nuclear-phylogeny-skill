# 全局多倍化事件库

日常使用随包公共库和本机离线库。仅在维护原始线索或用户要求时同步公开源表。新项目按实际研究范围补检，禁止按 Kew 全部末端逐一查文献。维护任务按实际步骤在聊天播报来源、筛选、复核和验收。原项目逐篇精读和逐物种验收要求保持不变。

## 公共版本与本机记录

公共库位于 database。version.json 记录 Kew 版本和文件摘要。events.tsv 保存已复核事件，evidence.tsv 与 references.tsv 列出依据，pending.tsv 仅保留未进入公共图的来源编号与分类。查看[数据说明](database/README.md)。先执行 scripts/kew_browser.py 即可离线初始化。首次使用不需要下载论文或同步原始表。--export 仅导出本机库。

同一分支确定有多次事件时，每行独立 ID，series 填同一个组名。若有可靠顺序，sequence 按从祖先到后代填不同正整数。仅确认发生次数时全部填 ? 并列显示。不同文献对同一事件的重复报道合并来源，不能当成两次复制。无法判定关系时保留待核。

升级时替换技能文件并保留本机缓存及个人库。自动初始化的总树在版本变化后生成新目录并继承高亮和本机记录。手工登记的总树只刷新 HTML 和定位表，静态图按需重画。同 ID 的本机撤回或来源变化可暂停公共标记，范围、倍数或顺序冲突需复核。维护者按公开许可和审核结果另建发布版本，禁止直接分发个人库、项目表或论文 PDF。

## 建库与查询

在技能根目录运行。Python 3，联网时需要 requests。全局库在与 Kew 索引同级的 polyploidy/library.json。写入使用同一把锁和原子替换，旧版 JSON 在 history 下，原始下载文件在 sources 下。--export 使用专用目录，会更新同名表。未登记 Kew 时可以先导入线索。

    python -X utf8 scripts/event_library.py --sync --export 事件库导出目录
    python -X utf8 scripts/event_library.py --export 事件库导出目录

第一条获取[1KP 补表 1–3](https://www.nature.com/articles/s41586-019-1693-2)及 [PGDD PhyloWGD](https://plantgenome.uga.edu/phylowgd) 的测定和分类表。第二条仅导出本地记录。离线导入可将 --sync 换为 --source-dir 原始下载目录，文件名与 files.tsv 一致。校验失败、来源编号消失或网络受阻时保留在用库，核对发行版本并继续独立的项目工作。

按 sources.tsv 的 sample_orders、reported_lineage 和 samples.tsv 的学名查询。1KP 以补表 2 编号为主，经补表 3 的峰标签和样本代码连接补表 1。PGDD 按 WGD ID 汇总，保留逐样本 Ks 和年龄区间。angiosperm 表示已匹配样本分类，outside 排除，check 待核。编号、希腊字母、取样范围和峰值均不能直接定倍数或落枝。原始记录数不能当作独立事件数。

## 项目与文献增量

    python -X utf8 scripts/event_library.py --literature Santalales,Santalum --export 事件库导出目录
    python -X utf8 scripts/event_library.py --project 项目目录/species.tsv --export 事件库导出目录

将示例替换为当前公开的目、科或属学名，按检索缺口扩展。仅发送公开分类词到 Europe PMC。每组首次回溯约五年，后续按入库日重叠七天，指定起点可加 --since YYYY-MM-DD。联网失败不推进日期。literature.tsv 以 DOI 或数据库编号去重，searches.tsv 输出各组最近检索，历史保存在库版本中。仅作线索，按技能主体追到原文、补图、基因树和共线性，补查原始研究及最新冲突。

仅项目树时，在事件审核完成后用第二条归档到稳定的项目清单路径，不打开 Kew 或改变最近高亮项目。组合执行的 kew_browser.py --project 自动归档，无需重复。相同路径替换旧记录，不要归档测试目录。projects.tsv 是原项目事件，落枝结果另查 Kew 的 event_mapping.tsv。

## 复核与发布

从导出的 reviews.tsv 复制表头到新文件，每行一个全局事件。id 全库稳定唯一，source_ids 用 | 关联核实属于同一事件的来源编号，文献独立发现可留空。写清 decision。pending 待核、excluded 排除、confirmed 确认。来源变化置 recheck，需重新复核。只合并核实相同的事件，分歧保留原始记录及争议理由。同一来源不能归给两个事件。

confirmed 必须完成原始核基因文献核查，填写 name、factor（整数或 Meso-8x）、nuclear_review 为 passed、evidence、reference（含 DOI）、figure、scope_basis，ks 可空。用 descendants 填完整后代学名，以 | 分隔。仅当原文明确覆盖整科并核对了 Kew 全部后代时，才可改填 family，二选一。单个代表种不能证明末端特有。证据冲突时不提升状态。程序只核对字段和单系范围，不能替代科学判断。

对有完整目级或跨目祖先枝证据的事件可改用 orders，按 Kew 物种树逐目列出全部目名，以 | 分隔。orders、family、descendants 三列只填一列。必须核实范围内外分支和所有末端的归属。整科或整目分支包括谱系内未定种，不视为项目精确学名匹配。取样变动后复核。定位表对完整目集合列出目名和末端总数，库中保留逐个末端。

    python -X utf8 scripts/event_library.py --reviews 本次复核.tsv --export 事件库导出目录

复核后按 [Kew 流程](kew.md) 确认事件标记和物种高亮。用同一 id 改为 pending 或 excluded 撤回全局记录，另行处理独立项目证据。分别报告来源记录数、分类范围、已复核、实际落枝及未落枝原因。未标注表示尚无可展示的记录。增量维护由调用技能触发，无后台定时任务。

## v4.3 证据等级与分类群

公共事件表和证据表记录 grade、age、peaks，原研究的 Ks 放在 ks。A 级需要多项独立研究并有核树、共线性等一致证据。B 级有原始研究支持，可能只来自单项研究或部分后代按共同祖先推断。仅有单峰或取样不足列 C，存在范围、倍数或来源归属分歧列 D。C、D 保持 pending，均不发布为公共标记。尚未完成具体审核的来源不分级。本机项目审核和显示规则保持不变。交互图可点击标记查看范围、年代、Ks 及 DOI，展开分类统计可按物种定位。分级属于本库审核结论。

文献明确覆盖完整的属集合或科集合时，可在保留完整 descendants 名单的前提下额外填写 taxa，例如 genus=Kadsura|Schisandra 或 family=Cyperaceae|Juncaceae。不得和 family、orders 混用。程序核对各分类群存在、所有后代没有增减且共同祖先恰为该集合。仅在这种完整取样范围内，可将单纯的属级未定种作为推定后代纳入名单。个人物种匹配必须仍使用精确学名。

PGDD 取 Consensus Peak 及 90% HCR，单位为 Ma。按来源报告样本 Ks 峰值范围，不做跨谱系时钟换算。定年不同单列说明，无法拆分的同枝峰不分别定年。
