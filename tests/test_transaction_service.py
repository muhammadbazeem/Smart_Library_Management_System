import sqlite3
from datetime import date

import pytest

from config import MAX_ACTIVE_LOANS_PER_STUDENT
from database.connection import get_connection
from database.initialization import initialize_database
from services.book_service import BookService
from services.library_indexes import LibraryIndexes
from services.student_service import StudentService
from services.transaction_service import TransactionService, calculate_fine, parse_date


@pytest.fixture
def library(tmp_path):
    db_path = initialize_database(tmp_path / "transactions.db")
    indexes = LibraryIndexes(db_path)
    books = BookService(db_path, indexes)
    students = StudentService(db_path, indexes)
    book = books.create_book("Test Book", "Author", "Category", 2024, None, 2, 2)
    student = students.create_student(
        "Test Student", "student@example.com", "CS", 2, "123456", 101
    )
    transactions = TransactionService(db_path, indexes, daily_fine_rate=10)
    return db_path, indexes, book, student, transactions


def test_issue_decreases_availability_and_creates_transaction(library):
    _, indexes, book, student, service = library
    transaction = service.issue_book(
        book["book_id"], student["student_id"], date(2026, 1, 1), date(2026, 1, 10)
    )

    updated = indexes.books_by_id.search(book["book_id"])
    assert transaction["status"] == "issued"
    assert transaction["book_title"] == "Test Book"
    assert updated["available_copies"] == 1
    assert updated["borrow_count"] == 1


def test_student_cannot_exceed_active_loan_limit(library):
    db_path, indexes, book, student, service = library
    BookService(db_path, indexes).update_book(
        book["book_id"],
        {
            "total_copies": MAX_ACTIVE_LOANS_PER_STUDENT + 1,
            "available_copies": MAX_ACTIVE_LOANS_PER_STUDENT + 1,
        },
    )
    for _ in range(MAX_ACTIVE_LOANS_PER_STUDENT):
        service.issue_book(
            book["book_id"], student["student_id"], "2026-01-01", "2026-01-10"
        )

    with pytest.raises(ValueError, match="limit"):
        service.issue_book(
            book["book_id"], student["student_id"], "2026-01-01", "2026-01-10"
        )

    persisted_book = service.book_repository.get_book_by_id(book["book_id"])
    assert persisted_book["available_copies"] == 1
    assert persisted_book["borrow_count"] == MAX_ACTIVE_LOANS_PER_STUDENT
    assert (
        service.get_active_loan_count(student["student_id"])
        == MAX_ACTIVE_LOANS_PER_STUDENT
    )


def test_issue_rejects_missing_entities_unavailable_and_invalid_dates(library):
    _, _, book, student, service = library
    with pytest.raises(LookupError, match="Book"):
        service.issue_book(9999, student["student_id"], "2026-01-01", "2026-01-10")
    with pytest.raises(LookupError, match="Student"):
        service.issue_book(book["book_id"], 9999, "2026-01-01", "2026-01-10")
    with pytest.raises(ValueError, match="Due date"):
        service.issue_book(
            book["book_id"], student["student_id"], "2026-01-10", "2026-01-01"
        )
    with pytest.raises(ValueError, match="ISO YYYY-MM-DD"):
        service.issue_book(
            book["book_id"], student["student_id"], "invalid", "2026-01-10"
        )

    service.issue_book(book["book_id"], student["student_id"], "2026-01-01", "2026-01-10")
    service.issue_book(book["book_id"], student["student_id"], "2026-01-01", "2026-01-10")
    with pytest.raises(ValueError, match="No copies"):
        service.issue_book(book["book_id"], student["student_id"], "2026-01-01", "2026-01-10")


def test_issue_rolls_back_copy_update_when_transaction_insert_fails(library):
    db_path, _, book, student, service = library
    with get_connection(db_path) as connection:
        connection.execute(
            """
            CREATE TRIGGER reject_test_issue
            BEFORE INSERT ON transactions
            BEGIN SELECT RAISE(ABORT, 'simulated insert failure'); END
            """
        )

    with pytest.raises(sqlite3.IntegrityError, match="simulated insert failure"):
        service.issue_book(
            book["book_id"], student["student_id"], "2026-01-01", "2026-01-10"
        )

    persisted_book = service.book_repository.get_book_by_id(book["book_id"])
    assert persisted_book["available_copies"] == 2
    assert persisted_book["borrow_count"] == 0
    with get_connection(db_path) as connection:
        assert connection.execute("SELECT COUNT(*) FROM transactions").fetchone()[0] == 0


@pytest.mark.parametrize(
    ("due", "returned", "expected_days", "expected_fine"),
    [
        (date(2026, 1, 10), date(2026, 1, 10), 0, 0),
        (date(2026, 1, 10), date(2026, 1, 8), 0, 0),
        (date(2026, 1, 10), date(2026, 1, 11), 1, 10),
        (date(2026, 1, 10), date(2026, 1, 15), 5, 50),
    ],
)
def test_fine_calculation(due, returned, expected_days, expected_fine):
    assert calculate_fine(due, returned) == (expected_days, expected_fine)
    assert calculate_fine(due, returned, daily_fine_rate=2.5)[1] == expected_days * 2.5


def test_invalid_dates_and_fine_rates_are_rejected():
    with pytest.raises(ValueError, match="ISO YYYY-MM-DD"):
        parse_date("not-a-date")
    with pytest.raises(ValueError, match="finite non-negative"):
        calculate_fine("2026-01-10", "2026-01-11", daily_fine_rate=-1)


def test_return_updates_once_and_rejects_duplicates(library):
    _, indexes, book, student, service = library
    transaction = service.issue_book(
        book["book_id"], student["student_id"], "2026-01-01", "2026-01-10"
    )
    returned = service.return_book(transaction["transaction_id"], "2026-01-13")

    assert returned["status"] == "returned"
    assert returned["return_date"] == "2026-01-13"
    assert returned["overdue_days"] == 3
    assert returned["fine_amount"] == 30
    assert indexes.books_by_id.search(book["book_id"])["available_copies"] == 2
    with pytest.raises(ValueError, match="already been returned"):
        service.return_book(transaction["transaction_id"], "2026-01-14")
    with pytest.raises(LookupError, match="Transaction"):
        service.return_book(9999, "2026-01-14")


def test_return_date_cannot_precede_issue_date(library):
    _, _, book, student, service = library
    transaction = service.issue_book(
        book["book_id"], student["student_id"], "2026-01-10", "2026-01-20"
    )
    with pytest.raises(ValueError, match="earlier than issue date"):
        service.return_book(transaction["transaction_id"], "2026-01-09")

    assert service.repository.get_transaction_by_id(
        transaction["transaction_id"]
    )["status"] == "issued"


def test_return_rolls_back_if_transaction_update_fails(library):
    db_path, _, book, student, service = library
    transaction = service.issue_book(
        book["book_id"], student["student_id"], "2026-01-01", "2026-01-10"
    )
    with get_connection(db_path) as connection:
        connection.execute(
            """
            CREATE TRIGGER reject_test_return
            BEFORE UPDATE OF status ON transactions
            BEGIN SELECT RAISE(ABORT, 'simulated return failure'); END
            """
        )

    with pytest.raises(sqlite3.IntegrityError, match="simulated return failure"):
        service.return_book(transaction["transaction_id"], "2026-01-11")

    current = service.book_repository.get_book_by_id(book["book_id"])
    assert current["available_copies"] == 1
    assert service.repository.get_transaction_by_id(transaction["transaction_id"])["status"] == "issued"


def test_return_never_exceeds_total_copies(library):
    db_path, _, book, student, service = library
    transaction = service.issue_book(
        book["book_id"], student["student_id"], "2026-01-01", "2026-01-10"
    )
    with get_connection(db_path) as connection:
        connection.execute(
            "UPDATE books SET available_copies = total_copies WHERE book_id = ?",
            (book["book_id"],),
        )

    with pytest.raises(ValueError, match="exceed total copies"):
        service.return_book(transaction["transaction_id"], "2026-01-10")
    assert service.repository.get_transaction_by_id(transaction["transaction_id"])["status"] == "issued"


def test_overdue_uses_dynamic_cutoff_and_excludes_returned_and_due_today(library):
    _, _, _, student, service = library
    three_copy_book = BookService(service.db_path, service.indexes).create_book(
        "Three Copy Book", "Author", "Category", 2024, None, 3, 3
    )
    overdue = service.issue_book(
        three_copy_book["book_id"], student["student_id"], "2026-01-01", "2026-01-09"
    )
    due_today = service.issue_book(
        three_copy_book["book_id"], student["student_id"], "2026-01-01", "2026-01-10"
    )
    returned = service.issue_book(
        three_copy_book["book_id"], student["student_id"], "2026-01-01", "2026-01-08"
    )
    service.return_book(returned["transaction_id"], "2026-01-08")

    rows = service.get_overdue_transactions(date(2026, 1, 10))
    assert [row["transaction_id"] for row in rows] == [overdue["transaction_id"]]
    assert rows[0]["overdue_days"] == 1
    assert rows[0]["estimated_fine"] == 10
    assert due_today["transaction_id"] not in [row["transaction_id"] for row in rows]
