from pathlib import Path

import plotly.express as px
import streamlit as st

from algorithms.bst import BinarySearchTree
from algorithms.bst import Node
from algorithms.hash_table import HashTable
from algorithms.max_heap import MaxHeap
from algorithms.merge_sort import merge_sort
from algorithms.searching import binary_search, linear_search
from components.navigation import standalone_page_context
from database.repositories import BookRepository
from services.benchmark_service import benchmark_algorithms
from services.library_indexes import LibraryIndexes


MAX_VISUAL_DATASET: int = 100
CUSTOM_TITLE_EXAMPLE: str = "The Hobbit\nAlgorithms Unlocked\nDatabase Systems"


def _library_or_custom_books(db_path: str | Path) -> list[dict]:
    st.subheader("Demonstration dataset")
    library_books = BookRepository(db_path).get_books_in_insertion_order()
    mode = st.radio(
        "Dataset source",
        ["Library records", "Custom titles (not saved)"],
        index=0 if library_books else 1,
        horizontal=True,
    )
    if mode == "Custom titles (not saved)":
        title_lines = st.text_area(
            "Enter one title per line",
            value=CUSTOM_TITLE_EXAMPLE,
            height=110,
        )
        titles = [line.strip() for line in title_lines.splitlines() if line.strip()]
        books = [
            {
                "book_id": index + 1,
                "title": title,
                "author": "Custom dataset",
                "category": "Demonstration",
                "publication_year": 0,
                "isbn": None,
                "total_copies": 1,
                "available_copies": 1,
                "borrow_count": (index * 7) % 13,
            }
            for index, title in enumerate(titles[:MAX_VISUAL_DATASET])
        ]
        st.caption("Custom examples are temporary visualization data; they are not saved to SQLite.")
    else:
        books = library_books
        if len(books) > MAX_VISUAL_DATASET:
            st.info(
                f"Showing the first {MAX_VISUAL_DATASET} books for visualization "
                "responsiveness. Dedicated book search still uses the full catalogue."
            )
        books = books[:MAX_VISUAL_DATASET]

    st.caption(f"Dataset size: {len(books)}")
    return books


def _format_title(book: dict) -> str:
    return f"{book['title']} (ID {book['book_id']})"


def _tree_lines(
    node: Node[str, list[dict]] | None,
    depth: int = 0,
    output: list[str] | None = None,
) -> list[str]:
    if output is None:
        output = []
    if node is not None:
        _tree_lines(node.right, depth + 1, output)
        output.append(f"{'    ' * depth}└─ {node.key}")
        _tree_lines(node.left, depth + 1, output)
    return output


def _build_hash_table_demo(
    books: list[dict],
    load_factor_limit: float,
) -> tuple[HashTable[int, dict], int, int]:
    capacity = max(5, len(books) * 2 + 1)
    table: HashTable[int, dict] = HashTable(
        initial_capacity=capacity,
        load_factor_limit=load_factor_limit,
    )
    for book in books:
        table.insert(book["book_id"], book)

    initial_capacity = table.capacity
    next_key = max((book["book_id"] for book in books), default=0) + 100
    while table.capacity == initial_capacity:
        while table.contains(next_key):
            next_key += 1
        table.insert(
            next_key,
            {
                "book_id": next_key,
                "title": f"Temporary resize example {next_key}",
                "author": "Visualizer only",
            },
        )
        next_key += 1

    resized_capacity = table.capacity
    occupied_bucket = next(
        index for index, bucket in enumerate(table.inspect_buckets()) if bucket
    )
    colliding_key = next_key + (
        occupied_bucket - next_key % table.capacity
    ) % table.capacity
    while table.contains(colliding_key):
        colliding_key += table.capacity
    table.insert(
        colliding_key,
        {
            "book_id": colliding_key,
            "title": "Temporary collision example",
            "author": "Visualizer only",
        },
    )
    return table, initial_capacity, resized_capacity


def _render_hash_table(books: list[dict]) -> None:
    st.subheader("Hash Table — separate chaining")
    st.write(
        "Library book IDs and temporary demonstration entries use the custom "
        "HashTable. The example deliberately collides keys, triggers a resize, and "
        "then shows the rehashed bucket chains. Temporary entries are not saved."
    )
    resize_limit = st.selectbox("Resize threshold", [0.5, 0.75, 1.0], index=1)
    table, initial_capacity, resized_capacity = _build_hash_table_demo(
        books, resize_limit
    )

    query = st.number_input("Book ID to look up", min_value=0, step=1, key="hash_lookup_id")
    if st.button("Search Hash Table", key="hash_search"):
        result = table.search(int(query))
        if result is None:
            st.warning("ID was not found in this demonstration table.")
        else:
            st.success(f"Located {_format_title(result)}.")

    metrics = st.columns(3)
    metrics[0].metric("Entries", table.size)
    metrics[1].metric(
        "Capacity after rehash",
        table.capacity,
        delta=f"{initial_capacity} → {resized_capacity}",
    )
    metrics[2].metric("Load factor", f"{table.load_factor:.2f}")
    st.metric("Insertion collisions since last rehash", table.collisions)
    st.caption(
        "The resize is automatic when the selected load-factor limit is exceeded. "
        "Collision count resets when entries are rehashed; the displayed count is "
        "for insertions since the most recent resize."
    )
    st.caption("Expected lookup O(1); worst case O(n). Space O(n).")
    st.dataframe(
        [{
            "Bucket": index,
            "Chain": " → ".join(
                f"{key}: {entry['title']}" for key, entry in bucket
            ) or "—",
            "Chain length": len(bucket),
        } for index, bucket in enumerate(table.inspect_buckets())],
        use_container_width=True,
        hide_index=True,
    )


def _make_title_tree(books: list[dict]) -> BinarySearchTree[str, list[dict]]:
    tree: BinarySearchTree[str, list[dict]] = BinarySearchTree()
    for book in books:
        matches = tree.search(book["title"]) or []
        matches.append(book)
        tree.insert(book["title"], matches)
    return tree


def _render_bst(books: list[dict]) -> None:
    st.subheader("Binary Search Tree")
    if not books:
        st.info("Add books or choose custom titles to build a BST.")
        return
    tree = _make_title_tree(books)
    title_options: list[str] = []
    seen_titles: set[str] = set()
    for book in books:
        normalized_title = book["title"].strip().casefold()
        if normalized_title not in seen_titles:
            title_options.append(book["title"])
            seen_titles.add(normalized_title)
    st.caption(
        "Titles are trimmed and case-folded like the application index. Duplicate "
        "titles share one BST node whose value is a list of matching book records."
    )
    insertion_rows: list[dict[str, str]] = []
    inserted_titles: set[str] = set()
    for book in books:
        normalized_title = book["title"].strip().casefold()
        insertion_rows.append({
            "Inserted title": book["title"],
            "BST action": (
                "Append record to existing duplicate-title node"
                if normalized_title in inserted_titles else "Create a new title node"
            ),
        })
        inserted_titles.add(normalized_title)
    st.dataframe(insertion_rows, use_container_width=True, hide_index=True)
    with st.form("bst_insert_demo"):
        temporary_title = st.text_input("Temporary title to insert", key="bst_insert_title")
        insert_title = st.form_submit_button("Insert into demonstration BST")
    if insert_title:
        clean_title = temporary_title.strip()
        if not clean_title:
            st.warning("Enter a title to insert.")
        else:
            matching_records = tree.search(clean_title) or []
            matching_records.append({
                "book_id": -1,
                "title": clean_title,
                "author": "Visualizer only",
            })
            tree.insert(clean_title, matching_records)
            if clean_title.casefold() not in seen_titles:
                title_options.append(clean_title)
                seen_titles.add(clean_title.casefold())
            st.success(
                f"Inserted temporary title {clean_title!r}; duplicate titles share "
                "the existing node. SQLite is unchanged."
            )
    query = st.selectbox("Title to search", title_options, key="bst_search_title")
    if st.button("Search BST", key="bst_search"):
        result = tree.search(query)
        if result is not None:
            st.success(f"Found {len(result)} matching record(s) for “{query}”.")
            st.dataframe(
                [{
                    "Book ID": book["book_id"],
                    "Title": book["title"],
                    "Author": book["author"],
                } for book in result],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.warning("Title was not found.")

    st.markdown("**Traversals**")
    left, middle, right = st.columns(3)
    left.write("Inorder (alphabetical)")
    left.code(" → ".join(key for key, _ in tree.inorder_traversal()) or "(empty)")
    middle.write("Preorder")
    middle.code(" → ".join(key for key, _ in tree.preorder_traversal()) or "(empty)")
    right.write("Postorder")
    right.code(" → ".join(key for key, _ in tree.postorder_traversal()) or "(empty)")

    st.markdown("**Tree structure**")
    st.code("\n".join(_tree_lines(tree.root)) or "(empty)")
    st.caption(
        f"Nodes: {tree.size()} · Height: {tree.height()} · "
        "Average O(log n) when balanced; worst O(n) when skewed."
    )

    delete_title = st.selectbox(
        "Title to delete from this temporary tree",
        ["(none)", *title_options],
        key="bst_delete_title",
    )
    if delete_title != "(none)" and st.button("Demonstrate BST deletion", key="bst_delete"):
        deleted = tree.delete(delete_title)
        st.success(f"Deleted from the in-memory demonstration: {delete_title}.")
        st.caption(
            "This removes the complete title node (including duplicate-title records) "
            "from the temporary tree only; SQLite is unchanged. Remaining inorder keys: "
            + " → ".join(key for key, _ in tree.inorder_traversal())
        )
        if not deleted:
            st.warning("No such key was present in the temporary tree.")


def _render_merge_sort(books: list[dict]) -> None:
    st.subheader("Merge Sort — divide and conquer")
    if not books:
        st.info("Add books or enter custom titles to demonstrate Merge Sort.")
        return
    sort_field = st.selectbox(
        "Sort key", ["Title", "Author", "Publication year"]
    )
    reverse = st.checkbox("Descending order")
    if sort_field == "Title":
        key = lambda book: book["title"].casefold()
        display_key = lambda book: book["title"]
    elif sort_field == "Author":
        key = lambda book: book["author"].casefold()
        display_key = lambda book: book["author"]
    else:
        key = lambda book: book["publication_year"]
        display_key = lambda book: book["publication_year"]

    steps: list[dict[str, object]] = []
    sorted_books = merge_sort(books, key=key, reverse=reverse, trace=steps.append)
    left, right = st.columns(2)
    left.write("Input order")
    left.dataframe(
        [{"Title": book["title"], "Sort key": display_key(book)} for book in books],
        use_container_width=True,
        hide_index=True,
    )
    right.write("Sorted output")
    right.dataframe(
        [{"Title": book["title"], "Sort key": display_key(book)} for book in sorted_books],
        use_container_width=True,
        hide_index=True,
    )
    st.write("Recursive split/merge operations")
    st.dataframe(
        [{
            "Step": index + 1,
            "Operation": step["action"],
            "Sequence size": step["size"],
            "Split sizes": (
                f"{step['left_size']} + {step['right_size']}"
                if step["action"] == "split" else "—"
            ),
        } for index, step in enumerate(steps[:80])],
        use_container_width=True,
        hide_index=True,
    )
    if len(steps) > 80:
        st.caption("Showing the first 80 steps.")
    st.caption("Stable sorting · Time O(n log n) in all cases · Auxiliary space O(n).")


def _render_heap(books: list[dict]) -> None:
    st.subheader("Max Heap — book popularity")
    dataset_key = tuple(
        (book["book_id"], book["title"], book["borrow_count"])
        for book in books
    )
    if st.session_state.get("heap_visualizer_dataset") != dataset_key:
        st.session_state["heap_visualizer_dataset"] = dataset_key
        heap_items = list(books)
    else:
        heap_items = st.session_state["heap_visualizer_items"]

    heap = MaxHeap[dict](
        key=lambda book: book["borrow_count"],
        tie_key=lambda book: book["title"],
    )
    heap.build_heap(heap_items)
    st.session_state["heap_visualizer_items"] = heap.get_heap()
    if not heap.is_empty():
        maximum = heap.peek_max()
        st.metric(
            "Most borrowed book",
            maximum["title"],
            f"{maximum['borrow_count']} lifetime checkout(s)",
        )
    else:
        st.info("No book records are available.")

    st.markdown("**Heap array with parent/child positions**")
    heap_rows = []
    values = heap.get_heap()
    for index, book in enumerate(values):
        parent_index = heap.parent(index) if index else None
        left_index = heap.left_child(index)
        right_index = heap.right_child(index)
        heap_rows.append({
            "Index": index,
            "Book": book["title"],
            "Borrow count": book["borrow_count"],
            "Parent index": str(parent_index) if parent_index is not None else "—",
            "Left child index": str(left_index) if left_index < len(values) else "—",
            "Right child index": str(right_index) if right_index < len(values) else "—",
        })
    if heap_rows:
        st.dataframe(heap_rows, use_container_width=True, hide_index=True)

    with st.form("heap_insert_demo"):
        title = st.text_input("Temporary book title", "Heap demo entry")
        count = st.number_input("Borrow count", min_value=0, value=25, step=1)
        insert = st.form_submit_button("Insert into demonstration heap")
    if insert:
        heap.insert({
            "title": title,
            "borrow_count": int(count),
            "book_id": -1,
        })
        st.session_state["heap_visualizer_items"] = heap.get_heap()
        st.session_state["heap_visualizer_message"] = (
            f"Inserted temporary item. New maximum: {heap.peek_max()['title']}."
        )
        st.rerun()
    if st.button("Extract maximum from demonstration heap", key="heap_extract"):
        maximum = heap.extract_max()
        if maximum is None:
            st.info("Heap is empty.")
        else:
            st.session_state["heap_visualizer_items"] = heap.get_heap()
            st.session_state["heap_visualizer_message"] = (
                f"Extracted {maximum['title']} ({maximum['borrow_count']} checkouts)."
            )
            st.rerun()
    message = st.session_state.pop("heap_visualizer_message", None)
    if message:
        st.success(message)
    st.caption("Bottom-up build O(n) · Insert/extract O(log n) · Peek O(1).")


def _render_search_demo(books: list[dict], binary: bool = False) -> None:
    label = "Binary Search" if binary else "Linear Search"
    st.subheader(label)
    if not books:
        st.info("Add books or choose custom titles to demonstrate searching.")
        return

    if binary:
        data = merge_sort(books, key=lambda book: book["title"].casefold())
        st.caption("Displayed input is sorted by title with the custom Merge Sort implementation.")
    else:
        data = books
        st.caption("This search scans the supplied collection in its current insertion order.")
    st.dataframe(
        [{"Position": index, "Title": book["title"]} for index, book in enumerate(data)],
        use_container_width=True,
        hide_index=True,
    )
    query = st.text_input(f"{label} title", key=f"{label}_query")
    if st.button(f"Run {label}", key=f"{label}_run"):
        if not query.strip():
            st.warning("Enter a title to search.")
            return
        steps: list[dict[str, object]] = []
        key = lambda book: book["title"].casefold()
        if binary:
            result = binary_search(
                data, query.strip().casefold(), key=key, trace=steps.append
            )
            st.dataframe(
                [{
                    "Midpoint probe": step["probe"],
                    "Cumulative key comparisons": step["comparison"],
                    "Key comparisons at probe": step["probe_comparisons"],
                    "Low": step["low"],
                    "High": step["high"],
                    "Middle": step["middle"],
                    "Middle title": step["value"],
                    "Decision": step["outcome"],
                } for step in steps],
                use_container_width=True,
                hide_index=True,
            )
            st.info(
                "Binary Search requires input sorted by the same title key. "
                "Each probe may perform one equality and one ordering comparison."
            )
            complexity = "Best O(1); average/worst O(log n); space O(1)."
        else:
            result = linear_search(
                data, query.strip().casefold(), key=key, trace=steps.append
            )
            st.dataframe(
                [{
                    "Probe": step["probe"],
                    "Cumulative key comparisons": step["comparison"],
                    "Key comparisons at probe": step["probe_comparisons"],
                    "Position": step["index"],
                    "Examined title": step["value"],
                    "Match": step["matched"],
                } for step in steps],
                use_container_width=True,
                hide_index=True,
            )
            complexity = "Best O(1); average/worst O(n); space O(1)."
        metrics = st.columns(2)
        metrics[0].metric("Key comparisons", result.comparisons)
        metrics[1].metric(
            "Midpoint probes" if binary else "Items examined",
            result.probes,
        )
        if result.index >= 0:
            st.success(f"Found: {_format_title(data[result.index])}")
        else:
            st.warning("Title was not found.")
        st.caption(complexity)


def _render_benchmarks() -> None:
    st.subheader("Performance analyzer")
    st.write(
        "Measurements use deterministic datasets, `time.perf_counter()`, and repeated "
        "trials. They are empirical, not proof of asymptotic complexity."
    )
    sizes = st.multiselect(
        "Dataset sizes (maximum 2,000)",
        [50, 100, 250, 500, 1000, 2000],
        default=[100, 500, 1000],
    )
    repetitions = st.slider("Repeated trials", min_value=1, max_value=5, value=3)
    if st.button("Run benchmarks", type="primary"):
        if not sizes:
            st.warning("Choose at least one size.")
        else:
            with st.spinner("Running bounded benchmark trials..."):
                try:
                    st.session_state["benchmark_results"] = benchmark_algorithms(
                        sizes, repetitions=repetitions, seed=2026
                    )
                except ValueError as error:
                    st.error(str(error))

    results = st.session_state.get("benchmark_results")
    if not results:
        st.info("Run the benchmarks to view measured results.")
        return

    st.caption(
        f"Each runtime is the average of {repetitions} trials measured with "
        "`time.perf_counter()`. The search workloads use the same generated values "
        "and target; Linear Search scans the original unsorted sequence, while "
        "Binary Search scans its sorted copy. Binary Search timing excludes sorting; "
        "Merge Sort preparation is timed and reported separately. Operation counts "
        "are deterministic counts, not elapsed-time measurements."
    )
    st.subheader("Equivalent search workload: Linear vs Binary")
    search_rows = [
        {
            "Size": result["size"],
            "Algorithm": name,
            "Average seconds": result[f"{key}_seconds"],
        }
        for result in results
        for name, key in [
            ("Linear Search", "linear_search"),
            ("Binary Search", "binary_search"),
        ]
    ]
    st.plotly_chart(
        px.line(
            search_rows,
            x="Size",
            y="Average seconds",
            color="Algorithm",
            markers=True,
            log_x=True,
            log_y=True,
            title="Average lookup runtime (log scales)",
        ),
        use_container_width=True,
    )
    st.subheader("Operation counts (separate from elapsed time)")
    st.dataframe(
        [{
            "Size": result["size"],
            "Target": result["target"],
            "Linear items examined": result["linear_probes"],
            "Linear key comparisons": result["linear_comparisons"],
            "Binary midpoint probes": result["binary_probes"],
            "Binary key comparisons": result["binary_comparisons"],
        } for result in results],
        use_container_width=True,
        hide_index=True,
    )
    st.subheader("Average measured lookup runtime (Binary Search sorting excluded)")
    st.dataframe(
        [{
            "Size": result["size"],
            "Linear Search average seconds": result["linear_search_seconds"],
            "Binary Search average seconds": result["binary_search_seconds"],
            "Merge Sort average seconds": result["merge_sort_seconds"],
        } for result in results],
        use_container_width=True,
        hide_index=True,
    )

    hash_rows = [
        {
            "Size": result["size"],
            "Load threshold": threshold,
            "Average seconds": details["seconds"],
            "Final load factor": details["load_factor"],
        }
        for result in results
        for threshold, details in result["hash_lookup"].items()
    ]
    st.plotly_chart(
        px.line(
            hash_rows,
            x="Size",
            y="Average seconds",
            color="Load threshold",
            markers=True,
            title="Custom HashTable lookup under different resize thresholds",
        ),
        use_container_width=True,
    )
    st.dataframe(
        [{
            "Size": row["size"],
            "Resize threshold": threshold,
            "Final load factor": metrics["load_factor"],
            "Capacity": metrics["capacity"],
            "Insertion collisions": metrics["collisions"],
        } for row in results
          for threshold, metrics in row["hash_lookup"].items()],
        use_container_width=True,
        hide_index=True,
    )

    bst_rows = [
        {
            "Size": result["size"],
            "Insertion order": order,
            "Average search seconds": result[key],
        }
        for result in results
        for order, key in [
            ("Balanced-looking", "balanced_bst_search_seconds"),
            ("Skewed ascending", "skewed_bst_search_seconds"),
        ]
    ]
    st.plotly_chart(
        px.line(
            bst_rows,
            x="Size",
            y="Average search seconds",
            color="Insertion order",
            markers=True,
            title="BST lookup: balanced-looking vs skewed tree",
        ),
        use_container_width=True,
    )
    st.caption("BST construction is outside the timed lookup operation.")

    sort_rows = [
        {"Size": item["size"], "Seconds": item["merge_sort_seconds"]}
        for item in results
    ]
    st.plotly_chart(
        px.line(sort_rows, x="Size", y="Seconds", markers=True, title="Merge Sort runtime"),
        use_container_width=True,
    )
    heap_rows = [
        {"Size": item["size"], "Operation": "Build heap", "Seconds": item["heap_build_seconds"]}
        for item in results
    ] + [
        {
            "Size": item["size"],
            "Operation": "Extract all (heap prebuilt)",
            "Seconds": item["heap_extract_all_seconds"],
        }
        for item in results
    ]
    st.plotly_chart(
        px.line(
            heap_rows,
            x="Size",
            y="Seconds",
            color="Operation",
            markers=True,
            title="Max Heap construction and extraction",
        ),
        use_container_width=True,
    )
    st.caption(
        "Hash-table timing depends on collisions/load factor. Results also vary with "
        "hardware, Python overhead, and input distribution; theoretical complexity "
        "remains the algorithmic analysis."
    )


def render(db_path: str | Path) -> None:
    st.title("Algorithm Visualizer")
    st.caption(
        "Interactive academic demonstrations use the custom data structures in "
        "`algorithms/`; custom datasets exist only in this page's memory."
    )
    books = _library_or_custom_books(db_path)
    section = st.selectbox(
        "Choose a demonstration",
        [
            "Hash Table",
            "Binary Search Tree",
            "Merge Sort",
            "Max Heap",
            "Linear Search",
            "Binary Search",
            "Performance Analyzer",
        ],
    )
    st.divider()
    if section == "Hash Table":
        _render_hash_table(books)
    elif section == "Binary Search Tree":
        _render_bst(books)
    elif section == "Merge Sort":
        _render_merge_sort(books)
    elif section == "Max Heap":
        _render_heap(books)
    elif section == "Linear Search":
        _render_search_demo(books)
    elif section == "Binary Search":
        _render_search_demo(books, binary=True)
    else:
        _render_benchmarks()


if __name__ == "__main__":
    context: tuple[Path, LibraryIndexes] = standalone_page_context()

    render(context[0])
