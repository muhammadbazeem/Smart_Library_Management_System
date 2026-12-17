from algorithms.merge_sort import merge_sort


def test_empty_single_sorted_reverse_and_duplicates():
    assert merge_sort([]) == []
    assert merge_sort([7]) == [7]
    assert merge_sort([1, 2, 3, 4]) == [1, 2, 3, 4]
    assert merge_sort([4, 3, 2, 1]) == [1, 2, 3, 4]
    assert merge_sort([4, 3, 2, 1], reverse=True) == [4, 3, 2, 1]
    assert merge_sort([3, -1, 3, 0]) == [-1, 0, 3, 3]


def test_strings_and_key_function():
    assert merge_sort(["pear", "Apple", "banana"], key=str.lower) == [
        "Apple",
        "banana",
        "pear",
    ]
    assert merge_sort(["pear", "Apple", "banana"], key=str.lower, reverse=True) == [
        "pear",
        "banana",
        "Apple",
    ]


def test_book_records_stability_and_input_preservation():
    books = [
        {"title": "Zulu", "author": "A", "year": 2020},
        {"title": "Alpha", "author": "C", "year": 2019},
        {"title": "Beta", "author": "B", "year": 2020},
    ]
    original = [dict(book) for book in books]

    sorted_by_title = merge_sort(books, key=lambda book: book["title"])
    assert [book["title"] for book in sorted_by_title] == ["Alpha", "Beta", "Zulu"]
    assert books == original

    stable = merge_sort(
        [{"name": "first", "rank": 2}, {"name": "second", "rank": 1}, {"name": "third", "rank": 2}],
        key=lambda item: item["rank"],
    )
    assert [item["name"] for item in stable] == ["second", "first", "third"]


def test_merge_sort_trace_reports_real_split_and_merge_steps():
    steps = []
    assert merge_sort([4, 1, 3, 2], trace=steps.append) == [1, 2, 3, 4]
    assert any(step["action"] == "split" for step in steps)
    assert any(step["action"] == "merge" for step in steps)

