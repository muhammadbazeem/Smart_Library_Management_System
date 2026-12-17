from dataclasses import dataclass
from typing import Callable, Sequence, TypeVar


T = TypeVar("T")


@dataclass(frozen=True)
class SearchResult:
    index: int
    comparisons: int
    probes: int = 0

    def __eq__(self, other: object) -> bool:
        if isinstance(other, int):
            return self.index == other
        if isinstance(other, SearchResult):
            return self.index == other.index and self.comparisons == other.comparisons
        return False

    def __hash__(self) -> int:
        return hash(self.index)

    def __int__(self) -> int:
        return self.index

    def __index__(self) -> int:
        return self.index


def linear_search(
    data: Sequence[T],
    target: object,
    key: Callable[[T], object] | None = None,
    trace: Callable[[dict[str, object]], None] | None = None,
) -> SearchResult:
    """Search unsorted data; comparisons count key equality tests, probes count items."""
    get_value = key if key is not None else lambda item: item
    comparisons = 0
    probes = 0

    for index, item in enumerate(data):
        probes += 1
        comparisons += 1
        value = get_value(item)
        matched = value == target
        if trace is not None:
            trace({
                "index": index,
                "value": value,
                "target": target,
                "matched": matched,
                "comparison": comparisons,
                "probe": probes,
                "probe_comparisons": 1,
            })
        if matched:
            return SearchResult(index=index, comparisons=comparisons, probes=probes)
    return SearchResult(index=-1, comparisons=comparisons, probes=probes)


def binary_search(
    data: Sequence[T],
    target: object,
    key: Callable[[T], object] | None = None,
    trace: Callable[[dict[str, object]], None] | None = None,
) -> SearchResult:
    """Search sorted data; count each equality/order test and each midpoint probe."""
    get_value = key if key is not None else lambda item: item
    comparisons = 0
    probes = 0
    low = 0
    high = len(data) - 1

    while low <= high:
        probes += 1
        middle = (low + high) // 2
        middle_value = get_value(data[middle])
        comparisons += 1
        if middle_value == target:
            outcome = "found"
        else:
            comparisons += 1
            if middle_value < target:
                outcome = "too_low"
            else:
                outcome = "too_high"
        if trace is not None:
            trace({
                "low": low,
                "high": high,
                "middle": middle,
                "value": middle_value,
                "target": target,
                "outcome": outcome,
                "comparison": comparisons,
                "probe": probes,
                "probe_comparisons": 1 if outcome == "found" else 2,
            })
        if outcome == "found":
            return SearchResult(index=middle, comparisons=comparisons, probes=probes)
        if outcome == "too_low":
            low = middle + 1
        else:
            high = middle - 1
    return SearchResult(index=-1, comparisons=comparisons, probes=probes)

