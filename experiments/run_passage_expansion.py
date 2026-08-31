"""
Run graph-based passage expansion with BM25 seed retrieval.

This optional experiment starts with BM25 top-k seed passages, expands through
the concept graph using seed passage concepts, finds passages containing graph
neighbor concepts, reranks the merged candidate pool, and writes the standard
four-file retrieval artifact package:

- topk.jsonl
- per_query.csv
- summary.csv
- expansion_traces.jsonl
"""

import argparse
import sys
from pathlib import Path
from types import SimpleNamespace


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT / "src"))
sys.path.append(str(PROJECT_ROOT / "src" / "retrieval"))
sys.path.append(str(PROJECT_ROOT / "src" / "eval"))

from bm25 import BM25Retriever, load_passages
from graph_passage_expansion import (
    SUPPORTED_RANKING_STRATEGIES,
    build_concept_to_passages,
    build_passage_concepts_by_id,
    collect_baseline_concepts,
    collect_graph_candidate_passages,
    collect_neighbor_concepts,
    match_baseline_concepts,
    rerank_merged_candidates,
)
from metrics import load_qrels, mrr_at_k, ndcg_at_k, recall_at_k
from utils.file_io import load_graph, load_jsonl, write_csv, write_jsonl


DEFAULT_OUTPUT_ROOT = "reports/results/week6_passage_expansion"

PER_QUERY_COLUMNS = [
    "method",
    "top_k",
    "hop",
    "strategy",
    "alpha",
    "k1",
    "b",
    "query_id",
    "recall_at_5",
    "recall_at_10",
    "mrr_at_10",
    "ndcg_at_10",
]

SUMMARY_COLUMNS = [
    "method",
    "top_k",
    "hop",
    "strategy",
    "alpha",
    "k1",
    "b",
    "num_queries",
    "recall_at_5",
    "recall_at_10",
    "mrr_at_10",
    "ndcg_at_10",
]


def parse_args():
    """Parse command-line arguments for one passage expansion run."""
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--queries",
        default="data/processed/hotpotqa/queries.jsonl",
    )
    parser.add_argument(
        "--passages",
        default="data/processed/hotpotqa/passages.jsonl",
    )
    parser.add_argument(
        "--qrels",
        default="data/processed/hotpotqa/qrels.jsonl",
    )
    parser.add_argument(
        "--passage_concepts",
        default="data/processed/concepts/passage_concepts.jsonl",
    )
    parser.add_argument(
        "--graph",
        default="data/processed/concept_graph.pkl",
    )
    parser.add_argument("--hop", type=int, default=1)
    parser.add_argument("--strategy", default="edge_weight")
    parser.add_argument("--alpha", type=float, default=0.5)
    parser.add_argument("--top_k", type=int, default=10)
    parser.add_argument("--k1", type=float, default=1.5)
    parser.add_argument("--b", type=float, default=0.75)
    parser.add_argument(
        "--output_dir",
        default=None,
    )
    args = parser.parse_args()

    if args.hop not in {0, 1, 2}:
        parser.error("--hop must be 0, 1, or 2")
    if args.strategy not in SUPPORTED_RANKING_STRATEGIES:
        supported = "', '".join(sorted(SUPPORTED_RANKING_STRATEGIES))
        parser.error(f"--strategy must be one of '{supported}'")
    if not 0 <= args.alpha <= 1:
        parser.error("--alpha must be between 0 and 1")
    if args.top_k < 10:
        parser.error("--top_k must be at least 10 to compute @10 metrics")

    return args


def format_float(value):
    """Format experiment parameters and metrics with stable precision."""
    return f"{value:.6f}"


def format_alpha_label(alpha):
    """Return a compact alpha label for parameterized output directories."""
    return f"{alpha:.2f}".replace(".", "")


def build_default_output_dir(args):
    """Build a parameter-specific output directory under the default root."""
    alpha_label = format_alpha_label(args.alpha)

    return (
        Path(DEFAULT_OUTPUT_ROOT)
        / f"hop{args.hop}_{args.strategy}_alpha{alpha_label}"
    )


def resolve_output_dir(args):
    """Use an explicit output directory or the parameter-specific default."""
    if args.output_dir:
        return Path(args.output_dir)

    return build_default_output_dir(args)


def run_passage_expansion_retrieval(
    queries,
    retriever,
    passage_concepts_by_id,
    concept_to_passages,
    graph,
    hop,
    strategy,
    alpha,
    top_k,
):
    """
    Run only the passage-expansion retrieval loop.

    This function builds per-query BM25 seeds, expands to graph candidate
    passages, reranks merged candidates, and returns in-memory results plus
    trace records. It does not evaluate metrics or write files.
    """
    results_by_id = {}
    topk_records = []
    expansion_traces = []

    for index, query_record in enumerate(queries, start=1):
        query_id = query_record["query_id"]
        query = query_record["query"]

        baseline_results = retriever.retrieve(query, top_k=top_k)
        baseline_concepts = collect_baseline_concepts(
            baseline_results=baseline_results,
            passage_concepts_by_id=passage_concepts_by_id,
        )
        matched_baseline_concepts, unmatched_baseline_concepts = (
            match_baseline_concepts(baseline_concepts, graph)
        )
        neighbor_concepts = collect_neighbor_concepts(
            baseline_concepts=baseline_concepts,
            graph=graph,
            hop=hop,
            strategy=strategy,
        )
        graph_candidate_passage_ids = collect_graph_candidate_passages(
            neighbor_concepts=neighbor_concepts,
            concept_to_passages=concept_to_passages,
        )
        ranked_results, all_ranked_candidates = rerank_merged_candidates(
            query=query,
            baseline_results=baseline_results,
            graph_candidate_passage_ids=graph_candidate_passage_ids,
            neighbor_concepts=neighbor_concepts,
            passage_concepts_by_id=passage_concepts_by_id,
            retriever=retriever,
            alpha=alpha,
            top_k=top_k,
        )

        results_by_id[query_id] = ranked_results
        topk_records.append(
            {
                "query_id": query_id,
                "query": query,
                "results": ranked_results,
            }
        )
        expansion_traces.append(
            {
                "query_id": query_id,
                "original_query": query,
                "baseline_results": baseline_results,
                "baseline_concepts": baseline_concepts,
                "matched_baseline_concepts": matched_baseline_concepts,
                "unmatched_baseline_concepts": unmatched_baseline_concepts,
                "neighbor_concepts": neighbor_concepts,
                "expanded_concepts": neighbor_concepts,
                "graph_candidate_count": len(graph_candidate_passage_ids),
                "merged_candidate_count": len(all_ranked_candidates),
                "top_k": top_k,
                "hop": hop,
                "strategy": strategy,
                "alpha": alpha,
            }
        )

        if index % 10 == 0 or index == len(queries):
            print(f"Expanded passages and retrieved {index}/{len(queries)} queries")

    return results_by_id, topk_records, expansion_traces


def evaluate_results(queries, qrels, results_by_id):
    """
    Compute per-query metrics and summary metrics in original query order.
    """
    per_query_metrics = {}
    recall_at_k(results_by_id, qrels, 5, per_query_metrics)
    recall_at_k(results_by_id, qrels, 10, per_query_metrics)
    mrr_at_k(results_by_id, qrels, 10, per_query_metrics)
    ndcg_at_k(results_by_id, qrels, 10, per_query_metrics)

    query_ids = [query_record["query_id"] for query_record in queries]
    summary = {
        "recall_at_5": 0.0,
        "recall_at_10": 0.0,
        "mrr_at_10": 0.0,
        "ndcg_at_10": 0.0,
    }
    per_query_rows = []

    for query_id in query_ids:
        metrics = per_query_metrics.get(query_id, {})
        row = {
            "query_id": query_id,
            "recall_at_5": metrics.get("recall_at_5", 0.0),
            "recall_at_10": metrics.get("recall_at_10", 0.0),
            "mrr_at_10": metrics.get("mrr_at_10", 0.0),
            "ndcg_at_10": metrics.get("ndcg_at_10", 0.0),
        }
        per_query_rows.append(row)

        for metric_name in summary:
            summary[metric_name] += row[metric_name]

    if query_ids:
        for metric_name in summary:
            summary[metric_name] /= len(query_ids)

    return per_query_rows, summary


def add_experiment_columns(rows, args, method):
    """Attach experiment parameters to each per-query metric row."""
    enriched_rows = []

    for row in rows:
        enriched_rows.append(
            {
                "method": method,
                "top_k": args.top_k,
                "hop": args.hop,
                "strategy": args.strategy,
                "alpha": format_float(args.alpha),
                "k1": format_float(args.k1),
                "b": format_float(args.b),
                "query_id": row["query_id"],
                "recall_at_5": format_float(row["recall_at_5"]),
                "recall_at_10": format_float(row["recall_at_10"]),
                "mrr_at_10": format_float(row["mrr_at_10"]),
                "ndcg_at_10": format_float(row["ndcg_at_10"]),
            }
        )

    return enriched_rows


def build_summary_row(args, method, num_queries, summary):
    """Build the one-row summary.csv record for this passage expansion run."""
    return {
        "method": method,
        "top_k": args.top_k,
        "hop": args.hop,
        "strategy": args.strategy,
        "alpha": format_float(args.alpha),
        "k1": format_float(args.k1),
        "b": format_float(args.b),
        "num_queries": num_queries,
        "recall_at_5": format_float(summary["recall_at_5"]),
        "recall_at_10": format_float(summary["recall_at_10"]),
        "mrr_at_10": format_float(summary["mrr_at_10"]),
        "ndcg_at_10": format_float(summary["ndcg_at_10"]),
    }


def write_outputs(output_dir, topk_records, per_query_rows, summary_row, traces):
    """Write the four standard output files for one experiment run."""
    output_dir = Path(output_dir)

    write_jsonl(topk_records, output_dir / "topk.jsonl")
    write_csv(per_query_rows, output_dir / "per_query.csv", PER_QUERY_COLUMNS)
    write_csv([summary_row], output_dir / "summary.csv", SUMMARY_COLUMNS)
    write_jsonl(traces, output_dir / "expansion_traces.jsonl")


def run_passage_expansion_experiment(
    queries,
    retriever,
    passage_concepts_by_id,
    concept_to_passages,
    graph,
    qrels,
    hop,
    strategy,
    alpha,
    top_k,
    k1,
    b,
    output_dir,
):
    """
    Run one complete passage-expansion experiment package.

    This function wraps run_passage_expansion_retrieval(), computes per-query
    and summary metrics, writes the standard four files, and returns the full
    in-memory outputs for orchestration scripts.
    """
    results_by_id, topk_records, expansion_traces = (
        run_passage_expansion_retrieval(
            queries=queries,
            retriever=retriever,
            passage_concepts_by_id=passage_concepts_by_id,
            concept_to_passages=concept_to_passages,
            graph=graph,
            hop=hop,
            strategy=strategy,
            alpha=alpha,
            top_k=top_k,
        )
    )
    per_query_rows, summary = evaluate_results(queries, qrels, results_by_id)

    args = SimpleNamespace(
        top_k=top_k,
        hop=hop,
        strategy=strategy,
        alpha=alpha,
        k1=k1,
        b=b,
    )
    method = "passage_expansion_bm25"
    per_query_rows = add_experiment_columns(per_query_rows, args, method)
    summary_row = build_summary_row(
        args=args,
        method=method,
        num_queries=len(queries),
        summary=summary,
    )

    write_outputs(
        output_dir=output_dir,
        topk_records=topk_records,
        per_query_rows=per_query_rows,
        summary_row=summary_row,
        traces=expansion_traces,
    )

    print(f"Wrote top-k results to {output_dir}/topk.jsonl")
    print(f"Wrote per-query metrics to {output_dir}/per_query.csv")
    print(f"Wrote summary metrics to {output_dir}/summary.csv")
    print(f"Wrote expansion traces to {output_dir}/expansion_traces.jsonl")

    return {
        "results_by_id": results_by_id,
        "topk_records": topk_records,
        "per_query_rows": per_query_rows,
        "summary_row": summary_row,
        "summary": summary,
        "expansion_traces": expansion_traces,
    }


def main():
    """Load inputs, run passage expansion retrieval, evaluate, and save."""
    args = parse_args()

    queries = load_jsonl(args.queries)
    passages = load_passages(args.passages)
    qrels = load_qrels(args.qrels)
    passage_concept_rows = load_jsonl(args.passage_concepts)
    graph = load_graph(args.graph)

    passage_concepts_by_id = build_passage_concepts_by_id(passage_concept_rows)
    concept_to_passages = build_concept_to_passages(passage_concept_rows)
    retriever = BM25Retriever(passages, k1=args.k1, b=args.b)
    output_dir = resolve_output_dir(args)

    run_passage_expansion_experiment(
        queries=queries,
        retriever=retriever,
        passage_concepts_by_id=passage_concepts_by_id,
        concept_to_passages=concept_to_passages,
        graph=graph,
        qrels=qrels,
        hop=args.hop,
        strategy=args.strategy,
        alpha=args.alpha,
        top_k=args.top_k,
        k1=args.k1,
        b=args.b,
        output_dir=output_dir,
    )


if __name__ == "__main__":
    main()
