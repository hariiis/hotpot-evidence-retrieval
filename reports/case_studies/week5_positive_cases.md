# Week 5 Positive Cases: Graph Expansion

本报告基于当前 best-path scoring 结果重新筛选 graph-based query expansion 的正例。主比较配置为：

- Baseline: `hop=0, top_n=0`, BM25 only
- Expansion: `hop=1, top_n=3, strategy=edge_weight`
- BM25: `k1=1.5, b=0.75, top_k=10`

Query concepts 中标注 `(unmatched)` 的 concept 没有 exact-match graph node，因此不会作为 expansion source。

## 正例筛选标准

为避免把单项改善同时伴随其他指标下降的案例称为正例，本报告采用 metric-level Pareto improvement 标准：Recall@5、Recall@10、MRR@10 和 nDCG@10 均不下降，且至少一项严格提高。案例同时报告所有 gold passages 的 full-corpus rank movement，不把局部收益表述为所有 evidence 都改善。

100 条 query 中有 11 条满足 metric-level Pareto improvement，但只有 `q_000060` 一条在四项指标上都严格提高。若只要求 Recall@10、MRR@10 和 nDCG@10 同时严格提高，也只有 `q_000049` 和 `q_000060`，而且两者都只召回 comparison 的一侧。因此，下列三例分别代表：唯一的 strict all-metric gain、完整 evidence-chain recall gain，以及 expanded relation concepts 将新 evidence 拉入 top-10 的典型案例。

| Query ID | Type | Positive pattern | Recall@5 | Recall@10 | MRR@10 | nDCG@10 |
|---|---|---|---|---|---|---|
| `q_000060` | Comparison | Strict all-metric gain | `0.000 -> 0.500` | `0.000 -> 0.500` | `0.000 -> 0.200` | `0.000 -> 0.237` |
| `q_000026` | Bridge | Complete evidence-chain recall gain | `0.500 -> 0.500` | `0.500 -> 1.000` | `0.500 -> 0.500` | `0.387 -> 0.571` |
| `q_000046` | Bridge | New relation evidence recovered | `0.500 -> 0.500` | `0.500 -> 0.750` | `1.000 -> 1.000` | `0.586 -> 0.698` |

## Case 1: `q_000060`

**Question:** Are both Cypress and Ajuga genera?

**Query concepts:** `cypress`, `ajuga`, `cypress ajuga genera` (unmatched)

**Expanded concepts:** `cupressaceae`, `cupressus`, `family cupressaceae`

| Gold passage | Baseline rank | Expansion rank |
|---|---:|---:|
| `Cypress::0` | >10 | 5 |
| `Ajuga::0` | >10 | >10 |

`cupressaceae`、`cupressus` 和 `family cupressaceae` 与 Cypress 的 taxonomy description 直接重合，使 `Cypress::0` 进入 rank 5。这是唯一一条 Recall@5、Recall@10、MRR@10 和 nDCG@10 全部严格提高的 query。

不过，这仍不是完整的 comparison success。三个 expansion slots 都来自 Cypress 一侧，`Ajuga::0` 仍在 top-10 外。该案例证明 graph signal 可以提供有效的 taxonomy clues，但也显示 candidate budget 需要在两个 comparison entities 之间保持平衡。

## Case 2: `q_000026`

**Question:** Who was the writer of These Boots Are Made for Walkin' and who died in 2007?

**Query concepts:** `boots walkin`, `2007`, `writer`, `boots`, `walkin`

**Expanded concepts:** `nancy sinatra`, `producer`, `song`

| Gold passage | Baseline rank | Expansion rank |
|---|---:|---:|
| `These Boots Are Made for Walkin'::0` | 2 | 2 |
| `Lee Hazlewood::0` | >10 | 9 |

BM25 已经找到歌曲页面，但没有把 Lee Hazlewood 的 biography 排进 top-10。`nancy sinatra`、`producer` 和 `song` 同时出现在歌曲与人物关系中，为原 query 补充了 bridge context，使 `Lee Hazlewood::0` 进入 rank 9，同时保持首条 gold passage 在 rank 2。

该案例的 Recall@10 从 0.500 提升到 1.000，nDCG@10 从 0.387 提升到 0.571，Recall@5 和 MRR@10 均不下降。与只提升一个已召回 passage 的案例相比，它更直接说明 graph expansion 可以补回缺失的 evidence hop。

## Case 3: `q_000046`

**Question:** A medieval fortress in Dirleton, East Lothian, Scotland borders on the south side of what coastal area?

**Query concepts:** `dirleton`, `east lothian`, `scotland`, `medieval fortress`, `scotland borders` (unmatched), `south`, `coastal area`

**Expanded concepts:** `east`, `north`, `west`

| Gold passage | Baseline rank | Expansion rank |
|---|---:|---:|
| `Yellowcraigs::0` | 3 | 3 |
| `Yellowcraigs::1` | 2362 | 2388 |
| `Yellowcraigs::2` | 20 | 10 |
| `Dirleton Castle::0` | 1 | 1 |

BM25 已经找到 fortress page 和 Yellowcraigs 的概述，但没有把描述四个边界方向的 `Yellowcraigs::2` 排入 top-10。Expansion 加入 `east`、`north` 和 `west` 后，这三个词与该 gold sentence 中的边界关系直接重合，使其从 rank 20 升到 rank 10。

该案例的 Recall@10 从 0.500 提升到 0.750，nDCG@10 从 0.586 提升到 0.698，Recall@5 和 MRR@10 保持不变。`Yellowcraigs::1` 从 rank 2362 降到 2388，说明它不是所有 gold passages 都改善；但新增 directional concepts 与进入 top-10 的 relation evidence 存在清楚、可检查的对应，比仅对已召回 passage 做小幅重排更能体现 expansion 的作用。

## 正例总结

当前结果不支持“存在多个所有指标都严格提高的全面正例”这一更强说法：四项指标全部严格提高的 query 只有 `q_000060`。更稳妥的 evidence-based conclusion 是：

1. Graph expansion 可以补回缺失的 bridge evidence，例如 `q_000026`。
2. Graph expansion 可以补充原 query 未覆盖的 relation wording，使新的 evidence passage 进入 top-10，例如 `q_000046`。
3. 即使所有指标都提高，comparison query 仍可能只改善一个 entity，例如 `q_000060`。
4. 正例成立的共同条件是 expanded concepts 与具体 evidence wording 对齐，并且没有形成足以压低其他 gold passages 的竞争。
