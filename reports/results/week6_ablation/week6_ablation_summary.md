# Week 6 Filtering Ablation Summary

## Setup

本实验比较三个固定设置：

| Experiment         | Hop | Top-n | Strategy    | Filtering |
|---                 |---: |---:   |---          |---        |
| BM25 baseline      | 0   | 0     | none        | off       |
| main expansion     | 1   | 3     | edge_weight | off       |
| filtered expansion | 1   | 3     | edge_weight | on        |

Filtering 规则固定为：在 expansion candidate selection 阶段过滤 `passage_count` 最高的 top 1% concepts。原始 concept graph 不删除、不修改。具体输出见 `reports/results/week6_ablation/week6_ablation_results.csv`。

本轮结果使用 corrected best-path scoring：同一个 candidate concept 被多条路径命中时保留最佳路径，不再累加。Week 6 的 main expansion 已统一为 corrected hop-1 实验中更稳的 `hop=1, top_n=3, edge_weight`；filtered expansion 也在这个 main expansion 基础上运行。

## Main Results

| Experiment         | Recall@5 | Recall@10 | MRR@10   | nDCG@10  | Delta Recall@10 | Delta MRR@10 | Delta nDCG@10 |
|---                 |---:      |---:       |---:      |---:      |---:             |---:          |---:           |
| BM25 baseline      | 0.546500 | 0.632333  | 0.755694 | 0.585073 | 0.000000        | 0.000000     | 0.000000      |
| main expansion     | 0.469000 | 0.601500  | 0.626385 | 0.502265 | -0.030833       | -0.129309    | -0.082808     |
| filtered expansion | 0.473167 | 0.609000  | 0.596385 | 0.497250 | -0.023333       | -0.159309    | -0.087823     |

## Findings

1. Filtering 是否优于未过滤的 main expansion？

结论是混合的。Filtering 使 Recall@10 从 0.601500 提升到 0.609000，Recall@5 也从 0.469000 提升到 0.473167；但 MRR@10 从 0.626385 下降到 0.596385，nDCG@10 从 0.502265 下降到 0.497250。也就是说，它能帮助少量 evidence 进入 cutoff，但会伤害一部分已召回 evidence 的排序。

2. Filtering 是否减少高频泛词进入 expanded concepts？

是。Filtered expansion 阻止 top 1% high-passage-count concepts 被选入 expanded concepts。当前 run 中有 79 条 query 的 selected concepts 因 filtering 发生变化；其中 18 条 nDCG@10 相对 main 改善，38 条不变，23 条下降。

3. Filtering 是否减少严重 query drift？

部分减少，但不稳定。Filtering 能修复少数由 high-frequency concepts 引起的 drift，例如 `q_000039` 和 `q_000031`；但它也可能删除虽泛但有用的 concepts，或补入新的错误 concepts，例如 `q_000010`、`q_000033` 和 `q_000079`。因此 filtering 不是 semantic relevance classifier。

4. Filtering 后是否仍然低于 BM25 baseline？

是。Filtered expansion 相对 baseline 仍低很多：Recall@10 低 0.023333，MRR@10 低 0.159309，nDCG@10 低 0.087823。

## Conclusion

改用 `hop=1, top_n=3, edge_weight` 后，main expansion 明显好于旧 Week 6 main setting，但仍低于 BM25 baseline。Top 1% `passage_count` filtering 是有用的 noise-control diagnostic ablation：它略微提高 recall，但没有带来 rank-sensitive 指标的整体收益。结论应表述为：filtering 可以揭示 high-frequency concept drift，但不足以解决 query expansion 的核心问题，核心问题仍是 expanded concepts 的 semantic relevance、source reliability 和 replacement concept selection。
