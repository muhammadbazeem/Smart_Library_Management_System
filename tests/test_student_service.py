import pytest

from database.initialization import initialize_database
from database.connection import get_connection
from services.library_indexes import LibraryIndexes
from services.student_service import StudentService
from services.transaction_service import TransactionService
from services.book_service import BookService


@pytest.fixture
def services(tmp_path):
    db_path = initialize_database(tmp_path / "students.db")
    indexes = LibraryIndexes(db_path)
    return db_path, StudentService(db_path, indexes)


def test_create_update_search_and_index(services):
    _, service = services
    service.create_student(
        "Ali Raza", "ali@example.com", "Computer Science", 3, "03001234567", 501
    )
    assert service.get_student(501)["email"] == "ali@example.com"

    updated = service.update_student(501, {"name": "Ali Hassan", "semester": 4})
    assert updated["name"] == "Ali Hassan"
    assert len(service.search_students("Ali")) == 1
    service.delete_student(501)
    assert service.get_student(501) is None


def test_duplicate_email_and_invalid_data(services):
    _, service = services
    service.create_student("One", "same@example.com", "CS", 1, "111", 601)
    with pytest.raises(ValueError):
        service.create_student("Two", "same@example.com", "CS", 2, "222", 602)
    with pytest.raises(ValueError):
        service.create_student("Bad", "invalid-email", "CS", 1, "333", 603)
    with pytest.raises(ValueError):
        service.create_student("Bad", "name@.", "CS", 1, "333", 605)
    with pytest.raises(ValueError):
        service.create_student("Bad", "bad@example.com", "CS", 21, "333", 604)


def test_duplicate_student_id(services):
    _, service = services
    service.create_student("One", "one@example.com", "CS", 1, "111", 701)
    with pytest.raises(ValueError):
        service.create_student("Duplicate", "duplicate@example.com", "CS", 1, "222", 701)
    with pytest.raises(ValueError):
        service.create_student("Boolean ID", "bool@example.com", "CS", 1, "222", True)


def test_student_update_rejects_unknown_fields(services):
    _, service = services
    service.create_student("Known Fields", "known@example.com", "CS", 1, "111", 702)
    with pytest.raises(ValueError, match="Unsupported student fields"):
        service.update_student(702, {"not_a_student_field": "ignored"})


def test_delete_is_blocked_by_active_transaction(services):
    db_path, service = services
    student = service.create_student(
        "Issued Student", "issued.student@example.com", "CS", 2, "111", 801
    )

    with get_connection(db_path) as connection:
        book = connection.execute(
            """
            INSERT INTO books
            (title, author, category, publication_year, total_copies, available_copies)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            ("Issued Book", "Author", "Category", 2024, 1, 0),
        )
        connection.execute(
            """
            INSERT INTO transactions
            (book_id, student_id, issue_date, due_date, status)
            VALUES (?, ?, '2026-01-01', '2026-01-10', 'issued')
            """,
            (book.lastrowid, student["student_id"]),
        )

    with pytest.raises(ValueError, match="active transactions"):
        service.delete_student(student["student_id"])


def test_cannot_delete_student_with_preserved_transaction_history(services):
    db_path, service = services
    student = service.create_student(
        "Past Student", "past.student@example.com", "CS", 2, "111", 802
    )
    book = BookService(db_path).create_book(
        "Returned Book", "Author", "Category", 2024, None, 1, 1
    )
    transactions = TransactionService(db_path)
    loan = transactions.issue_book(
        book["book_id"], student["student_id"], "2026-01-01", "2026-01-15"
    )
    transactions.return_book(loan["transaction_id"], "2026-01-10")

    with pytest.raises(ValueError, match="transaction history"):
        service.delete_student(student["student_id"])
    assert service.get_student(student["student_id"]) is not None
