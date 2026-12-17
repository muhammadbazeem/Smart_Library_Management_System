import sqlite3
from pathlib import Path
from datetime import datetime

from config import DATABASE_PATH
from database.repositories import BookRepository
from services.library_indexes import LibraryIndexes


class BookService:
    def __init__(
        self,
        db_path: str | Path = DATABASE_PATH,
        indexes: LibraryIndexes | None = None,
    ) -> None:
        self.db_path = Path(db_path)
        self.repository = BookRepository(db_path)
        self.indexes = indexes if indexes is not None else LibraryIndexes(db_path)
        self.indexes.refresh_if_stale()

    def _validate(
        self,
        title: str,
        author: str,
        category: str,
        publication_year: int,
        isbn: str | None,
        total_copies: int,
        available_copies: int,
    ) -> tuple[str, str, str, str | None]:
        if not title or not title.strip():
            raise ValueError("Book title is required.")
        if not author or not author.strip():
            raise ValueError("Author is required.")
        if not category or not category.strip():
            raise ValueError("Category is required.")

        if type(publication_year) is not int:
            raise ValueError("Publication year must be a whole number.")
        current_year = datetime.now().year
        if publication_year < 0 or publication_year > current_year:
            raise ValueError(f"Publication year must be between 0 and {current_year}.")
        if type(total_copies) is not int or type(available_copies) is not int:
            raise ValueError("Copy counts must be whole numbers.")
        if total_copies < 0 or available_copies < 0:
            raise ValueError("Copy counts cannot be negative.")
        if available_copies > total_copies:
            raise ValueError("Available copies cannot exceed total copies.")

        clean_isbn = isbn.strip() if isbn and isbn.strip() else None
        return title.strip(), author.strip(), category.strip(), clean_isbn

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
        title, author, category, isbn = self._validate(
            title, author, category, publication_year, isbn, total_copies, available_copies
        )
        if isbn:
            for existing in self.search_books(isbn, "isbn"):
                if existing["isbn"] and existing["isbn"].strip().lower() == isbn.lower():
                    raise ValueError("An identical ISBN already exists.")
        try:
            book = self.repository.create_book(
                title, author, category, publication_year, isbn, total_copies, available_copies
            )
        except sqlite3.IntegrityError as error:
            if "books.isbn" in str(error):
                raise ValueError("A book with this ISBN already exists.") from error
            raise
        self.indexes.refresh_if_stale()
        return book

    def get_book(self, book_id: int) -> dict | None:
        self.indexes.refresh_if_stale()
        return self.indexes.books_by_id.search(book_id)

    def get_all_books(self) -> list[dict]:
        return self.repository.get_all_books()

    def update_book(self, book_id: int, changes: dict) -> dict:
        allowed_changes = {
            "title",
            "author",
            "category",
            "publication_year",
            "isbn",
            "total_copies",
            "available_copies",
        }
        unsupported = set(changes) - allowed_changes
        if unsupported:
            raise ValueError(f"Unsupported book fields: {', '.join(sorted(unsupported))}")

        current = self.repository.get_book_by_id(book_id)
        if current is None:
            raise LookupError("Book was not found.")

        combined = {
            "title": current["title"],
            "author": current["author"],
            "category": current["category"],
            "publication_year": current["publication_year"],
            "isbn": current["isbn"],
            "total_copies": current["total_copies"],
            "available_copies": current["available_copies"],
        }
        combined.update(changes)

        title, author, category, isbn = self._validate(
            combined["title"],
            combined["author"],
            combined["category"],
            combined["publication_year"],
            combined["isbn"],
            combined["total_copies"],
            combined["available_copies"],
        )

        if isbn:
            for match in self.search_books(isbn, "isbn"):
                if match["book_id"] != book_id:
                    raise ValueError("An identical ISBN already exists.")

        normalized_values = {
            "title": title,
            "author": author,
            "category": category,
            "publication_year": combined["publication_year"],
            "isbn": isbn,
            "total_copies": combined["total_copies"],
            "available_copies": combined["available_copies"],
        }
        validated_changes = {
            field: normalized_values[field] for field in changes
        }
        try:
            book = self.repository.update_book(book_id, validated_changes)
        except sqlite3.IntegrityError as error:
            if "books.isbn" in str(error):
                raise ValueError("A book with this ISBN already exists.") from error
            raise

        self.indexes.refresh_if_stale()
        return book

    def delete_book(self, book_id: int) -> None:
        if self.repository.has_active_transaction(book_id):
            raise ValueError("Book cannot be deleted while it has active issued transactions.")
        if self.repository.has_reservation(book_id):
            raise ValueError("Book cannot be deleted while reservations exist.")
        if self.repository.has_transaction_history(book_id):
            raise ValueError("Book cannot be deleted while transaction history exists.")
        try:
            deleted = self.repository.delete_book(book_id)
        except sqlite3.IntegrityError as error:
            raise ValueError(
                "Book cannot be deleted while referenced by library history."
            ) from error
        if not deleted:
            raise LookupError("Book was not found.")
        self.indexes.refresh_if_stale()

    def search_books(self, term: str = "", field: str | None = None) -> list[dict]:
        return self.repository.search_books(term, field)

    def search_by_title(self, title: str) -> dict | None:
        matches = self.search_all_by_title(title)
        return matches[0] if matches else None

    def search_all_by_title(self, title: str) -> list[dict]:
        self.indexes.refresh_if_stale()
        return self.indexes.books_by_title.search(title) or []

    def ordered_titles(self) -> list[str]:
        self.indexes.refresh_if_stale()
        return [str(key) for key, _ in self.indexes.books_by_title.inorder_traversal()]
