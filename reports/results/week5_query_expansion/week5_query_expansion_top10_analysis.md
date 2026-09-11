# Week 5 Query Expansion Top-10 Manual Analysis

## 检查范围

- Trace 机器读取文件: `data/results/query_expansion_trace_top10.jsonl`
- Trace 可读 Markdown: `reports/results/week5_query_expansion/query_expansion_trace_top10_readable.md`
- 标注机器读取文件: `data/results/query_expansion_trace_top10_labeled.jsonl`
- 标注可读 Markdown: `reports/results/week5_query_expansion/query_expansion_trace_top10_labeled_readable.md`
- Query 范围: `q_000001` 到 `q_000010`
- Expansion 配置: `hop=1`, `top_n=3`, `strategy=edge_weight`
- Scoring: 同一个 candidate concept 被多条路径命中时保留最佳路径，不再累加。
- K/U/N 标注检查: 重新生成 `top_n=3` trace 后，`gold_concepts` 中已有 K/U/N 标签没有变化；变化只来自 `expanded_concepts` 和 `expanded_gold_overlap`。

本文件分析的是 1-hop raw edge-weight manual trace；它不是 hop-2 结果，也不是 `edge_weight_log_passage_count` 结果。

## 总体结论

best-path scoring 和 `top_n=3` 下，top-10 manual trace 仍然显示 graph expansion 不稳定。10 条 query 中只有 `q_000001` 明确扩到核心判断属性 `american`；`q_000004` 和 `q_000009` 有若干 useful overlap；其余 query 多数没有扩到关键 bridge entity 或 answer-bearing concepts，并且常引入年份、泛词、政治/娱乐/体育主题噪声。

和旧 trace 相比，一个重要变化是多路径命中不再把同一 candidate 的 score 堆高。例如 `q_000001` 中 `american` 的 score 从旧结果中的累加分数降到 best-path score。把 `top_n` 从 5 降到 3 后，部分后排噪声被移除，但排序问题仍然存在：具体关键实体经常没有进入 top-3，泛 source node 仍会带来强噪声。

## 逐条分析

| Query | 判断 | 说明 |
|---|---|---|
| `q_000001` | 基本合理 | 扩展词 `american` 命中 comparison 的核心国籍属性；`c robert cargill` 和 `1960s` 对判断帮助弱。 |
| `q_000002` | 不合理 | top-3 扩展词为 `soundtrack`、`boy`、`life`，没有命中 `shirley temple`、`chief`、`protocol` 等关键概念。 |
| `q_000003` | 不合理 | 扩展到 `assistant secretaries`、`united states`、`1917`，完全偏离 Animorphs / Hork-Bajir evidence chain。 |
| `q_000004` | 部分合理 | `esma sultan`、`ottoman`、`18th century` 有帮助，但仍缺少 neighborhood 判断所需的 `fatih`、`ortak y neighborhood` 等关键地点。 |
| `q_000005` | 不合理 | 扩展词 `national intelligence`、`producer`、`american` 没有补出 `adriana trigiani`、`greenwich village` 或 `film director`。 |
| `q_000006` | 弱相关 | `2013`、`2014` 与 gold concepts 有 overlap，但没有扩到 `winner` 或 `yg entertainment`。 |
| `q_000007` | 不合理 | 扩展到 `american`、`american rapper`、`method man`，偏离 Aladin / management consulting chain。 |
| `q_000008` | 不合理 | `members`、`buffaloes`、`boulder` 明显来自体育/学校噪声，未接近 arena capacity evidence。 |
| `q_000009` | 部分合理 | `american` 和 `juergen teller` 有 gold overlap，`film` 是泛词；但问题问 older，关键应是出生日期，当前没有扩出。 |
| `q_000010` | 不合理 | 扩到 `united kingdom`、`canada`、`president`，没有强化 United States 判断，反而引入其他国家和政治词。 |

## 改进建议

1. 对泛 source node 做约束。`person`、`set`、`film`、`people`、`united states`、`series` 这类 source 很容易产生高 lexical overlap 但语义错误的 neighbors。
2. 优先保留具体多词实体和题目目标属性。当前失败多来自没有扩出 `shirley temple`、`yg entertainment`、`androscoggin bank colisee` 等关键实体。
3. 不建议恢复无界累加。多路径累加会把“可由多个 source 触达”混入 score，本轮实验显示它会乐观化 hop-1 指标。若要利用 multi-source support，应作为单独、受限的 reranking feature 重新实验。
4. 在当前 scoring 下，`top_n=3` 比 `top_n=5/10` 更值得作为诊断设置，因为它减少噪声词直接进入 BM25 query 的机会。

## 下一步

继续保留 trace 诊断字段和 K/U/N 标注，但后续应把重点放在 source reliability、candidate semantic specificity、entity balance 上，而不是扩大 hop 或恢复 path accumulation。
