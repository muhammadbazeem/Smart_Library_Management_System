from pathlib import Path
from typing import TYPE_CHECKING

import streamlit as st

if TYPE_CHECKING:
    from services.library_indexes import LibraryIndexes


def standalone_page_context() -> tuple[Path, "LibraryIndexes"]:
    from config import DATABASE_PATH
    from services.library_indexes import LibraryIndexes

    if "library_indexes" not in st.session_state:
        st.session_state.library_indexes = LibraryIndexes(DATABASE_PATH)
    return DATABASE_PATH, st.session_state.library_indexes
