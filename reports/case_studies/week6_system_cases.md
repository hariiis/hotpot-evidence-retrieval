# Week 6 系统案例分析

本报告复用 Week 5 的 5 个 positive cases 和 5 个 negative cases，并新增 1 个 filtering 成功案例 `q_000055`。所有案例统一按照 Week 6 的实验设置重新比较 BM25 baseline、main expansion 和 filtered expansion，避免混用 Week 5 中不同 `hop` 或 `top_n` 设置下的结果。


## 范围与对比定义

### 系统设置

| System    | Retrieval query                         | Expansion setting                                 | Filtering |
|---        |---                                      |---                                                |---        |
| Baseline  | Original query                          | `hop=0, top_n=0`                                  | Off       |
| Main      | Original query + graph concepts         | `hop=1, top_n=5`, `edge_weight_log_passage_count` | Off       |
| Filtered  | Original query + allowed graph concepts | `hop=1, top_n=5`, `edge_weight_log_passage_count` | On        |

Filtered expansion 按 graph node 的 `passage_count` 从高到低排序，将最高频的 top 1% concepts 加入 blocklist。这些 concepts 不会被选为 expanded concepts，但 original query 和 concept graph 不会被删除或修改。

### 普遍性判定

“普遍/常见”表示该变化方向与 query-level aggregate distribution 一致，或在相应 query type 中频繁出现；“特殊”表示该案例属于较少见的受益方向，或依赖一组异常精确的 expanded concepts。该标签只用于描述观察到的模式，不表示统计显著性。comparison 只有 21 条 query，因此相关概括需要比 bridge 更谨慎。

## 具体案例分类

| 编号 | 类别                                  | Cases                                                       |

| 1    | bridge query 中有效                   | `q_000033`, `q_000021`, `q_000070`                          |
| 2    | bridge query 中无效                   | `q_000057`, `q_000051`, `q_000068`, `q_000078`              |
| 3    | comparison query 中有效               | `q_000060`, `q_000049`                                      |
| 4    | comparison query 中无效               | `q_000034`                                                  |
| 5    | filtering 成功修复 query drift        | `q_000055`                                                  |
| 6    | filtering 仍然失败                    | `q_000034`, `q_000057`, `q_000051`, `q_000068`, `q_000078`  |

第 6 类与第 2、4 类存在重叠：同一条 query 可以同时属于某种 query type 的无效 expansion case，并且属于 filtering 未能修复的 case。下文每个案例只展开一次，并在标题中标注全部所属类别。

## 案例详情

### 案例 1：`q_000033` - bridge query 中有效

**问题：** Which French ace pilot and adventurer fly L'Oiseau Blanc?

| System             | Recall@10 | MRR@10 | nDCG@10 |
|---                 |---:       |---:    |---:     |
| Baseline           | 0.500     | 0.333  | 0.307   |
| Main expansion     | 1.000     | 1.000  | 0.807   |
| Filtered expansion | 1.000     | 1.000  | 0.807   |

| Gold passage           | Rank: baseline -> main -> filtered  |
|---                     |---                                  |
| `Charles Nungesser::0` | `3 -> 1 -> 1`                       |
| `L'Oiseau Blanc::1`    | `26 -> 8 -> 8`                      |

Main expansion 加入 `15 march`、`15 march 1892`、`charles eug ne`、`charles eug ne jules marie nungesser` 和 `jules marie nungesser`。这些具体的人名与日期线索和 Nungesser evidence 直接重合，使第一个 gold passage 升至 rank 1，并将第二个 evidence hop 从 rank 26 拉入 top-10。

Filtering 没有删除任何 selected concept，因此 filtered expansion 与 main expansion 完全相同。

**判断：** 这是一个**特殊的正例**。bridge 中只有 22/79 条 query 的 nDCG@10 改善，而 37/79 条下降；本例的大幅收益依赖一组非常具体的人名和日期 concepts。


### 案例 2：`q_000060` - comparison query 中有效

**问题：** Are both Cypress and Ajuga genera?

| System             | Recall@10 | MRR@10 | nDCG@10 |
|---                 |---:       |---:    |---:     |
| Baseline           | 0.000     | 0.000  | 0.000   |
| Main expansion     | 1.000     | 0.167  | 0.412   |
| Filtered expansion | 1.000     | 0.167  | 0.412   |

| Gold passage | Rank: baseline -> main -> filtered |
|---           |---                                  |
| `Cypress::0` | `20 -> 6 -> 6`                      |
| `Ajuga::0`   | `25 -> 8 -> 8`                      |

Expansion 加入 `genera`、`cupressus`、`family cupressaceae`、`lamiaceae` 和 `cupressaceae`。这组 concepts 同时包含 Cypress 和 Ajuga 的 taxonomy evidence，因此两个 gold passages 都从 top-10 外进入 top-10，没有出现只扩展其中一个 comparison entity 的失衡。

Filtering 没有改变 selected concepts，也没有改变检索结果。

**判断：** 这是一个**特殊的 comparison 正例**。21 条 comparison queries 中只有 3 条在 main expansion 下改善 nDCG@10。


### 案例 3：`q_000021` - bridge query 中有效

**问题：** Which other Mexican Formula One race car driver has held the podium besides the Force India driver born in 1990?

| System             | Recall@10 | MRR@10 | nDCG@10 |
|---                 |---:       |---:    |---:     |
| Baseline           | 0.667     | 0.333  | 0.437   |
| Main expansion     | 0.667     | 1.000  | 0.765   |
| Filtered expansion | 0.667     | 1.000  | 0.765   |

| Gold passage                         | Rank: baseline -> main -> filtered |
|---                                   |---                                  |
| `Sergio Pérez::0`                    | `3 -> 1 -> 1`                       |
| `Formula One drivers from Mexico::2` | `4 -> 2 -> 2`                       |
| `Formula One drivers from Mexico::1` | `19 -> 21 -> 21`                    |

Expansion 加入 `sergio p rez`、`26 january 1990`、`checo p rez`、`mexican racing driver` 和 `sahara force india f1 team`，显著加强了 Sergio Perez 相关 evidence。前两个 gold passages 分别升至 rank 1 和 rank 2，但第三个 gold passage 从 rank 19 降至 rank 21。

因此，本例的收益主要是已有 top-10 evidence 的排序改善，而不是召回更多 gold passages。Filtering 没有改变 selected concepts。

**判断：** 这是一个**特殊但不完整的正例**。MRR@10 和 nDCG@10 明显改善，但 Recall@10 不变，而且仍有一个 evidence hop 受到伤害。


### 案例 4：`q_000070` - bridge query 中有效

**问题：** The 2017-18 Wigan Athletic F.C. season will be a year in which the team competes in the league cup known as what for sponsorship reasons?

| System             | Recall@10 | MRR@10 | nDCG@10 |
|---                 |---:       |---:    |---:     |
| Baseline           | 0.500     | 0.167  | 0.218   |
| Main expansion     | 0.500     | 1.000  | 0.613   |
| Filtered expansion | 0.500     | 1.000  | 0.613   |

| Gold passage                            | Rank: baseline -> main -> filtered |
|---                                      |---                                  |
| `EFL Cup::0`                            | `6 -> 1 -> 1`                       |
| `2017–18 Wigan Athletic F.C. season::1` | `13 -> 25 -> 22`                    |

Main expansion 中的 `annual knockout football competition` 能直接加强 `EFL Cup::0`，但同时引入了无关的 `hornets`。Filtering 删除 `hornets` 后，候选列表补入与答案直接相关的 `carabao cup`。

Filtered expansion 的语义更干净，并将 season passage 从 rank 25 提升到 rank 22，但两个系统的 top-10 metrics 完全相同，因为该 passage 仍在 top-10 外。

**判断：** Filtering 确实删除了一个错误 concept，但语义清理没有转化为 cutoff-level metric gain。这是一个**特殊的局部正例**，不能据此认为 filtering 普遍有效。


### 案例 5：`q_000049` - comparison query 中有效

**问题：** Are Ferocactus and Silene both types of plant?

| System             | Recall@10 | MRR@10 | nDCG@10 |
|---                 |---:       |---:    |---:     |
| Baseline           | 0.000     | 0.000  | 0.000   |
| Main expansion     | 0.500     | 0.333  | 0.307   |
| Filtered expansion | 0.500     | 0.333  | 0.307   |

| Gold passage    | Rank: baseline -> main -> filtered |
|---              |---                                  |
| `Silene::0`     | `19 -> 3 -> 3`                      |
| `Ferocactus::0` | `13 -> 17 -> 17`                    |

Selected concepts 为 `flowering plant`、`species`、`caryophyllaceae`、`pink family` 和 `genus silene`，几乎全部围绕 Silene。它们将 `Silene::0` 从 rank 19 提升到 rank 3，却把 `Ferocactus::0` 从 rank 13 降到 rank 17。

这些 concepts 都不在 high-frequency blocklist 中，因此 filtering 没有改变结果。

**判断：** 这是一个**特殊且不完整的 comparison 正例**。Query-level metric 虽然改善，但 expansion 明显偏向一个 comparison entity，仍保留了 comparison query 容易失衡的问题。


### 案例 6：`q_000034` - comparison query 中无效；filtering 仍然失败

**问题：** Are Freakonomics and In the Realm of the Hackers both American documentaries?

| System             | Recall@10 | MRR@10 | nDCG@10 |
|---                 |---:       |---:    |---:     |
| Baseline           | 1.000     | 0.500  | 0.693   |
| Main expansion     | 0.000     | 0.000  | 0.000   |
| Filtered expansion | 0.000     | 0.000  | 0.000   |

| Gold passage                     | Rank: baseline -> main -> filtered |
|---                               |---                                  |
| `In the Realm of the Hackers::0` | `2 -> 26 -> 26`                     |
| `Freakonomics (film)::0`         | `3 -> 34 -> 34`                     |

Expansion 从 `american` 等 source nodes 扩出 `american animated television series`、`actor`、`nicolas cage`、`american comedy television series` 和 `american lawyer`，把 documentary comparison 带向错误的 entertainment topic cluster。两个原本位于 top-3 的 gold passages 都跌出 top-10。

这些错误 concepts 不属于 top 1% 高频 nodes，因此 filtering 没有删除它们，filtered expansion 与 main expansion 完全相同。

**判断：** 这是一个**常见的 comparison 失败模式**。15/21 条 comparison queries 的 nDCG@10 在 main expansion 下下降，说明 frequency filtering 无法处理低频但语义错误的 topic cluster。


### 案例 7：`q_000057` - bridge query 中无效；filtering 仍然失败

**问题：** D1NZ is a series based on what oversteering technique?

| System             | Recall@10 | MRR@10 | nDCG@10 |
|---                 |---:       |---:    |---:     |
| Baseline           | 0.500     | 1.000  | 0.613   |
| Main expansion     | 0.000     | 0.000  | 0.000   |
| Filtered expansion | 0.000     | 0.000  | 0.000   |

| Gold passage               | Rank: baseline -> main -> filtered |
|---                         |---                                  |
| `D1NZ::0`                  | `1 -> 14 -> 14`                     |
| `Drifting (motorsport)::0` | `42 -> 73 -> 73`                    |

关键短语 `oversteering technique` 没有匹配到 graph node，expansion 只能从泛化的 `series` 出发，随后进入 `dc entertainment`、`warner bros`、`david slack` 和 Teen Titans concepts 组成的错误 topic cluster。`D1NZ::0` 从 rank 1 降至 rank 14，另一个 gold passage 也进一步下降。

这些错误 concepts 均未进入 high-frequency blocklist，因此 filtering 完全无效。

**判断：** 这是一个**常见但程度较严重的 bridge 失败**。bridge 中有 37/79 条 query 的 nDCG@10 下降，说明该失败不是孤立异常。


### 案例 8：`q_000051` - bridge query 中无效；filtering 仍然失败

**问题：** Which year and which conference was the 14th season for this conference as part of the NCAA Division that the Colorado Buffaloes played in with a record of 2-6 in conference play?

| System             | Recall@10 | MRR@10 | nDCG@10 |
|---                 |---:       |---:    |---:     |
| Baseline           | 1.000     | 1.000  | 1.000   |
| Main expansion     | 1.000     | 0.250  | 0.479   |
| Filtered expansion | 0.333     | 0.111  | 0.141   |

| Gold passage                                | Rank: baseline -> main -> filtered |
|---                                          |---                                  |
| `2009 Colorado Buffaloes football team::0`  | `3 -> 4 -> 9`                       |
| `2009 Colorado Buffaloes football team::2`  | `1 -> 10 -> 12`                     |
| `2009 Big 12 Conference football season::0` | `2 -> 9 -> 11`                      |

Main expansion 选择 `university colorado`、`men`、`university`、`fbs` 和 `men's basketball team`，使检索重点从 2009 Big 12 football season 偏向通用 university 和 basketball 内容。

Filtering 删除了 `men` 和 `university`，说明它确实识别并阻止了高频泛词；但后续补入的 `2016 17` 和 `boulder` 仍然偏离目标年份与赛事。最终三个 gold passages 的名次全部下降，其中两个跌出 top-10。

**判断：** Filtering 删除了造成 drift 的泛词，但没有修复 query，反而进一步伤害所有 gold ranks。Main expansion 的退化属于常见方向；如此严重的 filtering-induced tail failure 是**特殊但重要的反例**。

**Week 5 配置说明：** Week 5 对该 query 使用 `hop=1, top_n=10`。本报告中的名次已按照 Week 6 统一的 `hop=1, top_n=5` 设置重算，不能直接沿用 Week 5 的 expansion ranks。


### 案例 9：`q_000068` - bridge query 中无效；filtering 部分缓解但仍然失败

**问题：** What is the name of the singer who's song was released as the lead single from the album "Confessions", and that had popular song stuck behind for eight consecutive weeks?

| System             | Recall@10 | MRR@10 | nDCG@10 |
|---                 |---:       |---:    |---:     |
| Baseline           | 1.000     | 1.000  | 1.000   |
| Main expansion     | 1.000     | 0.167  | 0.403   |
| Filtered expansion | 1.000     | 0.250  | 0.501   |

| Gold passage             | Rank: baseline -> main -> filtered |
|---                       |---                                  |
| `Yeah! (Usher song)::4`  | `1 -> 6 -> 4`                       |
| `I Don't Wanna Know::1`  | `2 -> 9 -> 5`                       |

Baseline 已经把两个 gold passages 排在 rank 1 和 rank 2。Main expansion 加入 `billboard hot 100`、`ellie goulding`、`pooh`、`american` 和 `winnie`，使 query 从 Usher/"Confessions" 相关证据漂移到更泛的 pop-song chart 和 Ellie Goulding 主题。Recall@10 没有下降，但两个 gold passages 跌到 rank 6 和 rank 9，因此 MRR@10 和 nDCG@10 明显下降。

Filtering 删除了 `pooh` 和 `american`，补入 `usher` 和 `charts`，因此两个 gold passages 回升到 rank 4 和 rank 5。但保留下来的 `billboard hot 100`、`ellie goulding`、`winnie`，加上新增的 `charts`，仍然增加了 pop/chart/song 方向的 lexical mass，使 BM25 继续优先匹配其他流行歌曲页面，无法恢复 baseline 的前两名排序。

**判断：** 这是一个**常见的 bridge 退化模式**：当 baseline 已经很强时，额外 expanded concepts 容易扰乱 top ranks。Filtering 删除了部分错误词，但 replacement concepts 仍然没有准确指向 Usher/"Confessions" 这条 evidence chain，因此仍归为 filtering 未能完全修复的失败例。

**Week 5 配置说明：** 重跑后的 Week 5 `hop=2, hop_decay=0.5, top_n=10` 中，该 query 也是明确负例：expanded concepts 包括 `ellie goulding`、`pooh`、`winnie`、`delirium` 和 `english singer`，使 `Yeah! (Usher song)::4` 从 rank 1 降到 rank 15，`I Don't Wanna Know::1` 从 rank 2 降到 rank 10。


### 案例 10：`q_000078` - bridge query 中无效；filtering 仍然失败

**问题：** Alvaro Mexia had a diplomatic mission with which tribe of indigenous people?

| System             | Recall@10 | MRR@10 | nDCG@10 |
|---                 |---:       |---:    |---:     |
| Baseline           | 0.667     | 1.000  | 0.765   |
| Main expansion     | 0.333     | 1.000  | 0.469   |
| Filtered expansion | 0.333     | 1.000  | 0.469   |

| Gold passage                       | Rank: baseline -> main -> filtered |
|---                                 |---                                  |
| `Alvaro Mexia::0`                  | `1 -> 1 -> 1`                       |
| `Alvaro Mexia::1`                  | `2 -> 11 -> 11`                     |
| `Indigenous peoples of Florida::2` | `2538 -> 46 -> 46`                  |

1-hop expansion 加入 `embassy`、`receiving state`、`nairobi`、`republic` 和 `17th century spanish explorer`，产生了明显的混合结果。`Indigenous peoples of Florida::2` 从 rank 2538 大幅提升到 rank 46，但仍未进入 top-10；与此同时，原本位于 rank 2 的 `Alvaro Mexia::1` 降到 rank 11。

这些 concepts 均未被 blocklist 覆盖，因此 filtering 无法删除 diplomatic/embassy drift。

**判断：** Evidence hops 朝不同方向变化是 expansion 不稳定的重要表现；但 `2538 -> 46` 仍未形成 top-10 gain 的具体幅度属于**特殊情况**。

**Week 5 配置说明：** 重跑后的 Week 5 `hop=2, hop_decay=0.5, top_n=10` 仍然失败，但失败方向从旧结果中的 Embassy/Nairobi/State Department cluster 变为 embassy/republic/honours drift：expanded concepts 包括 `embassy`、`receiving state`、`people's republic`、`people's republic china`、`nairobi` 和 `queen elizabeth ii`，三个 gold passages 均跌出 top-10。本报告中的 main/filtering ranks 仍使用 Week 6 的 1-hop 设置。


### 案例 11：`q_000055` - filtering 成功修复 query drift

**问题：** Ellie Goulding worked with what other writers on her third studio album, Delirium?

| System             | Recall@10 | MRR@10 | nDCG@10 |
|---                 |---:       |---:    |---:     |
| Baseline           | 0.500     | 1.000  | 0.541   |
| Main expansion     | 0.500     | 0.500  | 0.414   |
| Filtered expansion | 0.500     | 1.000  | 0.559   |

| Gold passage                          | Rank: baseline -> main -> filtered |
|---                                    |---                                  |
| `Delirium (Ellie Goulding album)::0`  | `5 -> 4 -> 1`                       |
| `Delirium (Ellie Goulding album)::3`  | `151 -> 231 -> 261`                 |
| `On My Mind (Ellie Goulding song)::0` | `1 -> 2 -> 4`                       |
| `On My Mind (Ellie Goulding song)::2` | `101 -> 159 -> 181`                 |

Main expansion 选择 `english singer`、`2015`、`english`、`songwriter ellie goulding` 和 `song`。Filtering 删除 `2015`、`english` 和 `song` 后，补入 `6 november`、`6 november 2015` 和 `british singer songwriter ellie goulding`。新的 concept set 与 album evidence 更具体地对应，使 `Delirium (Ellie Goulding album)::0` 从 rank 4 升至 rank 1。

MRR@10 从 0.500 恢复到 1.000，nDCG@10 也超过 main expansion 和 baseline。不过，filtering 并不是 semantic correctness classifier：`2015` 在事实层面与 album 有关，只是因为 corpus frequency 较高而被删除。本例的改善来自减少泛化 lexical mass，并让更具体的候选进入 top five。

**判断：** 这是最清晰的 **filtering success**，但属于**特殊情况**。26 条 selected concepts 发生变化的 queries 中，只有 6 条 nDCG@10 改善，而且这 6 条全部是 bridge queries。Recall@10 仍然不变，因此修复主要体现在高排名 evidence 的重新排序，而不是增加 top-10 evidence coverage。



## Query type 案例总结

### Bridge query：何时有效，何时无效

Bridge query 在 expansion 补充具体的 entity、日期、别名或 answer attributes 时更容易受益。`q_000033` 和 `q_000021` 通过人名、日期与别名改善关键 evidence 的排序；`q_000070` 则利用 `annual knockout football competition` 将 answer-bearing passage 提升到 rank 1。

Bridge query 中的 graph expansion 失败包含两种机制：一是 graph coverage 不足，导致 expansion 无法从关键 bridge concept 出发，如 `q_000057` 未匹配 `oversteering technique`，只能从 `series` 扩到 Teen Titans cluster；二是 expansion 从 matched nodes 产生错误方向，如 `q_000051`、`q_000068` 和 `q_000078` 分别偏向错误年份、basketball、错误 singer/album cluster 和 embassy-related concepts，并造成 evidence-hop 排名失衡或 top-rank 退化。

在全部 79 条 bridge queries 中，main expansion 的 nDCG@10 有 22 条改善、20 条不变、37 条下降。因此，具体而准确的 concepts 可以产生明显收益，但 bridge query 整体仍更常出现负向变化。

### Comparison query：何时有效，何时无效

Comparison query 是否有效，主要取决于 expansion 能否同时覆盖两个 comparison entities。`q_000060` 同时获得 Cypress 和 Ajuga 的 taxonomy concepts，因此两个 gold passages 都进入 top-10；`q_000049` 的 concepts 几乎只围绕 Silene，虽然 query-level metric 改善，但 Ferocactus evidence 继续下降，属于不完整的正例。

当 expansion 偏向一个 entity 或从泛词进入错误 topic cluster 时，comparison query 容易退化。`q_000034` 从 `american` 扩展到 entertainment concepts，使两个原本位于 top-3 的 gold passages 都跌出 top-10。

在 21 条 comparison queries 中，main expansion 的 nDCG@10 只有 3 条改善、3 条不变、15 条下降。Comparison 的 negative rate 高于 bridge，但由于样本量较小，该结果应视为描述性观察。


## Filtering 案例总结

### Filtering 成功修复 query drift

`q_000055` 是最清晰的修复案例。这种成功并不常见。

26 条 selected concepts 发生变化的 queries 中，只有 6 条 nDCG@10 改善，而且全部属于 bridge queries。`q_000070` 也显示 filtering 可以删除错误 concept 并补入 `carabao cup`，但其 top-10 metrics 没有变化，说明语义清理不一定会转化为 cutoff-level gain。

### Filtering 仍然失败

Filtering 失败有三种原因。第一种是错误 concepts 不在 high-frequency blocklist 中，因此最终 expanded query 完全不变，例如 `q_000034`、`q_000057` 和 `q_000078`。第二种是 filtering 成功删除泛词，但后续补入的 concepts 仍然错误，例如 `q_000051` 删除 `men` 和 `university` 后补入 `2016 17` 和 `boulder`，导致两个 gold passages 进一步跌出 top-10。第三种是 replacement concepts 能降低部分明显噪声，但没有把 expansion 重新对齐到目标 evidence chain；当 baseline 本身已经很强时，即使 filtering 后的 query 看起来更合理，额外 lexical mass 仍可能扰乱 top ranks，例如 `q_000068`。

在 26 条 selected concepts 发生变化的 queries 中，6 条 nDCG@10 改善、14 条不变、6 条下降。因此，top 1% `passage_count` filtering 能控制高频 concept noise，但无法判断 semantic relevance，也不能保证 replacement concepts 更适合当前 query。

### Filtering 结论

Top 1% `passage_count` filtering 能按设计阻止 172 个高频 concepts 进入 expanded query，但不能稳定改善检索。Filtering 改变了 26 条 queries 的 selected concepts，其中 6 条 nDCG@10 改善、14 条不变、6 条下降。它可以修复 `q_000055` 这样的高频 lexical drift，也可能像 `q_000051` 一样在删除泛词后引入新的错误候选。

因此，当前 filtering 更适合作为诊断性 noise-control ablation，而不能视为优于 main expansion 或 BM25 baseline 的系统改进。案例分析支持的核心判断是：expanded concept 的 semantic relevance 和 entity balance 比单纯的 corpus frequency 更重要。



## 数据与复现

| Evidence type             | Path |
|---                        |---   |
| Week 5 positive cases     | `reports/case_studies/week5_positive_cases.md` |
| Week 5 negative cases     | `reports/case_studies/week5_negative_cases.md` |
| Query text and query type | `data/processed/hotpotqa/queries.jsonl` |
| Gold passages             | `data/processed/hotpotqa/qrels.jsonl` |
| Passage corpus            | `data/processed/hotpotqa/passages.jsonl` |
| Week 6 metrics and traces | `reports/results/week6_ablation/` |
| Filtering blocklist       | `reports/results/week6_ablation/filtered_expansion_concept_blocklist.csv` |
| Query-level distributions | `reports/results/week6_query_level_stability/` |
| Query-type aggregates     | `reports/results/week6_query_type_breakdown/` |
| Parameter sensitivity     | `reports/case_studies/week6_parameter_sensitivity_cases.md` |

Full-corpus ranks 使用 `src/retrieval/bm25.py` 重新计算，参数为 `k1=1.5`、`b=0.75`，并使用 `passage_id` 进行 deterministic tie-breaking。Baseline 使用 original query；main expansion 和 filtered expansion 使用各自保存的 expanded query。
