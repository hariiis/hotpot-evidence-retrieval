# Week 6 Query-level Stability Analysis Summary

## 1. 实验介绍

本实验逐条 query 比较 BM25 baseline 与两种 expansion 方法的指标差异：

- `main_expansion`: `hop=1`, `top_n=3`, `edge_weight`
- `filtered_expansion`: 在 main expansion 基础上过滤 top 1% high-passage-count concepts

Delta 定义为：

```text
delta = method_value - baseline_value
```

输入与输出文件：

- Query-level delta 明细：`reports/results/week6_query_level_stability/week6_per_query_deltas.csv`
- Query-level delta 汇总：`reports/results/week6_query_level_stability/week6_query_delta_summary.csv`
- Query type breakdown：`reports/results/week6_query_type_breakdown/week6_query_type_results.csv`

本轮结果使用 corrected best-path scoring。Week 6 main expansion 已改为 `hop=1, top_n=3, edge_weight`，因此不能沿用旧 run 中关于 main/filtered stability 的数字。

## 2. Query-level Delta 总表

| Method             | Metric    | Positive | Zero | Negative | Mean delta | Min delta | Max delta |
|---                 |---        |---:      |---: |---:      |---:        |---:       |---:       |
| main_expansion     | Recall@5  | 4        | 78   | 18       | -0.077500  | -1.000000 | 0.500000  |
| main_expansion     | Recall@10 | 6        | 82   | 12       | -0.030833  | -1.000000 | 0.500000  |
| main_expansion     | MRR@10    | 3        | 66   | 31       | -0.129310  | -0.857143 | 0.666667  |
| main_expansion     | nDCG@10   | 12       | 40   | 48       | -0.082808  | -0.693426 | 0.306573  |
| filtered_expansion | Recall@5  | 5        | 75   | 20       | -0.073333  | -1.000000 | 0.500000  |
| filtered_expansion | Recall@10 | 7        | 82   | 11       | -0.023333  | -1.000000 | 0.500000  |
| filtered_expansion | MRR@10    | 3        | 60   | 37       | -0.159310  | -0.875000 | 0.200000  |
| filtered_expansion | nDCG@10   | 14       | 38   | 48       | -0.087823  | -0.693426 | 0.237198  |

## 3. Query Type Aggregate Results

| Method             | Query type | Num queries | Recall@10 | MRR@10   | nDCG@10  | Delta Recall@10 | Delta MRR@10 | Delta nDCG@10 |
|---                 |---         |---:         |---:       |---:      |---:      |---:             |---:          |---:           |
| BM25 baseline      | bridge     | 79          | 0.620042  | 0.775141 | 0.579967 | 0.000000        | 0.000000     | 0.000000      |
| BM25 baseline      | comparison | 21          | 0.678571  | 0.682540 | 0.604278 | 0.000000        | 0.000000     | 0.000000      |
| main expansion     | bridge     | 79          | 0.590506  | 0.656922 | 0.511138 | -0.029536       | -0.118219    | -0.068830     |
| main expansion     | comparison | 21          | 0.642857  | 0.511508 | 0.468884 | -0.035714       | -0.171032    | -0.135394     |
| filtered expansion | bridge     | 79          | 0.596835  | 0.625030 | 0.501347 | -0.023207       | -0.150111    | -0.078621     |
| filtered expansion | comparison | 21          | 0.654762  | 0.488624 | 0.481838 | -0.023810       | -0.193915    | -0.122440     |

## 4. Analysis

改用 `hop=1, top_n=3, edge_weight` 后，query-level instability 比旧 main setting 缓和，但仍是负向。Main expansion 的 `nDCG@10` 为 12 positive、40 zero、48 negative；`MRR@10` 为 3 positive、66 zero、31 negative。

Filtering 对 recall 有轻微帮助，但对排序质量没有整体帮助。相对 main expansion，filtered expansion 的 Recall@10 negative query 数从 12 降到 11，positive query 数从 6 增到 7；但 `MRR@10` negative query 数从 31 增到 37，mean MRR delta 从 -0.129310 变为 -0.159310。`nDCG@10` 的 positive query 数从 12 增到 14，但 zero 减少、negative 仍为 48，mean delta 从 -0.082808 变为 -0.087823。

The query-type breakdown shows both bridge and comparison queries degrade. Comparison has a larger average nDCG loss (`-0.135394` main, `-0.122440` filtered), while bridge contributes more absolute failures because it has 79 of the 100 queries. Under main expansion, nDCG@10 signs are:

- bridge: 10 positive, 34 zero, 35 negative
- comparison: 2 positive, 6 zero, 13 negative

Filtering 的 query-type effect 也不是单向收益。Bridge Recall@10 从 0.590506 到 0.596835，但 MRR@10 和 nDCG@10 分别下降 0.031892 和 0.009791。Comparison Recall@10 与 nDCG@10 小幅上升，但 MRR@10 下降 0.022884。

## 5. Conclusion

Query-level analysis supports the aggregate finding: corrected graph query expansion remains below BM25 baseline even under the stronger `hop=1, top_n=3, edge_weight` main setting. Filtering is a useful diagnostic for high-frequency drift, but it is not a reliable improvement because it can trade recall gains for worse ranking. The next analysis should focus on semantic relevance, source-node reliability, and how replacement concepts are selected after filtering.
