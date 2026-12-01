# Concept Co-occurrence and Multi-Hop Evidence Retrieval on HotpotQA

This repository accompanies [the manuscript](sample_paper/writing_sample.md). It evaluates whether concepts selected from a corpus-derived co-occurrence graph help BM25 retrieve sentence-level evidence for multi-hop questions. The comparison includes BM25, dense retrieval, hybrid retrieval, graph query expansion, frequency-penalized expansion, and expansion with high-frequency concepts filtered out.

Start with the [paper results index](PAPER_RESULTS.md) to find the source files behind each result, or read the [English case studies](reports/results/week7_final_report/final_case_studies_en.md) for examples of evidence recovery and retrieval failures.

The README, paper results index, and English case studies are provided in English. Some exploratory notes and intermediate experiment summaries contain both English and Chinese. The original reports are retained as research records.

## Study scope

The dataset uses the first 100 examples from the HotpotQA distractor development set. Nonempty context sentences are pooled across the examples and deduplicated by `title::sentence_index`. Each query searches the same corpus, rather than only its own original distractor contexts.

| Item | Count or setting |
|---|---|
| Queries | 100: 79 bridge and 21 comparison questions |
| Sentence-level passages | 4,085 |
| Positive relevance judgments | 243 supporting-fact annotations |
| Graph | 17,163 concept nodes and 113,966 co-occurrence edges |
| Evaluation | Per-query means of Recall@5, Recall@10, MRR@10, and nDCG@10 |

The primary expansion configuration is `hop=1, top_n=3, strategy=edge_weight`. When several paths reach the same candidate, the highest path score is retained. Frequency-penalized scoring and filtering are compared separately at this configuration. Filtering excludes the top 1% of nodes by `passage_count` from candidate selection; it does not remove nodes from the graph.

## Main results

| Method | Recall@5 | Recall@10 | MRR@10 | nDCG@10 |
|---|---:|---:|---:|---:|
| BM25 | 0.546500 | 0.632333 | 0.755694 | 0.585073 |
| Dense | 0.570333 | 0.653167 | 0.722802 | 0.577069 |
| Hybrid | 0.572833 | 0.722333 | 0.787853 | 0.641097 |
| Primary query concept expansion | 0.469000 | 0.601500 | 0.626385 | 0.502265 |
| Frequency-penalized query concept expansion | 0.420667 | 0.591500 | 0.571246 | 0.470664 |
| Filtered query concept expansion | 0.473167 | 0.609000 | 0.596385 | 0.497250 |

Hybrid has the highest scores among these six configurations. All three graph-expansion variants score below BM25. These are descriptive results on a small sample: parameter selection and evaluation use the same 100 queries. See the [results index](PAPER_RESULTS.md) for the saved sources, parameter comparisons, and limits of each comparison.

## Repository guide

| Location | Contents |
|---|---|
| [sample_paper/writing_sample.md](sample_paper/writing_sample.md) | English manuscript |
| [PAPER_RESULTS.md](PAPER_RESULTS.md) | Manuscript-to-results and code index |
| [src/data/](src/data/) | Sentence-level dataset preparation |
| [src/retrieval/](src/retrieval/) | BM25, dense, hybrid, and graph expansion implementations |
| [src/graph/](src/graph/) | Concept extraction, graph construction, statistics, and coverage diagnostics |
| [src/eval/metrics.py](src/eval/metrics.py) | Retrieval metric definitions |
| [experiments/](experiments/) | Retrieval runners and per-query analysis scripts |
| [data/processed/](data/processed/) | Saved query, passage, qrel, concept, and graph inputs |
| [reports/results/](reports/results/) | Saved metrics, rankings, expansion traces, and analyses |
| [tests/](tests/) | Implementation tests |

Directories named `week2` through `week7` record stages of the project. Use the results index to identify the configurations reported in the manuscript; some older notes describe historical settings.

## Environment

The current local environment uses Python 3.12.3. From the repository root, create an environment and install the pinned dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

[requirements.txt](requirements.txt) includes spaCy and its `en_core_web_sm` model, NetworkX, NumPy, Sentence Transformers, and pytest. Dense and hybrid retrieval use `sentence-transformers/all-MiniLM-L6-v2`; loading it requires a local model cache or an initial download. The saved processed inputs and retrieval outputs can be inspected without rerunning extraction or downloading the encoder.

## Reproduce the reported retrieval configurations

Run the following commands from the repository root with the environment activated. They use the saved processed inputs and write fresh results under `reports/results/reproduced/` and `data/results/reproduced/`, leaving the original experiment outputs available for comparison. Running these commands again replaces their own reproduction outputs.

### BM25

```bash
python experiments/run_bm25.py \
  --queries data/processed/hotpotqa/queries.jsonl \
  --passages data/processed/hotpotqa/passages.jsonl \
  --qrels data/processed/hotpotqa/qrels.jsonl \
  --k1 1.5 --b 0.75 --top_k 10 \
  --topk_output data/results/reproduced/bm25_top10.jsonl \
  --per_query_output reports/results/reproduced/bm25/per_query.csv \
  --summary_output reports/results/reproduced/bm25/summary.csv
```

### Dense

```bash
python experiments/run_dense.py \
  --queries data/processed/hotpotqa/queries.jsonl \
  --passages data/processed/hotpotqa/passages.jsonl \
  --qrels data/processed/hotpotqa/qrels.jsonl \
  --model sentence-transformers/all-MiniLM-L6-v2 --top_k 10 \
  --cache_dir data/cache/dense \
  --topk_output data/results/reproduced/dense_top10.jsonl \
  --per_query_output reports/results/reproduced/dense/per_query.csv \
  --summary_output reports/results/reproduced/dense/summary.csv
```

### Hybrid

```bash
python experiments/run_hybrid.py \
  --queries data/processed/hotpotqa/queries.jsonl \
  --passages data/processed/hotpotqa/passages.jsonl \
  --qrels data/processed/hotpotqa/qrels.jsonl \
  --k1 1.5 --b 0.75 \
  --model sentence-transformers/all-MiniLM-L6-v2 \
  --alphas 0.50 --candidate_k 100 --top_k 10 \
  --cache_dir data/cache/dense \
  --output_dir data/results/reproduced \
  --report_dir reports/results/reproduced/hybrid
```

### Primary and frequency-penalized expansion

```bash
for strategy in edge_weight edge_weight_log_passage_count; do
  python experiments/run_query_expansion.py \
    --queries data/processed/hotpotqa/queries.jsonl \
    --passages data/processed/hotpotqa/passages.jsonl \
    --qrels data/processed/hotpotqa/qrels.jsonl \
    --query_concepts data/processed/concepts/query_concepts.jsonl \
    --graph data/processed/concept_graph.pkl \
    --hop 1 --hop_decay 0.5 --top_n 3 --strategy "$strategy" \
    --k1 1.5 --b 0.75 --top_k 10 \
    --output_dir "reports/results/reproduced/hop1_top3_$strategy"
done
```

Each expansion run writes `topk.jsonl`, `per_query.csv`, `summary.csv`, and `expansion_traces.jsonl`.

### Filtering ablation

```bash
python experiments/run_ablation.py \
  --output_dir reports/results/reproduced/ablation \
  --aggregate_output reports/results/reproduced/ablation/ablation_results.csv
```

This script runs BM25, primary expansion, and filtered expansion at their fixed settings. Filtering blocks 172 concepts, selected by descending passage count with concept text breaking ties. It was evaluated only at `hop=1, top_n=3, strategy=edge_weight`; there is no six-setting filtering sweep in the saved experiments.

For the complete expansion parameter grids, Hybrid sensitivity results, and question-type aggregation, see [PAPER_RESULTS.md](PAPER_RESULTS.md).

## Optional: rebuild inputs and graph diagnostics

The raw HotpotQA JSON is excluded from version control. If you have the original distractor development JSON, the dataset builder can regenerate the first 100 examples in a separate directory:

```bash
python src/data/build_hotpotqa_dataset.py \
  --input data/raw/hotpotqa.json \
  --output_dir data/reproduced/hotpotqa \
  --num_examples 100 --mode pooled
```

To extract concepts and build a graph from those regenerated records:

```bash
python src/graph/extract_concepts.py \
  --queries data/reproduced/hotpotqa/queries.jsonl \
  --passages data/reproduced/hotpotqa/passages.jsonl \
  --query_output data/reproduced/concepts/query_concepts.jsonl \
  --passage_output data/reproduced/concepts/passage_concepts.jsonl

python src/graph/build_graph.py \
  --passage_concepts data/reproduced/concepts/passage_concepts.jsonl \
  --output data/reproduced/concept_graph.pkl
```

The retrieval commands above use the saved `data/processed/` inputs. To evaluate regenerated inputs instead, change their input paths to the corresponding `data/reproduced/` files.

To recompute structural and coverage diagnostics for the saved graph:

```bash
python src/graph/analyze_graph.py \
  --output reports/results/reproduced/graph_stats.csv

python src/graph/coverage_diagnostics.py \
  --output reports/results/reproduced/coverage_stats.csv
```

The coverage diagnostic averages per-query concept fractions across all 100 queries. Its one-hop set includes matched query concepts and all their neighbors. This differs from the primary retrieval method, which selects three candidates, and from passage-retrieval recall, which measures recovery of gold passages.

## Working with saved evidence

The [English case studies](reports/results/week7_final_report/final_case_studies_en.md) retain the original queries, concept strings, passage IDs, metrics, and ranks. The [results index](PAPER_RESULTS.md) identifies the underlying files and documents how to reconstruct the question-type table, including frequency-penalized expansion.

The saved CSVs and top-10 rankings provide the reference values for this study. Dense results may depend on the model and numerical environment; concept extraction may depend on the spaCy model version. The pinned dependencies and saved concept records support comparisons with the reported setting. The manuscript's limitations describe the small sample, shared tuning/evaluation queries, and scope of the graph-expansion conclusions.
