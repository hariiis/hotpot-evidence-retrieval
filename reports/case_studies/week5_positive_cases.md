# Week 5 Positive Cases: Graph Expansion

本报告解释 corrected best-path scoring 后，graph-based query expansion 仍然有效的少数 query。主比较配置为：

- Baseline: `hop=0, top_n=0`, BM25 only
- Expansion: `hop=1, top_n=3, strategy=edge_weight`
- Rank 变化：用同一个 BM25 retriever 对完整 passage corpus 重新排序得到，不只依赖保存的 top-10。

需要注意：该配置是当前 corrected hop-1 实验中更稳的 expansion 设置，但 aggregate metrics 仍低于 BM25 baseline。本文件只分析少数 query-level 改善案例。

## Case 1: `q_000033`

| Field | Value |
|---|---|
| Query | Which French ace pilot and adventurer fly L'Oiseau Blanc |
| Expanded concepts | `english`, `8 1927`, `chief` |
| Gold evidence | `Charles Nungesser::0`; `L'Oiseau Blanc::1` |
| Baseline top-5 | `W. E. Johns::1`; `François Coli::0`; `Charles Nungesser::0`; `Gervais Raoul Lufbery::0`; `Georges Madon::0` |
| Expansion top-5 | `Charles Nungesser::0`; `François Coli::0`; `W. E. Johns::1`; `L'Oiseau Blanc::0`; `Gervais Raoul Lufbery::0` |
| Metric change | Recall@10 `0.500 -> 0.500`; MRR@10 `0.333 -> 1.000`; nDCG@10 `0.307 -> 0.613` |
| Gold rank change | `Charles Nungesser::0`: `3 -> 1`; `L'Oiseau Blanc::1`: `26 -> 50` |

**原因分析。** Expansion 明显改善首个 relevant passage 的排序，使 `Charles Nungesser::0` 从 rank 3 升到 rank 1。关键原因是原 query 已经包含 `French ace pilot` 和 `adventurer`，而 `Charles Nungesser::0` 正好是高度词面匹配的 biography sentence；扩展词里的 `8 1927` 又补上了该句中的时间线索，进一步把这个 passage 和其他飞行员/冒险者候选区分开。换句话说，expansion 没有发现新的 answer entity，而是强化了已经接近正确的 Nungesser passage。

但这个改善是单侧的。`L'Oiseau Blanc::1` 的核心内容是 aircraft 被 Charles Nungesser 和 François Coli 驾驶，真正有用的线索应更接近 aircraft/title 或两位飞行员关系；当前 top-3 concepts 中的 `english`、`8 1927`、`chief` 对这条 aircraft sentence 帮助有限，甚至会引入其他英文/职位/日期相关页面。因此第二个 evidence hop 从 rank 26 降到 rank 50。这说明该 case 是 rank-sensitive positive case，而不是完整 recall positive case。

## Case 2: `q_000060`

| Field | Value |
|---|---|
| Query | Are both Cypress and Ajuga genera? |
| Expanded concepts | `cupressaceae`, `cupressus`, `family cupressaceae` |
| Gold evidence | `Cypress::0`; `Ajuga::0` |
| Baseline top-5 | `Cypress-pine::0`; `Ajugeae::0`; `Cupressus::0`; `Libocedrus::1`; `Cedrol::0` |
| Expansion top-5 | `Cupressus::0`; `Cypress-pine::0`; `Pilgerodendron::0`; `Cedrol::0`; `Cypress::0` |
| Metric change | Recall@10 `0.000 -> 0.500`; MRR@10 `0.000 -> 0.200`; nDCG@10 `0.000 -> 0.237` |
| Gold rank change | `Cypress::0`: `20 -> 5`; `Ajuga::0`: `25 -> 13` |

**原因分析。** Expansion 补入了 Cypress 一侧相关的 taxonomy concepts，使 `Cypress::0` 进入 top-5。`Cypress::0` 的句子直接说 Cypress 属于 `family Cupressaceae`，因此 `cupressaceae`、`cupressus`、`family cupressaceae` 都会显著增强该 passage 的 BM25 匹配；这些词比原 query 中单独的 `Cypress` 更具体，能把真正的 taxonomy evidence 从 Cypress-pine、Cupressus 等相邻页面中推上来。

这个 case 同时暴露 comparison query 的 entity-balance 问题。问题问的是 Cypress 和 Ajuga 是否都为 genera，但 top-3 raw edge-weight 全部偏向 Cypress/Cupressaceae 侧，没有选入 Ajuga 侧最有用的 `lamiaceae` 或通用判断词 `genera`。所以 `Ajuga::0` 仍在 top-10 外。这里的“为什么”不是 graph 完全无效，而是 top-3 budget 被一个 entity 消耗掉，导致 expansion 只改善一个关键概念的 evidence。

## Case 3: `q_000049`

| Field | Value |
|---|---|
| Query | Are Ferocactus and Silene both types of plant? |
| Expanded concepts | `flowering plant`, `species`, `caryophyllaceae` |
| Gold evidence | `Ferocactus::0`; `Silene::0` |
| Baseline top-5 | `Sex determination in Silene::0`; `Silene tomentosa::0`; `Silene antirrhina::0`; `Silene stenophylla::0`; `Silene conoidea::0` |
| Expansion top-5 | `Silene stenophylla::0`; `Silene tomentosa::0`; `Silene antirrhina::0`; `Sex determination in Silene::0`; `Silene conoidea::0` |
| Metric change | Recall@10 `0.000 -> 0.500`; MRR@10 `0.000 -> 0.167`; nDCG@10 `0.000 -> 0.218` |
| Gold rank change | `Silene::0`: `19 -> 6`; `Ferocactus::0`: `13 -> 20` |

**原因分析。** `flowering plant`、`species` 和 `caryophyllaceae` 增强了 Silene 侧的 lexical matching，使 `Silene::0` 进入 top-10。原因很直接：`Silene::0` 的 gold sentence 是 “Silene is a genus of flowering plants in the family Caryophyllaceae”，expanded concepts 几乎逐字覆盖了这条 sentence 的判别性短语。BM25 因此更容易把 `Silene::0` 从一组 Silene 相关但非 gold 的页面中识别出来。

但 expansion 对 Ferocactus 侧没有对应帮助。`Ferocactus::0` 的关键线索是 cactus/cacti、barrel-shaped、spines、flowers，而当前 top-3 concepts 没有补入这些 Ferocactus-specific terms；`species` 和 `flowering plant` 反而更容易强化泛植物或 Silene family 相关页面。结果是 `Silene::0` 上升，`Ferocactus::0` 从 rank 13 降到 rank 20。因此这是不完整的 comparison 正例：query-level 指标改善，但机制上只帮了一个 entity。

## Case 4: `q_000026`

| Field | Value |
|---|---|
| Query | Who was the writer of These Boots Are Made for Walkin' and who died in 2007? |
| Expanded concepts | `nancy sinatra`, `producer`, `song` |
| Gold evidence | `These Boots Are Made for Walkin'::0`; `Lee Hazlewood::0` |
| Baseline top-5 | `Boots (EP)::0`; `These Boots Are Made for Walkin'::0`; `Boots (album)::3`; `Nancy Sinatra::1`; `Kon Kan::1` |
| Expansion top-5 | `Boots (EP)::0`; `These Boots Are Made for Walkin'::0`; `Nancy Sinatra::1`; `Boots (album)::3`; `Kon Kan::1` |
| Metric change | Recall@10 `0.500 -> 1.000`; MRR@10 `0.500 -> 0.500`; nDCG@10 `0.387 -> 0.571` |
| Gold rank change | `These Boots Are Made for Walkin'::0`: `2 -> 2`; `Lee Hazlewood::0`: `106 -> 9` |

**原因分析。** Expansion 保留了已强召回的 song evidence，同时把 writer-side evidence `Lee Hazlewood::0` 从 rank 106 拉入 top-10。这里最重要的词是 `nancy sinatra`、`producer` 和 `song`：`These Boots Are Made for Walkin'::0` 直接包含 “written by Lee Hazlewood and recorded by Nancy Sinatra”，而 `Lee Hazlewood::0` 又包含 “songwriter”、“record producer” 和 “Nancy Sinatra”。这些词把 song page 和 person page 连成同一个 lexical neighborhood。

原 query 中有 `writer` 和 `2007`，但没有 `Nancy Sinatra` 或 `producer`，所以 BM25 很难从全 corpus 中直接找到 Lee Hazlewood biography。Expansion 补入的 concepts 提供了 bridge evidence 的上下文：Lee Hazlewood 不只是“died in 2007”的人，也是与 Nancy Sinatra/song/producer 强相关的人。因此第二个 evidence hop 被拉入 top-10。首个 relevant passage rank 没变，说明收益来自补足 bridge hop，而不是简单提升已有 top passage。

## Case 5: `q_000075`

| Field | Value |
|---|---|
| Query | Robert Suettinger was the national intelligence officer under which former Governor of Arkansas? |
| Expanded concepts | `governor`, `1977 1979`, `1979 1981` |
| Gold evidence | `Robert Suettinger::0`; `Bill Clinton::0`; `Bill Clinton::1` |
| Baseline top-5 | `Robert Suettinger::0`; `Robert Suettinger::1`; `National Intelligence Cross::0`; `Peter W. Smith::3`; `Ground Intelligence Officer::0` |
| Expansion top-5 | `Robert Suettinger::0`; `Bill Clinton::1`; `Bill Clinton::2`; `Robert Suettinger::1`; `National Intelligence Cross::0` |
| Metric change | Recall@10 `0.667 -> 0.667`; MRR@10 `1.000 -> 1.000`; nDCG@10 `0.611 -> 0.765` |
| Gold rank change | `Robert Suettinger::0`: `1 -> 1`; `Bill Clinton::1`: `9 -> 2`; `Bill Clinton::0`: `2371 -> 2380` |

**原因分析。** Expansion 没有增加 top-10 recall，但把已有 top-10 的 `Bill Clinton::1` 从 rank 9 提升到 rank 2。原因是扩展词 `governor`、`1977 1979`、`1979 1981` 与 `Bill Clinton::1` 的 sentence 高度对齐：该句明确说明 Clinton 在担任总统前曾任 Arkansas governor，并列出任期 `1979 to 1981` 和 `1983 to 1992`。这些词把 governor-of-Arkansas 这一 answer-defining evidence 从 Clinton 的一般 biography 信息中凸显出来。

与此同时，`Robert Suettinger::0` 本来已经在 rank 1，因为原 query 直接包含 `Robert Suettinger` 和 `national intelligence officer`，不需要 expansion 才能召回。Expansion 的作用是把第二跳 Clinton/governor evidence 提前，而不是发现新的 Suettinger evidence。`Bill Clinton::0` 仍然很远，也说明不是所有 Clinton passages 都受益；真正受益的是包含 governor 任期信息的具体 evidence sentence。

## 正例总结

修正 scoring 并切换到 `hop=1, top_n=3, edge_weight` 后，positive cases 更局部。有效情况主要有两类：

1. Expansion 补出原 query 缺失的 entity/type clue，使一个 evidence hop 进入 top-10，例如 `q_000026`、`q_000060` 和 `q_000049`。
2. Expansion 改善已有 relevant passage 的排序，例如 `q_000033` 和 `q_000075`。

多数正例仍是不完整的：它们常只改善一个 evidence hop 或只改善排序，而不是稳定提高所有 gold passages 的 rank。这解释了为什么 aggregate metrics 仍然低于 BM25 baseline。
