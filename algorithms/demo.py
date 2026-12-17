"""Small, runnable examples of the custom algorithms in library scenarios."""

from algorithms.bst import BinarySearchTree
from algorithms.hash_table import HashTable
from algorithms.max_heap import MaxHeap
from algorithms.merge_sort import merge_sort
from algorithms.searching import binary_search, linear_search


def demonstrate() -> None:
    books = [
        {"book_id": 101, "title": "Algorithms", "author": "Cormen", "borrow_count": 12},
        {"book_id": 102, "title": "Databases", "author": "Silberschatz", "borrow_count": 18},
        {"book_id": 103, "title": "Networks", "author": "Tanenbaum", "borrow_count": 9},
    ]

    book_index = HashTable[int, dict]()
    for book in books:
        book_index.insert(book["book_id"], book)
    print("Hash table lookup:", book_index.search(102)["title"])

    title_index = BinarySearchTree[str, dict]()
    for book in books:
        title_index.insert(book["title"], book)
    print("BST inorder titles:", [key for key, _ in title_index.inorder_traversal()])

    print("Merge-sorted titles:", [
        book["title"]
        for book in merge_sort(books, key=lambda book: book["title"])
    ])

    popularity = MaxHeap[dict](
        key=lambda book: book["borrow_count"],
        tie_key=lambda book: book["title"],
    )
    popularity.build_heap(books)
    print("Most borrowed:", popularity.peek_max()["title"])

    print("Linear search comparison:", linear_search(books, "Networks", lambda book: book["title"]))
    sorted_by_title = merge_sort(books, key=lambda book: book["title"])
    print("Binary search comparison:", binary_search(
        sorted_by_title, "Networks", lambda book: book["title"]
    ))


if __name__ == "__main__":
    demonstrate()
