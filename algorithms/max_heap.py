from typing import Callable, Generic, Iterable, List, TypeVar


T = TypeVar("T")


class MaxHeap(Generic[T]):
    """Array-backed max heap with optional priority and tie-breaking keys."""

    def __init__(
        self,
        key: Callable[[T], object] | None = None,
        tie_key: Callable[[T], object] | None = None,
    ) -> None:
        self._heap: List[T] = []
        self._key = key
        self._tie_key = tie_key

    @staticmethod
    def parent(index: int) -> int:
        return (index - 1) // 2

    @staticmethod
    def left_child(index: int) -> int:
        return (2 * index) + 1

    @staticmethod
    def right_child(index: int) -> int:
        return (2 * index) + 2

    def _priority(self, value: T) -> tuple:
        primary = self._key(value) if self._key is not None else value
        secondary = self._tie_key(value) if self._tie_key is not None else ""
        if isinstance(primary, str):
            primary = (0, primary.lower())
        else:
            primary = (1, primary)
        if isinstance(secondary, str):
            secondary = secondary.lower()
        return primary, secondary

    def _comes_before(self, first: T, second: T) -> bool:
        """Return whether first should come above second."""
        first_priority = self._priority(first)
        second_priority = self._priority(second)
        return first_priority > second_priority

    def _sift_up(self, index: int) -> None:
        while index > 0:
            parent_index = self.parent(index)
            if not self._comes_before(self._heap[index], self._heap[parent_index]):
                break
            self._heap[index], self._heap[parent_index] = (
                self._heap[parent_index],
                self._heap[index],
            )
            index = parent_index

    def _sift_down(self, index: int) -> None:
        while True:
            largest = index
            left = self.left_child(index)
            right = self.right_child(index)

            if left < len(self._heap) and self._comes_before(
                self._heap[left], self._heap[largest]
            ):
                largest = left
            if right < len(self._heap) and self._comes_before(
                self._heap[right], self._heap[largest]
            ):
                largest = right
            if largest == index:
                return

            self._heap[index], self._heap[largest] = (
                self._heap[largest],
                self._heap[index],
            )
            index = largest

    def insert(self, value: T) -> None:
        self._heap.append(value)
        self._sift_up(len(self._heap) - 1)

    def peek_max(self) -> T | None:
        return self._heap[0] if self._heap else None

    def extract_max(self) -> T | None:
        if not self._heap:
            return None
        maximum = self._heap[0]
        last = self._heap.pop()
        if self._heap:
            self._heap[0] = last
            self._sift_down(0)
        return maximum

    def sift_up(self, index: int) -> None:
        self._sift_up(index)

    def sift_down(self, index: int) -> None:
        self._sift_down(index)

    def heapify(self) -> None:
        for index in range(self.parent(len(self._heap) - 1), -1, -1):
            self._sift_down(index)

    def build_heap(self, data: Iterable[T]) -> None:
        self._heap = list(data)
        self.heapify()

    def get_heap(self) -> List[T]:
        return list(self._heap)

    def size(self) -> int:
        return len(self._heap)

    def is_empty(self) -> bool:
        return len(self._heap) == 0

    def clear(self) -> None:
        self._heap.clear()

