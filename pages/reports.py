from datetime import date
from pathlib import Path

import plotly.express as px
import streamlit as st

from components.navigation import standalone_page_context
from services.library_indexes import LibraryIndexes
from database.repositories import BookRepository, StudentRepository
from services.report_service import ReportService


def render(db_path: str | Path) -> None:
    st.title("Reports & Analytics")
    report = ReportService(db_path)
    books = BookRepository(db_path).get_all_books()
    students = StudentRepository(db_path).get_all_students()
    categories = sorted({book["category"] for book in books})

    st.subheader("Transaction report filters")
    use_date_filter = st.checkbox("Filter by issue date")
    if use_date_filter:
        date_range = st.date_input(
            "Issue date range",
            value=(date.today().replace(day=1), date.today()),
            key="report_date_range",
        )
        if isinstance(date_range, tuple) and len(date_range) == 2:
            start_date, end_date = date_range
        else:
            start_date = end_date = None
    else:
        start_date = end_date = None

    filter_columns = st.columns(3)
    with filter_columns[0]:
        category = st.selectbox("Category", ["All categories", *categories])
    with filter_columns[1]:
        student_options = [None, *[student["student_id"] for student in students]]
        selected_student = st.selectbox(
            "Student",
            student_options,
            format_func=lambda value: (
                "All students" if value is None else next(
                    f"{student['name']} (ID {value})"
                    for student in students if student["student_id"] == value
                )
            ),
        )
    with filter_columns[2]:
        status_filter = st.selectbox("Status", ["All", "issued", "returned"])

    selected_category = None if category == "All categories" else category
    selected_status = None if status_filter == "All" else status_filter
    try:
        transactions = report.transaction_report(
            start_date=start_date,
            end_date=end_date,
            category=selected_category,
            student_id=selected_student,
            status=selected_status,
        )
    except ValueError as error:
        st.error(str(error))
        return

    returned = [row for row in transactions if row["status"] == "returned"]
    fines_assessed = sum(float(row["fine_amount"]) for row in returned)
    overdue = [
        row for row in transactions
        if row["status"] == "issued" and row["due_date"] < date.today().isoformat()
    ]
    summary_columns = st.columns(4)
    summary_columns[0].metric("Filtered transactions", len(transactions))
    summary_columns[1].metric(
        "Active issues", sum(row["status"] == "issued" for row in transactions)
    )
    summary_columns[2].metric("Overdue", len(overdue))
    summary_columns[3].metric("Fines assessed (PKR)", f"Rs. {fines_assessed:,.2f}")

    st.subheader("Issue and return transactions")
    if transactions:
        st.dataframe(
            [{
                "Transaction ID": row["transaction_id"],
                "Book": row["book_title"],
                "Category": row["category"],
                "Student": row["student_name"],
                "Issued": row["issue_date"],
                "Due": row["due_date"],
                "Returned": row["return_date"] or "—",
                "Status": row["status"],
                "Fine (PKR)": row["fine_amount"],
            } for row in transactions],
            use_container_width=True,
            hide_index=True,
        )
        st.download_button(
            "Download filtered transactions CSV",
            data=report.records_to_csv(transactions),
            file_name="library_transactions.csv",
            mime="text/csv",
        )
    else:
        st.info("No transactions match these filters.")

    left, right = st.columns(2)
    with left:
        st.subheader("Book and category reports")
        if books:
            category_rows = [
                {
                    "Category": name,
                    "Unique titles": sum(book["category"] == name for book in books),
                    "Total copies": sum(book["total_copies"] for book in books if book["category"] == name),
                    "Available copies": sum(book["available_copies"] for book in books if book["category"] == name),
                }
                for name in categories
            ]
            st.dataframe(category_rows, use_container_width=True, hide_index=True)
            st.download_button(
                "Download book inventory CSV",
                data=report.records_to_csv(books),
                file_name="library_books.csv",
                mime="text/csv",
            )
        else:
            st.info("No book records are available.")

        popular = report.most_borrowed_books()
        if popular:
            st.markdown("**Most borrowed books**")
            figure = px.bar(
                list(reversed(popular)),
                x="borrow_count",
                y="title",
                orientation="h",
                labels={"borrow_count": "Lifetime checkouts", "title": "Title"},
            )
            st.plotly_chart(figure, use_container_width=True)
        else:
            st.caption("No checkouts have been recorded.")

    with right:
        st.subheader("Student activity")
        leaders = report.student_checkout_counts()
        departments = report.department_activity()
        if leaders:
            st.dataframe(
                [{
                    "Student ID": row["student_id"],
                    "Student": row["name"],
                    "Department": row["department"],
                    "Checkouts": row["checkout_count"],
                } for row in leaders],
                use_container_width=True,
                hide_index=True,
            )
            st.download_button(
                "Download student checkout CSV",
                data=report.records_to_csv(leaders),
                file_name="student_checkouts.csv",
                mime="text/csv",
            )
        else:
            st.info("No students are registered.")
        if departments and any(row["checkout_count"] for row in departments):
            figure = px.bar(
                departments,
                x="department",
                y="checkout_count",
                labels={"department": "Department", "checkout_count": "Checkouts"},
                title="Department-wise borrowing",
            )
            st.plotly_chart(figure, use_container_width=True)

    st.subheader("Overdue transactions")
    if overdue:
        overdue_rows = report.overdue_report()
        overdue_ids = {row["transaction_id"] for row in overdue}
        filtered_overdue = [
            row for row in overdue_rows if row["transaction_id"] in overdue_ids
        ]
        if selected_category:
            filtered_overdue = [
                row for row in filtered_overdue
                if next(
                    (tx["category"] for tx in transactions
                     if tx["transaction_id"] == row["transaction_id"]),
                    None,
                ) == selected_category
            ]
        st.dataframe(
            [{
                "Transaction ID": row["transaction_id"],
                "Student": row["student_name"],
                "Book": row["book_title"],
                "Due": row["due_date"],
                "Days overdue": row["overdue_days"],
                "Estimated fine (PKR)": row["estimated_fine"],
            } for row in filtered_overdue],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.success("No overdue transactions match these filters.")

    st.subheader("Reservation report")
    reservations = report.reservation_report()
    reservation_counts = report.reservation_counts()
    if reservation_counts:
        st.dataframe(reservation_counts, use_container_width=True, hide_index=True)
    if reservations:
        st.dataframe(reservations, use_container_width=True, hide_index=True)
        st.download_button(
            "Download reservations CSV",
            data=report.records_to_csv(reservations),
            file_name="library_reservations.csv",
            mime="text/csv",
        )
    else:
        st.info("No reservations have been recorded.")


if __name__ == "__main__":
    context: tuple[Path, LibraryIndexes] = standalone_page_context()

    render(context[0])
