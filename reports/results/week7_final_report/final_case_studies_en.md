# Final Case Studies

## 1. Scope and classification criteria

This report brings together the Week 5 and Week 6 case analyses. Metrics, selected expansion concepts, and top-10 rankings were checked against the saved results produced with best-path scoring. Each case compares the following three systems:

| System | Retrieval query | Expansion configuration | Filtering |
|---|---|---|---|
| BM25 baseline | Original query | `k1=1.5; b=0.75; top_k=10` | Off |
| Main expansion | Original query + graph concepts | `hop=1; hop_decay=0.5; top_n=3; strategy=edge_weight; candidate_scoring=best-path` | Off |
| Filtered expansion | Original query + allowed graph concepts | Same as main expansion | Block top 1% concepts by `passage_count` |

“Main expansion” denotes the primary expansion configuration in the manuscript. Cases are classified by the change from the BM25 baseline to main expansion.

- Positive cases have no decrease on any of the four main metrics and an improvement on at least one. Cases that bring additional gold evidence into the top 10 are preferred.
- Negative cases show a substantial decline in recall or ranking quality.
- Shared failure cases are those in which BM25 and main expansion both fail to retrieve the complete evidence chain in the top 10, and main expansion provides no improvement on the reported per-query metrics.

Across all 100 queries, only `q_000060` strictly improves Recall@5, Recall@10, MRR@10, and nDCG@10 simultaneously. The positive examples therefore include this one case and two bridge questions for which additional gold evidence enters the top 10 without any decrease on the four main metrics. They do not represent three cases of strict improvement on every metric.

The tables retain the source report's three-decimal precision. Ranks above 10 refer to positions in the full passage ranking and lie outside the evaluation cutoff. The [original bilingual report](final_case_studies.md) is retained alongside this English version.

## 2. Case overview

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

## 3. Cases where graph expansion improves retrieval

### 3.1 `q_000060`: The only case with strict improvement on all four metrics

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

The additions `cupressaceae`, `cupressus`, and `family cupressaceae` directly overlap with the taxonomic description of Cypress, moving `Cypress::0` to rank 5. This is the only query among the 100 for which all four main metrics strictly improve. Filtering changes neither the selected concepts nor the results.

However, all three expansion slots concern Cypress, while `Ajuga::0` remains outside the top 10. Even this case, with improvement on every metric, recovers evidence for only one side of the comparison. It does not recover the complete evidence chain.

### 3.2 `q_000026`: Recovering the complete bridge evidence chain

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

BM25 already retrieves the song passage, but the original wording, including `writer` and `2007`, does not place Lee Hazlewood's biography in the top 10. The additions `nancy sinatra`, `producer`, and `song` connect the song and biographical information. The second gold passage rises to rank 9, while the first remains at rank 2.

Main expansion raises Recall@10 from 0.500 to 1.000 and nDCG@10 from 0.387 to 0.571, without lowering either of the other two metrics. Filtering replaces `song` with `1966` and still retrieves both gold passages, but moves the first to rank 3. It preserves the recall gain while reducing the ranking benefit.

### 3.3 `q_000046`: Directional concepts bring additional evidence into the top 10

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

BM25 retrieves the fortress passage and the Yellowcraigs overview, but places `Yellowcraigs::2`, which describes the boundary relation, outside the top 10. Main expansion adds `east`, `north`, and `west`, matching directional wording in that sentence and moving it from rank 20 to rank 10. Recall@10 increases from 0.500 to 0.750 and nDCG@10 from 0.586 to 0.698; the other main metrics remain unchanged.

Filtered expansion instead selects `edinburgh`, `firth`, and `forth`. It moves `Yellowcraigs::1` from rank 2362 to rank 13 and keeps `Yellowcraigs::2` at rank 10. Under main expansion, `Yellowcraigs::1` falls from rank 2362 to rank 2388. Neither expansion method retrieves all four gold passages. The case therefore supports the narrower observation that directional concepts recover additional evidence, rather than complete evidence-chain recovery.

## 4. Cases where graph expansion degrades retrieval

### 4.1 `q_000034`: Frequent, generic terms shift retrieval toward entertainment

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

BM25 initially ranks the two documentary evidence passages second and third. Adding actor, animated television, and month-related wording introduces lexical matches with entertainment passages. Both gold passages fall outside the top 10, reducing Recall@10 from complete recovery to zero. This case shows a severe instance of query drift.

Filtered expansion replaces `july` with `nicolas cage`, but the replacement still concerns an unrelated entertainment topic. All three reported metrics remain zero. The case illustrates why passage-frequency filtering alone cannot determine whether an addition is relevant to the question.

### 4.2 `q_000051`: Recall is unchanged while ranking quality declines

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

BM25 places all three gold passages in the first three positions. Adding `university`, `university colorado`, and `boulder` promotes passages about Colorado and universities that do not answer the year and conference question. The three gold passages move to ranks 6–8. Recall@10 remains unchanged, while MRR@10 and nDCG@10 fall substantially.

Filtering removes `university` and adds `fbs`, providing only a partial recovery of ranking quality. It does not restore the baseline ordering. This case shows why recall alone can conceal the effect of expansion noise on the positions of relevant evidence.

### 4.3 `q_000057`: A missing source concept leaves expansion dependent on unrelated associations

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

Concept extraction produces `d1nz`, `series`, and `oversteering technique`, but only the first two match graph nodes. The expression most directly related to the answer, `oversteering technique`, cannot serve as a graph source. Expansion from the matched concepts, including the generic `series`, instead selects `david slack`, `dc entertainment`, and `english` from associations concerning Teen Titans production information. It does not supply concepts about drifting.

The previously first-ranked `D1NZ::0` falls to rank 6, while `Drifting (motorsport)::0`, which provides the answer, falls from rank 42 to rank 71. Filtering replaces `english` with `warner bros` from the same unrelated topic and leaves the per-query metrics unchanged. The missing match for the relevant expression helps explain why expansion follows associations unrelated to the question.

## 5. Cases where BM25 and graph expansion both fail

### 5.1 `q_000008`: Neither method recovers the arena-capacity bridge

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

BM25 ranks the team's home-arena information at 16 and the arena-capacity passage at 32, leaving the evidence chain outside the top 10. The bridge between the two gold passages is the arena, **Androscoggin Bank Colisée**. Its normalized graph concept, `androscoggin bank colis e`, appears in both passages and is also connected to the seated-capacity concept `3 677`.

However, the edge `home games -> androscoggin bank colis e` has weight 1. With best-path scoring and `top_n=3`, higher-scoring concepts such as `members`, `buffaloes`, and `boulder` take the available slots. Filtering replaces only `members` and still does not select the arena concept. Neither expansion method recovers the bridge. A useful concept can therefore be present in the graph but remain unavailable to retrieval because its selection score is too low.

### 5.2 `q_000010`: Both methods retrieve evidence for only one side of a comparison

**Question:** Are Local H and For Against both from the United States?

**Query concepts:** `local h`, `united states`

**Main expanded concepts:** `united kingdom`, `canada`, `president`

**Filtered expanded concepts:** `senate`, `fairfax county`, `1978`

**Relevant graph edges:** `local h -> american` (weight 1); `united states -> american` (weight 2)

| System | Recall@10 | MRR@10 | nDCG@10 |
|---|---:|---:|---:|
| BM25 baseline | 0.500 | 1.000 | 0.613 |
| Main expansion | 0.500 | 1.000 | 0.613 |
| Filtered expansion | 0.500 | 0.200 | 0.237 |

| Gold passage | Baseline rank | Main rank | Filtered rank |
|---|---:|---:|---:|
| `For Against::0` | 1 | 1 | 5 |
| `Local H::0` | 37 | 74 | 72 |

BM25 has lexical overlap with `Local H::0`, but treats the entity as the two unigrams `local` and `h`. Their contribution to the score does not bring the passage into the top 10; it ranks 37th. In the graph, `local h` is connected to `american` by an edge of weight 1, and `united states` is connected to `american` by an edge of weight 2. The graph does not merge these expressions or explicitly encode their semantic relationship. Under best-path scoring, the candidate score for `american` remains 2.

This score is below the scores of 7, 5, and 5 for `united kingdom`, `canada`, and `president`, respectively. Consequently, `american` is absent from the three main expansion concepts and cannot supply an additional match with the missing passage. `Local H::0` falls to rank 74. Filtered expansion also excludes the frequent concept `american`; its selected political concepts fail to recover Local H and move For Against from rank 1 to rank 5. This case illustrates the limits of using weak co-occurrence links to connect alternative expressions of the relation asked about.

## 6. Evidence sources

Paths below link to the original analyses and saved experimental records. Some historical analyses contain both English and Chinese.

- [Week 5 positive cases](../../case_studies/week5_positive_cases.md)
- [Week 5 negative cases](../../case_studies/week5_negative_cases.md)
- [Week 6 system cases](../../case_studies/week6_system_cases.md)
- [Week 5 top-10 analysis](../week5_query_expansion/week5_query_expansion_top10_analysis.md)
- [BM25 and expansion ablation results](../week6_ablation/)
- [Per-query metric changes](../week6_query_level_stability/week6_per_query_deltas.csv)
- [Query records](../../../data/processed/hotpotqa/queries.jsonl)
- [Gold passage judgments](../../../data/processed/hotpotqa/qrels.jsonl)
- [Paper results index](../../../PAPER_RESULTS.md)
