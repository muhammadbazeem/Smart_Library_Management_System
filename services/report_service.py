import csv
from datetime import date
from io import StringIO
from pathlib import Path

from config import DAILY_FINE_RATE, DATABASE_PATH
from database.repositories import (
    AnalyticsRepository,
    BookRepository,
    ReservationRepository,
    TransactionRepository,
)
from services.transaction_service import calculate_fine, parse_date
from algorithms.max_heap import MaxHeap


class ReportService:
    """Build fresh dashboard and report data from SQLite."""

    def __init__(self, db_path: str | Path = DATABASE_PATH) -> None:
        self.repository = AnalyticsRepository(db_path)
        self.books = BookRepository(db_path)
        self.reservations = ReservationRepository(db_path)
        self.transactions = TransactionRepository(db_path)

    def dashboard_data(self, today: date | str | None = None) -> dict:
        as_of = parse_date(today if today is not None else date.today())
        first_month = _month_offset(as_of, -11)
        activity_rows = self.repository.get_monthly_issue_activity(
            first_month, as_of.strftime("%Y-%m")
        )
        activity = {row["month"]: row["checkouts"] for row in activity_rows}
        months = [_month_offset(as_of, offset) for offset in range(-11, 1)]

        categories = self.repository.get_books_by_category()
        for item in categories:
            if not item["category"].strip():
                item["category"] = "Uncategorized"

        summary = self.repository.get_dashboard_summary(as_of.isoformat())
        summary["issued_copies"] = summary["currently_issued"]
        overdue_rows = self.transactions.get_overdue_transactions(as_of.isoformat())
        for row in overdue_rows:
            overdue_days, fine = calculate_fine(row["due_date"], as_of, DAILY_FINE_RATE)
            row["overdue_days"] = overdue_days
            row["daily_fine_rate"] = DAILY_FINE_RATE
            row["estimated_fine"] = fine
        return {
            "summary": summary,
            "categories": categories,
            "monthly_activity": [
                {"month": month, "checkouts": activity.get(month, 0)}
                for month in months
            ],
            "popular_books": self.most_borrowed_books(),
            "recent_transactions": self.repository.get_recent_transactions(8),
            "recent_books": self.repository.get_recent_books(5),
            "overdue_transactions": overdue_rows,
            "pending_reservations": self.reservations.get_reservations(
                status="pending"
            )[:5],
        }

    def most_borrowed_books(self, limit: int = 10) -> list[dict]:
        if limit < 1:
            raise ValueError("Limit must be positive.")
        popularity = MaxHeap[dict](
            key=lambda book: book["borrow_count"],
            tie_key=lambda book: book["title"],
        )
        popularity.build_heap([
            book for book in self.books.get_all_books()
            if book["borrow_count"] > 0
        ])
        result = []
        while not popularity.is_empty() and len(result) < limit:
            result.append(popularity.extract_max())
        return result

    def book_report(self) -> list[dict]:
        return self.books.get_all_books()

    def transaction_report(
        self,
        start_date: date | str | None = None,
        end_date: date | str | None = None,
        category: str | None = None,
        student_id: int | None = None,
        status: str | None = None,
    ) -> list[dict]:
        start = parse_date(start_date).isoformat() if start_date else None
        end = parse_date(end_date).isoformat() if end_date else None
        if start and end and start > end:
            raise ValueError("Start date cannot be later than end date.")
        return self.repository.get_transactions_report(
            start, end, category, student_id, status
        )

    def overdue_report(self, today: date | str | None = None) -> list[dict]:
        as_of = parse_date(today if today is not None else date.today())
        rows = self.transactions.get_overdue_transactions(as_of.isoformat())
        for row in rows:
            overdue_days, fine = calculate_fine(row["due_date"], as_of, DAILY_FINE_RATE)
            row["overdue_days"] = overdue_days
            row["daily_fine_rate"] = DAILY_FINE_RATE
            row["estimated_fine"] = fine
        return rows

    def student_history(self, student_id: int) -> list[dict]:
        return self.repository.get_student_borrowing_history(student_id)

    def student_checkout_counts(self) -> list[dict]:
        return self.repository.get_student_checkout_counts()

    def department_activity(self) -> list[dict]:
        return self.repository.get_department_activity()

    def reservation_report(self) -> list[dict]:
        return self.repository.get_reservations_report()

    def reservation_counts(self) -> list[dict]:
        return self.repository.get_reservation_counts()

    @staticmethod
    def records_to_csv(records: list[dict]) -> str:
        """Serialize records safely for spreadsheet use, mitigating formula injection."""
        if not records:
            return ""
        output = StringIO(newline="")
        writer = csv.DictWriter(output, fieldnames=list(records[0].keys()))
        writer.writeheader()
        for record in records:
            writer.writerow({
                key: _safe_csv_value(value) for key, value in record.items()
            })
        return output.getvalue()


def _month_offset(reference: date, offset: int) -> str:
    month_index = (reference.year * 12 + reference.month - 1) + offset
    year, month_zero_based = divmod(month_index, 12)
    return f"{year:04d}-{month_zero_based + 1:02d}"


def _safe_csv_value(value: object) -> object:
    if isinstance(value, str) and value.lstrip("\ufeff \t\r\n\v\f").startswith(
        ("=", "+", "-", "@")
    ):
        return "'" + value
    return value
