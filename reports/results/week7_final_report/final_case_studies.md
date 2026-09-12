# Week 7 Final Case Studies

## 1. 范围与分类标准

本文件复用 Week 5 和 Week 6 的案例分析，并以当前保存的 best-path scoring 结果重新核对指标、expanded concepts 和 top-10 排名。案例统一比较以下三个系统：

| System | Retrieval query | Expansion configuration | Filtering |
|---|---|---|---|
| BM25 baseline | Original query | `k1=1.5; b=0.75; top_k=10` | Off |
| Main expansion | Original query + graph concepts | `hop=1; hop_decay=0.5; top_n=3; strategy=edge_weight; candidate_scoring=best-path` | Off |
| Filtered expansion | Original query + allowed graph concepts | Same as main expansion | Block top 1% concepts by `passage_count` |

案例分类以 **Main expansion 相对 BM25 baseline** 的变化为准。

- Positive cases 要求四项主指标均不下降且至少一项提高，并优先选择将 gold evidence 拉入 top-10 的案例。
- Negative cases 出现明显 recall 或 ranking 退化
- shared failure cases 表示两个系统都没有在 top-10 找全 evidence chain，并且 main expansion 没有带来 query-level 指标收益。

全体 100 条 query 中，只有 `q_000060` 在 Recall@5、Recall@10、MRR@10 和 nDCG@10 四项上都严格提高。因此本节不声称存在三个 strict all-metric success，而是选择一个 strict case，以及两个能把新 gold evidence 拉入 top-10、同时不降低任何主指标的 bridge cases。

## 2. 案例总览

| Category | Query ID | Type | Main result | Primary mechanism |
|---|---|---|---|---|
| Positive | `q_000060` | Comparison | All four metrics improve | Taxonomy clues recover one entity |
| Positive | `q_000026` | Bridge | Recall@10: `0.500 -> 1.000` | Complete evidence chain recovered |
| Positive | `q_000046` | Bridge | Recall@10: `0.500 -> 0.750` | Directional relation evidence recovered |
| Negative | `q_000034` | Comparison | Recall@10: `1.000 -> 0.000` | Entertainment-oriented query drift |
| Negative | `q_000051` | Bridge | nDCG@10: `1.000 -> 0.472` | Generic location and university noise |
| Negative | `q_000057` | Bridge | Recall@5: `0.500 -> 0.000` | Missing bridge source and off-topic graph cluster |
| Shared failure | `q_000008` | Bridge | All three @10 metrics remain `0.000` | Missing arena-capacity bridge |
| Shared failure | `q_000010` | Comparison | Recall@10 remains `0.500` | Second entity remains outside top-10 |

## 3. Graph Expansion 改善案例

### 3.1 `q_000060`: 唯一的 strict all-metric improvement

**Question:** Are both Cypress and Ajuga genera?

**Query concepts:** `cypress`, `ajuga`, `cypress ajuga genera` (unmatched)

**Main expanded concepts:** `cupressaceae`, `cupressus`, `family cupressaceae`

**Filtered expanded concepts:** `cupressaceae`, `cupressus`, `family cupressaceae`

| System | Recall@5 | Recall@10 | MRR@10 | nDCG@10 |
|---|---:|---:|---:|---:|
| BM25 baseline | 0.000 | 0.000 | 0.000 | 0.000 |
| Main expansion | 0.500 | 0.500 | 0.200 | 0.237 |
| Filtered expansion | 0.500 | 0.500 | 0.200 | 0.237 |

| Gold passage | Baseline rank | Main rank | Filtered rank |
|---|---:|---:|---:|
| `Cypress::0` | 20 | 5 | 5 |
| `Ajuga::0` | 25 | 13 | 13 |

`cupressaceae`、`cupressus` 和 `family cupressaceae` 与 Cypress 的分类描述直接重合，使 `Cypress::0` 进入 rank 5。这是 100 条 query 中唯一一条四项主指标全部严格提高的 case。Filtering 没有改变 selected concepts 或结果。

不过，三个 expansion slots 全部来自 Cypress 一侧，`Ajuga::0` 仍未进入 top-10。因此，即使 metric improvement 最全面，该 case 仍只是 comparison 的单侧成功，不能表述为找全 evidence chain。

### 3.2 `q_000026`: 补回完整的 bridge evidence chain

**Question:** Who was the writer of These Boots Are Made for Walkin' and who died in 2007?

**Query concepts:** `boots walkin`, `2007`, `writer`, `boots`, `walkin`

**Main expanded concepts:** `nancy sinatra`, `producer`, `song`

**Filtered expanded concepts:** `nancy sinatra`, `producer`, `1966`

| System | Recall@5 | Recall@10 | MRR@10 | nDCG@10 |
|---|---:|---:|---:|---:|
| BM25 baseline | 0.500 | 0.500 | 0.500 | 0.387 |
| Main expansion | 0.500 | 1.000 | 0.500 | 0.571 |
| Filtered expansion | 0.500 | 1.000 | 0.333 | 0.491 |

| Gold passage | Baseline rank | Main rank | Filtered rank |
|---|---:|---:|---:|
| `These Boots Are Made for Walkin'::0` | 2 | 2 | 3 |
| `Lee Hazlewood::0` | 106 | 9 | 9 |

BM25 已经找到歌曲页面，但无法仅凭 `writer` 和 `2007` 把 Lee Hazlewood 的 biography 排进 top-10。`nancy sinatra`、`producer` 和 `song` 同时连接歌曲及人物信息，使第二条 gold evidence 进入 rank 9，同时保持首条 gold passage 在 rank 2。

Main expansion 的 Recall@10 从 0.500 提升到 1.000，nDCG@10 从 0.387 提升到 0.571，其余两项指标不下降。Filtering 把 `song` 替换为 `1966` 后仍找全两条 evidence，但把第一条 gold passage 推到 rank 3，说明 filtering 保留了 recall gain，却削弱了排序收益。

### 3.3 `q_000046`: relation concepts 将新 evidence 拉入 top-10

**Question:** A medieval fortress in Dirleton, East Lothian, Scotland borders on the south side of what coastal area?

**Query concepts:** `dirleton`, `east lothian`, `scotland`, `medieval fortress`, `scotland borders` (unmatched), `south`, `coastal area`

**Main expanded concepts:** `east`, `north`, `west`

**Filtered expanded concepts:** `edinburgh`, `firth`, `forth`

| System | Recall@5 | Recall@10 | MRR@10 | nDCG@10 |
|---|---:|---:|---:|---:|
| BM25 baseline | 0.500 | 0.500 | 1.000 | 0.586 |
| Main expansion | 0.500 | 0.750 | 1.000 | 0.698 |
| Filtered expansion | 0.500 | 0.750 | 1.000 | 0.698 |

| Gold passage | Baseline rank | Main rank | Filtered rank |
|---|---:|---:|---:|
| `Yellowcraigs::0` | 3 | 3 | 3 |
| `Yellowcraigs::1` | 2362 | 2388 | 13 |
| `Yellowcraigs::2` | 20 | 10 | 10 |
| `Dirleton Castle::0` | 1 | 1 | 1 |

BM25 已经找到 fortress page 和 Yellowcraigs 概述，但没有把描述边界关系的 `Yellowcraigs::2` 排进 top-10。Main expansion 加入 `east`、`north` 和 `west`，直接命中该 sentence 中的 directional relation，使其从 rank 20 升到 rank 10。Recall@10 因此从 0.500 提升到 0.750，nDCG@10 从 0.586 提升到 0.698，其余主指标保持不变。

Filtered expansion 改为 `edinburgh`、`firth` 和 `forth`，把 `Yellowcraigs::1` 从 rank 2362 大幅提升到 rank 13，同时保持 `Yellowcraigs::2` 在 rank 10。Main 下 `Yellowcraigs::1` 从 2362 降到 2388，且两个 expansion 系统都没有找全四条 gold evidence，因此该案例只支持“relation concepts 带回额外 evidence”的局部结论，而不是全面 evidence-chain success。

## 4. Graph Expansion 变差案例

### 4.1 `q_000034`: 高频泛词引起 entertainment drift

**Question:** Are Freakonomics and In the Realm of the Hackers both American documentaries?

**Query concepts:** `freakonomics`, `american`, `realm`, `hackers`, `american documentaries` (unmatched)

**Main expanded concepts:** `actor`, `american animated television series`, `july`

**Filtered expanded concepts:** `actor`, `american animated television series`, `nicolas cage`

| System | Recall@10 | MRR@10 | nDCG@10 |
|---|---:|---:|---:|
| BM25 baseline | 1.000 | 0.500 | 0.693 |
| Main expansion | 0.000 | 0.000 | 0.000 |
| Filtered expansion | 0.000 | 0.000 | 0.000 |

| Gold passage | Baseline rank | Main rank | Filtered rank |
|---|---:|---:|---:|
| `In the Realm of the Hackers::0` | 2 | 13 | 21 |
| `Freakonomics (film)::0` | 3 | 26 | 33 |

BM25 原本把两条 documentary evidence 排在 rank 2 和 rank 3。Expansion 加入 actor、animated television 和月份信息后，expanded query 与大量 entertainment passages 产生新的词面竞争，两个 gold passages 均跌出 top-10。这是最严重的 query drift 案例，Recall@10 从完整召回降为零。

Filtered expansion 将 `july` 替换为 `nicolas cage`，但 replacement concept 仍属于不相关的 entertainment cluster，所以三项指标仍为零。该案例说明 passage frequency filtering 无法替代 semantic relevance 判断。

### 4.2 `q_000051`: Recall 不变，但排序质量大幅下降

**Question:** Which year and which conference was the 14th season for this conference as part of the NCAA Division that the Colorado Buffaloes played in with a record of 2-6 in conference play?

**Query concepts:** `14th season`, `ncaa division`, `colorado`, `2 6`, `conference`, `colorado buffaloes`, `record`, `conference play` (unmatched)

**Main expanded concepts:** `university`, `university colorado`, `boulder`

**Filtered expanded concepts:** `university colorado`, `boulder`, `fbs`

| System | Recall@10 | MRR@10 | nDCG@10 |
|---|---:|---:|---:|
| BM25 baseline | 1.000 | 1.000 | 1.000 |
| Main expansion | 1.000 | 0.167 | 0.472 |
| Filtered expansion | 1.000 | 0.200 | 0.497 |

| Gold passage | Baseline rank | Main rank | Filtered rank |
|---|---:|---:|---:|
| `2009 Colorado Buffaloes football team::2` | 1 | 6 | 8 |
| `2009 Big 12 Conference football season::0` | 2 | 7 | 5 |
| `2009 Colorado Buffaloes football team::0` | 3 | 8 | 6 |

BM25 已经形成完美的 top-3 gold 排序。加入 `university`、`university colorado` 和 `boulder` 后，expanded query 强化了大量 Colorado 与 university 相关但不回答年份和 conference 的 passages，三条 gold evidence 被整体推到 rank 6-8。Recall@10 看似不变，但 MRR 和 nDCG 显示明显退化。

Filtering 删除 `university` 并补入 `fbs` 后只得到有限恢复，无法重建 baseline 的精确排序。该案例说明仅报告 Recall 会掩盖 graph noise 对 ranking quality 的影响。

### 4.3 `q_000057`: 关键 source concept 缺失导致错误扩展

**Question:** D1NZ is a series based on what oversteering technique?

**Query concepts:** `d1nz`, `series`, `oversteering technique` (unmatched)

**Main expanded concepts:** `david slack`, `dc entertainment`, `english`

**Filtered expanded concepts:** `david slack`, `dc entertainment`, `warner bros`

| System | Recall@5 | Recall@10 | MRR@10 | nDCG@10 |
|---|---:|---:|---:|---:|
| BM25 baseline | 0.500 | 0.500 | 1.000 | 0.613 |
| Main expansion | 0.000 | 0.500 | 0.167 | 0.218 |
| Filtered expansion | 0.000 | 0.500 | 0.167 | 0.218 |

| Gold passage | Baseline rank | Main rank | Filtered rank |
|---|---:|---:|---:|
| `D1NZ::0` | 1 | 6 | 6 |
| `Drifting (motorsport)::0` | 42 | 71 | 62 |

Concept extraction 得到 `d1nz`、`series` 和 `oversteering technique`，但 graph 中只匹配到前两个；真正指向答案的 `oversteering technique` 没有成为可扩展的 source concept。扩展因此受泛化的 `series` 等 source nodes 支配，进入以 Teen Titans 制作信息为主的无关 cluster，选出 `david slack`、`dc entertainment` 和 `english`，没有补出 drifting 相关概念。

结果是原本 rank 1 的 `D1NZ::0` 降到 rank 6，而提供实际答案的 `Drifting (motorsport)::0` 从 rank 42 进一步降到 rank 71。Filtering 只是把 `english` 替换为同一错误 cluster 中的 `warner bros`，没有改变 query-level 指标。本例的根本原因是关键 bridge expression 未能匹配 graph source，导致 expansion 从起点就沿错误语义方向传播。

## 5. BM25 与 Graph Expansion 均失败的案例

### 5.1 `q_000008`: 两个系统都没有建立 arena-capacity bridge

**Question:** The arena where the Lewiston Maineiacs played their home games can seat how many people?

**Query concepts:** `arena`, `lewiston maineiacs`, `home games`, `people`

**Main expanded concepts:** `members`, `buffaloes`, `boulder`

**Filtered expanded concepts:** `buffaloes`, `boulder`, `pac 12 conference`

| System | Recall@10 | MRR@10 | nDCG@10 |
|---|---:|---:|---:|
| BM25 baseline | 0.000 | 0.000 | 0.000 |
| Main expansion | 0.000 | 0.000 | 0.000 |
| Filtered expansion | 0.000 | 0.000 | 0.000 |

| Gold passage | Baseline rank | Main rank | Filtered rank |
|---|---:|---:|---:|
| `Lewiston Maineiacs::1` | 16 | 25 | 25 |
| `Androscoggin Bank Colisée::0` | 32 | 32 | 36 |

BM25 将球队的主场信息和场馆容量 passage 分别排在 rank 16 和 rank 32，未能建立完整 evidence chain。连接两条 gold evidence 的关键 bridge concept 是场馆 **Androscoggin Bank Colisée**；它在 graph 中被归一化为 `androscoggin bank colis e`，同时出现在球队和场馆 passages 中，并可进一步连接到 seated capacity `3 677`。

不过，`home games -> androscoggin bank colis e` 的 edge weight 只有 1，在 best-path scoring 和 `top_n=3` 下被 `members`、`buffaloes` 和 `boulder` 等高分泛概念挤出。Filtering 只替换了 `members`，仍未选中该场馆 concept，因此两个 expansion 系统都没有找回 bridge。该案例说明有用 concept 即使存在于 graph 中，也可能因权重过低而无法参与 retrieval。

### 5.2 `q_000010`: 两个系统都只能找到 comparison 的一侧

**Question:** Are Local H and For Against both from the United States?

**Query concepts:** `local h`, `united states`

**Main expanded concepts:** `united kingdom`, `canada`, `president`

**Filtered expanded concepts:** `senate`, `fairfax county`, `1978`

**Relevant graph edges:** `local h -> american`（weight 1）；`united states -> american`（weight 2）

| System | Recall@10 | MRR@10 | nDCG@10 |
|---|---:|---:|---:|
| BM25 baseline | 0.500 | 1.000 | 0.613 |
| Main expansion | 0.500 | 1.000 | 0.613 |
| Filtered expansion | 0.500 | 0.200 | 0.237 |

| Gold passage | Baseline rank | Main rank | Filtered rank |
|---|---:|---:|---:|
| `For Against::0` | 1 | 1 | 5 |
| `Local H::0` | 37 | 74 | 72 |

BM25 对 `Local H::0` 确实存在 lexical overlap，但它只把实体拆成 `local` 和 `h` 两个 unigram，累计分数不足以进入 top-10，因此该 passage 排在 rank 37。Graph 中 `local h` 与 `american` 相连，但 edge weight 只有 1；`united states` 与 `american` 之间也只有 weight 2 的低权重共现边。由于系统没有对这两个同义 concept nodes 进行 merging 或建立 semantic-equivalence relation，`american` 的 best-path score 仍为 2。

这个分数低于 `united kingdom`、`canada` 和 `president` 的 7/5/5，因此 `american` 没有进入 main expansion 的 top-3，无法额外强化包含该词的 `Local H::0`，其排名反而降到 74。Filtered expansion 又将高频 concept `american` 加入 blocklist，选出的政治相关 concepts 仍未找回 Local H，还把 For Against 从 rank 1 推到 rank 5。该案例说明低权重共现边不能替代对同义表达的显式语义处理。


## 6. Evidence Sources

- `reports/case_studies/week5_positive_cases.md`
- `reports/case_studies/week5_negative_cases.md`
- `reports/case_studies/week6_system_cases.md`
- `reports/results/week5_query_expansion/week5_query_expansion_top10_analysis.md`
- `reports/results/week6_ablation/`
- `reports/results/week6_query_level_stability/week6_per_query_deltas.csv`
- `data/processed/hotpotqa/queries.jsonl`
- `data/processed/hotpotqa/qrels.jsonl`
