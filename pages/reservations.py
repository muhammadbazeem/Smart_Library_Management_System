from datetime import date
from pathlib import Path

import streamlit as st

from components.navigation import standalone_page_context
from database.repositories import BookRepository, StudentRepository
from services.library_indexes import LibraryIndexes
from services.reservation_service import ReservationService


def render(db_path: str | Path, indexes: LibraryIndexes) -> None:
    st.title("Book Reservations")
    service = ReservationService(db_path, indexes)
    books = BookRepository(db_path).get_all_books()
    students = StudentRepository(db_path).get_all_students()

    create_tab, manage_tab = st.tabs(["Create Reservation", "View and Manage"])

    with create_tab:
        if not books or not students:
            st.info("Add at least one book and one student before creating a reservation.")
        else:
            with st.form("create_reservation_form", clear_on_submit=True):
                student_id = st.selectbox(
                    "Student",
                    [student["student_id"] for student in students],
                    format_func=lambda value: next(
                        f"{student['name']} (ID {student['student_id']})"
                        for student in students if student["student_id"] == value
                    ),
                )
                book_id = st.selectbox(
                    "Book",
                    [book["book_id"] for book in books],
                    format_func=lambda value: next(
                        f"{book['title']} — {book['available_copies']} available"
                        for book in books if book["book_id"] == value
                    ),
                )
                reserved_on = st.date_input("Reservation date", value=date.today())
                submitted = st.form_submit_button("Create Reservation")
            if submitted:
                try:
                    reservation = service.create_reservation(
                        book_id, student_id, reserved_on
                    )
                    st.success(
                        f"Created pending reservation #{reservation['reservation_id']} "
                        f"for {reservation['book_title']}."
                    )
                except (ValueError, LookupError) as error:
                    st.error(str(error))

    with manage_tab:
        status_filter = st.selectbox(
            "Filter by status", ["All", "pending", "fulfilled", "cancelled"]
        )
        search = st.text_input("Search reservations by ID, book, or student")
        status = None if status_filter == "All" else status_filter
        reservations = service.get_reservations(status, search)

        if not reservations:
            st.info("No reservations match the selected filters.")
        else:
            st.dataframe(
                [{
                    "Reservation ID": row["reservation_id"],
                    "Book": row["book_title"],
                    "Student": row["student_name"],
                    "Reserved": row["reservation_date"],
                    "Status": row["status"],
                } for row in reservations],
                use_container_width=True,
                hide_index=True,
            )

            pending = [row for row in reservations if row["status"] == "pending"]
            if pending:
                st.subheader("Process a pending reservation")
                selected_id = st.selectbox(
                    "Pending reservation",
                    [row["reservation_id"] for row in pending],
                    format_func=lambda value: next(
                        f"#{row['reservation_id']} — {row['book_title']} / {row['student_name']}"
                        for row in pending if row["reservation_id"] == value
                    ),
                )
                book = next(
                    book for book in books
                    if book["book_id"] == next(
                        row["book_id"] for row in pending
                        if row["reservation_id"] == selected_id
                    )
                )
                st.caption(
                    f"Available copies: {book['available_copies']}. "
                    "Fulfilment issues one copy immediately; it cannot be fulfilled "
                    "until a copy is available."
                )
                issue_date = st.date_input("Issue date", value=date.today())
                due_date = st.date_input(
                    "Due date",
                    value=service.default_due_date(date.today()),
                )
                action_col, cancel_col = st.columns(2)
                with action_col:
                    if st.button("Fulfil and Issue", type="primary"):
                        try:
                            reservation, transaction = service.fulfill_reservation(
                                selected_id, issue_date, due_date
                            )
                            st.success(
                                f"Reservation #{reservation['reservation_id']} fulfilled. "
                                f"Created issue transaction #{transaction['transaction_id']}."
                            )
                            st.rerun()
                        except (ValueError, LookupError) as error:
                            st.error(str(error))
                with cancel_col:
                    if st.button("Cancel Reservation"):
                        try:
                            reservation = service.cancel_reservation(selected_id)
                            st.success(f"Reservation #{reservation['reservation_id']} cancelled.")
                            st.rerun()
                        except (ValueError, LookupError) as error:
                            st.error(str(error))


if __name__ == "__main__":
    context: tuple[Path, LibraryIndexes] = standalone_page_context()
    render(*context)
