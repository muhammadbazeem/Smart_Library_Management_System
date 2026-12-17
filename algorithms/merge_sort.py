from typing import Callable, List, Sequence, TypeVar


T = TypeVar("T")


def merge_sort(
    data: Sequence[T],
    key: Callable[[T], object] | None = None,
    reverse: bool = False,
    trace: Callable[[dict[str, object]], None] | None = None,
) -> List[T]:
    """Return a stable merge-sorted copy without mutating the input."""
    if len(data) < 2:
        return list(data)

    middle = len(data) // 2
    if trace is not None:
        trace({
            "action": "split",
            "size": len(data),
            "left_size": middle,
            "right_size": len(data) - middle,
        })
    left = merge_sort(data[:middle], key, reverse, trace)
    right = merge_sort(data[middle:], key, reverse, trace)
    result = merge(left, right, key, reverse)
    if trace is not None:
        trace({"action": "merge", "size": len(result)})
    return result


def merge(
    left: Sequence[T],
    right: Sequence[T],
    key: Callable[[T], object] | None = None,
    reverse: bool = False,
) -> List[T]:
    """Merge two sorted sequences while preserving equal-key stability."""
    if key is None:
        key = lambda item: item  # type: ignore[assignment]

    result: List[T] = []
    left_index = 0
    right_index = 0

    while left_index < len(left) and right_index < len(right):
        left_key = key(left[left_index])
        right_key = key(right[right_index])
        if reverse:
            take_left = left_key >= right_key
        else:
            take_left = left_key <= right_key

        if take_left:
            result.append(left[left_index])
            left_index += 1
        else:
            result.append(right[right_index])
            right_index += 1

    while left_index < len(left):
        result.append(left[left_index])
        left_index += 1
    while right_index < len(right):
        result.append(right[right_index])
        right_index += 1

    return result

