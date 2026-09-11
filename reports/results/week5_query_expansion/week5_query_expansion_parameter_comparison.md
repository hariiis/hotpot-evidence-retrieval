# Week 5 Query Expansion Parameter Comparison

## 实验目的

本实验系统比较 graph-based query expansion 的 `hop`、`top_n` 和 ranking strategy 对 BM25 retrieval 的影响。核心问题是：

1. Graph expansion 是否超过 BM25 baseline？
2. `1-hop` 和 `2-hop` 哪个更稳？
3. `top_n` 应该取多少？
4. `edge_weight_log_passage_count` 是否比 raw `edge_weight` 更好？

本报告使用修正后的 query-expansion scoring：同一个 candidate concept 被多条路径命中时，只保留最佳路径，不再累加多条路径分数。`hop=2` 的 path score 使用两条边的平均值再乘以 `hop_decay=0.5`：

```text
hop2_score = (edge_weight_1 + edge_weight_2) / 2 * hop_decay
```

最终排序保持为：

```python
ranked.sort(key=lambda item: (-item["score"], item["hop"], item["concept"]))
```

## 实验设置

固定设置：

- BM25 `k1 = 1.5`
- BM25 `b = 0.75`
- retrieval `top_k = 10`
- query set: `data/processed/hotpotqa/queries.jsonl`
- passage corpus: `data/processed/hotpotqa/passages.jsonl`
- qrels: `data/processed/hotpotqa/qrels.jsonl`
- query concepts: `data/processed/concepts/query_concepts.jsonl`
- concept graph: `data/processed/concept_graph.pkl`
- `hop_decay = 0.5`

实验矩阵：

| Experiment      | Hop | Top-n |
|---              |---: |---:   |
| BM25 baseline   | 0   | 0     |
| 1-hop expansion | 1   | 3     |
| 1-hop expansion | 1   | 5     |
| 1-hop expansion | 1   | 10    |
| 2-hop expansion | 2   | 3     |
| 2-hop expansion | 2   | 5     |
| 2-hop expansion | 2   | 10    |

汇总结果文件：

- `reports/results/week5_query_expansion/week5_query_expansion_results_edge_weight.csv`
- `reports/results/week5_query_expansion/week5_query_expansion_results_edge_weight_log_passage_count.csv`

## Expansion 行为检查

两种 strategy 下，coverage/数量行为相同：

| Hop | Top-n | avg_matched_graph_nodes | num_zero_matched_graph_nodes | avg_expanded_concepts | num_zero_expanded_concepts |
|---: |---:   |---:                     |---:                          |---:                   |---:                        |
| 0   | 0     | 4.090000                | 0                            | 0.000000              | 100                        |
| 1   | 3     | 4.090000                | 0                            | 3.000000              | 0                          |
| 1   | 5     | 4.090000                | 0                            | 5.000000              | 0                          |
| 1   | 10    | 4.090000                | 0                            | 10.000000             | 0                          |
| 2   | 3     | 4.090000                | 0                            | 3.000000              | 0                          |
| 2   | 5     | 4.090000                | 0                            | 5.000000              | 0                          |
| 2   | 10    | 4.090000                | 0                            | 10.000000             | 0                          |

因此，指标下降不能解释为 expansion 没有发生；所有非-baseline 配置都为每个 query 加满了指定数量的 expanded concepts。

## Edge Weight 结果

Delta 定义为 `expansion_metric - baseline_metric`。

| Hop | Hop decay | Top-n | Recall@10 | MRR@10   | nDCG@10  | Delta Recall@10 | Delta MRR@10 | Delta nDCG@10 |
|---: |---:       |---:   |---:       |---:      |---:      |---:             |---:          |---:           |
| 0   | 0.500000  | 0     | 0.632333  | 0.755694 | 0.585073 | 0.000000        | 0.000000     | 0.000000      |
| 1   | 0.500000  | 3     | 0.601500  | 0.626385 | 0.502265 | -0.030833       | -0.129309    | -0.082808     |
| 1   | 0.500000  | 5     | 0.601500  | 0.565841 | 0.479526 | -0.030833       | -0.189853    | -0.105547     |
| 1   | 0.500000  | 10    | 0.540667  | 0.499587 | 0.423297 | -0.091666       | -0.256107    | -0.161776     |
| 2   | 0.500000  | 3     | 0.571500  | 0.622524 | 0.488658 | -0.060833       | -0.133170    | -0.096415     |
| 2   | 0.500000  | 5     | 0.547333  | 0.582996 | 0.460909 | -0.085000       | -0.172698    | -0.124164     |
| 2   | 0.500000  | 10    | 0.494833  | 0.520147 | 0.414668 | -0.137500       | -0.235547    | -0.170405     |

`edge_weight` 的所有 expansion 配置都低于 BM25 baseline。`hop=1, top_n=3` 是 raw edge-weight 下最稳的 expansion 配置，但仍然是负 delta。`top_n=10` 明显更差，说明追加更多 concepts 会放大 query drift。

## Edge Weight Log Passage Count 结果

| Hop | Hop decay | Top-n | Recall@10 | MRR@10   | nDCG@10  | Delta vs Baseline Recall@10 | Delta vs Baseline MRR@10 | Delta vs Baseline nDCG@10 | Delta vs Edge Weight Recall@10 | Delta vs Edge Weight MRR@10 | Delta vs Edge Weight nDCG@10 |
|---: |---:       |---:   |---:       |---:      |---:      |---:                         |---:                      |---:                       |---:                            |---:                         |---:                          |
| 0   | 0.500000  | 0     | 0.632333  | 0.755694 | 0.585073 | 0.000000                    | 0.000000                 | 0.000000                  | 0.000000                       | 0.000000                    | 0.000000                     |
| 1   | 0.500000  | 3     | 0.591500  | 0.571246 | 0.470664 | -0.040833                   | -0.184448                | -0.114409                 | -0.010000                      | -0.055139                   | -0.031601                    |
| 1   | 0.500000  | 5     | 0.549833  | 0.505262 | 0.424133 | -0.082500                   | -0.250432                | -0.160940                 | -0.051667                      | -0.060579                   | -0.055393                    |
| 1   | 0.500000  | 10    | 0.524833  | 0.484702 | 0.408996 | -0.107500                   | -0.270992                | -0.176077                 | -0.015834                      | -0.014885                   | -0.014301                    |
| 2   | 0.500000  | 3     | 0.588167  | 0.560897 | 0.463151 | -0.044166                   | -0.194797                | -0.121922                 | 0.016667                       | -0.061627                   | -0.025507                    |
| 2   | 0.500000  | 5     | 0.532333  | 0.481095 | 0.407278 | -0.100000                   | -0.274599                | -0.177795                 | -0.015000                      | -0.101901                   | -0.053631                    |
| 2   | 0.500000  | 10    | 0.505667  | 0.413841 | 0.368659 | -0.126666                   | -0.341853                | -0.216414                 | 0.010834                       | -0.106306                   | -0.046009                    |

修正 scoring 后，`edge_weight_log_passage_count` 不再显示 hop-1 改善。对 `hop=1` 的三个 `top_n`，它相对 raw `edge_weight` 在 Recall@10、MRR@10、nDCG@10 上全部为负。说明旧结果中 specificity strategy 的正向表现受到 path accumulation 影响，不能继续作为主结论。

## 主要发现

1. **Graph expansion 仍未超过 BM25 baseline。**
   两种 strategy、所有 hop/top_n 配置都低于 baseline。

2. **best-path scoring 后，hop-1 结果比旧 run 更弱。**
   例如 `hop=1, top_n=5, edge_weight_log_passage_count` 从旧结果的 Recall@10 `0.617333`、MRR@10 `0.619718`、nDCG@10 `0.510217` 降到 `0.549833`、`0.505262`、`0.424133`。

3. **`edge_weight_log_passage_count` 不是当前 hop-1 的改进项。**
   在 hop-1 下，它比 raw `edge_weight` 更差，尤其 `top_n=5` 的 nDCG@10 低 `0.055393`。

4. **`hop-1, top_n=3` 是当前最稳的 expansion setting。**
   raw `edge_weight` 下 `hop=1, top_n=3` 是全部 expansion 配置里综合表现最好的一个，但仍低于 baseline。

5. **hop-2 经过平均和 decay 后仍不稳定。**
   hop-2 不再有边数加和的分数优势，但 MRR@10 和 nDCG@10 仍明显下降，说明远距离 concept 本身的 semantic drift 没有被 hop decay 解决。

## 总体结论

本轮重跑确认：之前 hop-1 结果偏乐观，主要因为同一 candidate concept 可以从多条路径累加得分。改为 best-path scoring 后，query expansion 的 negative result 更清楚。当前不应把 `edge_weight_log_passage_count, hop=1, top_n=5` 作为有效主设置；如果后续仍要使用 query expansion 做诊断，建议以 `hop=1, top_n=3, edge_weight` 作为较保守的对照，并把改进重点放在 source node reliability、candidate semantic relevance 和 query-specific filtering 上。
