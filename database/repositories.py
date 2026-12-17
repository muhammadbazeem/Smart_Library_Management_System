import sqlite3
from pathlib import Path

from config import DATABASE_PATH, MAX_ACTIVE_LOANS_PER_STUDENT
from database.connection import get_connection


def _rows(connection: sqlite3.Connection, sql: str, params: tuple = ()) -> list[dict]:
    return [dict(row) for row in connection.execute(sql, params).fetchall()]


def _active_loan_count(connection: sqlite3.Connection, student_id: int) -> int:
    return int(
        connection.execute(
            "SELECT COUNT(*) FROM transactions WHERE student_id = ? AND status = 'issued'",
            (student_id,),
        ).fetchone()[0]
    )


class LibraryIndexRepository:
    def __init__(self, db_path: str | Path = DATABASE_PATH) -> None:
        self.db_path = Path(db_path)

    def get_index_version(self) -> int:
        with get_connection(self.db_path) as connection:
            row = connection.execute(
                "SELECT index_version FROM library_index_metadata WHERE metadata_id = 1"
            ).fetchone()
            return int(row["index_version"])

    def load_snapshot(self) -> tuple[int, list[dict], list[dict]]:
        with get_connection(self.db_path) as connection:
            connection.execute("BEGIN")
            version = int(connection.execute(
                "SELECT index_version FROM library_index_metadata WHERE metadata_id = 1"
            ).fetchone()["index_version"])
            books = _rows(connection, "SELECT * FROM books ORDER BY title")
            students = _rows(connection, "SELECT * FROM students ORDER BY name")
            return version, books, students


class BookRepository:
    def __init__(self, db_path: str | Path = DATABASE_PATH) -> None:
        self.db_path = Path(db_path)

    def create_book(
        self,
        title: str,
        author: str,
        category: str,
        publication_year: int,
        isbn: str | None,
        total_copies: int,
        available_copies: int,
    ) -> dict:
        with get_connection(self.db_path) as connection:
            cursor = connection.execute(
                """
                INSERT INTO books
                (title, author, category, publication_year, isbn, total_copies,
                 available_copies, borrow_count)
                VALUES (?, ?, ?, ?, ?, ?, ?, 0)
                """,
                (
                    title.strip(),
                    author.strip(),
                    category.strip(),
                    publication_year,
                    isbn.strip() if isbn else None,
                    total_copies,
                    available_copies,
                ),
            )
            return dict(connection.execute(
                "SELECT * FROM books WHERE book_id = ?", (cursor.lastrowid,)
            ).fetchone())

    def get_book_by_id(self, book_id: int) -> dict | None:
        with get_connection(self.db_path) as connection:
            row = connection.execute(
                "SELECT * FROM books WHERE book_id = ?", (book_id,)
            ).fetchone()
            return dict(row) if row else None

    def get_all_books(self) -> list[dict]:
        with get_connection(self.db_path) as connection:
            return _rows(connection, "SELECT * FROM books ORDER BY title")

    def get_books_in_insertion_order(self) -> list[dict]:
        with get_connection(self.db_path) as connection:
            return _rows(connection, "SELECT * FROM books ORDER BY book_id")

    def update_book(self, book_id: int, changes: dict) -> dict:
        allowed = {
            "title",
            "author",
            "category",
            "publication_year",
            "isbn",
            "total_copies",
            "available_copies",
            "borrow_count",
        }
        invalid = set(changes) - allowed
        if invalid:
            raise ValueError(f"Unsupported book fields: {', '.join(sorted(invalid))}")

        with get_connection(self.db_path, begin_immediate=True) as connection:
            current = connection.execute(
                "SELECT * FROM books WHERE book_id = ?", (book_id,)
            ).fetchone()
            if current is None:
                raise LookupError("Book was not found.")

            active_copies = int(connection.execute(
                """
                SELECT COUNT(*) FROM transactions
                WHERE book_id = ? AND status = 'issued'
                """,
                (book_id,),
            ).fetchone()[0])
            total_copies = changes.get("total_copies", current["total_copies"])
            available_copies = changes.get(
                "available_copies", current["available_copies"]
            )
            if total_copies < active_copies:
                raise ValueError(
                    "Total copies cannot be lower than the number currently issued."
                )
            if available_copies < 0:
                raise ValueError("Available copies cannot be negative.")
            if available_copies > total_copies - active_copies:
                raise ValueError(
                    "Available copies cannot exceed total copies minus currently issued copies."
                )

            if not changes:
                return dict(current)

            assignments = ", ".join(f"{field} = ?" for field in changes)
            params = tuple(changes[field] for field in changes) + (book_id,)
            connection.execute(
                f"UPDATE books SET {assignments} WHERE book_id = ?", params
            )
            row = connection.execute(
                "SELECT * FROM books WHERE book_id = ?", (book_id,)
            ).fetchone()
            return dict(row)

    def delete_book(self, book_id: int) -> bool:
        with get_connection(self.db_path) as connection:
            cursor = connection.execute(
                "DELETE FROM books WHERE book_id = ?", (book_id,)
            )
            return cursor.rowcount == 1

    def search_books(self, term: str = "", field: str | None = None) -> list[dict]:
        term = term.strip()
        if field:
            allowed_fields = {"book_id", "title", "author", "category", "isbn"}
            if field not in allowed_fields:
                raise ValueError("Unsupported book search field.")
            sql = f"SELECT * FROM books WHERE CAST({field} AS TEXT) LIKE ? ORDER BY title"
            with get_connection(self.db_path) as connection:
                return _rows(connection, sql, (f"%{term}%",))

        pattern = f"%{term}%"
        with get_connection(self.db_path) as connection:
            return _rows(
                connection,
                """
                SELECT * FROM books
                WHERE CAST(book_id AS TEXT) LIKE ?
                   OR title LIKE ? OR author LIKE ? OR category LIKE ?
                   OR COALESCE(isbn, '') LIKE ?
                ORDER BY title
                """,
                (pattern, pattern, pattern, pattern, pattern),
            )

    def get_book_count(self) -> int:
        with get_connection(self.db_path) as connection:
            return int(connection.execute("SELECT COUNT(*) FROM books").fetchone()[0])

    def get_available_book_count(self) -> int:
        with get_connection(self.db_path) as connection:
            return int(connection.execute(
                "SELECT COALESCE(SUM(available_copies), 0) FROM books"
            ).fetchone()[0])

    def has_active_transaction(self, book_id: int) -> bool:
        with get_connection(self.db_path) as connection:
            row = connection.execute(
                "SELECT 1 FROM transactions WHERE book_id = ? AND status = 'issued'",
                (book_id,),
            ).fetchone()
            return row is not None

    def get_active_transaction_count(self, book_id: int) -> int:
        with get_connection(self.db_path) as connection:
            count = connection.execute(
                "SELECT COUNT(*) FROM transactions WHERE book_id = ? AND status = 'issued'",
                (book_id,),
            ).fetchone()[0]
            return int(count)

    def has_transaction_history(self, book_id: int) -> bool:
        with get_connection(self.db_path) as connection:
            row = connection.execute(
                "SELECT 1 FROM transactions WHERE book_id = ?",
                (book_id,),
            ).fetchone()
            return row is not None

    def has_reservation(self, book_id: int) -> bool:
        with get_connection(self.db_path) as connection:
            row = connection.execute(
                "SELECT 1 FROM reservations WHERE book_id = ?",
                (book_id,),
            ).fetchone()
            return row is not None


class StudentRepository:
    def __init__(self, db_path: str | Path = DATABASE_PATH) -> None:
        self.db_path = Path(db_path)

    def create_student(
        self,
        name: str,
        email: str,
        department: str,
        semester: int,
        phone: str,
        student_id: int | None = None,
    ) -> dict:
        with get_connection(self.db_path) as connection:
            if student_id is None:
                cursor = connection.execute(
                    """
                    INSERT INTO students (name, email, department, semester, phone)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (name.strip(), email.strip().lower(), department.strip(), semester, phone.strip()),
                )
                student_id = int(cursor.lastrowid)
            else:
                connection.execute(
                    """
                    INSERT INTO students
                    (student_id, name, email, department, semester, phone)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (student_id, name.strip(), email.strip().lower(), department.strip(), semester, phone.strip()),
                )
            row = connection.execute(
                "SELECT * FROM students WHERE student_id = ?", (student_id,)
            ).fetchone()
            return dict(row)

    def get_student_by_id(self, student_id: int) -> dict | None:
        with get_connection(self.db_path) as connection:
            row = connection.execute(
                "SELECT * FROM students WHERE student_id = ?", (student_id,)
            ).fetchone()
            return dict(row) if row else None

    def get_all_students(self) -> list[dict]:
        with get_connection(self.db_path) as connection:
            return _rows(connection, "SELECT * FROM students ORDER BY name")

    def update_student(self, student_id: int, changes: dict) -> dict:
        allowed = {"name", "email", "department", "semester", "phone"}
        invalid = set(changes) - allowed
        if invalid:
            raise ValueError(f"Unsupported student fields: {', '.join(sorted(invalid))}")
        normalized_changes = dict(changes)
        if "email" in normalized_changes:
            normalized_changes["email"] = normalized_changes["email"].strip().lower()

        assignments = ", ".join(f"{field} = ?" for field in normalized_changes)
        params = tuple(normalized_changes[field] for field in normalized_changes) + (student_id,)
        with get_connection(self.db_path) as connection:
            cursor = connection.execute(
                f"UPDATE students SET {assignments} WHERE student_id = ?",
                params,
            )
            if cursor.rowcount == 0:
                raise LookupError("Student was not found.")
            row = connection.execute(
                "SELECT * FROM students WHERE student_id = ?", (student_id,)
            ).fetchone()
            return dict(row)

    def delete_student(self, student_id: int) -> bool:
        with get_connection(self.db_path) as connection:
            cursor = connection.execute(
                "DELETE FROM students WHERE student_id = ?", (student_id,)
            )
            return cursor.rowcount == 1

    def search_students(self, term: str = "", department: str | None = None) -> list[dict]:
        pattern = f"%{term.strip()}%"
        sql = """
            SELECT * FROM students
            WHERE (CAST(student_id AS TEXT) LIKE ? OR name LIKE ? OR email LIKE ?)
        """
        params: list = [pattern, pattern, pattern]
        if department:
            sql += " AND department = ?"
            params.append(department)
        sql += " ORDER BY name"
        with get_connection(self.db_path) as connection:
            return _rows(connection, sql, tuple(params))

    def get_student_count(self) -> int:
        with get_connection(self.db_path) as connection:
            return int(connection.execute("SELECT COUNT(*) FROM students").fetchone()[0])

    def has_active_transaction(self, student_id: int) -> bool:
        with get_connection(self.db_path) as connection:
            row = connection.execute(
                "SELECT 1 FROM transactions WHERE student_id = ? AND status = 'issued'",
                (student_id,),
            ).fetchone()
            return row is not None

    def has_transaction_history(self, student_id: int) -> bool:
        with get_connection(self.db_path) as connection:
            row = connection.execute(
                "SELECT 1 FROM transactions WHERE student_id = ?",
                (student_id,),
            ).fetchone()
            return row is not None

    def has_reservation(self, student_id: int) -> bool:
        with get_connection(self.db_path) as connection:
            row = connection.execute(
                "SELECT 1 FROM reservations WHERE student_id = ?",
                (student_id,),
            ).fetchone()
            return row is not None


class TransactionRepository:
    def __init__(self, db_path: str | Path = DATABASE_PATH) -> None:
        self.db_path = Path(db_path)

    @staticmethod
    def _transaction_row(connection: sqlite3.Connection, transaction_id: int) -> dict:
        row = connection.execute(
            """
            SELECT t.*, b.title AS book_title, b.author AS book_author,
                   s.name AS student_name, s.email AS student_email
            FROM transactions t
            JOIN books b ON b.book_id = t.book_id
            JOIN students s ON s.student_id = t.student_id
            WHERE t.transaction_id = ?
            """,
            (transaction_id,),
        ).fetchone()
        if row is None:
            raise LookupError("Transaction was not found.")
        return dict(row)

    def issue_book(
        self,
        book_id: int,
        student_id: int,
        issue_date: str,
        due_date: str,
    ) -> tuple[dict, dict]:
        with get_connection(self.db_path, begin_immediate=True) as connection:
            if connection.execute(
                "SELECT 1 FROM students WHERE student_id = ?", (student_id,)
            ).fetchone() is None:
                raise LookupError("Student was not found.")

            book = connection.execute(
                "SELECT available_copies FROM books WHERE book_id = ?", (book_id,)
            ).fetchone()
            if book is None:
                raise LookupError("Book was not found.")
            if book["available_copies"] < 1:
                raise ValueError("No copies of this book are currently available.")
            if (
                _active_loan_count(connection, student_id)
                >= MAX_ACTIVE_LOANS_PER_STUDENT
            ):
                raise ValueError(
                    f"Student has reached the limit of "
                    f"{MAX_ACTIVE_LOANS_PER_STUDENT} active loans."
                )

            updated = connection.execute(
                """
                UPDATE books
                SET available_copies = available_copies - 1,
                    borrow_count = borrow_count + 1
                WHERE book_id = ? AND available_copies > 0
                """,
                (book_id,),
            )
            if updated.rowcount != 1:
                raise ValueError("No copies of this book are currently available.")

            cursor = connection.execute(
                """
                INSERT INTO transactions
                (book_id, student_id, issue_date, due_date, status)
                VALUES (?, ?, ?, ?, 'issued')
                """,
                (book_id, student_id, issue_date, due_date),
            )
            transaction = self._transaction_row(connection, int(cursor.lastrowid))
            book_row = connection.execute(
                "SELECT * FROM books WHERE book_id = ?", (book_id,)
            ).fetchone()
            return transaction, dict(book_row)

    def get_active_loan_count(self, student_id: int) -> int:
        with get_connection(self.db_path) as connection:
            return _active_loan_count(connection, student_id)

    def return_book(
        self,
        transaction_id: int,
        return_date: str,
        fine_amount: float,
    ) -> tuple[dict, dict]:
        with get_connection(self.db_path, begin_immediate=True) as connection:
            transaction = connection.execute(
                "SELECT * FROM transactions WHERE transaction_id = ?",
                (transaction_id,),
            ).fetchone()
            if transaction is None:
                raise LookupError("Transaction was not found.")
            if transaction["status"] != "issued":
                raise ValueError("This transaction has already been returned.")

            updated_book = connection.execute(
                """
                UPDATE books
                SET available_copies = available_copies + 1
                WHERE book_id = ? AND available_copies < total_copies
                """,
                (transaction["book_id"],),
            )
            if updated_book.rowcount != 1:
                raise ValueError("Returning this transaction would exceed total copies.")

            updated_transaction = connection.execute(
                """
                UPDATE transactions
                SET return_date = ?, fine_amount = ?, status = 'returned'
                WHERE transaction_id = ? AND status = 'issued'
                """,
                (return_date, fine_amount, transaction_id),
            )
            if updated_transaction.rowcount != 1:
                raise ValueError("This transaction has already been returned.")
            returned = self._transaction_row(connection, transaction_id)
            book_row = connection.execute(
                "SELECT * FROM books WHERE book_id = ?", (transaction["book_id"],)
            ).fetchone()
            return returned, dict(book_row)

    def get_active_transactions(self) -> list[dict]:
        with get_connection(self.db_path) as connection:
            return _rows(
                connection,
                """
                SELECT t.*, b.title AS book_title, s.name AS student_name
                FROM transactions t
                JOIN books b ON b.book_id = t.book_id
                JOIN students s ON s.student_id = t.student_id
                WHERE t.status = 'issued'
                ORDER BY t.due_date, t.transaction_id
                """,
            )

    def get_overdue_transactions(self, today: str) -> list[dict]:
        with get_connection(self.db_path) as connection:
            return _rows(
                connection,
                """
                SELECT t.*, b.title AS book_title, s.name AS student_name
                FROM transactions t
                JOIN books b ON b.book_id = t.book_id
                JOIN students s ON s.student_id = t.student_id
                WHERE t.status = 'issued' AND t.due_date < ?
                ORDER BY t.due_date, t.transaction_id
                """,
                (today,),
            )

    def get_transaction_by_id(self, transaction_id: int) -> dict | None:
        with get_connection(self.db_path) as connection:
            row = connection.execute(
                """
                SELECT t.*, b.title AS book_title, s.name AS student_name
                FROM transactions t
                JOIN books b ON b.book_id = t.book_id
                JOIN students s ON s.student_id = t.student_id
                WHERE t.transaction_id = ?
                """,
                (transaction_id,),
            ).fetchone()
            return dict(row) if row else None


class ReservationRepository:
    VALID_STATUSES: tuple[str, ...] = ("pending", "fulfilled", "cancelled")

    def __init__(self, db_path: str | Path = DATABASE_PATH) -> None:
        self.db_path = Path(db_path)

    def create_reservation(
        self,
        book_id: int,
        student_id: int,
        reservation_date: str,
    ) -> dict:
        with get_connection(self.db_path, begin_immediate=True) as connection:
            if connection.execute(
                "SELECT 1 FROM books WHERE book_id = ?", (book_id,)
            ).fetchone() is None:
                raise LookupError("Book was not found.")
            if connection.execute(
                "SELECT 1 FROM students WHERE student_id = ?", (student_id,)
            ).fetchone() is None:
                raise LookupError("Student was not found.")
            duplicate = connection.execute(
                """
                SELECT 1 FROM reservations
                WHERE book_id = ? AND student_id = ? AND status = 'pending'
                """,
                (book_id, student_id),
            ).fetchone()
            if duplicate is not None:
                raise ValueError("This student already has a pending reservation for the book.")

            cursor = connection.execute(
                """
                INSERT INTO reservations (book_id, student_id, reservation_date, status)
                VALUES (?, ?, ?, 'pending')
                """,
                (book_id, student_id, reservation_date),
            )
            return self._reservation_row(connection, int(cursor.lastrowid))

    @staticmethod
    def _reservation_row(
        connection: sqlite3.Connection,
        reservation_id: int,
    ) -> dict:
        row = connection.execute(
            """
            SELECT r.*, b.title AS book_title, s.name AS student_name
            FROM reservations r
            JOIN books b ON b.book_id = r.book_id
            JOIN students s ON s.student_id = r.student_id
            WHERE r.reservation_id = ?
            """,
            (reservation_id,),
        ).fetchone()
        if row is None:
            raise LookupError("Reservation was not found.")
        return dict(row)

    def get_reservations(
        self,
        status: str | None = None,
        search: str = "",
    ) -> list[dict]:
        if status is not None and status not in self.VALID_STATUSES:
            raise ValueError("Invalid reservation status.")
        sql = """
            SELECT r.*, b.title AS book_title, s.name AS student_name
            FROM reservations r
            JOIN books b ON b.book_id = r.book_id
            JOIN students s ON s.student_id = r.student_id
            WHERE 1 = 1
        """
        params: list = []
        if status is not None:
            sql += " AND r.status = ?"
            params.append(status)
        if search.strip():
            pattern = f"%{search.strip()}%"
            sql += """
                AND (
                    CAST(r.reservation_id AS TEXT) LIKE ?
                    OR b.title LIKE ? OR s.name LIKE ?
                    OR CAST(r.book_id AS TEXT) LIKE ?
                    OR CAST(r.student_id AS TEXT) LIKE ?
                )
            """
            params.extend([pattern] * 5)
        sql += " ORDER BY r.reservation_date DESC, r.reservation_id DESC"
        with get_connection(self.db_path) as connection:
            return _rows(connection, sql, tuple(params))

    def cancel_reservation(self, reservation_id: int) -> dict:
        with get_connection(self.db_path, begin_immediate=True) as connection:
            row = connection.execute(
                "SELECT status FROM reservations WHERE reservation_id = ?",
                (reservation_id,),
            ).fetchone()
            if row is None:
                raise LookupError("Reservation was not found.")
            if row["status"] != "pending":
                raise ValueError("Only pending reservations can be cancelled.")
            connection.execute(
                """
                UPDATE reservations SET status = 'cancelled'
                WHERE reservation_id = ? AND status = 'pending'
                """,
                (reservation_id,),
            )
            return self._reservation_row(connection, reservation_id)

    def fulfill_reservation(
        self,
        reservation_id: int,
        issue_date: str,
        due_date: str,
    ) -> tuple[dict, dict, dict]:
        with get_connection(self.db_path, begin_immediate=True) as connection:
            reservation = connection.execute(
                "SELECT * FROM reservations WHERE reservation_id = ?",
                (reservation_id,),
            ).fetchone()
            if reservation is None:
                raise LookupError("Reservation was not found.")
            if reservation["status"] != "pending":
                raise ValueError("Only pending reservations can be fulfilled.")

            book = connection.execute(
                "SELECT available_copies FROM books WHERE book_id = ?",
                (reservation["book_id"],),
            ).fetchone()
            if book is None:
                raise LookupError("Book was not found.")
            if connection.execute(
                "SELECT 1 FROM students WHERE student_id = ?",
                (reservation["student_id"],),
            ).fetchone() is None:
                raise LookupError("Student was not found.")
            if book["available_copies"] < 1:
                raise ValueError("No copies are currently available to fulfil this reservation.")
            if (
                _active_loan_count(connection, reservation["student_id"])
                >= MAX_ACTIVE_LOANS_PER_STUDENT
            ):
                raise ValueError(
                    f"Student has reached the limit of "
                    f"{MAX_ACTIVE_LOANS_PER_STUDENT} active loans."
                )

            updated_book = connection.execute(
                """
                UPDATE books
                SET available_copies = available_copies - 1,
                    borrow_count = borrow_count + 1
                WHERE book_id = ? AND available_copies > 0
                """,
                (reservation["book_id"],),
            )
            if updated_book.rowcount != 1:
                raise ValueError("No copies are currently available to fulfil this reservation.")
            cursor = connection.execute(
                """
                INSERT INTO transactions
                (book_id, student_id, issue_date, due_date, status)
                VALUES (?, ?, ?, ?, 'issued')
                """,
                (
                    reservation["book_id"],
                    reservation["student_id"],
                    issue_date,
                    due_date,
                ),
            )
            changed = connection.execute(
                """
                UPDATE reservations SET status = 'fulfilled'
                WHERE reservation_id = ? AND status = 'pending'
                """,
                (reservation_id,),
            )
            if changed.rowcount != 1:
                raise ValueError("Reservation is no longer pending.")

            transaction = TransactionRepository._transaction_row(
                connection, int(cursor.lastrowid)
            )
            current_book = connection.execute(
                "SELECT * FROM books WHERE book_id = ?", (reservation["book_id"],)
            ).fetchone()
            fulfilled_reservation = self._reservation_row(connection, reservation_id)
            return fulfilled_reservation, transaction, dict(current_book)


class AnalyticsRepository:
    """Read-only reporting queries built on the existing SQLite schema."""

    def __init__(self, db_path: str | Path = DATABASE_PATH) -> None:
        self.db_path = Path(db_path)

    def get_dashboard_summary(self, today: str) -> dict:
        with get_connection(self.db_path) as connection:
            row = connection.execute(
                """
                SELECT
                    (SELECT COUNT(*) FROM books) AS total_unique_books,
                    (SELECT COALESCE(SUM(total_copies), 0) FROM books) AS total_copies,
                    (SELECT COALESCE(SUM(available_copies), 0) FROM books) AS available_copies,
                    (SELECT COUNT(*) FROM students) AS registered_students,
                    (SELECT COUNT(*) FROM transactions WHERE status = 'issued')
                        AS currently_issued,
                    (SELECT COUNT(*) FROM transactions
                     WHERE status = 'issued' AND due_date < ?) AS overdue_transactions,
                    (SELECT COUNT(*) FROM reservations WHERE status = 'pending')
                        AS pending_reservations,
                    (SELECT COALESCE(SUM(borrow_count), 0) FROM books)
                        AS lifetime_checkouts
                """,
                (today,),
            ).fetchone()
            return dict(row)

    def get_books_by_category(self) -> list[dict]:
        with get_connection(self.db_path) as connection:
            return _rows(
                connection,
                """
                SELECT category, COUNT(*) AS unique_books,
                       COALESCE(SUM(total_copies), 0) AS total_copies,
                       COALESCE(SUM(available_copies), 0) AS available_copies
                FROM books
                GROUP BY category
                ORDER BY category
                """,
            )

    def get_monthly_issue_activity(self, first_month: str, last_month: str) -> list[dict]:
        with get_connection(self.db_path) as connection:
            return _rows(
                connection,
                """
                SELECT strftime('%Y-%m', issue_date) AS month, COUNT(*) AS checkouts
                FROM transactions
                WHERE strftime('%Y-%m', issue_date) BETWEEN ? AND ?
                GROUP BY strftime('%Y-%m', issue_date)
                ORDER BY month
                """,
                (first_month, last_month),
            )

    def get_recent_books(self, limit: int = 5) -> list[dict]:
        with get_connection(self.db_path) as connection:
            return _rows(
                connection,
                "SELECT * FROM books ORDER BY created_at DESC, book_id DESC LIMIT ?",
                (limit,),
            )

    def get_recent_transactions(self, limit: int = 10) -> list[dict]:
        with get_connection(self.db_path) as connection:
            return _rows(
                connection,
                """
                SELECT t.*, b.title AS book_title, s.name AS student_name
                FROM transactions t
                JOIN books b ON b.book_id = t.book_id
                JOIN students s ON s.student_id = t.student_id
                ORDER BY t.transaction_id DESC
                LIMIT ?
                """,
                (limit,),
            )

    def get_transactions_report(
        self,
        start_date: str | None = None,
        end_date: str | None = None,
        category: str | None = None,
        student_id: int | None = None,
        status: str | None = None,
    ) -> list[dict]:
        if status not in (None, "issued", "returned"):
            raise ValueError("Invalid transaction status.")
        sql = """
            SELECT t.*, b.title AS book_title, b.category, s.name AS student_name,
                   s.department
            FROM transactions t
            JOIN books b ON b.book_id = t.book_id
            JOIN students s ON s.student_id = t.student_id
            WHERE 1 = 1
        """
        params: list = []
        if start_date:
            sql += " AND t.issue_date >= ?"
            params.append(start_date)
        if end_date:
            sql += " AND t.issue_date <= ?"
            params.append(end_date)
        if category:
            sql += " AND b.category = ?"
            params.append(category)
        if student_id is not None:
            sql += " AND t.student_id = ?"
            params.append(student_id)
        if status:
            sql += " AND t.status = ?"
            params.append(status)
        sql += " ORDER BY t.issue_date DESC, t.transaction_id DESC"
        with get_connection(self.db_path) as connection:
            return _rows(connection, sql, tuple(params))

    def get_student_borrowing_history(self, student_id: int) -> list[dict]:
        with get_connection(self.db_path) as connection:
            return _rows(
                connection,
                """
                SELECT t.*, b.title AS book_title, b.author
                FROM transactions t
                JOIN books b ON b.book_id = t.book_id
                WHERE t.student_id = ?
                ORDER BY t.issue_date DESC, t.transaction_id DESC
                """,
                (student_id,),
            )

    def get_student_checkout_counts(self) -> list[dict]:
        with get_connection(self.db_path) as connection:
            return _rows(
                connection,
                """
                SELECT s.student_id, s.name, s.department,
                       COUNT(t.transaction_id) AS checkout_count
                FROM students s
                LEFT JOIN transactions t ON t.student_id = s.student_id
                GROUP BY s.student_id, s.name, s.department
                ORDER BY checkout_count DESC, s.name
                """,
            )

    def get_department_activity(self) -> list[dict]:
        with get_connection(self.db_path) as connection:
            return _rows(
                connection,
                """
                SELECT s.department, COUNT(t.transaction_id) AS checkout_count
                FROM students s
                LEFT JOIN transactions t ON t.student_id = s.student_id
                GROUP BY s.department
                ORDER BY checkout_count DESC, s.department
                """,
            )

    def get_reservation_counts(self) -> list[dict]:
        with get_connection(self.db_path) as connection:
            return _rows(
                connection,
                """
                SELECT status, COUNT(*) AS reservation_count
                FROM reservations
                GROUP BY status
                ORDER BY status
                """,
            )

    def get_reservations_report(self) -> list[dict]:
        with get_connection(self.db_path) as connection:
            return _rows(
                connection,
                """
                SELECT r.reservation_id, r.reservation_date, r.status,
                       b.title AS book_title, s.student_id, s.name AS student_name
                FROM reservations r
                JOIN books b ON b.book_id = r.book_id
                JOIN students s ON s.student_id = r.student_id
                ORDER BY r.reservation_date DESC, r.reservation_id DESC
                """,
            )
