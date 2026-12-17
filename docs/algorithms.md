# Data Structures and Algorithms

This project implements its educational algorithms manually; the database and UI
use these implementations to demonstrate core Analysis of Algorithms concepts.

## Complexity summary

| Algorithm | Average Time | Worst Time |
|---|---|---|
| Hash Table Search | O(1) | O(n) |
| BST Search | O(log n)* | O(n) |
| Merge Sort | O(n log n) | O(n log n) |
| Max Heap Insertion | O(log n) | O(log n) |
| Linear Search | O(n) | O(n) |
| Binary Search | O(log n) | O(log n) |

*BST average-case complexity assumes reasonably balanced structure. An ordinary
unbalanced BST can have O(n) search time.*

### Best-case and space summary

| Algorithm / operation | Best time | Auxiliary space |
|---|---|---|
| Hash Table search | O(1) | O(1) average lookup; O(n) table storage |
| BST search | O(1) | O(1) iterative lookup; O(n) tree storage |
| Merge Sort | O(n log n) | O(n) |
| Max Heap insert | O(1) | O(1) per insertion; O(n) heap storage |
| Max Heap extract max | O(1) | O(1) per extraction; O(n) heap storage |
| Max Heap build | O(n) | O(n) heap storage |
| Linear Search | O(1) | O(1) |
| Binary Search | O(1) | O(1) |

## 1. Hash Table

### How it works
The table stores entries in a list of buckets. Each key is converted into an integer by a hash function and mapped to a bucket. Entries with the same bucket index share that bucket's list of key-value pairs (separate chaining).

- Real-world purpose: fast lookup of books and students by ID.
- Average insert/search/delete: O(1).
- Worst case: O(n) when many keys collide.
- Best search: O(1); table storage: O(n).
- Limitations: poor hashing or a consistently collision-heavy dataset can degrade performance.
- The book and student ID services use the custom table as an in-memory index.
- Resizing doubles bucket capacity and reinserts entries; a resize operation itself is
  O(n), while insertion is amortized O(1) under ordinary hash distribution.

### Pseudocode
```text
insert(key, value):
    index = hash(key) modulo bucket_count
    search the chain at index
    if key exists: update its value
    otherwise append (key, value)
    if load factor exceeds the limit: grow and rehash

search(key):
    index = hash(key) modulo bucket_count
    for (stored_key, value) in buckets[index]:
        if stored_key equals key: return value
    return missing
```

## 2. Binary Search Tree

### How it works
Every node has at most two children. Keys less than the current node are stored on
the left and larger keys on the right. String keys are trimmed and Unicode
case-folded for case-insensitive title lookup. The library index groups books with
equal normalized titles in a list; the base BST updates the value for duplicate keys.

- Real-world purpose: index books by title and produce alphabetical traversal order.
- Average search/insert/delete: O(log n) for a reasonably balanced tree.
- Worst: O(n) for skewed insertion.
- Best search: O(1) when the root matches.
- Traversal: O(n) time and O(h) auxiliary stack space.
- Tree storage: O(n); h is the tree height.
- The library title index groups records with the same normalized title under one BST
  key. Inorder traversal supplies alphabetical title order.

### Pseudocode
```text
insert(root, key, value):
    if root is empty: create the root node
    otherwise compare key with each visited node
    move to the smaller or larger child until an empty child is found
    if key already exists: replace its value

search(root, key):
    while root is not empty:
        if key equals root.key: return root.value
        move to the smaller or larger child

delete(root, key):
    find the matching node and its parent
    if it has no left child: replace it with its right child
    else if it has no right child: replace it with its left child
    else copy the inorder successor and remove that successor
```

## 3. Merge Sort

### How it works
Merge sort recursively divides a sequence into halves, sorts each half, and merges the sorted halves. Equal-key items remain in their original relative order.

- Real-world purpose: sort books by title, author, or publication year.
- Best/average/worst: O(n log n).
- Auxiliary space: O(n), with O(log n) recursive call depth.
- Advantage: stable and predictable.
- Limitation: uses more auxiliary storage than in-place quicksort.
- Catalogue presentation sorting and binary-search preparation use this custom
  implementation; the algorithm visualizer traces actual recursive splits and merges.

### Pseudocode
```text
merge_sort(items):
    if fewer than two items: return a copy
    split items into left and right halves
    recursively sort each half
    merge both halves, taking from the left first when keys are equal
    return the merged sequence
```

## 4. Max Heap

### How it works
A complete binary tree is represented in a list. Each parent has priority greater than or equal to both children. The heap can use a borrow-count key and a title tie-break key.

- Real-world purpose: identify the most borrowed books.
- Peek: O(1).
- Insert/extract: O(log n).
- Build heap: O(n).
- Space: O(n).
- Best insert and extract: O(1) when no upward/downward swaps are needed; worst O(log n).
- The report service builds a heap keyed by lifetime checkout count to rank popular
  books. The visualizer shows its array, parent/child positions, insertion and extraction.
- Bottom-up heap construction is O(n), not O(n log n).

### Pseudocode
```text
insert(value):
    append value to the array
    sift it upward while it outranks its parent

extract_max():
    save the root, move the last item to the root
    sift the new root downward
    return the saved maximum

build_heap(items):
    place items in the array
    sift down from the last parent to the root
```

## 5. Linear Search

### How it works
Linear search examines each item sequentially and optionally extracts a field using a key function.

- Real-world purpose: search an unsorted book collection.
- Best: O(1).
- Average/worst: O(n).
- Auxiliary space: O(1).
- Results include the matching index and comparison count.
- Each examined item performs one equality comparison between its extracted key and
  the target; the result also reports the number of items examined.
- The dedicated search page searches the book-ID insertion-order list; the visualizer
  displays each comparison from the actual search loop.

### Pseudocode
```text
for each item from first to last:
    count one comparison
    if key(item) equals target: return its index
return missing
```

## 6. Binary Search

### How it works
Binary search repeatedly divides an already sorted search interval. Its input must be sorted by the same key and comparison rule used for searching.

- Real-world purpose: search a collection previously sorted by merge sort or a database field.
- Best: O(1).
- Average/worst: O(log n).
- Key comparisons are counted individually: each midpoint first gets an equality
  comparison, then a second ordering comparison if it is not equal. Midpoint probes
  are reported separately from primitive key comparisons.
- Auxiliary space: O(1).
- Limitation: incorrect results occur if the input is not sorted according to the target key.
- The search page sorts a copy with the custom Merge Sort using the same normalized
  field key before calling Binary Search. The visualizer shows the sorted input and
  the low/high/middle interval from each actual iteration.

### Pseudocode
```text
low = 0; high = length(items) - 1
key_comparisons = 0
while low <= high:
    middle = floor((low + high) / 2)
    key_comparisons += 1
    if key(items[middle]) equals target: return middle
    key_comparisons += 1
    if key(items[middle]) < target: low = middle + 1
    otherwise: high = middle - 1
return missing
```

Linear Search counts one equality comparison per item examined. Binary Search counts
one equality comparison per probe plus an ordering comparison for each nonmatching
midpoint. The visualizer reports both total primitive key comparisons and probes.

## Benchmark methodology

The bounded benchmark uses a deterministic generated dataset and the same successful
target for Linear and Binary Search. Linear Search scans the original unsorted
sequence; Binary Search scans a custom-Merge-Sort copy. The reported Binary Search
runtime excludes sorting and measures lookup only; Merge Sort preparation is timed
and reported separately. Each elapsed-time result is an average of repeated
`time.perf_counter()` trials. Operation counts (probes and key comparisons) are
deterministic and separate from elapsed runtime. Results are measured observations,
not fabricated constants or proofs of asymptotic complexity.

The Hash Table visualizer uses the custom implementation, actual library IDs when
available, and temporary entries to guarantee a collision and trigger a resize. It
shows final bucket chains, load factor, and collision count since the most recent
rehash.

The BST visualizer mirrors the application title index: trimmed and case-folded
duplicate titles share one node containing a list of matching records. It shows
inorder, preorder, and postorder traversals, insertion grouping, search, and
temporary deletion. The tree is unbalanced; sorted insertion can produce height n
and O(n) operations.

## Verification

`tests/test_hash_table.py`, `tests/test_bst.py`, `tests/test_merge_sort.py`,
`tests/test_max_heap.py`, and `tests/test_searching.py` cover collisions, resizing,
duplicate keys, deletion cases, skewed trees, stable sorting, empty inputs, missing
values, operation counts, and search traces. Run them with
`python -m pytest -q tests/test_hash_table.py tests/test_bst.py tests/test_merge_sort.py tests/test_max_heap.py tests/test_searching.py`.
