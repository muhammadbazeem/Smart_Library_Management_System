import csv
from io import StringIO

from database.initialization import initialize_database
from services.book_service import BookService
from services.library_indexes import LibraryIndexes
from services.report_service import ReportService
from services.reservation_service import ReservationService
from services.student_service import StudentService
from services.transaction_service import TransactionService


def test_empty_dashboard_returns_real_zero_metrics_and_calendar_months(tmp_path):
    db_path = initialize_database(tmp_path / "empty-reports.db")
    dashboard = ReportService(db_path).dashboard_data("2026-12-16")

    assert dashboard["summary"]["total_unique_books"] == 0
    assert dashboard["summary"]["total_copies"] == 0
    assert dashboard["summary"]["registered_students"] == 0
    assert dashboard["categories"] == []
    assert dashboard["popular_books"] == []
    assert len(dashboard["monthly_activity"]) == 12
    assert all(month["checkouts"] == 0 for month in dashboard["monthly_activity"])


def test_dashboard_and_filtered_reports_reflect_database_records(tmp_path):
    db_path = initialize_database(tmp_path / "reports.db")
    indexes = LibraryIndexes(db_path)
    books = BookService(db_path, indexes)
    students = StudentService(db_path, indexes)
    book = books.create_book("Analytics Book", "Author", "Computing", 2024, None, 2, 2)
    student = students.create_student(
        "Report Student", "report@example.com", "Computing", 3, "123456", 303
    )
    transactions = TransactionService(db_path, indexes, daily_fine_rate=10)
    loan = transactions.issue_book(
        book["book_id"], student["student_id"], "2026-12-01", "2026-12-05"
    )
    transactions.return_book(loan["transaction_id"], "2026-12-07")
    ReservationService(db_path, indexes).create_reservation(
        book["book_id"], student["student_id"], "2026-12-08"
    )

    report = ReportService(db_path)
    dashboard = report.dashboard_data("2026-12-16")
    assert dashboard["summary"]["total_unique_books"] == 1
    assert dashboard["summary"]["total_copies"] == 2
    assert dashboard["summary"]["available_copies"] == 2
    assert dashboard["summary"]["lifetime_checkouts"] == 1
    assert dashboard["summary"]["pending_reservations"] == 1
    assert dashboard["popular_books"][0]["title"] == "Analytics Book"
    assert dashboard["monthly_activity"][-1] == {
        "month": "2026-12",
        "checkouts": 1,
    }

    filtered = report.transaction_report(
        start_date="2026-12-01",
        end_date="2026-12-03",
        category="Computing",
        student_id=303,
        status="returned",
    )
    assert len(filtered) == 1
    assert filtered[0]["fine_amount"] == 20
    assert report.student_history(303)[0]["book_title"] == "Analytics Book"
    assert report.student_checkout_counts()[0]["checkout_count"] == 1
    assert report.department_activity()[0]["department"] == "Computing"
    assert report.reservation_counts()[0]["reservation_count"] == 1


def test_csv_export_quotes_fields_and_neutralizes_spreadsheet_formulas():
    csv_text = ReportService.records_to_csv([
        {"title": "=cmd|' /C calc'!A0", "author": 'Doe, "Jane"'},
    ])
    rows = list(csv.DictReader(StringIO(csv_text)))

    assert rows == [{"title": "'=cmd|' /C calc'!A0", "author": 'Doe, "Jane"'}]
    bom_formula = ReportService.records_to_csv([{"title": "\ufeff=1+1"}])
    assert list(csv.DictReader(StringIO(bom_formula))) == [{"title": "'\ufeff=1+1"}]
    assert ReportService.records_to_csv([]) == ""
