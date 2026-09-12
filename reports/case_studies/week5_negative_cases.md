# Week 5 Negative Cases: Graph Expansion

本报告解释 corrected best-path scoring 后，graph-based query expansion 在哪些 query 上失败。负例覆盖两类设置：

- `hop=1, top_n=5`：1-hop 下已经会被泛 source node 带偏。
- `hop=2, hop_decay=0.5, top_n=10`：2-hop 已经使用路径平均和 hop decay，但仍会引入远距离噪声。

Baseline 均为 `hop=0, top_n=0` 的 BM25 only。Rank 变化用同一个 BM25 retriever 对完整 passage corpus 重新排序得到。

Query concepts 中标注 `(unmatched)` 的 concept 没有 exact-match graph node，因此不会作为 expansion source。

## Case 1: `q_000034`

| Field | Value |
|---|---|
| Expansion setting | `hop=1`, `top_n=5`, `strategy=edge_weight_log_passage_count` |
| Query | Are Freakonomics and In the Realm of the Hackers both American documentaries? |
| Query concepts | `freakonomics`; `american`; `realm`; `hackers`; `american documentaries` (unmatched) |
| Expanded concepts | `american animated television series`, `actor`, `nicolas cage`, `american comedy television series`, `american lawyer` |
| Gold evidence | `Freakonomics (film)::0`; `In the Realm of the Hackers::0` |
| Baseline top-5 | `Birthday Honours::3`; `In the Realm of the Hackers::0`; `Freakonomics (film)::0`; `The Longer We Make Love::3`; `Chris Menges::1` |
| Expansion top-5 | `It Could Happen to You (1994 film)::0`; `Evicted!::1`; `Iron Man (TV series)::0`; `Web Weirdos::0`; `Andy's Ancestry::0` |
| Metric change | Recall@10 `1.000 -> 0.000`; MRR@10 `0.500 -> 0.000`; nDCG@10 `0.693 -> 0.000` |
| Gold rank change | `In the Realm of the Hackers::0`: `2 -> 26`; `Freakonomics (film)::0`: `3 -> 34` |

**原因分析。** `american` 作为泛 source node 产生 entertainment-oriented neighbors，把 documentary comparison 带向 actor/TV/film pages。错误 concepts 不需要 2-hop 就能出现，说明 hop-1 已经足以产生严重 query drift。

## Case 2: `q_000057`

| Field | Value |
|---|---|
| Expansion setting | `hop=1`, `top_n=5`, `strategy=edge_weight_log_passage_count` |
| Query | D1NZ is a series based on what oversteering technique? |
| Query concepts | `d1nz`; `series`; `oversteering technique` (unmatched) |
| Expanded concepts | `dc entertainment`, `warner bros`, `david slack`, `dc nation's`, `dc nation's new teen titans shorts` |
| Gold evidence | `D1NZ::0`; `Drifting (motorsport)::0` |
| Baseline top-5 | `D1NZ::0`; `Raaz Pichhle Janam Ka::0`; `Rising Star (France)::0`; `D1NZ::1`; `List of The Office (U.S. TV series) characters::0` |
| Expansion top-5 | `Teen Titans (season 1)::1`; `Teen Titans (season 4)::1`; `List of Teen Titans Go! episodes::2`; `List of Teen Titans episodes::1`; `Teen Titans Go! (TV series)::2` |
| Metric change | Recall@10 `0.500 -> 0.000`; MRR@10 `1.000 -> 0.000`; nDCG@10 `0.613 -> 0.000` |
| Gold rank change | `D1NZ::0`: `1 -> 14`; `Drifting (motorsport)::0`: `42 -> 73` |

**原因分析。** 关键概念 `oversteering technique` 没有匹配到 graph node，expansion 只能从 `series` 等泛节点扩展，结果进入 Teen Titans production cluster。这个失败来自 source concept coverage 和 source reliability，而不是 hop-2。

## Case 3: `q_000051`

| Field | Value |
|---|---|
| Expansion setting | `hop=1`, `top_n=5`, `strategy=edge_weight_log_passage_count` |
| Query | Which year and which conference was the 14th season for this conference as part of the NCAA Division that the Colorado Buffaloes played in with a record of 2-6 in conference play? |
| Query concepts | `14th season`; `ncaa division`; `colorado`; `2 6`; `conference`; `colorado buffaloes`; `record`; `conference play` (unmatched) |
| Expanded concepts | `university colorado`, `boulder`, `fbs`, `men`, `university` |
| Gold evidence | `2009 Colorado Buffaloes football team::0`; `2009 Colorado Buffaloes football team::2`; `2009 Big 12 Conference football season::0` |
| Baseline top-5 | `2009 Colorado Buffaloes football team::2`; `2009 Big 12 Conference football season::0`; `2009 Colorado Buffaloes football team::0`; `1989 Colorado Buffaloes football team::0`; `2011 Colorado Buffaloes football team::0` |
| Expansion top-5 | `2012 Colorado Buffaloes football team::0`; `2011 Colorado Buffaloes football team::0`; `2014 Colorado Buffaloes football team::0`; `2015 Colorado Buffaloes football team::0`; `2009 Big 12 Conference football season::0` |
| Metric change | Recall@10 `1.000 -> 1.000`; MRR@10 `1.000 -> 0.200`; nDCG@10 `1.000 -> 0.497` |
| Gold rank change | `2009 Colorado Buffaloes football team::2`: `1 -> 8`; `2009 Big 12 Conference football season::0`: `2 -> 5`; `2009 Colorado Buffaloes football team::0`: `3 -> 6` |

**原因分析。** Recall@10 没有下降，但所有 gold passages 都被推到更低 rank。Expanded concepts 把 query 从 2009 Big 12 football season 拉向 general Colorado / university / FBS terms，损害 ranking quality。这个 case 说明只看 Recall@10 会低估 expansion 的伤害。

## Case 4: `q_000078`

| Field | Value |
|---|---|
| Expansion setting | `hop=2`, `hop_decay=0.5`, `top_n=10`, `strategy=edge_weight_log_passage_count` |
| Query | Alvaro Mexia had a diplomatic mission with which tribe of indigenous people? |
| Query concepts | `alvaro mexia`; `diplomatic mission`; `indigenous people` (unmatched) |
| Expanded concepts | `embassy`, `receiving state`, `people's republic`, `people's republic china`, `nairobi`, `republic`, `good works`, `orders`, `queen elizabeth ii`, `citizens` |
| Gold evidence | `Alvaro Mexia::0`; `Alvaro Mexia::1`; `Indigenous peoples of Florida::2` |
| Baseline top-5 | `Alvaro Mexia::0`; `Alvaro Mexia::1`; `Diplomatic mission::1`; `List of diplomatic missions of Azerbaijan::3`; `Diplomatic mission::0` |
| Expansion top-5 | `1965 Birthday Honours::0`; `2013 Birthday Honours::0`; `2014 Birthday Honours::0`; `2015 Birthday Honours::0`; `2016 Birthday Honours::0` |
| Metric change | Recall@10 `0.667 -> 0.000`; MRR@10 `1.000 -> 0.000`; nDCG@10 `0.765 -> 0.000` |
| Gold rank change | `Alvaro Mexia::0`: `1 -> 19`; `Alvaro Mexia::1`: `2 -> 25`; `Indigenous peoples of Florida::2`: `2538 -> 2584` |

**原因分析。** Hop-2 的 average + decay 修复了分数尺度问题，但没有解决 semantic drift。`diplomatic mission` 相关路径扩到 embassy/republic/honours cluster，使原本 rank 1/2 的 Alvaro Mexia evidence 全部跌出 top-10。

## 负例总结

常见失败原因：

1. **泛 source node 导致主题漂移。** `american`、`series`、`conference`、`diplomatic mission` 等 source nodes 会产生 lexical matching 很强但语义错误的 candidates。
2. **best-path scoring 暴露了旧结果的乐观偏差。** 不再累加路径后，hop-1 aggregate 指标明显下降，说明旧的正向趋势部分来自 unintended multi-path boosting。
3. **top_n 过大会放大噪声。** 在 `top_n=10` 下，tail concepts 更容易覆盖原始 query 中真正重要的实体和约束。
4. **hop-2 decay 不能单独保证可靠性。** 路径平均和 `hop_decay=0.5` 消除了长度优势，但远距离 concept 仍可能语义错误。

当前结论是：query expansion 的主要问题不是 coverage 不足，而是 expanded concept 的 semantic relevance 和 source reliability 不够。后续改进应优先控制 source node 和 candidate quality，而不是恢复分数累加或继续扩大 hop/top_n。
