from datetime import date

import pytest
from streamlit.testing.v1 import AppTest

from config import MAX_ACTIVE_LOANS_PER_STUDENT
from pages.issue_return import _can_issue_book


@pytest.fixture
def student():
    return {"student_id": 101}


@pytest.fixture
def book():
    return {"book_id": 201, "available_copies": 1}


def test_issue_button_enables_when_all_requirements_are_satisfied(student, book):
    assert _can_issue_book(
        student, book, date(2026, 1, 1), date(2026, 1, 15), 0, True
    )


def test_confirmation_checkbox_reactively_enables_issue_button():
    app = AppTest.from_string(
        """
from datetime import date
from pages.issue_return import _render_issue_form

class Transactions:
    def default_due_date(self, issue_date):
        from datetime import timedelta
        return issue_date + timedelta(days=14)
    def get_active_loan_count(self, student_id):
        return 0
    def issue_book(self, *args):
        return {
            "transaction_id": 1,
            "book_title": "Test Book",
            "student_name": "Test Student",
            "due_date": "2026-01-15",
        }

_render_issue_form(
    Transactions(),
    [{"book_id": 201, "title": "Test Book", "available_copies": 1}],
    [{"student_id": 101, "name": "Test Student"}],
)
"""
    ).run()
    assert app.button[0].label == "Issue Book"
    assert app.button[0].disabled

    app.checkbox[0].set_value(True).run()

    assert not app.button[0].disabled


@pytest.mark.parametrize(
    ("issue_date", "due_date", "active_count", "confirmed", "available_copies"),
    [
        ("not-a-date", "2026-01-15", 0, True, 1),
        ("2026-01-01", "2025-12-31", 0, True, 1),
        ("2026-01-01", "2026-01-15", MAX_ACTIVE_LOANS_PER_STUDENT, True, 1),
        ("2026-01-01", "2026-01-15", 0, False, 1),
        ("2026-01-01", "2026-01-15", 0, True, 0),
    ],
)
def test_issue_button_stays_disabled_when_any_requirement_fails(
    student, book, issue_date, due_date, active_count, confirmed, available_copies
):
    book["available_copies"] = available_copies
    assert not _can_issue_book(
        student, book, issue_date, due_date, active_count, confirmed
    )
