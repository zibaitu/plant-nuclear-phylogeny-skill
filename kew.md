# Kew 4.0 被子植物核基因总树

选「两者同时执行（推荐）」或「仅 Kew 总树」时使用。全量首次生成目、科、物种三个层级，每层各一张 PDF 和 SVG，另附 Newick。物种级 species.html 可按目、科、属筛选，搜索学名，切换环形全图。项目树与 Kew 结果各用独立目录。

## 优先复用全量结果

在技能根目录执行命令。第 1 阶段先确定范围。仅浏览全量总树或组合执行时，按选择运行下面一条命令。组合时使用项目已核准的 species.tsv（至少含 id 和 scientific_name），默认在全量总树中定位项目物种。用新的项目专属子目录保存高亮视图和 project_matches.tsv。用户只要文件时省略 --open。

    python -X utf8 scripts/kew_browser.py --open
    python -X utf8 scripts/kew_browser.py --project 项目目录/species.tsv --output 项目结果目录/Kew高亮 --open

成功时直接进入第 3 阶段，说明已复用并提供命令输出的文件链接。组合时核对匹配表与交互树的绿色圆点，按项目 ID 报告未匹配项。若打开浏览器失败，直接提供文件链接。若提示 KEW_BASE_REQUIRED，先检查用户已提供的全量结果目录；有完整可用结果就登记，否则进入第 2 阶段生成全量三图。第 3 阶段验收通过后登记并重试原命令。

    python -X utf8 scripts/kew_browser.py --register 全量结果目录

显式要求重新绘图、导出子集、指定层级或生成带高亮的静态图时，走下方绘图流程。仅登记全量三图的基础目录。复用总树时无需重复下载或重画。

## 交互浏览

- 总树首次打开显示环形总览。点外圈或目名看分支，滚轮缩放，拖动平移。放大后依次显示科、属和学名。圆心展示 Angiosperms（被子植物）和本图物种末端数，包含仅鉴定到属的 sp. 记录。按 / 搜索全部目、科的中文名或拉丁学名，也可搜索属名、物种学名和事件编号。搜索在全树定位，事件受当前项目范围和开关限制。
- 分支图只按原树裁剪。点击空心圆折叠、三角展开。数字为当前筛选下的末端数，绿点后的数字为其中项目匹配数。折叠名称是可见后代共有的最低分类标签，同名分支可出现多次。下方缩略条上排是全树位置，下排可跳到当前视窗的其他位置。
- 点物种后选择「与另一物种比较」，搜索或点第二个物种。绿、蓝分别表示 A、B 路径，金色圆环是完整物种树上的最近共同祖先。两物种共有和单侧路径事件按已启用的全树入枝统计，单侧记录不能证明单种特有。节点编号仅在同一底树内有效。
- 单看目、科、属或项目子集时，右侧分支概况按全树后代范围列出三类记录。祖先共享事件覆盖全部当前末端且另有后代，分支内事件的全部后代都在当前范围中，部分覆盖的事件只与当前范围交叉。后两者均不能直接解释为当前类群独有。共享事件由外向内排列，谱系推断并不等于逐种取样。点击祖先事件可在当前视图查证据。导出分支时附上祖先共享编号，不在裁剪树上补画入枝。
- 悬停环形图扇区、分支线、折叠三角或末端查看分类、后代数、项目匹配和相关事件。筛选时同时提示当前与完整分支的末端数。扇区统计针对连续区段，点击目名后按整目筛选。悬停提示不参与导出。
- 点击树上的事件标记进入覆盖全部后代的分类范围。大分支可展开查看。逐种取样标注限于当前审核摘要明确列出的部分材料，不能将投影末端全算作文献验证。项目匹配仅表示学名吻合。
- 右上角可导出当前画面或整个筛选分支，保留折叠、选中路径和图例。PDF 和 SVG 保存矢量路径与文字，PNG 为高清图片。PDF 内置 jsPDF、svg2pdf.js 与 Noto Sans SC 字体子集，许可附于 HTML 文件内。新增本地标签若使用了子集外的字符，优先选择 SVG。整幅高度超过 12,000 像素时整枝仅导出 SVG，可折叠后再导出 PNG 或 PDF。当前视窗可能截断枝线，完整展示请选整个分支。
- 浏览器允许本地存储时，同一路径再次打开可恢复筛选、缩放、折叠和比较。「重置」恢复默认界面。更换版本、项目或浏览器后可能回到初始状态。

导航名称仅供显示和检索。64 个目的中文名参考 [APG IV 中文分类概要](https://zh.wikipedia.org/zh-cn/APG_IV_分类法)，416 个科按 [NSII 植物分类匹配服务](https://www.nsii.org.cn/2017/namesautocheck_apg.php) 的原科名字段对照，包括荚蒾科 Viburnaceae。另补[球枝木科 Tiganophytaceae](https://zh.wikipedia.org/wiki/球枝木属)。分类归属和亲缘关系沿用 Kew 4.0，不用中文名合并节点。

## 数据概览与分类检索

- 点击顶部“数据概览”（窄屏为柱形图标）。有项目时优先打开“项目覆盖率”，未导入项目时先显示“公共事件库”。两个页面可随时切换。
- 可按目或科查看、筛选和点击跳转。表格按匹配数从高到低排列。分子是当前高亮范围内精确匹配的不同物种学名数，分母为本图对应分类群的已定名物种数，排除 `sp.`。全量公共树有 20,375 个末端，扣除 433 个未定种后分母为 19,942。分母为零时显示“—”。未匹配项目材料见 `project_matches.tsv`。该比例只反映项目在本图取样中的覆盖情况，无法代表该分类群全球已知物种的研究比例。
- “全部项目”合并去重，“当前项目”使用当前清单，“指定目”只计算勾选的目。仅显示项目物种、折叠或缩放均不改变分母。分支右栏显示当前目、科或属的比例，顶部概览汇总所选项目范围。R 重绘的子集按该文件实际包含的分类群计算。
- 公共事件库的版本和日期来自 `database/version.json` 的发布标识。每次生成页面时按公共事件表汇总 A/B 级数量，按 `references.tsv` 的 DOI 去重并标明预印本。引用条数是事件与文献之间的记录行数。只统计随包公共数据，独立于本机项目、当前分类群和事件开关。
- 搜索支持已有中文属名、别名、部分物种俗名和历史异名。可试“玉米属”“梨果寄生属”“鲁冰花”和 `Scurrula chinensis`。同名多结果时请核对拉丁学名后点选。检索词不用于项目匹配或事件落枝。无可靠中文对应时，保留拉丁名并将音译明确标为“暂译”。

### 名称来源

`database/taxonomy.tsv` 按 Kew 图中实际名称建索引，覆盖全部 12,239 个属，其中 11,948 个中文属名有资料来源，291 个音译标为“暂译”。另含少量物种检索示例及 1,216 个附加检索词条。中文名称和别名供检索参考，异名处理随不同分类系统而变化，材料认定请另查原始凭证。

- NSII 后的编号指向[国家标本资源共享平台的植物科属种分类系统匹配服务](https://www.nsii.org.cn/2017/namesautocheck_apg.php)的记录。主要依据刘冰的全球被子植物科属名录。常规匹配要求拉丁属名一致、科名一致且中文名唯一。保留“狭义”限定。少数科范围或拼写不同的条目单独核对，来源列附名录科名或对应属名。展示位置始终依据 Kew 原树。
- 科界差异与拼写参考 [檀香目分类](https://www.mobot.org/mobot/research/Apweb/orders/santalalesweb2.htm)、[Keraunea 修订](https://pubmed.ncbi.nlm.nih.gov/37215999/)、[Agdestis](https://powo.science.kew.org/taxon/323287-2)、[Peltanthera](https://powo.science.kew.org/taxon/546871-1)、[Lebrunia](https://powo.science.kew.org/taxon/19358-1)、[Anthenantia](https://npgsweb.ars-grin.gov/gringlobal/taxon/taxonomygenus?id=748)、[Panphalea](https://powo.science.kew.org/taxon/urn%3Alsid%3Aipni.org%3Anames%3A10379-1)、[Lechenaultia](https://npgsweb.ars-grin.gov/gringlobal/taxon/taxonomygenus?id=6595)和 [Kitaibela](https://alienplantsbelgium.myspecies.info/content/kitaibela)。另参照[坛花兰属](https://www.efloras.org/florataxon.aspx?flora_id=3&taxon_id=200100)、[高山罂粟属](https://www.iplant.cn/info/Oreomecon)和[鳞托菊](https://bkso.baidu.com/item/鳞托菊/785843)。
- phonetic 是本版为检索与导航所作的中文音译。暂无可信名称、存在同名异物或归属有疑问时使用，标记随中文名存储。引用、取样和证据核验均使用拉丁名。更新译名前先核对来源及所属科。
- plantlist、Liu 对应 [plantlist_data](https://github.com/helixcn/plantlist_data) 的属名表及刘冰等（2015）《中国被子植物科属概览》。WD 表示参考 [Wikidata](https://www.wikidata.org/wiki/Wikidata:Licensing) 的中文标签或别名，对照属名及上级分类。WD/Zea 另参考[玉蜀黍属](https://zh.wikipedia.org/wiki/玉蜀黍属)。
- iPlant 表示参考[植物智](https://www.iplant.cn/)和《中国植物志》的中文名称或异名，例见[广寄生](https://www.iplant.cn/info/Taxillus%20chinensis?t=focn)、[番茄](https://www.iplant.cn/info/Solanum%20lycopersicum)及[拟南芥](https://www.iplant.cn/info/Arabidopsis%20thaliana)。SCBG 参考[中国科学院华南植物园](https://www.scbg.ac.cn/hx/201404/t20140421_6734605.html)对鲁冰花的介绍。

## 项目高亮

每次组合执行用上面的 --project 命令，按项目清单的绝对路径记录匹配学名。同路径更新会替换该清单的旧匹配，跨项目同名仅计一次。使用稳定的项目清单路径，避免把临时样例或测试数据加入累计记录。匹配设置保存在本机 Kew 4.0 索引里。

- 常用总树默认显示「全部项目物种」，每次登记项目后刷新已打开的页面。项目专属 HTML 是生成时的快照，默认显示「当前项目物种」。总树中的当前项目是最近一次登记的项目。
- 「指定目物种」可多选，以累计匹配物种在 Kew 里的目归属筛选。匹配数为零的目没有可高亮的末端。左侧目、科、属导航控制可见范围，「只看项目物种」裁剪至当前高亮集合。
- 交付时分别列出当前和累计的唯一匹配数。高亮只表示学名匹配，不推断加倍事件或改变全树拓扑。

## 多倍化事件

读取[全局事件库](events.md)。首次使用由 kew_browser.py 从 database 离线初始化全量图，无需同步源表。组合流程的最终 --project 同时存入项目事件。「全部项目物种」叠加公共、本机全局及各项目事件。「当前项目物种」保留公共背景及当前项目事件。项目目录的 event_mapping.tsv 仅列本项目，visible_events.tsv 同时列出公共背景，按 status 区分已定位和未定位。「指定目物种」的树上标记仅保留完整落在所选目内的事件。查看所选目的分支时，额外提供覆盖该分支的跨目公共祖先事件作为背景，仍服从四类开关，不计作本地新增记录。全局库更新刷新已登记的交互总树及 event_mapping.tsv。旧项目快照保持原样。

- 预制 PDF/SVG 展示公共版本的事件编号。重新运行 kew.R 可加入本机审查结果。先在全量物种树核对后代，再核对目标树是否完整覆盖、单系且有独立入枝。rank_events.tsv 列出各层级的结果。partial_group 表示仅覆盖部分目或科，outside_or_clipped 表示超出选区，root_or_extra_tips 表示无入枝或有额外后代。分层图编号只对应本图图例，跨图按事件 ID 比对。Kew 提供分支位置，不能用高亮、Ks 峰或现存倍性替代核文献证据。
- 用同一路径的 species.tsv 再运行上方 --project 命令，输出到新目录。程序同时读取其同目录的 events.tsv、event_audit.tsv 和 evidence.tsv。项目审查、范围或证据有变动时，先重跑项目审查再更新。先前只有清单的项目可先做高亮，审查完成后再生成最终快照。交付最终 HTML、project_matches.tsv 和 event_mapping.tsv，报告已定位数和未落枝原因。
- 只处理通过审查、文献与图号可核查、事件倍数或历史类型明确的事件。先核实文献能否支持在 Kew 中的实际谱系范围。候选或仅有代表种、无法判断是否仅属该末端的事件，在事件名明确写 candidate 或待核。不得用缺省的单个后代 ID 推断事件只属于该物种。
- 在完整 Kew 树上，单种事件标在末端枝，共享事件标在共同祖先的入枝。所有后代须准确匹配且该分支不含额外末端。缺种、非单系、超出证据范围、项目根外或同枝有不同事件的情况均保留在表中。不能将未匹配的共享事件降为单种事件。只有另行复核了完整谱系依据，才可用其完整范围定位，禁止按分类名称自动扩展项目证据。
- 交互树和网页导出图按项目树的形状和配色使用实心标记。WGD ×2 用青绿色方形，WGT ×3 用紫色六边形，WGDE ×5 用橙红色圆形。其他多倍化保留单一开关，古八倍化用紫色三角形，其余已知倍数用深色框内的白色数字表示。原有静态三图和项目图保留各自的图例。WGDE 需有 ×5 证据。按全部项目、当前项目或指定目切换，分支图剪枝时隐藏被折叠节点的标记。搜索事件名或编号可定位，悬停或点击查看证据。候选、Ks 和文献不另设开关。

## 聊天播报与执行

实际进入每个阶段前先在聊天中播报「Kew 第 N/3 阶段｜阶段名称」和当前工作。耗时较长时报告实际进度，续跑或回退时说明原因和起点。

1. **范围与核基因来源**。确定全量、单目或多目。仅指定 Kew 时默认全量。将中文目名核对为拉丁名。确认使用官方 4.0 Angiosperms353 核基因树。仅对照样本身份时可参考条形码。排除叶绿体、线粒体和无法分离核信号的混合树。分类与配色不能调整分支。核对依赖及输出路径。
2. **提取与绘图**。在技能根目录运行下方命令。首次使用下载六份 Kew 官方文件至 R 用户缓存，复用前校验 SHA-256。检查脚本输出的取样数及三个层级的末端数。若退出非零，排查数据、网络或依赖后重试。校验失败时保留错误信息，禁止自动切换数据源。每次指定新的结果目录。
3. **验图与交付**。运行下方验图命令，渲染并查看各 PDF，核对分支、标签、边界、匹配标记、样本数量和图例。核对 review.md、samples.tsv、sources.tsv。报告三层末端数、去重、未定种、例外与来源。单目时说明目级图的上下文。只交付核验通过的图。仅在用户明确指定某一层级时按该层级验收。

## 用法

R 需要 ape、digest、svglite、jsonlite 和 Cairo，Python 需要 PyMuPDF。Windows 使用 UTF-8，找不到 Rscript 时检查用户的 AppData/Local/Programs/R/R-*/bin。输出路径可以是绝对路径。

    Rscript --vanilla scripts/kew.R 结果目录
    Rscript --vanilla scripts/kew.R 单目目录 Cornales
    Rscript --vanilla scripts/kew.R 多目目录 Fabales,Alismatales,Piperales
    Rscript --vanilla scripts/kew.R 只看物种 all species
    Rscript --vanilla scripts/kew.R 标记项目物种 all all 项目目录/species.tsv
    python -X utf8 scripts/check_kew.py 结果目录

参数依次为新目录、目名列表（逗号分隔或 all）、层级（all、order、family、species）、可选的项目表。验图脚本第二个参数为层级，默认 all。全量无需项目数据。单目时在 64 目总览高亮目标，科和物种取该目；多目时三个层级均取指定范围。若只有一个末端，说明该层次没有可比较的内部分支。大于 600 个末端的静态图标注主要区段，HTML 可搜索全部物种级末端。

## 证据范围

- 使用 [Kew 4.0 发行目录](https://sftp.kew.org/pub/treeoflife/releases/4.0/) 的三个官方树文件各自剪枝。原始树由 Kew 基于 Angiosperms353 核基因推断，物种树使用 weighted ASTRAL。基因清单包含 353 个参与建树的位点，单个样本可有缺失。见 [Kew 方法](https://treeoflife.kew.org/methods) 和 [发布说明](https://sftp.kew.org/pub/treeoflife/releases/4.0/kew_tree_of_life_release_notes_4.0.txt)。
- 以完整名称和序列号匹配样本，同种优先保留种级命名的原始末端，再按原标签字节顺序选代表。保留属级未定种 sp. 标记，单列数量。Apodanthaceae 在两份原树中归目不同，筛选与配色依物种树，科级拓扑沿用科树。例外见 review.md。
- 可选项目表按 id 和 scientific_name 读取。仅高亮学名准确匹配的物种，核查 project_matches.tsv，材料身份、异名、品系和杂交关系需单独举证。未收录者保留在原项目树中。
- 结果为官方核基因拓扑的剪枝展示。枝长用于排版，省略剪枝后的支持度。禁止将其当作分化时间、项目逐种文献验收或 WGD/WGT 落枝证据。引用 Royal Botanic Gardens, Kew，Tree of Life Explorer 4.0，CC BY 4.0，注明筛选和去重方法。
