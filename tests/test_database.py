import sqlite3

import pytest

from database.connection import get_connection
from database.initialization import initialize_database


def test_database_initializes_tables_without_seeding_an_admin(tmp_path):
    db_path = initialize_database(tmp_path / "test.db")

    assert db_path.exists()
    with get_connection(db_path) as connection:
        tables = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        assert {
            "admins",
            "books",
            "students",
            "transactions",
            "reservations",
        }.issubset(tables)

        assert connection.execute("SELECT COUNT(*) FROM admins").fetchone()[0] == 0


def test_initialization_is_idempotent(tmp_path):
    db_path = tmp_path / "test.db"
    initialize_database(db_path)
    initialize_database(db_path)

    with get_connection(db_path) as connection:
        count = connection.execute("SELECT COUNT(*) FROM admins").fetchone()[0]
        assert count == 0


def test_reinitialization_preserves_records_and_creates_phase_four_indexes(tmp_path):
    db_path = tmp_path / "existing.db"
    initialize_database(db_path)
    with get_connection(db_path) as connection:
        connection.execute(
            """
            INSERT INTO books
            (title, author, category, publication_year, total_copies, available_copies)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            ("Persistent", "Author", "Category", 2024, 1, 1),
        )
        student = connection.execute(
            """
            INSERT INTO students (name, email, department, semester, phone)
            VALUES (?, ?, ?, ?, ?)
            """,
            ("Persistent Student", "persistent@example.com", "CS", 2, "123"),
        )
        book = connection.execute(
            "SELECT book_id FROM books WHERE title = 'Persistent'"
        ).fetchone()
        connection.execute(
            """
            INSERT INTO transactions
            (book_id, student_id, issue_date, due_date, status)
            VALUES (?, ?, '2026-01-01', '2026-01-10', 'issued')
            """,
            (book["book_id"], student.lastrowid),
        )
        connection.execute(
            """
            INSERT INTO reservations (book_id, student_id, reservation_date, status)
            VALUES (?, ?, '2026-01-01', 'pending')
            """,
            (book["book_id"], student.lastrowid),
        )
        connection.execute(
            "INSERT INTO admins (username, password_hash) VALUES (?, ?)",
            ("preserved-admin", "preserved-hash"),
        )

    initialize_database(db_path)
    with get_connection(db_path) as connection:
        assert connection.execute(
            "SELECT title FROM books WHERE book_id = 1"
        ).fetchone()["title"] == "Persistent"
        assert connection.execute("SELECT COUNT(*) FROM students").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM transactions").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM reservations").fetchone()[0] == 1
        assert connection.execute(
            "SELECT username FROM admins WHERE username = 'preserved-admin'"
        ).fetchone()["username"] == "preserved-admin"
        indexes = {
            row["name"] for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'index'"
            )
        }
        assert "idx_transactions_due_date" in indexes
        assert "idx_reservations_book" in indexes


def test_foreign_keys_and_book_copy_constraints(tmp_path):
    db_path = initialize_database(tmp_path / "test.db")

    with get_connection(db_path) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO transactions
                (book_id, student_id, issue_date, due_date, status)
                VALUES (?, ?, ?, ?, ?)
                """,
                (999, 999, "2026-01-01", "2026-01-10", "issued"),
            )

        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO books
                (title, author, category, publication_year, total_copies, available_copies)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                ("Invalid", "Author", "Test", 2026, 2, 3),
            )

