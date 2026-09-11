# Week 6 实验设置与复现检查

## Compared Retrieval Configurations

| Role               | Method                               | Strategy    | Hop | top_n |
|---                 |---                                   |---          |---: |---:   |
| Baseline           | BM25 only                            | N/A         | N/A | N/A   |
| Sanity check       | BM25 only via query-expansion script | edge_weight | 0   | 0     |
| Main expansion     | Query expansion + BM25               | edge_weight | 1   | 3     |
| Historical control | Query expansion + BM25               | `edge_weight_log_passage_count` | 1 | 5 |

本轮复现使用 corrected best-path scoring：同一个 candidate concept 被多条路径命中时保留最佳路径，不再累加。Week 6 main expansion 已改为 `hop=1, top_n=3, edge_weight`。旧的 `hop=1, top_n=5, edge_weight_log_passage_count` 只保留为 historical control，不再作为 main expansion 或 filtering 的基础。

## Fixed Experimental Conditions

1. Queries：`data/processed/hotpotqa/queries.jsonl`，100 queries。
2. Corpus：`data/processed/hotpotqa/passages.jsonl`，100 个 HotpotQA examples 的 pooled context passage pool，共 4085 个 sentence-level passages。
3. Passage 粒度：sentence-level passages；`passage_id` 使用 `title::sentence_index` 格式。
4. qrels：`data/processed/hotpotqa/qrels.jsonl`，243 条 positive qrels。
5. BM25 参数：`k1=1.5`, `b=0.75`。
6. Retrieval top_k：10。
7. Graph 文件：`data/processed/concept_graph.pkl`。
8. Query concept 文件：`data/processed/concepts/query_concepts.jsonl`。
9. Passage concept 文件：`data/processed/concepts/passage_concepts.jsonl`。
10. Main expansion strategy：`edge_weight`。
11. Main expansion 配置：`hop=1`, `top_n=3`。
12. Candidate scoring：best-path score；不累加同一 candidate 的多条路径。

## Reproduced Results

| Setting                                              | Recall@5 | Recall@10 | MRR@10   | nDCG@10  | Match |
|---                                                   |---:      |---:       |---:      |---:      |---    |
| BM25 only                                            | 0.546500 | 0.632333  | 0.755694 | 0.585073 | 与 Week 2 BM25 summary 完全一致 |
| BM25 only via query-expansion script: hop=0, top_n=0 | 0.546500 | 0.632333  | 0.755694 | 0.585073 | 与 Week 5 hop0 metrics 一致 |
| Main expansion: hop=1, top_n=3, edge_weight          | 0.469000 | 0.601500  | 0.626385 | 0.502265 | 与 corrected Week 5 hop1_top3 metrics 一致 |
| Historical control: hop=1, top_n=5, log-passage-count | 0.429000 | 0.549833 | 0.505262 | 0.424133 | 与 corrected Week 5 old Week 6 setting 一致 |

机器可读的 reproduction summary 保存在 `reports/results/week6_reproduction/reproduction_summary.csv`。

## Additional Consistency Checks

1. 新增复现目录 `reports/results/week6_reproduction/hop1_top3_edge_weight/`，用于保存当前 main expansion 的 top-k、per-query metrics、summary 和 expansion traces。
2. `reports/results/week6_ablation/main_expansion/summary.csv` 与 `reports/results/week6_reproduction/hop1_top3_edge_weight/summary.csv` 的核心 metrics 一致。
3. Week 6 filtering ablation 已在 `hop=1, top_n=3, edge_weight` 基础上重跑；旧 `edge_weight_log_passage_count` 结果不再控制 Week 6 ablation、query-level stability 或 query-type breakdown。

## Conclusion

Week 6 的固定实验设置已完成切换与复现检查。后续 Week 6 分析应使用 `hop=1, top_n=3, edge_weight` 作为 main expansion，并在此基础上解释 filtering；旧 `hop=1, top_n=5, edge_weight_log_passage_count` 只能作为历史对照。
