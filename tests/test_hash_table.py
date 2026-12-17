from algorithms.hash_table import HashTable


def test_insert_search_update_and_contains():
    table = HashTable[str, str]()
    table.insert("b001", "Data Structures")
    table.insert("b001", "Algorithms")

    assert table.search("b001") == "Algorithms"
    assert table.contains("b001")
    assert table.size == 1


def test_delete_existing_and_missing():
    table = HashTable[int, str]()
    table.insert(1, "one")
    table.insert(2, "two")

    assert table.delete(1)
    assert not table.delete(99)
    assert table.search(1) is None
    assert table.search(2) == "two"


def test_empty_missing_get_and_load_factor():
    table = HashTable[str, int](initial_capacity=4)
    assert table.search("missing") is None
    assert table.get("missing", 7) == 7
    assert table.load_factor == 0


def test_none_values_are_still_present_keys():
    table = HashTable[str, None]()
    table.insert("present", None)
    assert table.search("present") is None
    assert table.contains("present")
    assert "present" in table


def test_collision_and_resize():
    table = HashTable[int, str](initial_capacity=2, load_factor_limit=0.5)
    for number in range(20):
        table.insert(number, str(number))

    assert table.capacity > 2
    assert table.size == 20
    assert all(table.search(number) == str(number) for number in range(20))
    assert table.inspect_buckets()


def test_delete_handles_chain_items():
    table = HashTable[int, str](initial_capacity=1)
    table.insert(1, "one")
    table.insert(2, "two")
    table.insert(3, "three")

    assert table.delete(1)
    assert table.delete(2)
    assert table.delete(3)
    assert table.size == 0

