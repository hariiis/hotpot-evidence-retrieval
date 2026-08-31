"""
Graph-based passage expansion for concept-aware evidence retrieval.

This module starts from a BM25 seed set, reads the concepts attached to those
seed passages, expands through the concept graph, finds passages containing the
neighbor concepts, and reranks the merged candidate pool with a normalized
BM25/graph score interpolation.
"""

import math

try:
    from .graph_query_expansion import (
        SUPPORTED_RANKING_STRATEGIES,
        _edge_weight,
    )
    from graph.build_graph import deduplicate_concepts
except ImportError:  # pragma: no cover - used when scripts import modules directly
    from graph_query_expansion import (
        SUPPORTED_RANKING_STRATEGIES,
        _edge_weight,
    )
    from graph.build_graph import deduplicate_concepts


# 1. Building dictionaries

def build_passage_concepts_by_id(passage_concept_rows):
    """Return passage_id -> deduplicated concepts in source order."""
    passage_concepts_by_id = {}

    for row in passage_concept_rows:
        passage_id = row["passage_id"]
        passage_concepts_by_id[passage_id] = deduplicate_concepts(
            row.get("concepts") or []
        )

    return passage_concepts_by_id


def build_concept_to_passages(passage_concept_rows):
    """Return concept -> passage_ids for exact normalized concept matching."""
    concept_to_passages = {}

    for row in passage_concept_rows:
        passage_id = row["passage_id"]

        for concept in deduplicate_concepts(row.get("concepts") or []):
            concept_to_passages.setdefault(concept, []).append(passage_id)

    return concept_to_passages


# 2. Baseline concept collection

def collect_baseline_concepts(baseline_results, passage_concepts_by_id):
    """Collect concepts from BM25 seed passages in ranked passage order."""
    concepts = []

    for result in baseline_results:
        passage_id = result["passage_id"]
        concepts.extend(passage_concepts_by_id.get(passage_id, []))

    return deduplicate_concepts(concepts)


def match_baseline_concepts(baseline_concepts, graph):
    """Split baseline concepts by whether they exist as graph nodes."""
    matched_baseline_concepts = []
    unmatched_baseline_concepts = []

    for concept in baseline_concepts:
        if concept in graph:
            matched_baseline_concepts.append(concept)
        else:
            unmatched_baseline_concepts.append(concept)

    return matched_baseline_concepts, unmatched_baseline_concepts


# 3. Neighbor concept collection

def collect_neighbor_concepts(
    baseline_concepts,
    graph,
    hop=1,
    strategy="edge_weight",
):
    """
    Collect graph-neighbor concepts from baseline passage concepts.

    Returns ranked dictionaries with concept, score, hop, and source_concept.
    Scores use the requested strategy. For hop=2, the raw path score is the sum
    of the two edge weights.
    """
    if hop not in {0, 1, 2}:
        raise ValueError("hop must be 0, 1, or 2")
    if strategy not in SUPPORTED_RANKING_STRATEGIES:
        supported = "', '".join(sorted(SUPPORTED_RANKING_STRATEGIES))
        raise ValueError(f"strategy must be one of '{supported}'")

    if hop == 0:
        return []

    baseline_concept_set = set(baseline_concepts)
    best_neighbors = {}

    for source_concept in baseline_concepts:
        if source_concept not in graph:
            continue

        for neighbor in graph.neighbors(source_concept):
            _add_neighbor_candidate(
                best_neighbors=best_neighbors,
                concept=neighbor,
                source_concept=source_concept,
                raw_score=_edge_weight(graph, source_concept, neighbor),
                hop=1,
                baseline_concept_set=baseline_concept_set,
                graph=graph,
                strategy=strategy,
            )

            if hop == 1:
                continue

            for second_hop_neighbor in graph.neighbors(neighbor):
                raw_score = (
                    _edge_weight(graph, source_concept, neighbor)
                    + _edge_weight(graph, neighbor, second_hop_neighbor)
                )
                _add_neighbor_candidate(
                    best_neighbors=best_neighbors,
                    concept=second_hop_neighbor,
                    source_concept=source_concept,
                    raw_score=raw_score,
                    hop=2,
                    baseline_concept_set=baseline_concept_set,
                    graph=graph,
                    strategy=strategy,
                )

    ranked_neighbors = list(best_neighbors.values())
    ranked_neighbors.sort(
        key=lambda item: (
            -item["score"],
            item["hop"],
            item["concept"],
            item["source_concept"],
        )
    )

    return ranked_neighbors


# 4. Graph candidate collection

def collect_graph_candidate_passages(neighbor_concepts, concept_to_passages):
    """Return all passages containing at least one neighbor concept."""
    candidate_passage_ids = set()

    for item in neighbor_concepts:
        candidate_passage_ids.update(concept_to_passages.get(item["concept"], []))

    return candidate_passage_ids


# 5. Passage scoring and normalization

def score_passage_graph_connection(
    passage_id,
    passage_concepts_by_id,
    neighbor_score_by_concept,
):
    """Return the strongest neighbor-concept connection score for a passage."""
    best_score = 0.0

    for concept in passage_concepts_by_id.get(passage_id, []):
        best_score = max(best_score, neighbor_score_by_concept.get(concept, 0.0))

    return best_score


def normalize_scores(scores):
    """Normalize non-negative scores by the maximum score in the mapping."""
    if not scores:
        return {}

    max_score = max(scores.values())

    if max_score <= 0:
        return {key: 0.0 for key in scores}

    return {
        key: value / max_score
        for key, value in scores.items()
    }


# 6. Candidate reranking

def rerank_merged_candidates(
    query,
    baseline_results,
    graph_candidate_passage_ids,
    neighbor_concepts,
    passage_concepts_by_id,
    retriever,
    alpha=0.5,
    top_k=10,
):
    """
    Merge BM25 seeds with graph candidates and rerank by interpolated score.

    final_score = alpha * normalized_bm25_score
                  + (1 - alpha) * normalized_graph_score

    Scores are normalized per query by dividing by the maximum non-zero score
    within the merged candidate pool. The graph score for a passage is the
    strongest single connection between any baseline concept and any neighbor
    concept contained by that candidate passage.
    """
    if not 0 <= alpha <= 1:
        raise ValueError("alpha must be between 0 and 1")
    if top_k <= 0:
        return [], []

    # Rerank only the union of BM25 seed passages and graph-expanded passages.
    baseline_passage_ids = {result["passage_id"] for result in baseline_results}
    merged_passage_ids = baseline_passage_ids | set(graph_candidate_passage_ids)
    # Drop passage IDs that do not exist in the active BM25 index.
    known_passage_ids = set(retriever.passage_ids)
    merged_passage_ids &= known_passage_ids

    # Convert neighbor concept scores into passage-level graph scores.
    neighbor_score_by_concept = {
        item["concept"]: item["score"]
        for item in neighbor_concepts
    }
    bm25_scores = retriever.score_passages(query, merged_passage_ids)
    graph_scores = {
        passage_id: score_passage_graph_connection(
            passage_id=passage_id,
            passage_concepts_by_id=passage_concepts_by_id,
            neighbor_score_by_concept=neighbor_score_by_concept,
        )
            for passage_id in merged_passage_ids
    }

    # Normalize BM25 and graph scores separately before interpolation because
    # they are measured on different scales.
    normalized_bm25_scores = normalize_scores(bm25_scores)
    normalized_graph_scores = normalize_scores(graph_scores)

    ranked_candidates = []
    for passage_id in merged_passage_ids:
        normalized_bm25 = normalized_bm25_scores.get(passage_id, 0.0)
        normalized_graph = normalized_graph_scores.get(passage_id, 0.0)
        final_score = (
            alpha * normalized_bm25
            + (1 - alpha) * normalized_graph
        )
        ranked_candidates.append(
            {
                "passage_id": passage_id,
                "score": final_score,
                "bm25_score": bm25_scores.get(passage_id, 0.0),
                "graph_score": graph_scores.get(passage_id, 0.0),
                "normalized_bm25_score": normalized_bm25,
                "normalized_graph_score": normalized_graph,
            }
        )

    ranked_candidates.sort(
        key=lambda item: (
            -item["score"],
            -item["normalized_bm25_score"],
            -item["normalized_graph_score"],
            item["passage_id"],
        )
    )

    return ranked_candidates[:top_k], ranked_candidates


# 7. Helper functions

def _add_neighbor_candidate(
    best_neighbors,
    concept,
    source_concept,
    raw_score,
    hop,
    baseline_concept_set,
    graph,
    strategy,
):
    """Keep the strongest path from baseline concepts to one neighbor concept."""
    if concept in baseline_concept_set:
        return

    score = rank_neighbor_score(
        concept=concept,
        graph=graph,
        raw_score=raw_score,
        strategy=strategy,
    )
    current = best_neighbors.get(concept)

    if current is None or _is_better_neighbor(score, hop, source_concept, current):
        best_neighbors[concept] = {
            "concept": concept,
            "score": score,
            "raw_score": raw_score,
            "hop": hop,
            "source_concept": source_concept,
        }


def _is_better_neighbor(score, hop, source_concept, current):
    """Return True if a neighbor path should replace the current best path."""
    return (
        score > current["score"]
        or (
            score == current["score"]
            and (
                hop < current["hop"]
                or (
                    hop == current["hop"]
                    and source_concept < current["source_concept"]
                )
            )
        )
    )


def rank_neighbor_score(concept, graph, raw_score, strategy):
    """Score one neighbor concept under the selected graph ranking strategy."""
    if strategy == "edge_weight":
        return raw_score

    passage_count = max(1, graph.nodes[concept].get("passage_count", 1))
    return raw_score / math.log(2 + passage_count)
