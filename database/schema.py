SCHEMA_STATEMENTS = (
    """
    CREATE TABLE IF NOT EXISTS admins (
        admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS books (
        book_id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        author TEXT NOT NULL,
        category TEXT NOT NULL,
        publication_year INTEGER NOT NULL
            CHECK (publication_year BETWEEN 0 AND 2100),
        isbn TEXT UNIQUE,
        total_copies INTEGER NOT NULL CHECK (total_copies >= 0),
        available_copies INTEGER NOT NULL CHECK (available_copies >= 0),
        borrow_count INTEGER NOT NULL DEFAULT 0 CHECK (borrow_count >= 0),
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        CHECK (available_copies <= total_copies)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS students (
        student_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        department TEXT NOT NULL,
        semester INTEGER NOT NULL CHECK (semester BETWEEN 1 AND 20),
        phone TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS transactions (
        transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
        book_id INTEGER NOT NULL,
        student_id INTEGER NOT NULL,
        issue_date TEXT NOT NULL,
        due_date TEXT NOT NULL,
        return_date TEXT,
        fine_amount REAL NOT NULL DEFAULT 0 CHECK (fine_amount >= 0),
        status TEXT NOT NULL CHECK (status IN ('issued', 'returned')),
        FOREIGN KEY (book_id) REFERENCES books(book_id),
        FOREIGN KEY (student_id) REFERENCES students(student_id),
        CHECK (due_date >= issue_date),
        CHECK (
            (status = 'issued' AND return_date IS NULL)
            OR (status = 'returned' AND return_date IS NOT NULL)
        )
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS reservations (
        reservation_id INTEGER PRIMARY KEY AUTOINCREMENT,
        book_id INTEGER NOT NULL,
        student_id INTEGER NOT NULL,
        reservation_date TEXT NOT NULL,
        status TEXT NOT NULL CHECK (
            status IN ('pending', 'fulfilled', 'cancelled')
        ),
        FOREIGN KEY (book_id) REFERENCES books(book_id),
        FOREIGN KEY (student_id) REFERENCES students(student_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS library_index_metadata (
        metadata_id INTEGER PRIMARY KEY CHECK (metadata_id = 1),
        index_version INTEGER NOT NULL DEFAULT 0
    )
    """,
    """
    INSERT OR IGNORE INTO library_index_metadata (metadata_id, index_version)
    VALUES (1, 0)
    """,
    "CREATE INDEX IF NOT EXISTS idx_books_title ON books(title)",
    "CREATE INDEX IF NOT EXISTS idx_books_author ON books(author)",
    "CREATE INDEX IF NOT EXISTS idx_books_category ON books(category)",
    "CREATE INDEX IF NOT EXISTS idx_transactions_status ON transactions(status)",
    "CREATE INDEX IF NOT EXISTS idx_transactions_book ON transactions(book_id)",
    "CREATE INDEX IF NOT EXISTS idx_transactions_student ON transactions(student_id)",
    "CREATE INDEX IF NOT EXISTS idx_transactions_due_date ON transactions(status, due_date)",
    "CREATE INDEX IF NOT EXISTS idx_reservations_status ON reservations(status)",
    "CREATE INDEX IF NOT EXISTS idx_reservations_student ON reservations(student_id)",
    "CREATE INDEX IF NOT EXISTS idx_reservations_book ON reservations(book_id)",
    """
    CREATE TRIGGER IF NOT EXISTS books_index_insert
    AFTER INSERT ON books
    BEGIN
        UPDATE library_index_metadata
        SET index_version = index_version + 1
        WHERE metadata_id = 1;
    END
    """,
    """
    CREATE TRIGGER IF NOT EXISTS books_index_update
    AFTER UPDATE ON books
    BEGIN
        UPDATE library_index_metadata
        SET index_version = index_version + 1
        WHERE metadata_id = 1;
    END
    """,
    """
    CREATE TRIGGER IF NOT EXISTS books_index_delete
    AFTER DELETE ON books
    BEGIN
        UPDATE library_index_metadata
        SET index_version = index_version + 1
        WHERE metadata_id = 1;
    END
    """,
    """
    CREATE TRIGGER IF NOT EXISTS students_index_insert
    AFTER INSERT ON students
    BEGIN
        UPDATE library_index_metadata
        SET index_version = index_version + 1
        WHERE metadata_id = 1;
    END
    """,
    """
    CREATE TRIGGER IF NOT EXISTS students_index_update
    AFTER UPDATE ON students
    BEGIN
        UPDATE library_index_metadata
        SET index_version = index_version + 1
        WHERE metadata_id = 1;
    END
    """,
    """
    CREATE TRIGGER IF NOT EXISTS students_index_delete
    AFTER DELETE ON students
    BEGIN
        UPDATE library_index_metadata
        SET index_version = index_version + 1
        WHERE metadata_id = 1;
    END
    """,
)

