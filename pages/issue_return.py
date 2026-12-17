from datetime import date
from pathlib import Path

import streamlit as st

from components.navigation import standalone_page_context
from config import MAX_ACTIVE_LOANS_PER_STUDENT
from database.repositories import BookRepository, StudentRepository
from services.library_indexes import LibraryIndexes
from services.transaction_service import TransactionService, calculate_fine, parse_date


def _valid_issue_dates(issue_date: date | str, due_date: date | str) -> bool:
    try:
        return parse_date(due_date) >= parse_date(issue_date)
    except ValueError:
        return False


def _can_issue_book(
    student: dict | None,
    book: dict | None,
    issue_date: date | str,
    due_date: date | str,
    active_loan_count: int,
    confirmed: bool,
) -> bool:
    if (
        student is None
        or book is None
        or book["available_copies"] < 1
        or active_loan_count >= MAX_ACTIVE_LOANS_PER_STUDENT
        or not confirmed
    ):
        return False
    return _valid_issue_dates(issue_date, due_date)


def _render_issue_form(
    transactions: TransactionService,
    books: list[dict],
    students: list[dict],
) -> None:
    if not students:
        st.info("Register a student before issuing a book.")
        return
    available_books = [book for book in books if book["available_copies"] > 0]
    if not available_books:
        st.info("There are currently no available book copies to issue.")
        return

    student_id = st.selectbox(
        "Student",
        [student["student_id"] for student in students],
        format_func=lambda value: next(
            f"{student['name']} (ID {student['student_id']})"
            for student in students if student["student_id"] == value
        ),
    )
    book_id = st.selectbox(
        "Available book",
        [book["book_id"] for book in available_books],
        format_func=lambda value: next(
            f"{book['title']} — {book['available_copies']} available"
            for book in available_books if book["book_id"] == value
        ),
    )
    issue_date = st.date_input("Issue date", value=date.today())
    due_date = st.date_input(
        "Due date",
        value=transactions.default_due_date(date.today()),
    )
    confirmed = st.checkbox("Confirm this book issue")
    selected_student = next(
        student for student in students if student["student_id"] == student_id
    )
    selected_book = next(
        book for book in available_books if book["book_id"] == book_id
    )
    active_loan_count = transactions.get_active_loan_count(student_id)
    can_issue = _can_issue_book(
        selected_student,
        selected_book,
        issue_date,
        due_date,
        active_loan_count,
        confirmed,
    )
    if active_loan_count >= MAX_ACTIVE_LOANS_PER_STUDENT:
        st.warning(
            f"This student already has the maximum of "
            f"{MAX_ACTIVE_LOANS_PER_STUDENT} active loans."
        )
    elif not _valid_issue_dates(issue_date, due_date):
        st.warning("Due date cannot be earlier than issue date.")

    if st.button("Issue Book", type="primary", disabled=not can_issue):
        try:
            transaction = transactions.issue_book(
                book_id, student_id, issue_date, due_date
            )
            st.success(
                f"Issued transaction #{transaction['transaction_id']} "
                f"for {transaction['book_title']} to {transaction['student_name']}. "
                f"Due {transaction['due_date']}."
            )
        except (ValueError, LookupError) as error:
            st.error(str(error))


def _render_return_content(transactions: TransactionService) -> None:
    active = transactions.get_active_transactions()
    if active:
        st.dataframe(
            [{
                "Transaction ID": row["transaction_id"],
                "Book": row["book_title"],
                "Student": row["student_name"],
                "Issue date": row["issue_date"],
                "Due date": row["due_date"],
                "Status": row["status"],
            } for row in active],
            use_container_width=True,
            hide_index=True,
        )
        selected_id = st.selectbox(
            "Transaction to return",
            [row["transaction_id"] for row in active],
            format_func=lambda value: next(
                f"#{row['transaction_id']} — {row['book_title']} / {row['student_name']}"
                for row in active if row["transaction_id"] == value
            ),
        )
        return_on = st.date_input("Return date", value=date.today())
        selected = next(row for row in active if row["transaction_id"] == selected_id)
        overdue_days, fine_amount = calculate_fine(
            selected["due_date"], return_on, transactions.daily_fine_rate
        )
        st.info(
            f"Overdue days: {overdue_days} · Daily fine: "
            f"Rs. {transactions.daily_fine_rate:.2f} · Estimated fine: "
            f"Rs. {fine_amount:.2f}"
        )
        if st.button("Confirm Return", type="primary"):
            try:
                returned = transactions.return_book(selected_id, return_on)
                st.success(
                    f"Returned transaction #{selected_id}. "
                    f"Overdue: {returned['overdue_days']} day(s); "
                    f"fine: Rs. {returned['fine_amount']:.2f}."
                )
                st.rerun()
            except (ValueError, LookupError) as error:
                st.error(str(error))
    else:
        st.info("There are no active issued books.")


def _render_overdue_content(transactions: TransactionService) -> None:
    overdue_rows = transactions.get_overdue_transactions()
    if overdue_rows:
        st.dataframe(
            [{
                "Student": row["student_name"],
                "Book": row["book_title"],
                "Issue date": row["issue_date"],
                "Due date": row["due_date"],
                "Overdue days": row["overdue_days"],
                "Daily fine (Rs.)": row["daily_fine_rate"],
                "Estimated fine (Rs.)": row["estimated_fine"],
            } for row in overdue_rows],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.success("There are no overdue books as of today.")


def render(
    db_path: str | Path,
    indexes: LibraryIndexes,
    mode: str = "all",
) -> None:
    title = {
        "issue": "Issue Books",
        "return": "Return Books",
        "all": "Issue and Return Books",
    }.get(mode)
    if title is None:
        raise ValueError("Mode must be 'issue', 'return', or 'all'.")
    st.title(title)
    transactions = TransactionService(db_path, indexes)

    if mode == "issue":
        _render_issue_form(
            transactions,
            BookRepository(db_path).get_all_books(),
            StudentRepository(db_path).get_all_students(),
        )
        return
    if mode == "return":
        _render_return_content(transactions)
        st.subheader("Overdue books")
        _render_overdue_content(transactions)
        return

    issue_tab, return_tab, overdue_tab = st.tabs(
        ["Issue Book", "Return Book", "Overdue Books"]
    )
    with issue_tab:
        _render_issue_form(
            transactions,
            BookRepository(db_path).get_all_books(),
            StudentRepository(db_path).get_all_students(),
        )
    with return_tab:
        _render_return_content(transactions)
    with overdue_tab:
        _render_overdue_content(transactions)


if __name__ == "__main__":
    context: tuple[Path, LibraryIndexes] = standalone_page_context()
    render(*context)
