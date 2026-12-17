from algorithms.max_heap import MaxHeap


def test_insert_peek_extract_and_empty():
    heap = MaxHeap[int]()
    assert heap.peek_max() is None
    assert heap.extract_max() is None

    for number in (5, 1, 9, 3, 9, -2):
        heap.insert(number)

    assert heap.peek_max() == 9
    assert heap.extract_max() == 9
    assert heap.extract_max() == 9
    assert heap.size() == 4


def test_build_heap_and_heap_property():
    heap = MaxHeap[int]()
    heap.build_heap([3, 1, 7, 2, 8, 5])
    assert heap.peek_max() == 8

    extracted = []
    while not heap.is_empty():
        extracted.append(heap.extract_max())
    assert extracted == [8, 7, 5, 3, 2, 1]


def test_duplicate_and_negative_values():
    heap = MaxHeap[int]()
    heap.build_heap([-5, -1, -3])
    assert heap.extract_max() == -1
    assert heap.extract_max() == -3
    assert heap.extract_max() == -5


def test_book_popularity_with_tie_by_title():
    heap = MaxHeap[dict](
        key=lambda book: book["borrow_count"],
        tie_key=lambda book: book["title"],
    )
    heap.build_heap([
        {"title": "Zulu", "borrow_count": 12},
        {"title": "Alpha", "borrow_count": 12},
        {"title": "Beta", "borrow_count": 20},
    ])

    assert heap.extract_max()["title"] == "Beta"
    assert heap.extract_max()["title"] == "Zulu"
    assert heap.extract_max()["title"] == "Alpha"

