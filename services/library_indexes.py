from pathlib import Path

from algorithms.bst import BinarySearchTree
from algorithms.hash_table import HashTable
from config import DATABASE_PATH
from database.repositories import LibraryIndexRepository


class LibraryIndexes:
    """In-memory ID and title indexes synchronized from SQLite after successful writes."""

    def __init__(self, db_path: str | Path = DATABASE_PATH) -> None:
        self.db_path = Path(db_path)
        self.books_by_id: HashTable[int, dict] = HashTable()
        self.students_by_id: HashTable[int, dict] = HashTable()
        self.books_by_title: BinarySearchTree[str, list[dict]] = BinarySearchTree()
        self._repository = LibraryIndexRepository(self.db_path)
        self._version = -1
        self.rebuild()

    def rebuild(self) -> None:
        version, books, students = self._repository.load_snapshot()
        books_by_id: HashTable[int, dict] = HashTable()
        students_by_id: HashTable[int, dict] = HashTable()
        books_by_title: BinarySearchTree[str, list[dict]] = BinarySearchTree()

        for book in books:
            books_by_id.insert(book["book_id"], book)
            title_books = books_by_title.search(book["title"]) or []
            title_books.append(book)
            books_by_title.insert(book["title"], title_books)
        for student in students:
            students_by_id.insert(student["student_id"], student)

        self.books_by_id = books_by_id
        self.students_by_id = students_by_id
        self.books_by_title = books_by_title
        self._version = version

    def refresh_if_stale(self) -> bool:
        """Rebuild indexes only when a SQLite trigger records a data mutation."""
        if self._repository.get_index_version() == self._version:
            return False
        self.rebuild()
        return True

    def add_or_update_book(self, book: dict) -> None:
        book_id = book["book_id"]
        previous = self.books_by_id.search(book_id)
        self.books_by_id.insert(book["book_id"], book)

        if previous is not None:
            old_title_books = self.books_by_title.search(previous["title"]) or []
            remaining = [
                indexed for indexed in old_title_books
                if indexed["book_id"] != book_id
            ]
            if remaining:
                self.books_by_title.insert(previous["title"], remaining)
            else:
                self.books_by_title.delete(previous["title"])

        matching_title_books = self.books_by_title.search(book["title"]) or []
        matching_title_books.append(book)
        self.books_by_title.insert(book["title"], matching_title_books)

    def remove_book(self, book_id: int) -> None:
        book = self.books_by_id.search(book_id)
        self.books_by_id.delete(book_id)
        if book is not None:
            self.rebuild()

    def add_or_update_student(self, student: dict) -> None:
        self.students_by_id.insert(student["student_id"], student)

    def remove_student(self, student_id: int) -> None:
        self.students_by_id.delete(student_id)
