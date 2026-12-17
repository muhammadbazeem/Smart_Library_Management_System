import random
from time import perf_counter
from typing import Callable

from algorithms.bst import BinarySearchTree
from algorithms.hash_table import HashTable
from algorithms.max_heap import MaxHeap
from algorithms.merge_sort import merge_sort
from algorithms.searching import binary_search, linear_search


MAX_BENCHMARK_SIZE = 2000


def _average_runtime(operation: Callable[[], object], repetitions: int) -> float:
    elapsed = 0.0
    for _ in range(repetitions):
        started = perf_counter()
        operation()
        elapsed += perf_counter() - started
    return elapsed / repetitions


def _balanced_insertion_order(values: list[int]) -> list[int]:
    order: list[int] = []

    def visit(low: int, high: int) -> None:
        if low > high:
            return
        middle = (low + high) // 2
        order.append(values[middle])
        visit(low, middle - 1)
        visit(middle + 1, high)

    visit(0, len(values) - 1)
    return order


def benchmark_algorithms(
    sizes: list[int],
    repetitions: int = 3,
    seed: int = 2026,
) -> list[dict]:
    """Benchmark equivalent or explicitly named workloads with fixed input data."""
    if not sizes:
        raise ValueError("Select at least one dataset size.")
    if any(size < 1 or size > MAX_BENCHMARK_SIZE for size in sizes):
        raise ValueError(f"Dataset sizes must be between 1 and {MAX_BENCHMARK_SIZE}.")
    if repetitions < 1 or repetitions > 10:
        raise ValueError("Repetitions must be between 1 and 10.")

    results: list[dict] = []
    for size in sizes:
        random_values = random.Random(seed + size).sample(
            range(size * 10 + 1), size
        )
        search_data = random_values
        binary_data = merge_sort(search_data)
        target = binary_data[-1]
        linear_result = linear_search(search_data, target)
        binary_result = binary_search(binary_data, target)

        merge_seconds = _average_runtime(
            lambda values=random_values: merge_sort(values),
            repetitions,
        )

        hash_metrics = {}
        for load_limit in (0.5, 0.75, 1.0):
            table = HashTable[int, int](
                initial_capacity=max(1, size),
                load_factor_limit=load_limit,
            )
            for value in search_data:
                table.insert(value, value)
            hash_metrics[str(load_limit)] = {
                "seconds": _average_runtime(
                    lambda: table.search(target), repetitions
                ),
                "target_found": table.search(target) is not None,
                "load_factor": table.load_factor,
                "capacity": table.capacity,
                "collisions": table.collisions,
            }

        balanced_order = _balanced_insertion_order(binary_data)

        def build_bst(order: list[int]) -> BinarySearchTree[int, int]:
            tree: BinarySearchTree[int, int] = BinarySearchTree()
            for value in order:
                tree.insert(value, value)
            return tree

        balanced_tree = build_bst(balanced_order)
        skewed_tree = build_bst(binary_data)
        balanced_seconds = _average_runtime(
            lambda: balanced_tree.search(target), repetitions
        )
        skewed_seconds = _average_runtime(
            lambda: skewed_tree.search(target), repetitions
        )

        heap = MaxHeap[int]()
        heap_build_seconds = _average_runtime(
            lambda: heap.build_heap(random_values), repetitions
        )

        def extract_all() -> float:
            extraction_heap = MaxHeap[int]()
            extraction_heap.build_heap(random_values)
            started = perf_counter()
            while not extraction_heap.is_empty():
                extraction_heap.extract_max()
            return perf_counter() - started

        heap_extraction_seconds = sum(
            extract_all() for _ in range(repetitions)
        ) / repetitions

        results.append({
            "size": size,
            "target": target,
            "binary_sort_included": False,
            "linear_search_seconds": _average_runtime(
                lambda: linear_search(search_data, target), repetitions
            ),
            "binary_search_seconds": _average_runtime(
                lambda: binary_search(binary_data, target), repetitions
            ),
            "linear_comparisons": linear_result.comparisons,
            "linear_probes": linear_result.probes,
            "binary_comparisons": binary_result.comparisons,
            "binary_probes": binary_result.probes,
            "merge_sort_seconds": merge_seconds,
            "hash_lookup": hash_metrics,
            "balanced_bst_search_seconds": balanced_seconds,
            "skewed_bst_search_seconds": skewed_seconds,
            "balanced_bst_target_found": balanced_tree.search(target) is not None,
            "skewed_bst_target_found": skewed_tree.search(target) is not None,
            "heap_build_seconds": heap_build_seconds,
            "heap_extract_all_seconds": heap_extraction_seconds,
        })
    return results
