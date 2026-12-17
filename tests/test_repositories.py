import pytest

from database.initialization import initialize_database
from database.repositories import BookRepository, StudentRepository


@pytest.fixture
def db_path(tmp_path):
    return initialize_database(tmp_path / "library.db")


def test_book_repository_crud_and_search(db_path):
    books = BookRepository(db_path)
    created = books.create_book("Dune", "Frank Herbert", "Science Fiction", 1965, "ISBN-1", 3, 3)

    assert books.get_book_by_id(created["book_id"])["title"] == "Dune"
    assert len(books.search_books("Dune")) == 1
    assert books.search_books("' OR 1=1 --") == []
    with pytest.raises(ValueError, match="Unsupported book search field"):
        books.search_books("anything", "title; DROP TABLE books")
    assert books.get_book_count() == 1
    assert books.get_available_book_count() == 3

    updated = books.update_book(created["book_id"], {"title": "Dune Messiah"})
    assert updated["title"] == "Dune Messiah"
    assert books.delete_book(created["book_id"])


def test_student_repository_crud_and_search(db_path):
    students = StudentRepository(db_path)
    created = students.create_student(
        "Ayesha Khan", "Ayesha@example.com", "Computer Science", 4, "03001234567", 101
    )
    assert created["email"] == "ayesha@example.com"
    assert students.get_student_by_id(101)["name"] == "Ayesha Khan"
    assert len(students.search_students("Ayesha")) == 1

    updated = students.update_student(101, {"semester": 5})
    assert updated["semester"] == 5
    assert students.delete_student(101)


def test_duplicate_constraints(db_path):
    books = BookRepository(db_path)
    books.create_book("One", "Author", "Category", 2020, "DUPLICATE", 1, 1)
    with pytest.raises(Exception):
        books.create_book("Two", "Author", "Category", 2021, "DUPLICATE", 1, 1)

