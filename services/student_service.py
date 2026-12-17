import re
import sqlite3
from pathlib import Path

from config import DATABASE_PATH
from database.repositories import StudentRepository
from services.library_indexes import LibraryIndexes


_EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


class StudentService:
    def __init__(
        self,
        db_path: str | Path = DATABASE_PATH,
        indexes: LibraryIndexes | None = None,
    ) -> None:
        self.db_path = Path(db_path)
        self.repository = StudentRepository(db_path)
        self.indexes = indexes if indexes is not None else LibraryIndexes(db_path)
        self.indexes.refresh_if_stale()

    def _validate(
        self,
        name: str,
        email: str,
        department: str,
        semester: int,
        phone: str,
        student_id: int | None = None,
    ) -> tuple[str, str, str, int, str]:
        if not name or not name.strip():
            raise ValueError("Student name is required.")
        if not email or not _EMAIL_PATTERN.fullmatch(email.strip()):
            raise ValueError("A valid email address is required.")
        if not department or not department.strip():
            raise ValueError("Department is required.")
        if type(semester) is not int or semester < 1 or semester > 20:
            raise ValueError("Semester must be between 1 and 20.")
        if not phone or not phone.strip():
            raise ValueError("Phone number is required.")

        clean_email = email.strip().lower()
        for existing in self.repository.get_all_students():
            if existing["email"].lower() == clean_email:
                if student_id is None or existing["student_id"] != student_id:
                    raise ValueError("A student with this email already exists.")
        return name.strip(), clean_email, department.strip(), semester, phone.strip()

    def create_student(
        self,
        name: str,
        email: str,
        department: str,
        semester: int,
        phone: str,
        student_id: int | None = None,
    ) -> dict:
        if student_id is not None:
            if type(student_id) is not int or student_id < 1:
                raise ValueError("Student ID must be a positive whole number.")
        name, email, department, semester, phone = self._validate(
            name, email, department, semester, phone, student_id
        )
        try:
            student = self.repository.create_student(
                name, email, department, semester, phone, student_id
            )
        except sqlite3.IntegrityError as error:
            raise ValueError("A duplicate student ID or email exists.") from error
        self.indexes.refresh_if_stale()
        return student

    def get_student(self, student_id: int) -> dict | None:
        self.indexes.refresh_if_stale()
        return self.indexes.students_by_id.search(student_id)

    def get_all_students(self) -> list[dict]:
        return self.repository.get_all_students()

    def update_student(self, student_id: int, changes: dict) -> dict:
        allowed_changes = {"name", "email", "department", "semester", "phone"}
        unsupported = set(changes) - allowed_changes
        if unsupported:
            raise ValueError(
                f"Unsupported student fields: {', '.join(sorted(unsupported))}"
            )

        current = self.repository.get_student_by_id(student_id)
        if current is None:
            raise LookupError("Student was not found.")

        combined = {
            "name": current["name"],
            "email": current["email"],
            "department": current["department"],
            "semester": current["semester"],
            "phone": current["phone"],
        }
        combined.update(changes)
        name, email, department, semester, phone = self._validate(
            combined["name"],
            combined["email"],
            combined["department"],
            combined["semester"],
            combined["phone"],
            student_id,
        )

        try:
            student = self.repository.update_student(
                student_id,
                {
                    "name": name,
                    "email": email,
                    "department": department,
                    "semester": semester,
                    "phone": phone,
                },
            )
        except sqlite3.IntegrityError as error:
            raise ValueError("A student with this email already exists.") from error
        self.indexes.refresh_if_stale()
        return student

    def delete_student(self, student_id: int) -> None:
        if self.repository.has_active_transaction(student_id):
            raise ValueError("Student cannot be deleted while active transactions exist.")
        if self.repository.has_reservation(student_id):
            raise ValueError("Student cannot be deleted while reservations exist.")
        if self.repository.has_transaction_history(student_id):
            raise ValueError("Student cannot be deleted while transaction history exists.")
        try:
            deleted = self.repository.delete_student(student_id)
        except sqlite3.IntegrityError as error:
            raise ValueError(
                "Student cannot be deleted while referenced by library history."
            ) from error
        if not deleted:
            raise LookupError("Student was not found.")
        self.indexes.refresh_if_stale()

    def search_students(
        self, term: str = "", department: str | None = None
    ) -> list[dict]:
        return self.repository.search_students(term, department)
