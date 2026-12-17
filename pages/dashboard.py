from pathlib import Path

import streamlit as st
import plotly.express as px

from components.navigation import standalone_page_context
from services.library_indexes import LibraryIndexes
from services.report_service import ReportService


def render(db_path: str | Path) -> None:
    report = ReportService(db_path).dashboard_data()
    summary = report["summary"]

    st.title("Library Dashboard")
    st.caption("Live overview from the library database")

    metrics = [
        ("Unique books", summary["total_unique_books"]),
        ("Total copies", summary["total_copies"]),
        ("Available copies", summary["available_copies"]),
        ("Currently issued", summary["currently_issued"]),
        ("Registered students", summary["registered_students"]),
        ("Overdue transactions", summary["overdue_transactions"]),
        ("Pending reservations", summary["pending_reservations"]),
        ("Lifetime checkouts", summary["lifetime_checkouts"]),
    ]
    for row_start in (0, 4):
        columns = st.columns(4)
        for column, (label, value) in zip(columns, metrics[row_start:row_start + 4]):
            column.metric(label, f"{value:,}")

    st.subheader("Collection and circulation")
    left, right = st.columns(2)
    if report["categories"]:
        with left:
            figure = px.bar(
                report["categories"],
                x="category",
                y="unique_books",
                labels={"category": "Category", "unique_books": "Unique books"},
                title="Books by category",
                color_discrete_sequence=["#2563eb"],
            )
            st.plotly_chart(figure, use_container_width=True)
    else:
        left.info("Add books to see category distribution.")

    if report["monthly_activity"]:
        with right:
            figure = px.line(
                report["monthly_activity"],
                x="month",
                y="checkouts",
                markers=True,
                labels={"month": "Month", "checkouts": "Checkouts"},
                title="Monthly borrowing activity (last 12 months)",
            )
            st.plotly_chart(figure, use_container_width=True)

    left, right = st.columns(2)
    if report["popular_books"]:
        with left:
            popular = list(reversed(report["popular_books"]))
            figure = px.bar(
                popular,
                x="borrow_count",
                y="title",
                orientation="h",
                labels={"borrow_count": "Lifetime checkouts", "title": "Book"},
                title="Most borrowed books",
                color_discrete_sequence=["#0f766e"],
            )
            st.plotly_chart(figure, use_container_width=True)
    else:
        left.info("No book checkouts have been recorded yet.")

    with right:
        circulation = [
            {"copy_status": "Available", "copies": summary["available_copies"]},
            {"copy_status": "Currently issued", "copies": summary["currently_issued"]},
        ]
        figure = px.bar(
            circulation,
            x="copy_status",
            y="copies",
            labels={"copy_status": "Copy status", "copies": "Copies"},
            title="Available versus issued copies",
            color="copy_status",
            color_discrete_map={"Available": "#2563eb", "Currently issued": "#f59e0b"},
        )
        st.plotly_chart(figure, use_container_width=True)

    left, right = st.columns(2)
    with left:
        st.subheader("Recent transactions")
        if report["recent_transactions"]:
            st.dataframe(
                [{
                    "ID": item["transaction_id"],
                    "Book": item["book_title"],
                    "Student": item["student_name"],
                    "Issued": item["issue_date"],
                    "Due": item["due_date"],
                    "Status": item["status"],
                } for item in report["recent_transactions"]],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No transactions have been recorded.")

        st.subheader("Recently added books")
        if report["recent_books"]:
            st.dataframe(
                [{
                    "Title": item["title"],
                    "Author": item["author"],
                    "Category": item["category"],
                    "Added": item["created_at"],
                } for item in report["recent_books"]],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No books have been added yet.")

    with right:
        st.subheader("Overdue books requiring attention")
        if report["overdue_transactions"]:
            st.dataframe(
                [{
                    "Student": item["student_name"],
                    "Book": item["book_title"],
                    "Due": item["due_date"],
                    "Days overdue": item["overdue_days"],
                    "Estimated fine (Rs.)": item["estimated_fine"],
                } for item in report["overdue_transactions"]],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.success("No books are overdue today.")

        st.subheader("Pending reservations")
        if report["pending_reservations"]:
            st.dataframe(
                [{
                    "ID": item["reservation_id"],
                    "Book": item["book_title"],
                    "Student": item["student_name"],
                    "Reserved": item["reservation_date"],
                } for item in report["pending_reservations"]],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("There are no pending reservations.")


if __name__ == "__main__":
    context: tuple[Path, LibraryIndexes] = standalone_page_context()

    render(context[0])
