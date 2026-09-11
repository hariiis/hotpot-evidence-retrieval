# Week 6 系统案例分析

本报告使用 corrected best-path scoring 后的 Week 6 结果，统一比较 BM25 baseline、main expansion 和 filtered expansion。Week 6 main expansion 已统一为 `hop=1, top_n=3, edge_weight`；filtered expansion 也在这个 main expansion 基础上运行。

## 范围与对比定义

| System | Retrieval query | Expansion setting | Filtering |
|---|---|---|---|
| Baseline | Original query | `hop=0, top_n=0` | Off |
| Main | Original query + graph concepts | `hop=1, top_n=3`, `edge_weight` | Off |
| Filtered | Original query + allowed graph concepts | `hop=1, top_n=3`, `edge_weight` | On |

Filtered expansion 按 graph node 的 `passage_count` 从高到低排序，将最高频的 top 1% concepts 加入 blocklist。原始 query 和 concept graph 不会被删除或修改。

本轮 query expansion 使用 best-path scoring：同一个 candidate concept 被多条路径命中时只保留最佳路径，不再累加。

## Aggregate Results

| System | Recall@10 | MRR@10 | nDCG@10 | Delta Recall@10 | Delta MRR@10 | Delta nDCG@10 |
|---|---:|---:|---:|---:|---:|---:|
| Baseline | 0.632333 | 0.755694 | 0.585073 | 0.000000 | 0.000000 | 0.000000 |
| Main expansion | 0.601500 | 0.626385 | 0.502265 | -0.030833 | -0.129309 | -0.082808 |
| Filtered expansion | 0.609000 | 0.596385 | 0.497250 | -0.023333 | -0.159309 | -0.087823 |

Main expansion 比旧 Week 6 setting 更强，但仍低于 BM25 baseline。Filtering 相对 main expansion 提高 Recall@10，却降低 MRR@10 和 nDCG@10。Query-level delta 显示 main expansion 的 `nDCG@10` 为 12 positive / 40 zero / 48 negative；filtered expansion 为 14 positive / 38 zero / 48 negative。

## 具体案例

### Case 1: `q_000033` - bridge 排序正例；filtering 伤害

**Question:** Which French ace pilot and adventurer fly L'Oiseau Blanc?

| System | Recall@10 | MRR@10 | nDCG@10 |
|---|---:|---:|---:|
| Baseline | 0.500 | 0.333 | 0.307 |
| Main expansion | 0.500 | 1.000 | 0.613 |
| Filtered expansion | 0.500 | 0.500 | 0.387 |

| Gold passage | Rank: baseline -> main -> filtered |
|---|---|
| `Charles Nungesser::0` | `3 -> 1 -> 2` |
| `L'Oiseau Blanc::1` | `26 -> 50 -> 68` |

Main expansion 加入 `english`、`8 1927` 和 `chief`，把 `Charles Nungesser::0` 推到 rank 1。Filtering 删除 `english` 后补入 `june 24`，使首个 gold passage 从 rank 1 回落到 rank 2，且第二个 evidence hop 更远。

**判断：** Main expansion 的收益是局部排序收益，因为 `8 1927` 等词把检索分数集中到 Nungesser 的飞行员经历和 1927 年飞行事件上。Filtering 删除 `english` 后，替代词 `june 24` 与目标人物和飞机关系较弱，所以既没有保住 rank 1，也没有改善第二个 evidence hop。

### Case 2: `q_000026` - bridge 召回正例

**Question:** Who was the writer of These Boots Are Made for Walkin' and who died in 2007?

| System | Recall@10 | MRR@10 | nDCG@10 |
|---|---:|---:|---:|
| Baseline | 0.500 | 0.500 | 0.387 |
| Main expansion | 1.000 | 0.500 | 0.571 |
| Filtered expansion | 1.000 | 0.333 | 0.491 |

| Gold passage | Rank: baseline -> main -> filtered |
|---|---|
| `These Boots Are Made for Walkin'::0` | `2 -> 2 -> 3` |
| `Lee Hazlewood::0` | `106 -> 9 -> 9` |

Main expansion 加入 `nancy sinatra`、`producer` 和 `song`，把 writer-side evidence `Lee Hazlewood::0` 拉入 top-10。Filtering 将 `song` 替换为 `1966`，recall 保持，但排序略差。

**判断：** 这是 graph expansion 补足缺失 bridge hop 的清楚正例：`producer` 和 `song` 同时连接歌曲页面与创作者信息，因此 Lee Hazlewood 从 rank 106 进入 top-10。Filtering 把仍有帮助的 `song` 换成日期 `1966`，没有增加新的语义连接，所以 recall 不变而首个 gold passage 排名变差。

### Case 3: `q_000060` - comparison 局部正例

**Question:** Are both Cypress and Ajuga genera?

| System | Recall@10 | MRR@10 | nDCG@10 |
|---|---:|---:|---:|
| Baseline | 0.000 | 0.000 | 0.000 |
| Main expansion | 0.500 | 0.200 | 0.237 |
| Filtered expansion | 0.500 | 0.200 | 0.237 |

| Gold passage | Rank: baseline -> main -> filtered |
|---|---|
| `Cypress::0` | `20 -> 5 -> 5` |
| `Ajuga::0` | `25 -> 13 -> 13` |

Main expansion 加入 `cupressaceae`、`cupressus` 和 `family cupressaceae`，使 Cypress evidence 进入 top-5。Filtering 没有改变 selected concepts。

**判断：** 这是 comparison 的局部正例，因为 `cupressaceae`、`cupressus` 等 taxonomy concepts 与 Cypress 的页面和证据表述高度重合。top-3 raw edge-weight 的候选预算集中在 Cypress 一侧，且没有覆盖 Ajuga 所需的 genus/taxonomy signal，所以只能改善一个 entity。

### Case 4: `q_000049` - comparison 局部正例

**Question:** Are Ferocactus and Silene both types of plant?

| System | Recall@10 | MRR@10 | nDCG@10 |
|---|---:|---:|---:|
| Baseline | 0.000 | 0.000 | 0.000 |
| Main expansion | 0.500 | 0.167 | 0.218 |
| Filtered expansion | 0.500 | 0.167 | 0.218 |

| Gold passage | Rank: baseline -> main -> filtered |
|---|---|
| `Silene::0` | `19 -> 6 -> 6` |
| `Ferocactus::0` | `13 -> 20 -> 20` |

Expansion 加入 `flowering plant`、`species` 和 `caryophyllaceae`，帮助 `Silene::0` 进入 top-10，但没有帮助 `Ferocactus::0`。Filtering 没有改变结果。

**判断：** Query-level metric 改善，是因为 `flowering plant` 和 `caryophyllaceae` 直接命中 Silene 的分类描述，足以把该 passage 拉进 top-10。Ferocactus 需要 cactus、barrel 或 spines 等另一组语义线索，但 top-3 没有提供这些词，因此 expansion 偏向一个 entity，无法完成 balanced comparison。

### Case 5: `q_000034` - comparison 失败；filtering 无效

**Question:** Are Freakonomics and In the Realm of the Hackers both American documentaries?

| System | Recall@10 | MRR@10 | nDCG@10 |
|---|---:|---:|---:|
| Baseline | 1.000 | 0.500 | 0.693 |
| Main expansion | 0.000 | 0.000 | 0.000 |
| Filtered expansion | 0.000 | 0.000 | 0.000 |

| Gold passage | Rank: baseline -> main -> filtered |
|---|---|
| `In the Realm of the Hackers::0` | `2 -> 13 -> 21` |
| `Freakonomics (film)::0` | `3 -> 26 -> 33` |

Expansion 从 `american` 等 source nodes 扩出 `actor`、`american animated television series` 和 `july`，把 documentary comparison 带向 entertainment cluster。Filtering 将 `july` 替换为 `nicolas cage`，仍没有回到 documentary evidence chain。

**判断：** 这是典型 semantic drift：`american` 虽然与问题表面词一致，却通过 graph 连接到 actor 和 animated television 等 entertainment cluster，导致两个原本靠前的 documentary passages 同时下沉。Filtering 只按 passage frequency 删除候选，无法判断 `nicolas cage` 等替代词的语义方向，因此没有修复 drift。

### Case 6: `q_000057` - bridge 排序退化；filtering 无效

**Question:** D1NZ is a series based on what oversteering technique?

| System | Recall@10 | MRR@10 | nDCG@10 |
|---|---:|---:|---:|
| Baseline | 0.500 | 1.000 | 0.613 |
| Main expansion | 0.500 | 0.167 | 0.218 |
| Filtered expansion | 0.500 | 0.167 | 0.218 |

| Gold passage | Rank: baseline -> main -> filtered |
|---|---|
| `D1NZ::0` | `1 -> 6 -> 6` |
| `Drifting (motorsport)::0` | `42 -> 71 -> 62` |

关键短语 `oversteering technique` 没有匹配到 graph node，expansion 从泛 source node 出发进入 Teen Titans production cluster：`david slack`、`dc entertainment`、`english`。Filtering 将 `english` 替换为 `warner bros`，主题仍然错误。

**判断：** 这是 source coverage 和 source reliability 共同造成的失败，因为关键短语 `oversteering technique` 没有对应 graph node，系统只能从泛化的 `series` 进入不相关的 Teen Titans cluster。Filtering 只替换了一个泛词，剩余 concepts 仍来自错误 source chain，所以 gold evidence 继续下沉。

### Case 7: `q_000051` - baseline 强排序被打散；filtering 仅小幅缓解

**Question:** Which year and which conference was the 14th season for this conference as part of the NCAA Division that the Colorado Buffaloes played in with a record of 2-6 in conference play?

| System | Recall@10 | MRR@10 | nDCG@10 |
|---|---:|---:|---:|
| Baseline | 1.000 | 1.000 | 1.000 |
| Main expansion | 1.000 | 0.167 | 0.472 |
| Filtered expansion | 1.000 | 0.200 | 0.497 |

| Gold passage | Rank: baseline -> main -> filtered |
|---|---|
| `2009 Colorado Buffaloes football team::2` | `1 -> 6 -> 8` |
| `2009 Big 12 Conference football season::0` | `2 -> 7 -> 5` |
| `2009 Colorado Buffaloes football team::0` | `3 -> 8 -> 6` |

Main expansion 加入 `university`、`university colorado` 和 `boulder`，把原本完美的 top-3 排序拉向泛 Colorado/university pages。Filtering 删除 `university` 后保留 `university colorado`、`boulder` 和 `fbs`，略微改善 MRR/nDCG，但仍远低于 baseline。

**判断：** Main expansion 会给 `university`、`boulder` 等泛 Colorado 页面增加词汇匹配分，因而打散 baseline 已经正确建立的三条 evidence-chain 排序。Filtering 删除一个泛词只能减轻部分竞争，不能重建原始 passage 之间的精确关系，所以 MRR/nDCG 仅小幅回升。

### Case 8: `q_000068` - baseline 强排序退化；filtering 部分缓解

**Question:** What is the name of the singer who's song was released as the lead single from the album "Confessions", and that had popular song stuck behind for eight consecutive weeks?

| System | Recall@10 | MRR@10 | nDCG@10 |
|---|---:|---:|---:|
| Baseline | 1.000 | 1.000 | 1.000 |
| Main expansion | 1.000 | 0.167 | 0.403 |
| Filtered expansion | 1.000 | 0.333 | 0.511 |

| Gold passage | Rank: baseline -> main -> filtered |
|---|---|
| `Yeah! (Usher song)::4` | `1 -> 6 -> 3` |
| `I Don't Wanna Know::1` | `2 -> 9 -> 7` |

Main expansion 加入 `american`、`ellie goulding` 和 `english`，把强 baseline 排序推向其他 pop-song pages。Filtering 删除 `american` 和 `english`，保留 `ellie goulding` 并补入 `winnie`、`blustery day`，排序有部分恢复但仍低于 baseline。

**判断：** Filtering 删除 `american` 和 `english` 后，减少了对其他流行歌曲页面的通用词匹配，因此两个 gold passages 部分回升。可是 `ellie goulding`、`winnie` 等替代 concepts 仍把分数带向错误的 pop-song cluster，没有真正对齐 Usher/`Confessions` evidence chain。

### Case 9: `q_000039` - filtering 成功恢复排序

**Question:** Are both Elko Regional Airport and Gerald R. Ford International Airport located in Michigan?

| System | Recall@10 | MRR@10 | nDCG@10 |
|---|---:|---:|---:|
| Baseline | 1.000 | 1.000 | 1.000 |
| Main expansion | 1.000 | 0.500 | 0.651 |
| Filtered expansion | 1.000 | 1.000 | 1.000 |

| Gold passage | Rank: baseline -> main -> filtered |
|---|---|
| `Gerald R. Ford International Airport::0` | `1 -> 2 -> 1` |
| `Elko Regional Airport::0` | `2 -> 4 -> 2` |

Main expansion 加入 `u s`、`cvn 78` 和 `faa`，其中 `u s` 引入额外 drift。Filtering 删除 `u s` 后保留 airport-specific clues `faa` 和 `faa lid`，恢复到 baseline 的前两名排序。

**判断：** 这是新设置下最清楚的 filtering success，因为 `u s` 只提供宽泛的国家/机构词汇，而 `faa`、`faa lid` 更直接对应机场页面的结构化属性。删除泛词后，替代 concepts 没有引入新的主题竞争，因而两个 airport passages 恢复到 baseline 的前两名。

### Case 10: `q_000010` - filtering 伤害排序

**Question:** Are Local H and For Against both from the United States?

| System | Recall@10 | MRR@10 | nDCG@10 |
|---|---:|---:|---:|
| Baseline | 0.500 | 1.000 | 0.613 |
| Main expansion | 0.500 | 1.000 | 0.613 |
| Filtered expansion | 0.500 | 0.200 | 0.237 |

| Gold passage | Rank: baseline -> main -> filtered |
|---|---|
| `For Against::0` | `1 -> 1 -> 5` |
| `Local H::0` | `37 -> 74 -> 72` |

Main expansion 的 `united kingdom`、`canada`、`president` 没有改变 top-10 metric；filtering 后补入 `senate`、`fairfax county` 和 `1978`，把 `For Against::0` 从 rank 1 推到 rank 5。

**判断：** Main expansion 没有破坏原本 rank 1 的 `For Against`，说明这些扩展词虽然不够有用，但尚未形成足够强的错误竞争。Filtering 补入 `senate`、`fairfax county` 和 `1978` 后反而增加了与其他政治页面的词汇重合，把原本正确的 passage 推到 rank 5，说明仅按 passage frequency 过滤不保证 replacement concepts 更相关。

## Query Type 总结

Bridge 和 comparison 在 corrected `hop=1, top_n=3, edge_weight` main setting 下都低于 BM25 baseline。Main expansion 的 nDCG@10 delta：

- bridge: `-0.068830`
- comparison: `-0.135394`

Comparison 的平均退化更大，但样本只有 21 条，需要谨慎表述。Bridge 样本更多，失败机制更丰富：有些 query 缺关键 bridge source，有些 query 从泛 source node 扩到错误主题，有些 query 在不同 evidence hops 上一升一降。

## Filtering 总结

Filtering 改变了 79 条 query 的 selected concepts，其中 18 条 nDCG@10 相对 main 改善、38 条不变、23 条下降。它对 aggregate 的影响是 mixed：

- Recall@10: `0.601500 -> 0.609000`
- MRR@10: `0.626385 -> 0.596385`
- nDCG@10: `0.502265 -> 0.497250`

Filtered expansion 仍低于 BM25 baseline。案例显示 filtering 的成功条件比较窄：当删除的是主要 high-frequency drift source，且 replacement concepts 更贴近 evidence chain 时可能有效，如 `q_000039` 和 `q_000031`；当被删除 concept 仍有用，或 replacement concepts 继续偏题时，filtering 会无效甚至伤害排序，如 `q_000033`、`q_000010` 和 `q_000057`。

## 可直接发给朱老师的总结

Best-path scoring 重新运行后，当前表现最好的 main expansion 是 `hop-1, top-3, edge_weight`，因此我已将 Week 5 和 Week 6 的 main expansion 统一改为这一设置。我觉得 `edge_weight_log_passage_count` 之前看起来有效，可能是因为旧 scoring 会累加同一 candidate 被多条路径命中的分数，而 passage-count 降权部分抵消了高频 candidate 的分数膨胀；改用 best-path 后，累加收益消失，降权反而可能把语义相关的高频 concept 排出 top-3。Filtering 的效果有限，虽然 Recall@10 略有提升，但 MRR@10 和 nDCG@10 反而下降，说明它有时会删掉仍有用的高频 concept，或引入更差的替代 concept，扰乱原有排序。总体看，当前方法仍没有解决核心问题，即 expanded concepts 是否真正具有 semantic relevance、能否对齐目标 evidence chain。

## 数据与复现

| Evidence type | Path |
|---|---|
| Week 5 positive cases | `reports/case_studies/week5_positive_cases.md` |
| Week 5 negative cases | `reports/case_studies/week5_negative_cases.md` |
| Query text and query type | `data/processed/hotpotqa/queries.jsonl` |
| Gold passages | `data/processed/hotpotqa/qrels.jsonl` |
| Passage corpus | `data/processed/hotpotqa/passages.jsonl` |
| Week 6 metrics and traces | `reports/results/week6_ablation/` |
| Filtering blocklist | `reports/results/week6_ablation/filtered_expansion_concept_blocklist.csv` |
| Query-level distributions | `reports/results/week6_query_level_stability/` |
| Query-type aggregates | `reports/results/week6_query_type_breakdown/` |
| Main reproduction run | `reports/results/week6_reproduction/hop1_top3_edge_weight/` |
