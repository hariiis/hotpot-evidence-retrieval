# Paper Results Index

This index maps the results in [the English manuscript](sample_paper/writing_sample.md) to saved inputs, outputs, and generating code. Section labels follow the manuscript's current organization: Section 5.1 contains the main results, 5.2 the graph diagnostics, 5.3 the primary expansion parameter comparison, and 5.4 the question-type breakdown.

Start with the [README](README.md) for installation and reproduction commands, or the [English case studies](reports/results/week7_final_report/final_case_studies_en.md) for the extended examples. Some linked historical analyses contain both English and Chinese; the numeric files and code are linked separately below.

## Shared dataset and evaluation

All reported retrieval configurations use the same 100 questions, 4,085 pooled sentence-level passages, and 243 positive relevance judgments. The sample contains 79 bridge and 21 comparison questions. Passage IDs have the form `title::sentence_index`.

| Material | Saved source | Generating code |
|---|---|---|
| Query text, answers, and question types | [queries.jsonl](data/processed/hotpotqa/queries.jsonl) | [Dataset builder](src/data/build_hotpotqa_dataset.py) |
| Shared passage corpus | [passages.jsonl](data/processed/hotpotqa/passages.jsonl) | Same dataset builder; first 100 examples, `mode=pooled` |
| Annotated gold passages | [qrels.jsonl](data/processed/hotpotqa/qrels.jsonl) | Same dataset builder; positive HotpotQA supporting facts |
| Dataset build record | [latest_run.txt](data/processed/hotpotqa/latest_run.txt) | Same dataset builder |
| Extracted concepts | [Query concepts](data/processed/concepts/query_concepts.jsonl), [passage concepts](data/processed/concepts/passage_concepts.jsonl) | [spaCy extraction and normalization](src/graph/extract_concepts.py) |
| Concept graph | [concept_graph.pkl](data/processed/concept_graph.pkl) | [Graph builder](src/graph/build_graph.py) |
| Metric definitions | Per-query and summary CSVs linked below | [Recall, MRR, and nDCG implementation](src/eval/metrics.py) |

Retrieval metrics are averaged across queries. Each Recall@k denominator is that query's number of annotated gold passages. MRR@10 uses the first relevant rank within 10, and nDCG@10 uses binary relevance. These differ from the concept-coverage diagnostics below.

## Section 5.1: main retrieval results

| Manuscript row | Saved summary | Per-query metrics and rankings | Runner |
|---|---|---|---|
| BM25 | [Summary](reports/results/week2_bm25/summary.csv) | [Per query](reports/results/week2_bm25/per_query.csv), [top 10](data/results/bm25_top10.jsonl) | [run_bm25.py](experiments/run_bm25.py) |
| Dense | [Summary](reports/results/week3_dense/summary.csv) | [Per query](reports/results/week3_dense/per_query.csv), [top 10](data/results/dense_top10.jsonl) | [run_dense.py](experiments/run_dense.py) |
| Hybrid | [Summary](reports/results/week3_hybrid/alpha_sensitivity/alpha_050_candidate100_summary.csv) | [Per query](reports/results/week3_hybrid/alpha_sensitivity/alpha_050_candidate100_per_query.csv), [top 10](data/results/hybrid_alpha_050_candidate100_top10.jsonl) | [run_hybrid.py](experiments/run_hybrid.py) |
| Primary expansion | [Summary](reports/results/week6_ablation/main_expansion/summary.csv) | [Per query](reports/results/week6_ablation/main_expansion/per_query.csv), [top 10](reports/results/week6_ablation/main_expansion/topk.jsonl), [traces](reports/results/week6_ablation/main_expansion/expansion_traces.jsonl) | [run_query_expansion.py](experiments/run_query_expansion.py), [run_ablation.py](experiments/run_ablation.py) |
| Frequency-penalized expansion | [Summary](reports/results/week6_reproduction/hop1_top3_edge_weight_log_passage_count/summary.csv) | [Per query](reports/results/week6_reproduction/hop1_top3_edge_weight_log_passage_count/per_query.csv), [top 10](reports/results/week6_reproduction/hop1_top3_edge_weight_log_passage_count/topk.jsonl), [traces](reports/results/week6_reproduction/hop1_top3_edge_weight_log_passage_count/expansion_traces.jsonl) | [run_query_expansion.py](experiments/run_query_expansion.py) |
| Filtered expansion | [Summary](reports/results/week6_ablation/filtered_expansion/summary.csv) | [Per query](reports/results/week6_ablation/filtered_expansion/per_query.csv), [top 10](reports/results/week6_ablation/filtered_expansion/topk.jsonl), [traces](reports/results/week6_ablation/filtered_expansion/expansion_traces.jsonl) | [run_ablation.py](experiments/run_ablation.py) |

The historical [final_main_results.csv](reports/results/week7_final_report/final_main_results.csv) contains five methods. It predates the addition of frequency-penalized expansion to the manuscript's main table; its five rows do not represent the complete current six-row table. Use the separate frequency-penalized summary above for that row.

BM25 uses `k1=1.5, b=0.75`. Dense uses `all-MiniLM-L6-v2` and cosine similarity. Hybrid uses min–max score normalization, `alpha=0.50`, and `candidate_k=100` per retriever. All expansion variants in the main table use `hop=1, top_n=3`; the scoring rule or filtering rule changes separately.

### Hybrid parameter selection

- [Alpha sensitivity: saved CSV directory](reports/results/week3_hybrid/alpha_sensitivity/) and [summary](reports/results/week3_hybrid/alpha_sensitivity/alpha_sensitivity_summary.md): `alpha=0.25/0.50/0.75`, with `candidate_k=100` fixed.
- [Candidate-pool sensitivity: saved CSV directory](reports/results/week3_hybrid/candidate_pool_sensitivity/) and [summary](reports/results/week3_hybrid/candidate_pool_sensitivity/candidate_pool_sensitivity_summary.md): `candidate_k=50/100/200`, with `alpha=0.50` fixed.

The final alpha has the highest Recall@10, MRR@10, and nDCG@10 among the tested alpha values. The `alpha=0.25` configuration has higher Recall@5. Parameter selection and the main evaluation use the same 100 queries.

## Section 5.2: concept graph diagnostics

| Diagnostic | Source and definition |
|---|---|
| Nodes, edges, mean degree, and largest connected component | [Graph statistics CSV](reports/results/week4_graph/week4_graph_stats.csv); generated by [analyze_graph.py](src/graph/analyze_graph.py) |
| Concept passage frequencies | Node attribute `passage_count` in [the graph](data/processed/concept_graph.pkl); [build_graph.py](src/graph/build_graph.py) counts a concept once per passage |
| Concept coverage | [Per-query rows and final mean row](reports/results/week4_graph/week4_coverage_stats.csv), [diagnostics report](reports/results/week4_graph/week4_coverage_diagnostics.md); generated by [coverage_diagnostics.py](src/graph/coverage_diagnostics.py) |

The three concept-coverage means across all 100 queries are:

| Metric | Per-query fraction | Mean |
|---|---|---:|
| Query-concept coverage in the graph | Query concepts present as graph nodes / all distinct query concepts | 0.846091 |
| Direct gold-concept coverage | Gold-evidence concepts present among original query concepts / all distinct gold-evidence concepts | 0.149021 |
| One-hop gold-concept coverage | Gold-evidence concepts in matched query concepts plus all their neighbors / all distinct gold-evidence concepts | 0.722147 |

Gold-evidence concepts are pooled and deduplicated across that query's annotated supporting passages. The one-hop diagnostic includes all neighbors and the matched query concepts themselves. Primary expansion selects three candidates. Concept coverage is therefore not the fraction of gold passages retrieved.

The graph has 234 concepts occurring in more than 10 passages. Examples are `american` (196), `united states` (125), `song` (88), and `film` (80). This descriptive threshold differs from the top-1% filtering rule. Recompute it from the saved graph with:

```python
import pickle

with open("data/processed/concept_graph.pkl", "rb") as handle:
    graph = pickle.load(handle)
counts = {concept: attrs["passage_count"] for concept, attrs in graph.nodes(data=True)}
print(sum(count > 10 for count in counts.values()))
for concept in ("american", "united states", "song", "film"):
    print(concept, counts[concept])
```

## Section 5.3: expansion parameter comparisons

- [Raw edge-weight grid](reports/results/week5_query_expansion/week5_query_expansion_results_edge_weight.csv): BM25 control plus `hop=1/2` crossed with `top_n=3/5/10`. This supplies the manuscript's parameter table.
- [Frequency-penalized grid](reports/results/week5_query_expansion/week5_query_expansion_results_edge_weight_log_passage_count.csv): the corresponding six expansion settings using `edge_weight_log_passage_count`.
- [Parameter comparison report](reports/results/week5_query_expansion/week5_query_expansion_parameter_comparison.md): descriptions of both grids and candidate selection behavior.
- [Saved run directories](reports/results/week5_query_expansion/): each setting has `summary.csv`, `per_query.csv`, `topk.jsonl`, and `expansion_traces.jsonl`.
- [Expansion implementation](src/retrieval/graph_query_expansion.py) and [experiment runner](experiments/run_query_expansion.py).

Candidate scores use the highest-scoring path rather than a sum across paths. Two-hop paths use the mean of their two edge weights multiplied by `hop_decay=0.5`. Frequency-penalized scoring divides the candidate score by `log(2 + passage_count)`. The `hop=0, top_n=0` row is a BM25 control, not an expansion run.

To repeat both six-setting grids without replacing the saved outputs:

```bash
for strategy in edge_weight edge_weight_log_passage_count; do
  for hop in 1 2; do
    for top_n in 3 5 10; do
      python experiments/run_query_expansion.py \
        --queries data/processed/hotpotqa/queries.jsonl \
        --passages data/processed/hotpotqa/passages.jsonl \
        --qrels data/processed/hotpotqa/qrels.jsonl \
        --query_concepts data/processed/concepts/query_concepts.jsonl \
        --graph data/processed/concept_graph.pkl \
        --hop "$hop" --hop_decay 0.5 --top_n "$top_n" \
        --strategy "$strategy" --k1 1.5 --b 0.75 --top_k 10 \
        --output_dir "reports/results/reproduced/grid/hop${hop}_top${top_n}_${strategy}"
    done
  done
done
```

## Section 5.4: results by question type

The [existing question-type CSV](reports/results/week6_query_type_breakdown/week6_query_type_results.csv) and [analysis script](experiments/analyze_query_types.py) cover BM25, primary expansion, and filtered expansion. The frequency-penalized rows in the manuscript are additionally grouped from the [saved per-query frequency-penalized results](reports/results/week6_reproduction/hop1_top3_edge_weight_log_passage_count/per_query.csv), using the same query metadata and averaging procedure. No retrieval rerun is needed.

For each method and question type, metrics are averaged across queries in that group. Deltas are calculated against BM25 within the same group, before rounding the group means to six decimals. The source per-query CSVs already store six-decimal values. The following command prints the four-method breakdown, including Recall@5, using the existing aggregation functions:

```bash
python - <<'PY'
import csv
import sys
from pathlib import Path
from experiments.analyze_query_types import (
    OUTPUT_COLUMNS,
    build_output_rows,
    load_per_query_metrics,
    load_query_types,
    summarize_method_by_type,
    validate_method_query_sets,
)

query_types = load_query_types("data/processed/hotpotqa/queries.jsonl")
paths = {
    "BM25 baseline": "reports/results/week6_ablation/bm25_baseline/per_query.csv",
    "main expansion": "reports/results/week6_ablation/main_expansion/per_query.csv",
    "frequency-penalized expansion": "reports/results/week6_reproduction/hop1_top3_edge_weight_log_passage_count/per_query.csv",
    "filtered expansion": "reports/results/week6_ablation/filtered_expansion/per_query.csv",
}
raw = {method: load_per_query_metrics(Path(path)) for method, path in paths.items()}
validate_method_query_sets(raw)
assert len(query_types) == 100
assert sum(kind == "bridge" for kind in query_types.values()) == 79
assert sum(kind == "comparison" for kind in query_types.values()) == 21
assert all(set(metrics) == set(query_types) for metrics in raw.values())
summaries = {
    method: summarize_method_by_type(metrics, query_types, method)
    for method, metrics in raw.items()
}
writer = csv.DictWriter(sys.stdout, fieldnames=OUTPUT_COLUMNS)
writer.writeheader()
writer.writerows(build_output_rows(summaries))
PY
```

The frequency-penalized rows used in the manuscript are:

| Question type | N | Recall@10 | MRR@10 | nDCG@10 | Delta Recall@10 | Delta MRR@10 | Delta nDCG@10 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Bridge | 79 | 0.579958 | 0.601843 | 0.480592 | -0.040084 | -0.173297 | -0.099375 |
| Comparison | 21 | 0.634921 | 0.456141 | 0.433317 | -0.043651 | -0.226398 | -0.170960 |

## Discussion, filtering, and case evidence

| Material | Evidence and scope |
|---|---|
| Filtering ablation | [Aggregate CSV](reports/results/week6_ablation/week6_ablation_results.csv), [172-concept blocklist](reports/results/week6_ablation/filtered_expansion_concept_blocklist.csv), [runner](experiments/run_ablation.py) |
| Per-query gains and losses | [Metric changes](reports/results/week6_query_level_stability/week6_per_query_deltas.csv), [summary CSV](reports/results/week6_query_level_stability/week6_query_delta_summary.csv), [analysis script](experiments/analyze_query_deltas.py) |
| Extended case studies | [English version](reports/results/week7_final_report/final_case_studies_en.md), [original bilingual version](reports/results/week7_final_report/final_case_studies.md) |
| Baseline case comparisons | [BM25, Dense, and Hybrid cases](reports/case_studies/week3_case_study.md) |
| Primary expansion consistency checks | [Reproduction summary](reports/results/week6_reproduction/reproduction_summary.csv), [report](reports/results/week6_reproduction/week6_experiment_reproduction_report.md) |

Filtering is evaluated only at `hop=1, top_n=3, strategy=edge_weight`. It selects the first `ceil(0.01 * 17163) = 172` concepts after sorting by descending passage count and then concept text. Concepts tied at the cutoff are resolved by that textual ordering; the blocklist is not equivalent to a single strict passage-count threshold.

The extended case studies compare BM25, primary expansion, and filtered expansion. They do not include frequency-penalized expansion. Ranks above 10 describe full-ranking positions outside the evaluation cutoff; they cannot be recovered from top-10 files alone. The original case reports preserve those rank traces, and the manuscript's Appendix A reproduces four of the cases.

The historical reproduction summary includes a `hop=1, top_n=5` frequency-penalized control. That control is distinct from the `hop=1, top_n=3` frequency-penalized configuration in the current main table.
