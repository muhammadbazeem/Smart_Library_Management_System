from algorithms.bst import BinarySearchTree


def test_insert_search_case_insensitive_and_duplicate_update():
    tree = BinarySearchTree[str, str]()
    tree.insert("Algorithms", "first")
    tree.insert("ALGORITHMS", "updated")

    assert tree.search("algorithms") == "updated"
    assert tree.size() == 1


def test_unicode_casefolded_string_search():
    tree = BinarySearchTree[str, str]()
    tree.insert("Straße", "book")
    assert tree.search("STRASSE") == "book"


def test_traversals_empty_and_populated():
    empty = BinarySearchTree[str, int]()
    assert empty.inorder_traversal() == []
    assert empty.height() == 0
    assert empty.get_minimum() is None
    assert empty.get_maximum() is None

    tree = BinarySearchTree[str, int]()
    for key in ("M", "B", "Z", "A", "C"):
        tree.insert(key, ord(key))

    assert [key for key, _ in tree.inorder_traversal()] == ["A", "B", "C", "M", "Z"]
    assert [key for key, _ in tree.preorder_traversal()][0] == "M"
    assert [key for key, _ in tree.postorder_traversal()][-1] == "M"


def test_delete_leaf_one_child_and_two_children():
    tree = BinarySearchTree[int, str]()
    for key in (50, 30, 70, 20, 40, 60, 80):
        tree.insert(key, str(key))

    assert tree.delete(20)
    assert tree.search(20) is None
    assert tree.delete(30)
    assert tree.search(30) is None
    assert tree.delete(50)
    assert tree.search(50) is None
    assert tree.inorder_traversal()[0][0] == 40
    assert tree.delete(999) is False


def test_one_child_and_skewed_tree():
    tree = BinarySearchTree[int, str]()
    tree.insert(10, "ten")
    tree.insert(5, "five")
    tree.insert(3, "three")

    assert tree.delete(5)
    assert tree.search(3) == "three"
    assert tree.height() == 2

    skewed = BinarySearchTree[int, int]()
    for number in range(1, 6):
        skewed.insert(number, number)
    assert skewed.height() == 5


def test_skewed_tree_traversals_exceed_python_recursion_limit():
    tree = BinarySearchTree[int, int]()
    for number in range(1, 1200):
        tree.insert(number, number)

    assert tree.height() == 1199
    assert len(tree.inorder_traversal()) == 1199
    assert len(tree.preorder_traversal()) == 1199
    assert len(tree.postorder_traversal()) == 1199

