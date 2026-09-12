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

Query concepts 中标注 `(unmatched)` 的 concept 没有 exact-match graph node，因此不会作为 expansion source。

## Aggregate Results

| System | Recall@10 | MRR@10 | nDCG@10 | Delta Recall@10 | Delta MRR@10 | Delta nDCG@10 |
|---|---:|---:|---:|---:|---:|---:|
| Baseline | 0.632333 | 0.755694 | 0.585073 | 0.000000 | 0.000000 | 0.000000 |
| Main expansion | 0.601500 | 0.626385 | 0.502265 | -0.030833 | -0.129309 | -0.082808 |
| Filtered expansion | 0.609000 | 0.596385 | 0.497250 | -0.023333 | -0.159309 | -0.087823 |

Main expansion 比旧 Week 6 setting 更强，但仍低于 BM25 baseline。Filtering 相对 main expansion 提高 Recall@10，却降低 MRR@10 和 nDCG@10。Query-level delta 显示 main expansion 的 `nDCG@10` 为 12 positive / 40 zero / 48 negative；filtered expansion 为 14 positive / 38 zero / 48 negative。

## 具体案例

### Case 1: `q_000060` - 唯一的 strict all-metric improvement

**Question:** Are both Cypress and Ajuga genera?

**Query concepts:** `cypress`, `ajuga`, `cypress ajuga genera` (unmatched)

| System | Recall@5 | Recall@10 | MRR@10 | nDCG@10 |
|---|---:|---:|---:|---:|
| Baseline | 0.000 | 0.000 | 0.000 | 0.000 |
| Main expansion | 0.500 | 0.500 | 0.200 | 0.237 |
| Filtered expansion | 0.500 | 0.500 | 0.200 | 0.237 |

| Gold passage | Rank: baseline -> main -> filtered |
|---|---|
| `Cypress::0` | `>10 -> 5 -> 5` |
| `Ajuga::0` | `>10 -> >10 -> >10` |

Main expansion 加入 `cupressaceae`、`cupressus` 和 `family cupressaceae`，使 `Cypress::0` 进入 top-5。Filtering 没有改变 selected concepts 或结果。

**判断：** 这是 100 条 query 中唯一一条 Recall@5、Recall@10、MRR@10 和 nDCG@10 全部严格提高的 case。Taxonomy concepts 与 Cypress evidence 直接重合，但 top-3 budget 全部集中在 Cypress 一侧，`Ajuga::0` 仍未进入 top-10。因此这是 metric-level 的全面改善，不是完整 comparison evidence-chain success。

### Case 2: `q_000026` - 找全 bridge evidence chain

**Question:** Who was the writer of These Boots Are Made for Walkin' and who died in 2007?

**Query concepts:** `boots walkin`, `2007`, `writer`, `boots`, `walkin`

| System | Recall@5 | Recall@10 | MRR@10 | nDCG@10 |
|---|---:|---:|---:|---:|
| Baseline | 0.500 | 0.500 | 0.500 | 0.387 |
| Main expansion | 0.500 | 1.000 | 0.500 | 0.571 |
| Filtered expansion | 0.500 | 1.000 | 0.333 | 0.491 |

| Gold passage | Rank: baseline -> main -> filtered |
|---|---|
| `These Boots Are Made for Walkin'::0` | `2 -> 2 -> 3` |
| `Lee Hazlewood::0` | `106 -> 9 -> 9` |

Main expansion 加入 `nancy sinatra`、`producer` 和 `song`，把 writer-side evidence `Lee Hazlewood::0` 拉入 top-10。Filtering 将 `song` 替换为 `1966`，recall 保持，但排序略差。

**判断：** 这是 graph expansion 补足缺失 bridge hop 的清楚正例：`producer` 和 `song` 同时连接歌曲页面与创作者信息，因此 Lee Hazlewood 从 rank 106 进入 top-10。Main expansion 找全两条 evidence，四项指标均不下降。Filtering 把仍有帮助的 `song` 换成日期 `1966`，保留了 recall gain，但首个 gold passage 排名变差。

### Case 3: `q_000046` - relation concepts 将新 evidence 拉入 top-10

**Question:** A medieval fortress in Dirleton, East Lothian, Scotland borders on the south side of what coastal area?

**Query concepts:** `dirleton`, `east lothian`, `scotland`, `medieval fortress`, `scotland borders` (unmatched), `south`, `coastal area`

| System | Recall@5 | Recall@10 | MRR@10 | nDCG@10 |
|---|---:|---:|---:|---:|
| Baseline | 0.500 | 0.500 | 1.000 | 0.586 |
| Main expansion | 0.500 | 0.750 | 1.000 | 0.698 |
| Filtered expansion | 0.500 | 0.750 | 1.000 | 0.698 |

| Gold passage | Rank: baseline -> main -> filtered |
|---|---|
| `Yellowcraigs::0` | `3 -> 3 -> 3` |
| `Yellowcraigs::1` | `2362 -> 2388 -> 13` |
| `Yellowcraigs::2` | `20 -> 10 -> 10` |
| `Dirleton Castle::0` | `1 -> 1 -> 1` |

Main expansion 加入 `east`、`north` 和 `west`，直接匹配 `Yellowcraigs::2` 中描述四个边界方向的 relation sentence，使该 passage 从 rank 20 进入 rank 10。Filtered expansion 改为 `edinburgh`、`firth` 和 `forth`，将 `Yellowcraigs::1` 从 rank 2362 提升到 rank 13，同时保持 `Yellowcraigs::2` 在 rank 10。

**判断：** 该 case 的 Recall@10 从 0.500 提升到 0.750，nDCG@10 从 0.586 提升到 0.698，且新增 concepts 与被拉回的 relation evidence 有直接词面对应。Main expansion 下 `Yellowcraigs::1` 从 rank 2362 降到 2388，因此不是所有 gold ranks 都提高；正向结论应限于 top-10 新增召回和整体 query-level metrics。

### Case 4: `q_000034` - comparison 失败；filtering 无效

**Question:** Are Freakonomics and In the Realm of the Hackers both American documentaries?

**Query concepts:** `freakonomics`, `american`, `realm`, `hackers`, `american documentaries` (unmatched)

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

### Case 5: `q_000057` - 关键 source concept 缺失导致错误扩展

**Question:** D1NZ is a series based on what oversteering technique?

**Query concepts:** `d1nz`, `series`, `oversteering technique` (unmatched)

**Main expanded concepts:** `david slack`, `dc entertainment`, `english`

**Filtered expanded concepts:** `david slack`, `dc entertainment`, `warner bros`

| System | Recall@5 | Recall@10 | MRR@10 | nDCG@10 |
|---|---:|---:|---:|---:|
| Baseline | 0.500 | 0.500 | 1.000 | 0.613 |
| Main expansion | 0.000 | 0.500 | 0.167 | 0.218 |
| Filtered expansion | 0.000 | 0.500 | 0.167 | 0.218 |

| Gold passage | Rank: baseline -> main -> filtered |
|---|---|
| `D1NZ::0` | `1 -> 6 -> 6` |
| `Drifting (motorsport)::0` | `42 -> 71 -> 62` |

关键短语 `oversteering technique` 没有匹配到 graph node，expansion 从泛 source node 出发进入 Teen Titans production cluster。Filtering 将 `english` 替换为 `warner bros`，主题仍然错误。

**判断：** 这是 source coverage 和 source reliability 共同造成的失败，因为关键短语 `oversteering technique` 没有对应 graph node，系统只能从泛化的 `series` 进入不相关的 Teen Titans cluster。原本 rank 1 的 `D1NZ::0` 降到 rank 6，提供答案的 `Drifting (motorsport)::0` 则从 rank 42 进一步降到 rank 71。Filtering 只替换了一个泛词，剩余 concepts 仍来自错误 source chain，所以 query-level 指标没有恢复。

### Case 6: `q_000051` - baseline 强排序被打散；filtering 仅小幅缓解

**Question:** Which year and which conference was the 14th season for this conference as part of the NCAA Division that the Colorado Buffaloes played in with a record of 2-6 in conference play?

**Query concepts:** `14th season`, `ncaa division`, `colorado`, `2 6`, `conference`, `colorado buffaloes`, `record`, `conference play` (unmatched)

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

### Case 7: `q_000039` - filtering 成功恢复排序

**Question:** Are both Elko Regional Airport and Gerald R. Ford International Airport located in Michigan?

**Query concepts:** `elko regional airport`, `gerald r ford`, `michigan`, `gerald r ford international airport`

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

### Case 8: `q_000010` - filtering 伤害排序

**Question:** Are Local H and For Against both from the United States?

**Query concepts:** `local h`, `united states`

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

BM25 与 `Local H::0` 存在 lexical overlap，但 `local` 和 `h` 两个 unigram 的累计分数不足以使其进入 top-10。Graph 中 `local h -> american` 的 edge weight 为 1，`united states -> american` 的 weight 为 2；由于两个同义 concept nodes 未合并，也没有显式 semantic-equivalence relation，`american` 的 best-path score 仍为 2，低于 main expansion top-3 的 7/5/5。

**判断：** `american` 未进入 top-3，因而无法强化 `Local H::0`，该 passage 反而从 rank 37 降到 rank 74。Filtering 又将 `american` 列入高频 blocklist，补入政治相关 concepts 后仍未找回 Local H，还把 For Against 从 rank 1 推到 rank 5。该案例说明低权重共现边不能替代对同义表达的显式语义处理。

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

Filtered expansion 仍低于 BM25 baseline。案例显示 filtering 的成功条件比较窄：当删除的是主要 high-frequency drift source，且 replacement concepts 更贴近 evidence chain 时可能有效，如 `q_000039` 和 `q_000031`；当 replacement concepts 继续偏题时，filtering 会无效甚至伤害排序，如 `q_000010` 和 `q_000057`。

与旧的 path-accumulation 配置相比，filtering 的效果会随 scoring/configuration 改变。旧配置（`hop-1, top-5, edge_weight_log_passage_count`）下，filtering 使 Recall@10 从 `0.6173` 降到 `0.6123`、MRR@10 从 `0.6197` 升到 `0.6272`、nDCG@10 从 `0.5102` 降到 `0.5101`；当前 best-path 配置（`hop-1, top-3, edge_weight`）下，Recall@10 从 `0.6015` 升到 `0.6090`，但 MRR@10 从 `0.6264` 降到 `0.5964`，nDCG@10 从 `0.5023` 降到 `0.4973`。由于两轮同时改变了 scoring、strategy 和 top-n，这里应作为结果变化观察，而不是将差异完全归因于 scoring。

## 可直接发给朱老师的总结

Best-path scoring 重新运行后，我已将 Week 5 和 Week 6 的 main expansion 统一改为表现更好的 `hop-1, top-3, edge_weight`。

1. 相比当前的 raw `edge_weight`，`edge_weight_log_passage_count` 在 best-path scoring 下表现更差；我觉得它之前看起来有效，可能是因为旧 scoring 会累加同一 candidate 被多条路径命中的分数，而 passage-count 降权部分抵消了高频 candidate 的分数膨胀。改用 best-path 后，累加收益消失，降权反而可能把语义相关的高频 concept 排出 top-3。Query-level 上变化更多集中在 zero，说明稳定性略好，但不代表平均性能提升。
2. Filtering 效果有限，而且会随 scoring/configuration 改变：旧配置下曾略微改善 MRR@10，但当前 best-path 配置下只提升 Recall@10，MRR@10 和 nDCG@10 反而下降。它仍未解决 expanded concepts 的 semantic relevance 问题。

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
