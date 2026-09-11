# Week 6 Query Type Breakdown Summary

## 1. 实验简介

本实验将 per-query retrieval metrics 与 HotpotQA query type metadata 连接，分别汇总 `bridge` 和 `comparison` queries 的检索表现。比较方法为：

- BM25 baseline
- main expansion: `hop=1`, `top_n=3`, `edge_weight`
- filtered expansion: main expansion + top 1% `passage_count` filtering

本轮结果使用 corrected best-path scoring。Week 6 main expansion 已统一为 `hop=1, top_n=3, edge_weight`。

结果文件：

- Query type breakdown: `reports/results/week6_query_type_breakdown/week6_query_type_results.csv`
- Overall ablation results: `reports/results/week6_ablation/week6_ablation_results.csv`

## 2. 数据呈现

|          |                   Total (100)               |                   Bridge (79)               |              Comparison (21)              |
| Method   | Recall@5 | Recall@10 | MRR@10   | nDCG@10  | Recall@5 | Recall@10 | MRR@10   | nDCG@10  | Recall@5 | Recall@10 | MRR@10   | nDCG@10  |
|---       |---:      |---:       |---:      |---:      |---:      |---:       |---:      |---:      |---:      |---:       |---:      |---:      |
| baseline | 0.546500 | 0.632333  | 0.755694 | 0.585073 | 0.528270 | 0.620042  | 0.775141 | 0.579967 | 0.615079 | 0.678571  | 0.682540 | 0.604278 |
| main     | 0.469000 | 0.601500  | 0.626385 | 0.502265 | 0.456540 | 0.590506  | 0.656922 | 0.511138 | 0.515873 | 0.642857  | 0.511508 | 0.468884 |
| filtered | 0.473167 | 0.609000  | 0.596385 | 0.497250 | 0.470253 | 0.596835  | 0.625030 | 0.501347 | 0.484127 | 0.654762  | 0.488624 | 0.481838 |

相对 BM25 baseline 的 query-type delta：

| Method             | Query type | Num queries | Delta Recall@10 | Delta MRR@10 | Delta nDCG@10 |
|---                 |---         |---:         |---:             |---:          |---:           |
| main expansion     | bridge     | 79          | -0.029536       | -0.118219    | -0.068830     |
| main expansion     | comparison | 21          | -0.035714       | -0.171032    | -0.135394     |
| filtered expansion | bridge     | 79          | -0.023207       | -0.150111    | -0.078621     |
| filtered expansion | comparison | 21          | -0.023810       | -0.193915    | -0.122440     |

Filtering 相对 main expansion 的变化：

| Query type | Delta Recall@10 | Delta MRR@10 | Delta nDCG@10 |
|---         |---:             |---:          |---:           |
| bridge     | +0.006329       | -0.031892    | -0.009791     |
| comparison | +0.011905       | -0.022884    | +0.012954     |

## 3. 数据分析

### 3.1 bridge 是否比 comparison 更容易从 graph expansion 中受益？

当前结果不支持 graph expansion 对任一 query type 有整体收益。Main expansion 在 bridge 和 comparison 上均低于 BM25 baseline：

- `bridge`: Recall@10 下降 0.029536，MRR@10 下降 0.118219，nDCG@10 下降 0.068830。
- `comparison`: Recall@10 下降 0.035714，MRR@10 下降 0.171032，nDCG@10 下降 0.135394。

Comparison 的 rank-sensitive 指标下降更大，尤其是 nDCG@10；bridge 的下降较小，但仍不是整体收益。

### 3.2 comparison 是否更容易出现只改善一个 evidence hop 的情况？

仅凭本 query-type aggregate 不能直接回答这个问题。当前表格按 query type 汇总 Recall@5、Recall@10、MRR@10 和 nDCG@10，只能说明某类 query 的平均召回和排序变化，不能判断具体哪一个 gold evidence passage 被改善、哪一个被伤害。

从结果中只能观察到：comparison 的 MRR@10 和 nDCG@10 退化更明显，说明 comparison query 的排序质量可能更容易受到 expansion 噪声影响。如果真的想回答“expansion 是否只改善一个关键概念的 evidence、同时让另一个关键概念 evidence 排名下降”，需要做案例层面的 gold passage rank movement 计算。

### 3.3 filtering 对哪种 query 类型更有效？

Filtering 的作用是 mixed。它对 bridge 和 comparison 的 Recall@10 都有小幅提升，但 bridge 的 MRR@10 和 nDCG@10 下降；comparison 的 nDCG@10 小幅提升，MRR@10 下降。说明 top 1% passage-count filtering 可以让少量 additional evidence 进入 top-10，但也会扰动已有相关 passage 的排序。

### 3.4 样本数说明

本实验共有 79 条 bridge 和 21 条 comparison。Bridge 样本更多，结论更稳定；comparison 样本较少，因此关于 comparison 更敏感的判断应作为描述性观察。

## 4. 总结

Corrected best-path scoring 后，`hop=1, top_n=3, edge_weight` 是比旧 Week 6 main setting 更稳的 expansion 对照，但 bridge 和 comparison 都仍低于 BM25 baseline。Filtering 不是整体改进：它略微改善 Recall@10，却可能降低 MRR@10 和 nDCG@10。后续改进应优先关注 expanded concepts 是否与目标 evidence chain 对齐，而不是仅按 corpus frequency 做过滤。
