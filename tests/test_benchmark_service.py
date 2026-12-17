import pytest

from services.benchmark_service import benchmark_algorithms


def test_benchmark_returns_metrics_for_each_algorithm_workload():
    results = benchmark_algorithms([10, 25], repetitions=2, seed=7)

    assert [row["size"] for row in results] == [10, 25]
    for row in results:
        assert row["linear_comparisons"] >= 1
        assert row["linear_probes"] == row["linear_comparisons"]
        assert 1 <= row["binary_probes"] <= row["size"]
        assert row["binary_probes"] <= row["binary_comparisons"] <= (
            2 * row["binary_probes"]
        )
        assert row["target"] in range(row["size"] * 10 + 1)
        assert row["binary_sort_included"] is False
        assert set(row["hash_lookup"]) == {"0.5", "0.75", "1.0"}
        assert all(
            metrics["target_found"] for metrics in row["hash_lookup"].values()
        )
        assert row["balanced_bst_target_found"]
        assert row["skewed_bst_target_found"]
        assert row["merge_sort_seconds"] >= 0
        assert row["heap_build_seconds"] >= 0
        assert row["heap_extract_all_seconds"] >= 0


def test_benchmark_rejects_unbounded_inputs_and_bad_repetitions():
    with pytest.raises(ValueError):
        benchmark_algorithms([], repetitions=1)
    with pytest.raises(ValueError):
        benchmark_algorithms([2001], repetitions=1)
    with pytest.raises(ValueError):
        benchmark_algorithms([10], repetitions=0)

