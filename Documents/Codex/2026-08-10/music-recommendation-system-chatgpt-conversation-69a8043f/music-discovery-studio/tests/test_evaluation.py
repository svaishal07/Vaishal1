from app.evaluation import EVALUATION_CASES, catalog_coverage, evaluate_local_catalog, intra_list_diversity, precision_at_k, recall_at_k
from app.recommender import recommend


def test_standard_ranking_metrics_are_computed_correctly():
    assert precision_at_k(["a", "b", "c"], {"a", "c"}, 2) == 0.5
    assert recall_at_k(["a", "b", "c"], {"a", "c"}, 2) == 0.5


def test_offline_evaluation_has_relevance_and_diversity_signal():
    metrics = evaluate_local_catalog(k=5)
    assert metrics["cases"] == float(len(EVALUATION_CASES))
    assert metrics["precision_at_5"] >= 0.45
    assert metrics["recall_at_5"] > 0
    # Focused study/workout intents should remain coherent; this lower bound
    # still verifies mixed artist/genre/mood/language signals in each result set.
    assert metrics["intra_list_diversity"] >= 0.50
    assert metrics["catalog_coverage"] > 0


def test_diversity_and_coverage_helpers_use_catalog_metadata():
    picks = recommend("instrumental focus music", "focus", "study", "Instrumental", 70, set(), set(), limit=5)
    assert intra_list_diversity(picks) > 0
    assert catalog_coverage([picks]) > 0
