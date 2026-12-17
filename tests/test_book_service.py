import sqlite3

import pytest

from database.initialization import initialize_database
from database.connection import get_connection
from services.book_service import BookService
from services.library_indexes import LibraryIndexes
from services.student_service import StudentService
from services.transaction_service import TransactionService


@pytest.fixture
def services(tmp_path):
    db_path = initialize_database(tmp_path / "books.db")
    indexes = LibraryIndexes(db_path)
    return db_path, BookService(db_path, indexes)


def test_create_search_update_and_index_consistency(services):
    _, service = services
    book = service.create_book("Clean Code", "Robert Martin", "Programming", 2008, "ISBN-A", 4, 4)

    assert service.get_book(book["book_id"])["title"] == "Clean Code"
    assert "Clean Code" in service.ordered_titles()
    updated = service.update_book(book["book_id"], {"title": "Clean Architecture"})
    assert updated["title"] == "Clean Architecture"
    assert "Clean Architecture" in service.ordered_titles()
    assert "Clean Code" not in service.ordered_titles()


def test_title_index_preserves_duplicate_titles_and_updates_changed_title(services):
    _, service = services
    first = service.create_book("Shared Title", "Author One", "Fiction", 2020, None, 1, 1)
    second = service.create_book("Shared Title", "Author Two", "History", 2021, None, 1, 1)

    matches = service.search_all_by_title("shared title")
    assert {book["book_id"] for book in matches} == {
        first["book_id"], second["book_id"]
    }

    service.update_book(first["book_id"], {"title": "New Title"})
    assert [book["book_id"] for book in service.search_all_by_title("Shared Title")] == [
        second["book_id"]
    ]
    assert [book["book_id"] for book in service.search_all_by_title("New Title")] == [
        first["book_id"]
    ]


def test_invalid_copy_and_duplicate_isbn(services):
    _, service = services
    with pytest.raises(ValueError):
        service.create_book("Bad", "Author", "Category", 2026, None, 2, 3)
    service.create_book("One", "Author", "Category", 2020, "SAME", 2, 2)
    with pytest.raises(ValueError):
        service.create_book("Two", "Author", "Category", 2021, "SAME", 1, 1)


@pytest.mark.parametrize(
    ("year", "total", "available"),
    [
        (-1, 1, 1),
        (3000, 1, 1),
        (True, 1, 1),
        (2024, True, 1),
        (2024, 1, False),
    ],
)
def test_invalid_book_numeric_inputs_are_rejected(services, year, total, available):
    _, service = services
    with pytest.raises(ValueError):
        service.create_book("Invalid", "Author", "Category", year, None, total, available)


def test_update_rejects_unknown_fields(services):
    _, service = services
    book = service.create_book("Known Fields", "Author", "Category", 2024, None, 1, 1)
    with pytest.raises(ValueError, match="Unsupported book fields"):
        service.update_book(book["book_id"], {"not_a_book_field": "ignored"})


def test_delete_and_persistence(services):
    db_path, service = services
    book = service.create_book("Temporary", "Author", "Category", 2024, None, 1, 1)
    service.delete_book(book["book_id"])
    assert service.get_book(book["book_id"]) is None

    rebuilt = LibraryIndexes(db_path)
    assert rebuilt.books_by_id.search(book["book_id"]) is None


def test_delete_is_blocked_by_active_transaction(services):
    db_path, service = services
    book = service.create_book("Issued Book", "Author", "Category", 2024, None, 1, 0)

    with get_connection(db_path) as connection:
        student = connection.execute(
            "INSERT INTO students (name, email, department, semester, phone) VALUES (?, ?, ?, ?, ?)",
            ("Test Student", "test.student@example.com", "CS", 1, "111"),
        )
        connection.execute(
            """
            INSERT INTO transactions
            (book_id, student_id, issue_date, due_date, status)
            VALUES (?, ?, '2026-01-01', '2026-01-10', 'issued')
            """,
            (book["book_id"], student.lastrowid),
        )

    with pytest.raises(ValueError, match="active issued transactions"):
        service.delete_book(book["book_id"])


def test_copy_edits_cannot_conflict_with_active_loans(services):
    db_path, service = services
    book = service.create_book("Copy Count", "Author", "Category", 2024, None, 2, 2)
    student = StudentService(db_path).create_student(
        "Borrower", "borrower@example.com", "CS", 1, "123", 44
    )
    TransactionService(db_path).issue_book(
        book["book_id"], student["student_id"], "2026-01-01", "2026-01-15"
    )

    with pytest.raises(ValueError, match="number currently issued"):
        service.update_book(book["book_id"], {"total_copies": 0, "available_copies": 0})
    with pytest.raises(ValueError, match="minus currently issued"):
        service.update_book(book["book_id"], {"available_copies": 2})

    persisted = service.repository.get_book_by_id(book["book_id"])
    assert persisted["total_copies"] == 2
    assert persisted["available_copies"] == 1


def test_inventory_update_validation_rolls_back_without_partial_changes(services):
    db_path, service = services
    book = service.create_book("Atomic Inventory", "Author", "Category", 2024, None, 3, 3)
    student = StudentService(db_path).create_student(
        "Borrower", "atomic.borrower@example.com", "CS", 1, "123", 46
    )
    TransactionService(db_path).issue_book(
        book["book_id"], student["student_id"], "2026-01-01", "2026-01-15"
    )

    with pytest.raises(ValueError, match="number currently issued"):
        service.update_book(
            book["book_id"],
            {"title": "Must Not Persist", "total_copies": 0, "available_copies": 0},
        )

    persisted = service.repository.get_book_by_id(book["book_id"])
    assert persisted["title"] == "Atomic Inventory"
    assert persisted["total_copies"] == 3
    assert persisted["available_copies"] == 2


def test_inventory_update_database_failure_is_rolled_back(services):
    db_path, service = services
    book = service.create_book("Before Failure", "Author", "Category", 2024, None, 2, 2)

    with get_connection(db_path) as connection:
        connection.execute(
            """
            CREATE TRIGGER reject_book_update
            BEFORE UPDATE ON books
            WHEN NEW.title = 'Rejected update'
            BEGIN
                SELECT RAISE(ABORT, 'simulated update failure');
            END
            """
        )

    with pytest.raises(sqlite3.IntegrityError, match="simulated update failure"):
        service.update_book(book["book_id"], {"title": "Rejected update"})

    persisted = service.repository.get_book_by_id(book["book_id"])
    assert persisted["title"] == "Before Failure"
    assert persisted["total_copies"] == 2
    assert persisted["available_copies"] == 2


def test_cannot_delete_book_with_preserved_transaction_history(services):
    db_path, service = services
    book = service.create_book("History", "Author", "Category", 2024, None, 1, 1)
    student = StudentService(db_path).create_student(
        "Past Borrower", "past@example.com", "CS", 1, "123", 45
    )
    transactions = TransactionService(db_path)
    loan = transactions.issue_book(
        book["book_id"], student["student_id"], "2026-01-01", "2026-01-15"
    )
    transactions.return_book(loan["transaction_id"], "2026-01-10")

    with pytest.raises(ValueError, match="transaction history"):
        service.delete_book(book["book_id"])
    assert service.get_book(book["book_id"]) is not None
