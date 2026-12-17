from collections.abc import Callable

import streamlit as st

from components.styling import apply_light_theme
from config import DATABASE_PATH
from database.initialization import initialize_database
from services.library_indexes import LibraryIndexes
from pages.books import render as render_books
from pages.students import render as render_students
from pages.issue_return import render as render_issue_return
from pages.reservations import render as render_reservations
from pages.dashboard import render as render_dashboard
from pages.search import render as render_search
from pages.reports import render as render_reports
from pages.algorithm_analyzer import render as render_algorithm_analyzer
from pages.settings_about import render as render_settings_about


st.set_page_config(
    page_title="Smart Library Management System",
    page_icon="📚",
    layout="wide",
)
apply_light_theme()

initialize_database(DATABASE_PATH)

if "library_indexes" not in st.session_state:
    st.session_state.library_indexes = LibraryIndexes(DATABASE_PATH)


def _render_page(render_page: Callable[[], None]) -> None:
    st.session_state.library_indexes.refresh_if_stale()
    render_page()


def _dashboard_page() -> None:
    _render_page(lambda: render_dashboard(DATABASE_PATH))


def _books_page() -> None:
    _render_page(lambda: render_books(DATABASE_PATH, st.session_state.library_indexes))


def _students_page() -> None:
    _render_page(
        lambda: render_students(DATABASE_PATH, st.session_state.library_indexes)
    )


def _issue_page() -> None:
    _render_page(
        lambda: render_issue_return(
            DATABASE_PATH, st.session_state.library_indexes, mode="issue"
        )
    )


def _return_page() -> None:
    _render_page(
        lambda: render_issue_return(
            DATABASE_PATH, st.session_state.library_indexes, mode="return"
        )
    )


def _reservations_page() -> None:
    _render_page(
        lambda: render_reservations(DATABASE_PATH, st.session_state.library_indexes)
    )


def _search_page() -> None:
    _render_page(
        lambda: render_search(DATABASE_PATH, st.session_state.library_indexes)
    )


def _reports_page() -> None:
    _render_page(lambda: render_reports(DATABASE_PATH))


def _algorithm_page() -> None:
    _render_page(lambda: render_algorithm_analyzer(DATABASE_PATH))


def _settings_page() -> None:
    _render_page(render_settings_about)


st.sidebar.markdown("## 📚 Smart Library")
navigation = st.navigation(
    {
        "Library": [
            st.Page(_dashboard_page, title="Dashboard", icon="🏠", default=True),
            st.Page(_books_page, title="Books", icon="📚"),
            st.Page(_students_page, title="Students", icon="👥"),
            st.Page(_issue_page, title="Issue Books", icon="📤"),
            st.Page(_return_page, title="Return Books", icon="📥"),
            st.Page(_reservations_page, title="Reservations", icon="📌"),
        ],
        "Insights": [
            st.Page(_search_page, title="Search Books", icon="🔎"),
            st.Page(_reports_page, title="Reports & Analytics", icon="📈"),
            st.Page(_algorithm_page, title="Algorithm Visualizer", icon="🧮"),
        ],
        "System": [
            st.Page(_settings_page, title="Settings / About", icon="⚙️"),
        ],
    },
    position="sidebar",
    expanded=True,
)
st.sidebar.caption(f"Current page: {navigation.title}")
navigation.run()
