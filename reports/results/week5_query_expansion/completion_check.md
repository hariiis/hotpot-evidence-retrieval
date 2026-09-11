# Week 5 Query Expansion Completion Check

## Scope

- Baseline run: `reports/results/week5_query_expansion/hop0_top0/`
- Corrected default expansion run: `reports/results/week5_query_expansion/hop1_top3/`
- Previous main expansion run: `reports/results/week5_query_expansion/hop1_top5/`
- Specificity baseline-label run: `reports/results/week5_query_expansion/hop0_top0_edge_weight_log_passage_count/`
- Specificity default-comparison run: `reports/results/week5_query_expansion/hop1_top3_edge_weight_log_passage_count/`
- Specificity expansion run: `reports/results/week5_query_expansion/hop1_top5_edge_weight_log_passage_count/`
- Query file: `data/processed/hotpotqa/queries.jsonl`
- Week 2 BM25 reference: `data/results/bm25_top10.jsonl`

This check uses the corrected query-expansion scoring: if the same candidate concept is reached by multiple paths, the candidate keeps the best path score rather than accumulating path scores.

## Checks

1. Runs have the same query count: Pass

`hop0_top0`, `hop1_top3`, `hop1_top5`, `hop0_top0_edge_weight_log_passage_count`, `hop1_top3_edge_weight_log_passage_count`, and `hop1_top5_edge_weight_log_passage_count` each contain 100 `topk.jsonl` records and 100 `per_query.csv` rows. The expansion runs each also contain 100 `expansion_traces.jsonl` records.

2. Every query has retrieval results: Pass

All four runs have 0 empty result lists, and every `topk.jsonl` record contains 10 retrieved passages.

3. Baseline matches Week 2 BM25: Pass

`hop0_top0/topk.jsonl` has the same passage-ranking order as `data/results/bm25_top10.jsonl`; remaining score differences are only floating-point precision noise.

4. Expansion traces explain new concepts: Pass

`hop0_top0` has 0 changed queries and 0 expanded concept lists, as expected for `hop=0, top_n=0`. `hop1_top3`, `hop1_top5`, `hop1_top3_edge_weight_log_passage_count`, and `hop1_top5_edge_weight_log_passage_count` each have 100 changed queries and 100 traces with `expanded_concepts`.

5. Summary equals per-query simple average: Pass

For all four runs, `summary.csv` matches the simple average of `per_query.csv` metrics up to CSV rounding.

6. Specificity strategy changes only candidate ranking: Pass

The `edge_weight_log_passage_count` strategy uses the same candidate pool as `edge_weight`; it changes only the ranking score:

```text
score = best_path_score / log(2 + candidate_passage_count)
```

7. `hop=0, top_n=0` is strategy-invariant: Pass

`hop0_top0` and `hop0_top0_edge_weight_log_passage_count` have identical metrics, because no expansion candidates are collected when `hop=0` or `top_n=0`.

## Metrics

| Run                                             | Strategy                        | Recall@5 | Recall@10 | MRR@10   | nDCG@10  |
|---                                              |---                              |---:      |---:       |---:      |---:      |
| `hop0_top0`                                     | `edge_weight`                   | 0.546500 | 0.632333  | 0.755694 | 0.585073 |
| `hop0_top0_edge_weight_log_passage_count`       | `edge_weight_log_passage_count` | 0.546500 | 0.632333  | 0.755694 | 0.585073 |
| `hop1_top3`                                     | `edge_weight`                   | 0.469000 | 0.601500  | 0.626385 | 0.502265 |
| `hop1_top3_edge_weight_log_passage_count`       | `edge_weight_log_passage_count` | 0.420667 | 0.591500  | 0.571246 | 0.470664 |
| `hop1_top5`                                     | `edge_weight`                   | 0.449000 | 0.601500  | 0.565841 | 0.479526 |
| `hop1_top5_edge_weight_log_passage_count`       | `edge_weight_log_passage_count` | 0.429000 | 0.549833  | 0.505262 | 0.424133 |

## Corrected Default Setting Check

Under corrected best-path scoring, the better conservative default is `hop=1, top_n=3, strategy=edge_weight`. It does not beat BM25 baseline, but among the checked hop-1 settings it has the strongest rank-sensitive metrics:

- `hop1_top3` and `hop1_top5` tie on Recall@10 at `0.601500`.
- `hop1_top3` has higher MRR@10 than `hop1_top5`: `0.626385` vs `0.565841`.
- `hop1_top3` has higher nDCG@10 than `hop1_top5`: `0.502265` vs `0.479526`.

The specificity strategy is now a secondary ablation rather than the recommended default. Compared with raw `edge_weight`, `edge_weight_log_passage_count` lowers all four summary metrics under both the corrected `top_n=3` default comparison and the old `top_n=5` main setting:

| Comparison                                      | Recall@5  | Recall@10 | MRR@10    | nDCG@10   |
|---                                              |---:       |---:       |---:       |---:       |
| Specificity minus edge-weight, `hop=1, top_n=3` | -0.048333 | -0.010000 | -0.055139 | -0.031601 |
| Specificity minus edge-weight, `hop=1, top_n=5` | -0.020000 | -0.051667 | -0.060579 | -0.055393 |

This differs from the earlier run because the previous implementation accumulated multiple paths to the same candidate concept. After switching to best-path scoring, the passage-count penalty no longer produces a metric improvement for this main hop-1 setting.

## Conclusion

The completion check passes: all result packages are complete and internally consistent. The corrected results show a stronger negative result for query expansion. The recommended corrected default for follow-up diagnosis is `hop=1, top_n=3, strategy=edge_weight`; `hop=1, top_n=5, edge_weight_log_passage_count` should be treated as an older Week 6 ablation setting, not as the preferred default.
