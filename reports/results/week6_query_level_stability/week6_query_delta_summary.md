# Week 6 Query-level Stability Analysis Summary

## 1. 实验介绍

本实验分析 graph-based query expansion 在 query level 上是否稳定。整体 ablation summary 只能说明平均指标变化，但不能说明平均下降来自“很多 query 小幅下降”，还是“少数 query 严重失败”。因此，本实验使用已经保存的 per-query metrics，逐条 query 比较 BM25 baseline 与两种 expansion 方法的指标差异。

比较方法如下：

- `bm25_baseline`: BM25 baseline。
- `main_expansion`: Week 6 main graph expansion 设置。
- `filtered_expansion`: 在 main expansion 基础上加入 concept filtering 的设置。

主要分析指标为 `nDCG@10`，因为它同时反映 evidence 是否被召回到 top-10 以及排序位置变化。`Recall@5`、`Recall@10` 和 `MRR@10` 作为辅助指标，用来区分召回变化和排序变化。

Delta 定义为：  delta = method_value - baseline_value

其中 `delta > 0` 表示该 query 在 expansion 后改善，`delta = 0` 表示无变化，`delta < 0` 表示受到伤害。

输入与输出文件：

- Query-level delta 明细：`reports/results/week6_query_level_stability/week6_per_query_deltas.csv`
- Query-level delta 汇总：`reports/results/week6_query_level_stability/week6_query_delta_summary.csv`
- Query type breakdown：`reports/results/week6_query_type_breakdown/week6_query_type_results.csv`

## 2. 数据呈现

### 2.1 Query-level delta 总表

| Method             | Metric    | Positive | Zero     | Negative | Mean delta | Min delta | Max delta |
|---                 |---        |---:      |---:      |---:      |---:        |---:       |---:       |
| main_expansion     | Recall@5  | 10       | 68       | 22       | -0.074167  | -1.000000 | 0.500000  |
| main_expansion     | Recall@10 | 13       | 71       | 16       | -0.015000  | -1.000000 | 1.000000  |
| main_expansion     | MRR@10    | 10       | 50       | 40       | -0.135976  | -1.000000 | 0.833333  |
| main_expansion     | nDCG@10   | 25       | 23       | 52       | -0.074856  | -0.693426 | 0.500000  |
| filtered_expansion | Recall@5  | 10       | 67       | 23       | -0.074167  | -1.000000 | 0.500000  |
| filtered_expansion | Recall@10 | 14       | 68       | 18       | -0.020000  | -1.000000 | 1.000000  |
| filtered_expansion | MRR@10    | 10       | 52       | 38       | -0.128532  | -1.000000 | 0.833333  |
| filtered_expansion | nDCG@10   | 28       | 23       | 49       | -0.075005  | -0.858733 | 0.500000  |

### 2.2 Query type aggregate results

| Method             | Query type | Num queries | Recall@10 | MRR@10   | nDCG@10  | Delta Recall@10 | Delta MRR@10 | Delta nDCG@10 |
|---                 |---         |---:         |---:       |---:      |---:      |---:             |---:          |---:           |
| BM25 baseline      | bridge     | 79          | 0.620042  | 0.775141 | 0.579967 | 0.000000        | 0.000000     | 0.000000      |
| BM25 baseline      | comparison | 21          | 0.678571  | 0.682540 | 0.604278 | 0.000000        | 0.000000     | 0.000000      |
| main expansion     | bridge     | 79          | 0.608439  | 0.662392 | 0.523408 | -0.011603       | -0.112749    | -0.056559     |
| main expansion     | comparison | 21          | 0.650794  | 0.459184 | 0.460592 | -0.027778       | -0.223356    | -0.143686     |
| filtered expansion | bridge     | 79          | 0.602110  | 0.672237 | 0.523457 | -0.017933       | -0.102903    | -0.056511     |
| filtered expansion | comparison | 21          | 0.650794  | 0.457596 | 0.459697 | -0.027778       | -0.224943    | -0.144581     |

### 2.3 nDCG@10 negative delta 集中度

| Method             | Negative queries | Total negative loss | Mean negative delta | Bottom 5 loss share | Bottom 10 loss share |
|---                 |---:              |---:                 |---:                 |---:                 |---:                  |
| main_expansion     | 52               | 12.609124           | -0.242483           | 25.1%               | 43.4%                |
| filtered_expansion | 49               | 12.836895           | -0.261977           | 26.7%               | 44.5%                |

## 3. 数据分析

### 3.1 数据总结：delta 分布以 zero 为主，负向变化多于正向变化

以 `nDCG@10` 为主要指标，main expansion 的 positive/zero/negative query 为 25/23/52，filtered expansion 为 28/23/49。两种方法中，negative query 均明显多于 positive query，说明 expansion 整体上更容易降低 top-10 内相关 evidence 的排序质量。Filtering 虽然增加了 positive query、减少了 negative query，但 mean delta 从 -0.074856 略降至 -0.075005，min delta 也从 -0.693426 降至 -0.858733，说明它改善了部分 query，却没有改善总体平均效果，并且出现了更严重的最差个案。

辅助指标进一步区分召回和排序变化。`Recall@5` 和 `Recall@10` 均以 zero delta 为主，说明 expansion 通常没有改变 top-k 中召回的相关 evidence 比例；但发生变化时，negative 多于 positive。尤其在 `Recall@10` 上，positive/zero/negative 从 13/71/16 变为 14/68/18，mean delta 从 -0.015000 变为 -0.020000，说明 filtering 未改善 top-10 recall。`MRR@10` 分别为 10/50/40 和 10/52/38，表明 expansion 经常使首个相关 evidence 的排名下降；filtering 略微减少了受损 query，但没有增加受益 query。

总体而言，`nDCG@10` 表明两种 expansion 方法都使更多 query 的 top-10 排序质量下降；辅助指标显示，这既与部分 query 的 evidence recall 下降有关，也与首个相关 evidence 的排名下降有关。平均下降是否被少数极端 case 显著放大，将在 3.2 中进一步分析。

### 3.2 Query-level stability：影响方向不稳定，tail failures 放大总体下降

以主要指标 'nDCG@10' 为例，main expansion 有 25 条 positive、23 条 zero 和 52 条 negative query；filtered expansion 分别有 28、23 和 49 条。两种方法都只有 23% 的 query 保持不变，说明 expansion 经常改变 top-10 内相关 evidence 的排序质量。不过，这种变化的方向并不稳定：虽然 negative query 多于 positive query，但仍有约四分之一的 query 受益。因此，expansion 的影响具有明显的 query-level heterogeneity，整体方向偏负，而不是在不同 query 上一致下降。

总体下降也不是仅由少数极端案例造成，因为 negative delta 覆盖了约一半的 query。但 tail failures 明显放大了损失：main expansion 中，最差 5 条和最差 10 条 query 分别贡献 25.1% 和 43.4% 的 total negative loss；filtered expansion 中则分别为 26.7% 和 44.5%。因此，负向影响分布在较多 query 上，同时又有相当一部分损失集中在严重失败案例中。

### 3.3 Filtering 的作用：减少了一些排序类 negative cases，但没有改善整体均值

Filtering 对排序类指标产生了有限但不一致的作用。在 `nDCG@10` 上，negative query 从 52 条减少至 49 条，positive query 从 25 条增加至 28 条；在 `MRR@10` 上，negative query 也从 40 条减少至 38 条。然而，`nDCG@10` 的 mean delta 从 -0.074856 略降至 -0.075005，total negative loss 从 12.609124 增至 12.836895，最差 delta 也从 -0.693426 降至 -0.858733。

因此，filtering 改善了少数 query 的变化方向，但没有改善整体 `nDCG@10`，并且剩余 negative cases 的下降幅度更大。现有结果只能说明 filtering 缓解了部分 query 的排序损失，不能说明它整体提高了 expansion 的稳定性或有效性。

### 3.4（补充）Query Type Analysis： 

按 query type 划分，失败案例在数量上更多来自 bridge，部分原因是样本中有 79 条 bridge、只有 21 条 comparison。但 comparison 的 negative rate 明显更高：两种 expansion 下均为 15/21（71.4%）；bridge 则分别为 37/79（46.8%）和 34/79（43.0%）。这与 aggregate result 一致：main expansion 下，comparison 的平均 `nDCG@10` delta 为 -0.143686，明显低于 bridge 的 -0.056559。因此，负向影响并非仅限于一种 query type，但 comparison query 对 expansion 更为敏感。

## 4. 结论

Query-level analysis 表明，graph expansion 对不同 query 的影响并不一致，且整体方向偏负。`nDCG@10` 的 negative delta 覆盖约一半的 query，说明平均下降并非仅由少数异常案例造成。同时，最差 10 条 query 贡献了约 44% 的 total negative loss，表明 tail failures 虽然不是下降的唯一来源，但明显放大了总体损失。

Filtering 略微减少了排序类 negative cases，但没有改善平均 `nDCG@10`，且最差个案下降更严重，因此作用有限。补充分析还显示，comparison query 的 negative rate 高于 bridge，但由于其样本量较小，这一结果仍需谨慎解释。

后续 case study 建议检查一下 3 类案例：

1. `nDCG@10` 或 `MRR@10` 大幅下降的 worst cases，用于解释 expansion 如何伤害 evidence 排名。
2. `nDCG@10` 改善但 `Recall@10` 不变的 cases，用于分析 expansion 是否主要改善排序而不是新增召回。
3. comparison query 的典型失败案例，检查其较高 negative rate 可能与哪些 expansion patterns 有关。
