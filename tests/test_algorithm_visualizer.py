import pytest

from pages.algorithm_analyzer import _build_hash_table_demo, _make_title_tree


def _book(book_id: int, title: str) -> dict:
    return {
        "book_id": book_id,
        "title": title,
        "author": "Example Author",
    }


@pytest.mark.parametrize("load_factor_limit", [0.5, 0.75, 1.0])
def test_hash_visualizer_demo_guarantees_collision_and_resize(load_factor_limit):
    books = [_book(1, "One"), _book(2, "Two"), _book(3, "Three")]

    table, initial_capacity, resized_capacity = _build_hash_table_demo(
        books, load_factor_limit
    )

    assert resized_capacity > initial_capacity
    assert table.capacity == resized_capacity
    assert table.collisions >= 1
    assert max(map(len, table.inspect_buckets())) >= 2
    assert table.load_factor == table.size / table.capacity
    for book in books:
        assert table.search(book["book_id"]) == book


def test_bst_visualizer_groups_duplicate_titles_and_deletes_title_node():
    books = [
        _book(1, "The Hobbit"),
        _book(2, " the HOBBIT "),
        _book(3, "Algorithms"),
    ]
    tree = _make_title_tree(books)

    duplicates = tree.search("THE HOBBIT")
    assert duplicates is not None
    assert [book["book_id"] for book in duplicates] == [1, 2]
    assert tree.size() == 2
    assert [key for key, _ in tree.inorder_traversal()] == [
        "Algorithms", " the HOBBIT "
    ]
    assert [key for key, _ in tree.preorder_traversal()]
    assert [key for key, _ in tree.postorder_traversal()]

    assert tree.delete("the hobbit") is True
    assert tree.search("The Hobbit") is None
