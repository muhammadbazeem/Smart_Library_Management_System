from typing import Generic, Iterable, Iterator, List, Tuple, TypeVar


K = TypeVar("K")
V = TypeVar("V")


class HashTable(Generic[K, V]):
    """Separate-chaining hash table; duplicate keys update their values."""

    def __init__(self, initial_capacity: int = 11, load_factor_limit: float = 0.75) -> None:
        if initial_capacity < 1:
            raise ValueError("Initial capacity must be at least 1.")
        if not 0 < load_factor_limit <= 1:
            raise ValueError("Load factor limit must be greater than 0 and at most 1.")

        self._buckets: List[List[Tuple[K, V]]] = [[] for _ in range(initial_capacity)]
        self._size = 0
        self._collisions = 0
        self.load_factor_limit = load_factor_limit

    def _hash(self, key: K) -> int:
        """Generate a bucket index for integer or string keys."""
        if isinstance(key, int) and not isinstance(key, bool):
            value = key
        elif isinstance(key, str):
            value = 5381
            for character in key:
                value = ((value * 33) + ord(character)) & 0xFFFFFFFF
        else:
            value = hash(key)
        return value % len(self._buckets)

    def insert(self, key: K, value: V) -> None:
        index = self._hash(key)
        bucket = self._buckets[index]

        for position, (existing_key, _) in enumerate(bucket):
            if existing_key == key:
                bucket[position] = (key, value)
                return

        if bucket:
            self._collisions += 1
        bucket.append((key, value))
        self._size += 1

        if self.load_factor > self.load_factor_limit:
            self._resize(len(self._buckets) * 2)

    def search(self, key: K) -> V | None:
        index = self._hash(key)
        for existing_key, value in self._buckets[index]:
            if existing_key == key:
                return value
        return None

    def get(self, key: K, default: V | None = None) -> V | None:
        result = self.search(key)
        return default if result is None else result

    def delete(self, key: K) -> bool:
        index = self._hash(key)
        bucket = self._buckets[index]
        for position, (existing_key, _) in enumerate(bucket):
            if existing_key == key:
                del bucket[position]
                self._size -= 1
                return True
        return False

    def contains(self, key: K) -> bool:
        index = self._hash(key)
        return any(existing_key == key for existing_key, _ in self._buckets[index])

    @property
    def size(self) -> int:
        return self._size

    @property
    def load_factor(self) -> float:
        return self._size / len(self._buckets)

    @property
    def collisions(self) -> int:
        return self._collisions

    @property
    def capacity(self) -> int:
        return len(self._buckets)

    def inspect_buckets(self) -> List[List[Tuple[K, V]]]:
        """Return a shallow copy for visualization and inspection."""
        return [list(bucket) for bucket in self._buckets]

    def items(self) -> Iterator[Tuple[K, V]]:
        for bucket in self._buckets:
            yield from bucket

    def __len__(self) -> int:
        return self._size

    def __contains__(self, key: object) -> bool:
        return self.contains(key)  # type: ignore[arg-type]

    def _resize(self, new_capacity: int) -> None:
        old_entries: Iterable[Tuple[K, V]] = list(self.items())
        self._buckets = [[] for _ in range(new_capacity)]
        self._size = 0
        self._collisions = 0
        for key, value in old_entries:
            self.insert(key, value)

