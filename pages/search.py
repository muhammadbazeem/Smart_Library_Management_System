from pathlib import Path

import streamlit as st

from services.library_indexes import LibraryIndexes
from algorithms.merge_sort import merge_sort
from algorithms.searching import binary_search, linear_search
from components.navigation import standalone_page_context
from database.repositories import BookRepository


FIELD_LABELS: dict[str, str] = {
    "Book ID": "book_id",
    "Title": "title",
    "Author": "author",
    "Category": "category",
    "ISBN": "isbn",
}


def _show_book(book: dict) -> None:
    st.success(f"Found: {book['title']} by {book['author']}")
    st.dataframe(
        [{
            "Book ID": book["book_id"],
            "Title": book["title"],
            "Author": book["author"],
            "Category": book["category"],
            "ISBN": book["isbn"] or "",
            "Year": book["publication_year"],
            "Available": book["available_copies"],
            "Total": book["total_copies"],
        }],
        use_container_width=True,
        hide_index=True,
    )


def render(db_path: str | Path, indexes: LibraryIndexes) -> None:
    indexes.refresh_if_stale()
    st.title("Search Books")
    st.caption("Compare custom search algorithms against the live library catalogue.")

    algorithm = st.selectbox(
        "Search algorithm",
        ["Linear Search", "Binary Search", "Hash Table (Book ID)", "BST (Title)"],
    )
    fields = (
        ["Book ID"] if algorithm == "Hash Table (Book ID)"
        else ["Title"] if algorithm == "BST (Title)"
        else list(FIELD_LABELS)
    )
    field_label = st.selectbox("Search field", fields)
    query = st.text_input(
        "Search value",
        placeholder="Enter an exact value; text search is case-insensitive",
    )
    submitted = st.button("Search", type="primary")

    if not submitted:
        if algorithm == "Binary Search":
            st.info("Binary Search requires input sorted by the selected field. "
                    "This page sorts with the project's custom Merge Sort first.")
        return
    if not query.strip():
        st.warning("Enter a value to search for.")
        return

    field = FIELD_LABELS[field_label]
    target: object = query.strip()
    if field == "book_id":
        try:
            target = int(query.strip())
        except ValueError:
            st.error("Book ID must be a whole number.")
            return
    else:
        target = query.strip().casefold()

    repository = BookRepository(db_path)
    books = repository.get_books_in_insertion_order()
    if not books:
        st.info("The library catalogue is empty.")
        return

    key = (
        (lambda book: book["book_id"])
        if field == "book_id"
        else (lambda book: (book[field] or "").casefold())
    )

    if algorithm == "Hash Table (Book ID)":
        book = indexes.books_by_id.search(int(target))
        st.caption(
            "Custom HashTable index, refreshed when SQLite's book/student change "
            "version changes."
        )
        st.metric("Insertion collisions in the current index", indexes.books_by_id.collisions)
        st.caption(
            "Collision count records insertions that encountered an occupied bucket; "
            "it is not a search-comparison count."
        )
        if book is None:
            st.warning("Book ID was not found.")
        else:
            _show_book(book)
        st.caption("Expected lookup: O(1); worst case: O(n).")
        return

    if algorithm == "BST (Title)":
        books_for_title = indexes.books_by_title.search(str(target))
        st.caption(
            f"Custom BST index — {indexes.books_by_title.size()} title nodes, "
            f"height {indexes.books_by_title.height()}."
        )
        if books_for_title is None:
            st.warning("Exact title was not found in the BST.")
        else:
            st.success(f"Found {len(books_for_title)} matching book record(s).")
            st.dataframe(
                [{
                    "Book ID": book["book_id"],
                    "Title": book["title"],
                    "Author": book["author"],
                    "Category": book["category"],
                    "ISBN": book["isbn"] or "",
                    "Year": book["publication_year"],
                    "Available": book["available_copies"],
                    "Total": book["total_copies"],
                } for book in books_for_title],
                use_container_width=True,
                hide_index=True,
            )
        st.caption("Average search: O(log n) when reasonably balanced; "
                   "worst case: O(n). This ordinary BST is not self-balancing.")
        return

    trace: list[dict[str, object]] = []
    if algorithm == "Linear Search":
        result = linear_search(books, target, key=key, trace=trace.append)
        st.caption("The collection is read in book-ID insertion order (not sorted by the selected field).")
        st.caption(
            f"Key comparisons: {result.comparisons} · Items examined: {result.probes} · "
            "Best O(1) · Average/worst O(n)"
        )
        if result.index >= 0:
            _show_book(books[result.index])
        else:
            st.warning("No matching book was found.")
        st.dataframe(
            [{
                "Probe": step["probe"],
                "Key comparisons so far": step["comparison"],
                "Key comparisons at probe": step["probe_comparisons"],
                "Collection index": step["index"],
                "Compared value": step["value"],
                "Match": "Yes" if step["matched"] else "No",
            } for step in trace],
            use_container_width=True,
            hide_index=True,
        )
        return

    sorted_books = merge_sort(books, key=key)
    result = binary_search(sorted_books, target, key=key, trace=trace.append)
    st.caption(
        f"Sorted input size: {len(sorted_books)} · Midpoint probes: {result.probes} · "
        f"Key comparisons: {result.comparisons} · Best O(1) · Average/worst O(log n)"
    )
    st.dataframe(
        [{
            "Position": index,
            "Book ID": book["book_id"],
            "Title": book["title"],
            "Search key": key(book),
        } for index, book in enumerate(sorted_books)],
        use_container_width=True,
        hide_index=True,
    )
    if result.index >= 0:
        _show_book(sorted_books[result.index])
    else:
        st.warning("No matching book was found.")
    st.dataframe(
        [{
            "Midpoint probe": step["probe"],
            "Cumulative key comparisons": step["comparison"],
            "Key comparisons at probe": step["probe_comparisons"],
            "Low": step["low"],
            "High": step["high"],
            "Middle": step["middle"],
            "Middle value": step["value"],
            "Decision": step["outcome"],
        } for step in trace],
        use_container_width=True,
        hide_index=True,
    )
    st.info("Binary Search is valid only because this collection was sorted with the same key.")


if __name__ == "__main__":
    context: tuple[Path, LibraryIndexes] = standalone_page_context()
    render(*context)
