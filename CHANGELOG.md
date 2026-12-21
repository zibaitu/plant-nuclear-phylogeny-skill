# 更新记录

## [5.3.0](https://github.com/zibaitu/plant-nuclear-phylogeny-skill/tree/v5.3.0) — 2026-12-21

[比较 v5.2.0 与 v5.3.0](https://github.com/zibaitu/plant-nuclear-phylogeny-skill/compare/v5.2.0...v5.3.0)

- 点击双物种比较中的金色节点查看共同祖先，两侧取样、原树支持、两套分化年代及祖先路径事件可回查来源。支持子树节点映射和离线使用。
- 20,373 个节点附 Kew 原树局部后验概率，4,718 个节点匹配两套定年。分别列出年轻与古老校准方案，标明取样情况和数据缺口。[查看方法与来源](kew.md#共同祖先信息卡)
- 原项目树流程、Kew 拓扑与 49 条公共事件保持不变。

## [5.2.0](https://github.com/zibaitu/plant-nuclear-phylogeny-skill/tree/v5.2.0) — 2026-12-20

[比较 v5.1.1 与 v5.2.0](https://github.com/zibaitu/plant-nuclear-phylogeny-skill/compare/v5.1.1...v5.2.0)

- 新增项目树八阶段进度、按证据续跑、逐批复审、受阻项记录及分开验收后的跟进。
- 内部节点、逐种覆盖、文献元数据及替代证据缺口进入待办。绘图前核对输入，验图后记录本轮文件，区分自动检查与执行者复核。
- 沿用 v5.1.1 的 Kew 公共库及事件，无需更新本机项目库。

## [5.1.1](https://github.com/zibaitu/plant-nuclear-phylogeny-skill/tree/v5.1.1) — 2026-12-20

本次发布包含 5.1.0 的全部改动。[比较 v5.0.0 与 v5.1.1](https://github.com/zibaitu/plant-nuclear-phylogeny-skill/compare/v5.0.0...v5.1.1)

- 补齐 Kew 全部 12,239 个属的中文显示名，其中 291 个标为“暂译”。同一中文名有多个候选时须核对拉丁名。原始拓扑、事件证据及项目匹配规则不变。

### 5.1.0 开发记录 — 2026-12-19

- 新增中文属名及检索别名、各目各科项目覆盖率和公共事件库概览。更新离线 PDF 中文字体子集。项目树流程、核基因拓扑和事件证据不变。

## [5.0.0](https://github.com/zibaitu/plant-nuclear-phylogeny-skill/tree/v5.0.0) — 2026-12-19

本次 GitHub 更新从 [v3.0.1](https://github.com/zibaitu/plant-nuclear-phylogeny-skill/tree/v3.0.1) 升级。[比较两个版本](https://github.com/zibaitu/plant-nuclear-phylogeny-skill/compare/v3.0.1...v5.0.0)

- 保留项目树八阶段、聊天进度、文献审核、WGDI 自比统计和分开验收。首次调用可选两者同时执行（推荐）、仅项目树、仅 Kew 总树。
- 随附 Kew 4.0 核基因底树和三级图，支持离线浏览及项目匹配。可切换全部项目、当前项目或指定目。
- 随附公共库，含 49 个已复核事件、分支范围、等级和文献。项目事件经独立审查后再定位。四类事件开关采用与项目图对应的实心标记。
- 新增中英文分类导航、环形总览、分支折叠、悬停详情、双物种路径与最近共同祖先比较。区分祖先共享、分支内和部分覆盖的事件。支持矢量 PDF、SVG 和高清 PNG 导出。
- 更新首页、使用教程和 Skill 说明，加入公共版截图和复现指引。

**迁移提示**　脚本由 `pipeline/` 移至 `scripts/`，五物种演示移至 `examples/Demo/`。新版取消 `expanded` 文献扩展模式。历史项目如需该模式，请使用 v3.0.1 及随附教程。旧版标签保留了升级前主分支的逐阶段播报更新。

## 3.0.1 — 2026-12-09

- 发布 Windows 使用教程和 Skill 流程说明，补齐从下载、安装到验证 Demo 的步骤，并说明不同 AI 客户端的使用方式。
- 明确预检所需输入、逐种身份核对、纳入文献精读、缺少 WGDI 自比结果时的填表方式，以及文献倍性与 2n 的使用条件。
- 使用公开脚本重新审核并绘制两个本地项目，分别验证 8 个和 16 个材料的全部直接覆盖及 PDF/SVG 检查。两个项目的 SVG 与既有结果逐字节相同。

## 2.0.0 — 2026-12-08

首次公开通用制图流程、模拟输入和检查脚本。未包含课题组真实数据及专用复刻模板。
