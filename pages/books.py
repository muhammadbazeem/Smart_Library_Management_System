from pathlib import Path

import streamlit as st

from components.navigation import standalone_page_context
from algorithms.merge_sort import merge_sort
from services.library_indexes import LibraryIndexes
from services.book_service import BookService


def render(db_path: str | Path, indexes: LibraryIndexes) -> None:
    st.title("Book Management")
    service = BookService(db_path, indexes)
    tab_add, tab_view, tab_edit = st.tabs(["Add Book", "View Books", "Edit or Delete"])

    with tab_add:
        with st.form("add_book", clear_on_submit=True):
            title = st.text_input("Title")
            author = st.text_input("Author")
            category = st.text_input("Category")
            publication_year = st.number_input("Publication year", 0, 2100, 2026)
            isbn = st.text_input("ISBN (optional)")
            total_copies = st.number_input("Total copies", 0, 10000, 1)
            available_copies = st.number_input("Available copies", 0, 10000, 1)
            submitted = st.form_submit_button("Add Book")
        if submitted:
            try:
                book = service.create_book(
                    title, author, category, int(publication_year),
                    isbn, int(total_copies), int(available_copies),
                )
                st.success(f"Added '{book['title']}' (ID {book['book_id']}).")
            except (ValueError, LookupError) as error:
                st.error(str(error))

    with tab_view:
        term = st.text_input("Search books", key="book_search")
        field = st.selectbox("Search field", ["All", "Book ID", "Title", "Author", "Category", "ISBN"])
        field_map = {
            "Book ID": "book_id", "Title": "title", "Author": "author",
            "Category": "category", "ISBN": "isbn",
        }
        books = service.search_books(term, None if field == "All" else field_map[field])
        categories = sorted({book["category"] for book in service.get_all_books()})
        category_filter = st.selectbox("Category filter", ["All categories", *categories])
        availability = st.selectbox(
            "Availability", ["Any", "In stock", "Out of stock"]
        )
        sort_option = st.selectbox(
            "Sort results",
            [
                "Title A-Z", "Title Z-A", "Author A-Z",
                "Publication year newest", "Most borrowed",
            ],
        )
        if category_filter != "All categories":
            books = [book for book in books if book["category"] == category_filter]
        if availability == "In stock":
            books = [book for book in books if book["available_copies"] > 0]
        elif availability == "Out of stock":
            books = [book for book in books if book["available_copies"] == 0]

        sort_keys = {
            "Title A-Z": (lambda book: book["title"].casefold(), False),
            "Title Z-A": (lambda book: book["title"].casefold(), True),
            "Author A-Z": (lambda book: book["author"].casefold(), False),
            "Publication year newest": (lambda book: book["publication_year"], True),
            "Most borrowed": (lambda book: book["borrow_count"], True),
        }
        sort_key, reverse = sort_keys[sort_option]
        books = merge_sort(books, key=sort_key, reverse=reverse)

        page_size = st.selectbox("Rows per page", [10, 25, 50, 100], index=1)
        page_count = max(1, (len(books) + page_size - 1) // page_size)
        page_number = st.number_input(
            "Page",
            min_value=1,
            max_value=page_count,
            value=1,
            step=1,
            key="book_list_page",
        )
        start = (int(page_number) - 1) * page_size
        visible_books = books[start:start + page_size]
        if visible_books:
            st.dataframe([{
                "ID": book["book_id"], "Title": book["title"],
                "Author": book["author"], "Category": book["category"],
                "Year": book["publication_year"], "ISBN": book["isbn"] or "",
                "Total": book["total_copies"], "Available": book["available_copies"],
                "Borrow count": book["borrow_count"],
            } for book in visible_books], use_container_width=True, hide_index=True)
            st.caption(f"Showing {start + 1}–{start + len(visible_books)} of {len(books)} books.")
        else:
            st.info("No books match the current search.")

    with tab_edit:
        books = service.get_all_books()
        if not books:
            st.info("Add a book before editing or deleting.")
            return
        selected_id = st.selectbox(
            "Select book", [book["book_id"] for book in books],
            format_func=lambda book_id: next(
                f"{book['book_id']} - {book['title']}"
                for book in books if book["book_id"] == book_id
            ),
        )
        current = next(book for book in books if book["book_id"] == selected_id)
        with st.form("edit_book"):
            title = st.text_input("Title", current["title"])
            author = st.text_input("Author", current["author"])
            category = st.text_input("Category", current["category"])
            publication_year = st.number_input("Publication year", 0, 2100, int(current["publication_year"]))
            isbn = st.text_input("ISBN", current["isbn"] or "")
            total_copies = st.number_input("Total copies", 0, 10000, int(current["total_copies"]))
            available_copies = st.number_input("Available copies", 0, 10000, int(current["available_copies"]))
            save = st.form_submit_button("Save Changes")
        if save:
            try:
                service.update_book(selected_id, {
                    "title": title, "author": author, "category": category,
                    "publication_year": int(publication_year), "isbn": isbn,
                    "total_copies": int(total_copies),
                    "available_copies": int(available_copies),
                })
                st.success("Book updated.")
                st.rerun()
            except (ValueError, LookupError) as error:
                st.error(str(error))
        st.divider()
        confirm_delete = st.checkbox("Confirm deletion")
        if st.button("Delete Selected Book", type="secondary", disabled=not confirm_delete):
            try:
                service.delete_book(selected_id)
                st.success("Book deleted.")
                st.rerun()
            except (ValueError, LookupError) as error:
                st.error(str(error))


if __name__ == "__main__":
    context: tuple[Path, LibraryIndexes] = standalone_page_context()
    render(*context)
