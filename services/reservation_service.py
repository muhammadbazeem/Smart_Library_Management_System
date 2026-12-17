from datetime import date, timedelta
import math
from pathlib import Path

from config import DAILY_FINE_RATE, DATABASE_PATH, DEFAULT_LOAN_DAYS
from database.repositories import ReservationRepository
from services.library_indexes import LibraryIndexes
from services.transaction_service import parse_date


class ReservationService:
    """Reservations are fulfilled by immediately issuing an available copy."""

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
        self.repository = ReservationRepository(db_path)
        self.indexes = indexes if indexes is not None else LibraryIndexes(db_path)
        self.indexes.refresh_if_stale()
        self.daily_fine_rate = daily_fine_rate
        self.default_loan_days = default_loan_days

    def create_reservation(
        self,
        book_id: int,
        student_id: int,
        reservation_date: date | str | None = None,
    ) -> dict:
        reserved_on = parse_date(
            reservation_date if reservation_date is not None else date.today()
        )
        return self.repository.create_reservation(
            book_id, student_id, reserved_on.isoformat()
        )

    def get_reservations(
        self,
        status: str | None = None,
        search: str = "",
    ) -> list[dict]:
        return self.repository.get_reservations(status, search)

    def cancel_reservation(self, reservation_id: int) -> dict:
        return self.repository.cancel_reservation(reservation_id)

    def fulfill_reservation(
        self,
        reservation_id: int,
        issue_date: date | str | None = None,
        due_date: date | str | None = None,
    ) -> tuple[dict, dict]:
        issued = parse_date(issue_date if issue_date is not None else date.today())
        due = (
            parse_date(due_date)
            if due_date is not None
            else self.default_due_date(issued)
        )
        if due < issued:
            raise ValueError("Due date cannot be earlier than issue date.")
        reservation, transaction, _ = self.repository.fulfill_reservation(
            reservation_id, issued.isoformat(), due.isoformat()
        )
        self.indexes.refresh_if_stale()
        return reservation, transaction

    def default_due_date(self, issue_date: date | str) -> date:
        return parse_date(issue_date) + timedelta(days=self.default_loan_days)
