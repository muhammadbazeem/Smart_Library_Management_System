from typing import Generic, List, Optional, TypeVar


K = TypeVar("K")
V = TypeVar("V")


def _normalize_key(key: K) -> K:
    if isinstance(key, str):
        return key.strip().casefold()  # type: ignore[return-value]
    return key


class Node(Generic[K, V]):
    """One BST entry, with child links and a pre-normalized comparison key."""

    def __init__(self, key: K, value: V) -> None:
        self.key = key
        self.normalized_key = _normalize_key(key)
        self.value = value
        self.left: Optional[Node[K, V]] = None
        self.right: Optional[Node[K, V]] = None


class BinarySearchTree(Generic[K, V]):
    """Unbalanced BST; trimmed string keys are compared using Unicode case folding."""

    def __init__(self) -> None:
        self.root: Optional[Node[K, V]] = None
        self._size = 0

    def insert(self, key: K, value: V) -> None:
        normalized = _normalize_key(key)
        if self.root is None:
            self.root = Node(key, value)
            self._size = 1
            return

        current = self.root
        while True:
            if normalized == current.normalized_key:
                current.key = key
                current.value = value
                return
            if normalized < current.normalized_key:
                if current.left is None:
                    current.left = Node(key, value)
                    self._size += 1
                    return
                current = current.left
            else:
                if current.right is None:
                    current.right = Node(key, value)
                    self._size += 1
                    return
                current = current.right

    def search(self, key: K) -> V | None:
        normalized = _normalize_key(key)
        current = self.root
        while current is not None:
            if normalized == current.normalized_key:
                return current.value
            current = current.left if normalized < current.normalized_key else current.right
        return None

    def delete(self, key: K) -> bool:
        normalized = _normalize_key(key)
        parent: Optional[Node[K, V]] = None
        current = self.root

        while current is not None and normalized != current.normalized_key:
            parent = current
            current = current.left if normalized < current.normalized_key else current.right
        if current is None:
            return False

        if current.left is not None and current.right is not None:
            successor_parent = current
            successor = current.right
            while successor.left is not None:
                successor_parent = successor
                successor = successor.left
            current.key = successor.key
            current.normalized_key = successor.normalized_key
            current.value = successor.value
            if successor_parent.left is successor:
                successor_parent.left = successor.right
            else:
                successor_parent.right = successor.right
        else:
            replacement = current.left if current.left is not None else current.right
            if parent is None:
                self.root = replacement
            elif parent.left is current:
                parent.left = replacement
            else:
                parent.right = replacement

        self._size -= 1
        return True

    def inorder_traversal(self) -> List[tuple[K, V]]:
        result: List[tuple[K, V]] = []
        stack: list[Node[K, V]] = []
        current = self.root
        while current is not None or stack:
            while current is not None:
                stack.append(current)
                current = current.left
            current = stack.pop()
            result.append((current.key, current.value))
            current = current.right
        return result

    def preorder_traversal(self) -> List[tuple[K, V]]:
        result: List[tuple[K, V]] = []
        if self.root is None:
            return result
        stack = [self.root]
        while stack:
            node = stack.pop()
            result.append((node.key, node.value))
            if node.right is not None:
                stack.append(node.right)
            if node.left is not None:
                stack.append(node.left)
        return result

    def postorder_traversal(self) -> List[tuple[K, V]]:
        result: List[tuple[K, V]] = []
        if self.root is None:
            return result
        stack: list[tuple[Node[K, V], bool]] = [(self.root, False)]
        while stack:
            node, visited = stack.pop()
            if visited:
                result.append((node.key, node.value))
                continue
            stack.append((node, True))
            if node.right is not None:
                stack.append((node.right, False))
            if node.left is not None:
                stack.append((node.left, False))
        return result

    def get_minimum(self) -> tuple[K, V] | None:
        if self.root is None:
            return None
        current = self.root
        while current.left is not None:
            current = current.left
        return current.key, current.value

    def get_maximum(self) -> tuple[K, V] | None:
        if self.root is None:
            return None
        current = self.root
        while current.right is not None:
            current = current.right
        return current.key, current.value

    def height(self) -> int:
        if self.root is None:
            return 0
        maximum = 0
        stack = [(self.root, 1)]
        while stack:
            node, depth = stack.pop()
            maximum = max(maximum, depth)
            if node.left is not None:
                stack.append((node.left, depth + 1))
            if node.right is not None:
                stack.append((node.right, depth + 1))
        return maximum

    def size(self) -> int:
        return self._size

