from algorithms.searching import binary_search, linear_search


def test_linear_search_existing_missing_and_empty():
    result = linear_search([10, 20, 30], 20)
    assert result.index == 1
    assert result.comparisons == 2

    missing = linear_search([10, 20, 30], 99)
    assert missing.index == -1
    assert missing.comparisons == 3
    assert linear_search([], 1).index == -1


def test_linear_search_single_duplicate_and_key():
    assert linear_search([7], 7).comparisons == 1
    assert linear_search([4, 4, 4], 4).index == 0

    books = [
        {"id": 1, "title": "Alpha"},
        {"id": 2, "title": "Beta"},
    ]
    result = linear_search(books, "Beta", key=lambda book: book["title"])
    assert result.index == 1
    assert result.comparisons == 2


def test_binary_search_existing_missing_and_empty():
    result = binary_search([2, 4, 6, 8, 10], 8)
    assert result.index == 3
    assert result.comparisons == 3
    assert result.probes == 2

    missing = binary_search([2, 4, 6], 5)
    assert missing.index == -1
    assert missing.comparisons == 4
    assert missing.probes == 2
    empty = binary_search([], 1)
    assert empty.index == -1
    assert empty.comparisons == 0
    assert empty.probes == 0


def test_binary_search_counts_success_and_boundary_comparisons_exactly():
    assert binary_search([1], 1).comparisons == 1
    assert binary_search([1], 2).comparisons == 2

    first = binary_search([1, 2, 3, 4, 5], 1)
    assert (first.index, first.comparisons, first.probes) == (0, 3, 2)
    last = binary_search([1, 2, 3, 4, 5], 5)
    assert (last.index, last.comparisons, last.probes) == (4, 5, 3)


def test_binary_search_by_book_field():
    books = [
        {"id": 1, "title": "Alpha"},
        {"id": 2, "title": "Beta"},
        {"id": 3, "title": "Gamma"},
    ]
    result = binary_search(books, "Gamma", key=lambda book: book["title"])
    assert result.index == 2
    assert result.comparisons == 3


def test_search_trace_is_emitted_by_the_actual_search_loops():
    linear_steps = []
    linear_result = linear_search(
        ["alpha", "beta", "gamma"],
        "beta",
        trace=linear_steps.append,
    )
    assert linear_result.comparisons == 2
    assert [step["value"] for step in linear_steps] == ["alpha", "beta"]
    assert linear_steps[-1]["matched"] is True

    binary_steps = []
    binary_result = binary_search(
        [1, 3, 5, 7, 9],
        7,
        trace=binary_steps.append,
    )
    assert binary_result.index == 3
    assert binary_result.probes == len(binary_steps)
    assert binary_result.comparisons == 3
    assert [step["probe_comparisons"] for step in binary_steps] == [2, 1]
    assert binary_steps[-1]["outcome"] == "found"

