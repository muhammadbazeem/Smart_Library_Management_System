import sqlite3
from datetime import date

import pytest

from config import MAX_ACTIVE_LOANS_PER_STUDENT
from database.connection import get_connection
from database.initialization import initialize_database
from services.book_service import BookService
from services.library_indexes import LibraryIndexes
from services.reservation_service import ReservationService
from services.student_service import StudentService
from services.transaction_service import TransactionService


@pytest.fixture
def library(tmp_path):
    db_path = initialize_database(tmp_path / "reservations.db")
    indexes = LibraryIndexes(db_path)
    books = BookService(db_path, indexes)
    students = StudentService(db_path, indexes)
    book = books.create_book("Reserved Book", "Author", "Category", 2024, None, 1, 1)
    student = students.create_student(
        "Reservation Student", "reservation@example.com", "CS", 1, "123456", 202
    )
    reservations = ReservationService(db_path, indexes)
    return db_path, indexes, book, student, reservations


def test_create_reservation_and_reject_duplicates_or_missing_records(library):
    _, _, book, student, service = library
    reservation = service.create_reservation(
        book["book_id"], student["student_id"], date(2026, 1, 1)
    )
    assert reservation["status"] == "pending"
    assert service.get_reservations("pending")[0]["reservation_id"] == reservation["reservation_id"]

    with pytest.raises(ValueError, match="pending reservation"):
        service.create_reservation(book["book_id"], student["student_id"], "2026-01-02")
    with pytest.raises(LookupError, match="Book"):
        service.create_reservation(9999, student["student_id"])
    with pytest.raises(LookupError, match="Student"):
        service.create_reservation(book["book_id"], 9999)

    assert service.get_reservations(search="Reserved Book")


def test_pending_reservation_does_not_change_availability(library):
    _, indexes, book, student, service = library
    service.create_reservation(book["book_id"], student["student_id"])
    assert indexes.books_by_id.search(book["book_id"])["available_copies"] == 1


def test_cancel_and_cannot_fulfill_cancelled_reservation(library):
    _, _, book, student, service = library
    reservation = service.create_reservation(book["book_id"], student["student_id"])
    cancelled = service.cancel_reservation(reservation["reservation_id"])
    assert cancelled["status"] == "cancelled"
    with pytest.raises(ValueError, match="Only pending"):
        service.fulfill_reservation(reservation["reservation_id"])
    with pytest.raises(ValueError, match="Only pending"):
        service.cancel_reservation(reservation["reservation_id"])
    replacement = service.create_reservation(book["book_id"], student["student_id"])
    assert replacement["status"] == "pending"


def test_fulfill_reservation_creates_transaction_and_updates_book_atomically(library):
    db_path, indexes, book, student, service = library
    reservation = service.create_reservation(book["book_id"], student["student_id"])
    fulfilled, transaction = service.fulfill_reservation(
        reservation["reservation_id"], "2026-01-01", "2026-01-15"
    )

    assert fulfilled["status"] == "fulfilled"
    assert transaction["status"] == "issued"
    assert transaction["book_id"] == book["book_id"]
    assert transaction["student_id"] == student["student_id"]
    updated_book = indexes.books_by_id.search(book["book_id"])
    assert updated_book["available_copies"] == 0
    assert updated_book["borrow_count"] == 1
    assert TransactionService(db_path, indexes).get_active_transactions()


def test_reservation_fulfilment_respects_student_active_loan_limit(library):
    db_path, indexes, _, student, service = library
    books = BookService(db_path, indexes)
    for number in range(MAX_ACTIVE_LOANS_PER_STUDENT):
        book = books.create_book(
            f"Existing Loan {number}", "Author", "Category", 2024, None, 1, 1
        )
        TransactionService(db_path, indexes).issue_book(
            book["book_id"], student["student_id"], "2026-01-01", "2026-01-15"
        )

    reserved_book = books.create_book(
        "Reserved At Limit", "Author", "Category", 2024, None, 1, 1
    )
    reservation = service.create_reservation(
        reserved_book["book_id"], student["student_id"]
    )
    with pytest.raises(ValueError, match="limit"):
        service.fulfill_reservation(reservation["reservation_id"])

    assert service.get_reservations("pending")[0]["status"] == "pending"
    assert (
        books.repository.get_book_by_id(reserved_book["book_id"])["available_copies"]
        == 1
    )


def test_reservation_can_wait_for_stock_but_cannot_fulfill_without_stock(library):
    db_path, _, book, student, service = library
    with get_connection(service.db_path) as connection:
        connection.execute(
            "UPDATE books SET available_copies = 0 WHERE book_id = ?",
            (book["book_id"],),
        )
    reservation = service.create_reservation(book["book_id"], student["student_id"])
    with pytest.raises(ValueError, match="No copies"):
        service.fulfill_reservation(reservation["reservation_id"])
    assert service.get_reservations("pending")[0]["status"] == "pending"
    assert BookService(db_path).repository.get_book_by_id(book["book_id"])["available_copies"] == 0


def test_fulfilment_rolls_back_copy_and_status_on_transaction_failure(library):
    db_path, _, book, student, service = library
    reservation = service.create_reservation(book["book_id"], student["student_id"])
    with get_connection(db_path) as connection:
        connection.execute(
            """
            CREATE TRIGGER reject_reserved_issue
            BEFORE INSERT ON transactions
            BEGIN SELECT RAISE(ABORT, 'simulated fulfilment failure'); END
            """
        )

    with pytest.raises(sqlite3.IntegrityError, match="simulated fulfilment failure"):
        service.fulfill_reservation(reservation["reservation_id"])

    with get_connection(db_path) as connection:
        current_book = connection.execute(
            "SELECT available_copies FROM books WHERE book_id = ?", (book["book_id"],)
        ).fetchone()
        current_reservation = connection.execute(
            "SELECT status FROM reservations WHERE reservation_id = ?",
            (reservation["reservation_id"],),
        ).fetchone()
        assert current_book["available_copies"] == 1
        assert current_reservation["status"] == "pending"
        assert connection.execute("SELECT COUNT(*) FROM transactions").fetchone()[0] == 0


def test_due_before_issue_is_rejected(library):
    _, _, book, student, service = library
    reservation = service.create_reservation(book["book_id"], student["student_id"])
    with pytest.raises(ValueError, match="Due date"):
        service.fulfill_reservation(reservation["reservation_id"], "2026-01-10", "2026-01-09")
