from database.connection import get_connection
from database.initialization import initialize_database
from database.repositories import BookRepository, StudentRepository
from services.library_indexes import LibraryIndexes


def test_library_indexes_refresh_after_external_book_and_student_mutations(tmp_path):
    db_path = initialize_database(tmp_path / "indexes.db")
    indexes = LibraryIndexes(db_path)
    books = BookRepository(db_path)
    students = StudentRepository(db_path)

    book = books.create_book("Before", "Author", "Category", 2020, None, 1, 1)
    student = students.create_student("Before Student", "before@example.com", "CS", 1, "1")
    assert indexes.refresh_if_stale() is True
    assert indexes.books_by_id.search(book["book_id"])["title"] == "Before"
    assert indexes.students_by_id.search(student["student_id"])["name"] == "Before Student"

    books.update_book(book["book_id"], {"title": "After"})
    students.update_student(student["student_id"], {"name": "After Student"})
    assert indexes.refresh_if_stale() is True
    assert indexes.books_by_title.search("Before") is None
    assert indexes.books_by_title.search("After")[0]["book_id"] == book["book_id"]
    assert indexes.students_by_id.search(student["student_id"])["name"] == "After Student"

    books.delete_book(book["book_id"])
    students.delete_student(student["student_id"])
    assert indexes.refresh_if_stale() is True
    assert indexes.books_by_id.search(book["book_id"]) is None
    assert indexes.books_by_title.search("After") is None
    assert indexes.students_by_id.search(student["student_id"]) is None


def test_library_indexes_skip_rebuild_when_database_version_is_unchanged(tmp_path):
    db_path = initialize_database(tmp_path / "unchanged.db")
    indexes = LibraryIndexes(db_path)
    existing_index = indexes.books_by_id

    assert indexes.refresh_if_stale() is False
    assert indexes.books_by_id is existing_index

    with get_connection(db_path) as connection:
        connection.execute(
            """
            INSERT INTO books
            (title, author, category, publication_year, total_copies, available_copies)
            VALUES ('Changed', 'Author', 'Category', 2020, 1, 1)
            """
        )
    assert indexes.refresh_if_stale() is True
    assert indexes.books_by_title.search("Changed") is not None
