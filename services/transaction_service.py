from datetime import date, datetime, timedelta
import math
from pathlib import Path

from config import DAILY_FINE_RATE, DATABASE_PATH, DEFAULT_LOAN_DAYS
from database.repositories import BookRepository, TransactionRepository
from services.library_indexes import LibraryIndexes


def parse_date(value: date | str) -> date:
    """Convert date or ISO-8601 date input to a date, rejecting malformed values."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value)
        except ValueError as error:
            raise ValueError("Date must use the ISO YYYY-MM-DD format.") from error
    raise ValueError("A date or ISO YYYY-MM-DD string is required.")


def calculate_fine(
    due_date: date | str,
    return_date: date | str,
    daily_fine_rate: float = DAILY_FINE_RATE,
) -> tuple[int, float]:
    """Return (overdue days, fine); lateness is clamped at zero."""
    if not math.isfinite(daily_fine_rate) or daily_fine_rate < 0:
        raise ValueError("Daily fine rate must be a finite non-negative amount.")
    due = parse_date(due_date)
    returned = parse_date(return_date)
    overdue_days = max(0, (returned - due).days)
    return overdue_days, overdue_days * daily_fine_rate


class TransactionService:
    """Issue/return workflow; borrow_count counts successful checkouts."""

    def __init__(
        self,
        db_path: str | Path = DATABASE_PATH,
        indexes: LibraryIndexes | None = None,
        daily_fine_rate: float = DAILY_FINE_RATE,
        default_loan_days: int = DEFAULT_LOAN_DAYS,
    ) -> None:
        if not math.isfinite(daily_fine_rate) or daily_fine_rate < 0:
            raise ValueError("Daily fine rate must be a finite non-negative amount.")
        if default_loan_days < 1:
            raise ValueError("Default loan duration must be at least one day.")
        self.db_path = Path(db_path)
        self.repository = TransactionRepository(db_path)
        self.book_repository = BookRepository(db_path)
        self.indexes = indexes if indexes is not None else LibraryIndexes(db_path)
        self.indexes.refresh_if_stale()
        self.daily_fine_rate = daily_fine_rate
        self.default_loan_days = default_loan_days

    def issue_book(
        self,
        book_id: int,
        student_id: int,
        issue_date: date | str,
        due_date: date | str,
    ) -> dict:
        issued = parse_date(issue_date)
        due = parse_date(due_date)
        if due < issued:
            raise ValueError("Due date cannot be earlier than issue date.")
        transaction, _ = self.repository.issue_book(
            book_id, student_id, issued.isoformat(), due.isoformat()
        )
        self.indexes.refresh_if_stale()
        return transaction

    def return_book(
        self,
        transaction_id: int,
        return_date: date | str | None = None,
    ) -> dict:
        returned_on = parse_date(return_date if return_date is not None else date.today())
        transaction = self.repository.get_transaction_by_id(transaction_id)
        if transaction is None:
            raise LookupError("Transaction was not found.")
        if transaction["status"] != "issued":
            raise ValueError("This transaction has already been returned.")
        issue_date = parse_date(transaction["issue_date"])
        if returned_on < issue_date:
            raise ValueError("Return date cannot be earlier than issue date.")

        overdue_days, fine_amount = calculate_fine(
            transaction["due_date"], returned_on, self.daily_fine_rate
        )
        result, _ = self.repository.return_book(
            transaction_id, returned_on.isoformat(), fine_amount
        )
        self.indexes.refresh_if_stale()
        result["overdue_days"] = overdue_days
        result["daily_fine_rate"] = self.daily_fine_rate
        return result

    def get_active_transactions(self) -> list[dict]:
        return self.repository.get_active_transactions()

    def get_active_loan_count(self, student_id: int) -> int:
        return self.repository.get_active_loan_count(student_id)

    def get_overdue_transactions(
        self,
        today: date | str | None = None,
    ) -> list[dict]:
        current_date = parse_date(today if today is not None else date.today())
        overdue = self.repository.get_overdue_transactions(current_date.isoformat())
        for transaction in overdue:
            due = parse_date(transaction["due_date"])
            days = (current_date - due).days
            transaction["overdue_days"] = days
            transaction["daily_fine_rate"] = self.daily_fine_rate
            transaction["estimated_fine"] = days * self.daily_fine_rate
        return overdue

    def default_due_date(self, issue_date: date | str) -> date:
        return parse_date(issue_date) + timedelta(days=self.default_loan_days)
