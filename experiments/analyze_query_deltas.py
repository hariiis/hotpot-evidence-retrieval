"""
Analyze Week 6 query-level metric deltas against the BM25 baseline.

This script joins saved per-query metrics from the BM25 baseline, main
expansion, and filtered expansion runs. It writes a detailed long-format delta
CSV for case-study selection, then aggregates that detail into a stability
summary by method and metric.
"""

import argparse
import csv
import sys
from dataclasses import dataclass
from pathlib import Path


# Add project modules to the import path when this script is run directly.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT / "src"))

from utils.file_io import load_jsonl, write_csv


BASELINE_METHOD = "bm25_baseline"
METRIC_NAMES = [
    "recall_at_5",
    "recall_at_10",
    "mrr_at_10",
    "ndcg_at_10",
]
PER_QUERY_DELTA_COLUMNS = [
    "query_id",
    "question",
    "query_type",
    "baseline_method",
    "method",
    "hop",
    "top_n",
    "strategy",
    "metric",
    "baseline_value",
    "method_value",
    "delta",
    "delta_sign",
]
SUMMARY_COLUMNS = [
    "method",
    "metric",
    "num_positive_delta",
    "num_zero_delta",
    "num_negative_delta",
    "mean_delta",
    "min_delta",
    "max_delta",
]

# The BM25 baseline and graph-expansion runs use different per-query CSV
# column names, so each canonical metric accepts all known aliases.
METRIC_COLUMN_ALIASES = {
    "recall_at_5": ["recall_at_5", "Recall@5"],
    "recall_at_10": ["recall_at_10", "Recall@10"],
    "mrr_at_10": ["mrr_at_10", "MRR@10", "RR@10"],
    "ndcg_at_10": ["ndcg_at_10", "nDCG@10"],
}

EPSILON = 1e-9


# 0. Helper

def format_float(value):
    """Format metric values with the same stable precision as other reports."""
    return f"{value:.6f}"


def delta_sign(delta):
    """Classify a metric delta while treating tiny floating-point noise as zero."""
    if delta > EPSILON:
        return "positive"

    if delta < -EPSILON:
        return "negative"

    return "zero"


# 1. Configuration

def parse_args():
    """Parse command-line arguments for the query-level delta analysis."""
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--queries",
        default="data/processed/hotpotqa/queries.jsonl",
        help="HotpotQA processed query metadata with query_id, query, and type.",
    )
    parser.add_argument(
        "--bm25_per_query",
        default="reports/results/week6_ablation/bm25_baseline/per_query.csv",
        help="Per-query metrics CSV for the BM25 baseline.",
    )
    parser.add_argument(
        "--main_expansion_per_query",
        default="reports/results/week6_ablation/main_expansion/per_query.csv",
        help="Per-query metrics CSV for the main graph-expansion run.",
    )
    parser.add_argument(
        "--filtered_expansion_per_query",
        default="reports/results/week6_ablation/filtered_expansion/per_query.csv",
        help="Per-query metrics CSV for the filtered graph-expansion run.",
    )
    parser.add_argument(
        "--detail_output",
        default="reports/results/week6_query_level_stability/week6_per_query_deltas.csv",
        help="Output CSV path for per-query metric deltas.",
    )
    parser.add_argument(
        "--summary_output",
        default="reports/results/week6_query_level_stability/week6_query_delta_summary.csv",
        help="Output CSV path for method/metric delta summary.",
    )

    return parser.parse_args()


@dataclass(frozen=True)
class MethodConfig:
    """Store one comparison method label and its per-query metric CSV path."""

    method: str
    per_query_path: Path


def get_comparison_method_configs(args):
    """Return the Week 6 expansion methods compared against BM25."""
    return [
        MethodConfig("main_expansion", Path(args.main_expansion_per_query)),
        MethodConfig(
            "filtered_expansion",
            Path(args.filtered_expansion_per_query),
        ),
    ]


# 2. Loading

def load_query_metadata(queries_path):
    """Return query_id -> question/type metadata for case-study filtering."""
    query_metadata = {}
    skipped_rows = 0

    for row in load_jsonl(queries_path):
        query_id = row.get("query_id")
        question = row.get("query")
        query_type = row.get("type")

        if not query_id or question is None:
            skipped_rows += 1
            continue

        query_metadata[query_id] = {
            "question": question,
            "query_type": query_type or "",
        }

    if skipped_rows:
        print(f"Skipped {skipped_rows} query rows without query_id/question")

    return query_metadata


def first_present_column(fieldnames, aliases, source_path):
    """Return the first available column name from a list of metric aliases."""
    for alias in aliases:
        if alias in fieldnames:
            return alias

    joined_aliases = ", ".join(aliases)
    raise ValueError(
        f"{source_path} is missing one of these columns: {joined_aliases}"
    )


def load_per_query_metrics(per_query_path):
    """Load per-query metrics plus expansion settings by query ID."""
    per_query_path = Path(per_query_path)
    rows_by_id = {}

    with per_query_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)

        if not reader.fieldnames or "query_id" not in reader.fieldnames:
            raise ValueError(f"{per_query_path} must contain a query_id column")

        metric_columns = {
            metric_name: first_present_column(
                reader.fieldnames,
                aliases,
                per_query_path,
            )
            for metric_name, aliases in METRIC_COLUMN_ALIASES.items()
        }

        for row in reader:
            query_id = row["query_id"]

            if query_id in rows_by_id:
                raise ValueError(
                    f"Duplicate query_id in {per_query_path}: {query_id}"
                )

            rows_by_id[query_id] = {
                "metrics": {
                    metric_name: float(row[column_name])
                    for metric_name, column_name in metric_columns.items()
                },
                "hop": row.get("hop", ""),
                "top_n": row.get("top_n", ""),
                "strategy": row.get("strategy", ""),
            }

    return rows_by_id


# 3. Validation

def validate_query_sets(baseline_rows, comparison_rows_by_method):
    """Raise when comparison methods do not match the BM25 query set."""
    baseline_ids = set(baseline_rows)

    for method, rows_by_id in comparison_rows_by_method.items():
        method_ids = set(rows_by_id)

        if method_ids == baseline_ids:
            continue

        missing_ids = baseline_ids - method_ids
        extra_ids = method_ids - baseline_ids
        missing_examples = ", ".join(sorted(missing_ids)[:5])
        extra_examples = ", ".join(sorted(extra_ids)[:5])

        raise ValueError(
            f"{method} has a different query set than {BASELINE_METHOD}: "
            f"missing={len(missing_ids)} [{missing_examples}], "
            f"extra={len(extra_ids)} [{extra_examples}]"
        )


def validate_query_metadata_coverage(query_ids, query_metadata):
    """Raise when metric rows lack question metadata needed for case studies."""
    missing_metadata_ids = {
        query_id for query_id in query_ids if query_id not in query_metadata
    }

    if missing_metadata_ids:
        missing_examples = ", ".join(sorted(missing_metadata_ids)[:5])

        raise ValueError(
            "Per-query metrics contain query IDs without metadata: "
            f"count={len(missing_metadata_ids)}, "
            f"examples=[{missing_examples}]"
        )


# 4. Delta Calculation

def build_per_query_delta_rows(
    baseline_rows,
    comparison_rows_by_method,
    query_metadata,
):
    """Build one long-format row per query, comparison method, and metric."""
    output_rows = []

    for method, comparison_rows in comparison_rows_by_method.items():
        for query_id in sorted(baseline_rows):
            baseline_metrics = baseline_rows[query_id]["metrics"]
            comparison_row = comparison_rows[query_id]
            comparison_metrics = comparison_row["metrics"]
            metadata = query_metadata[query_id]

            for metric_name in METRIC_NAMES:
                baseline_value = baseline_metrics[metric_name]
                method_value = comparison_metrics[metric_name]
                delta = method_value - baseline_value

                output_rows.append(
                    {
                        "query_id": query_id,
                        "question": metadata["question"],
                        "query_type": metadata["query_type"],
                        "baseline_method": BASELINE_METHOD,
                        "method": method,
                        "hop": comparison_row["hop"],
                        "top_n": comparison_row["top_n"],
                        "strategy": comparison_row["strategy"],
                        "metric": metric_name,
                        "baseline_value": format_float(baseline_value),
                        "method_value": format_float(method_value),
                        "delta": format_float(delta),
                        "delta_sign": delta_sign(delta),
                    }
                )

    return output_rows


# 5. Aggregation

def summarize_delta_rows(per_query_delta_rows, method_order):
    """Aggregate per-query delta rows into method/metric stability counts."""
    grouped_deltas = {
        (method, metric_name): []
        for method in method_order
        for metric_name in METRIC_NAMES
    }

    for row in per_query_delta_rows:
        grouped_deltas[(row["method"], row["metric"])].append(
            float(row["delta"])
        )

    summary_rows = []
    for method, metric_name in grouped_deltas:
        deltas = grouped_deltas[(method, metric_name)]

        if not deltas:
            raise ValueError(
                f"No delta rows found for method={method}, metric={metric_name}"
            )

        summary_rows.append(
            {
                "method": method,
                "metric": metric_name,
                "num_positive_delta": sum(
                    1 for delta in deltas if delta_sign(delta) == "positive"
                ),
                "num_zero_delta": sum(
                    1 for delta in deltas if delta_sign(delta) == "zero"
                ),
                "num_negative_delta": sum(
                    1 for delta in deltas if delta_sign(delta) == "negative"
                ),
                "mean_delta": format_float(sum(deltas) / len(deltas)),
                "min_delta": format_float(min(deltas)),
                "max_delta": format_float(max(deltas)),
            }
        )

    return summary_rows


# 6. Output

def write_outputs(per_query_delta_rows, summary_rows, args):
    """Write the detailed delta CSV and its aggregate summary CSV."""
    write_csv(
        per_query_delta_rows,
        args.detail_output,
        PER_QUERY_DELTA_COLUMNS,
    )
    write_csv(summary_rows, args.summary_output, SUMMARY_COLUMNS)

    print(f"Wrote per-query deltas to {args.detail_output}")
    print(f"Wrote query-delta summary to {args.summary_output}")


# 7. main

def main():
    """Run the query-level delta analysis and write both Week 6 CSV outputs."""
    args = parse_args()
    query_metadata = load_query_metadata(args.queries)
    baseline_rows = load_per_query_metrics(args.bm25_per_query)
    comparison_configs = get_comparison_method_configs(args)
    comparison_rows_by_method = {
        config.method: load_per_query_metrics(config.per_query_path)
        for config in comparison_configs
    }

    validate_query_sets(baseline_rows, comparison_rows_by_method)
    validate_query_metadata_coverage(
        query_ids=baseline_rows,
        query_metadata=query_metadata,
    )

    per_query_delta_rows = build_per_query_delta_rows(
        baseline_rows=baseline_rows,
        comparison_rows_by_method=comparison_rows_by_method,
        query_metadata=query_metadata,
    )
    summary_rows = summarize_delta_rows(
        per_query_delta_rows=per_query_delta_rows,
        method_order=[config.method for config in comparison_configs],
    )
    write_outputs(per_query_delta_rows, summary_rows, args)


if __name__ == "__main__":
    main()
