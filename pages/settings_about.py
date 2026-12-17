import streamlit as st

from components.navigation import standalone_page_context


def render() -> None:
    st.title("Settings / About")
    about, help_tab = st.tabs(["About", "Help"])

    with about:
        st.subheader("Smart Library Management System")
        st.write(
            "A university Analysis of Algorithms project that combines day-to-day "
            "library operations with practical custom data-structure demonstrations."
        )
        st.markdown(
            """
            - **Technology:** Python, Streamlit, SQLite, Plotly and pytest.
            - **Persistence:** SQLite is the source of truth; database files are created automatically.
            - **Hash Table:** indexes book and student IDs for expected O(1) lookup.
            - **Binary Search Tree:** indexes titles and provides alphabetical traversal.
            - **Merge Sort:** sorts catalogue records and visualizer datasets in O(n log n).
            - **Max Heap:** identifies books with the most lifetime checkouts.
            - **Linear / Binary Search:** demonstrate unsorted and sorted catalogue search.

            The project demonstrates implementation, complexity analysis, transaction
            safety and the difference between theoretical bounds and measured runtime.
            """
        )

    with help_tab:
        st.subheader("Library workflow")
        st.markdown(
            """
            1. Add catalogue records from **Books** and people from **Students**.
            2. Use **Issue Books** to choose a student and book, set issue and due
               dates, then confirm issue.
            3. Use **Return Books** to return active loans. The fine is Rs. 10 per
               day late by default, configurable in `config.py`.
            4. Create pending reservations from **Reservations**. Fulfilment issues
               an available copy to the reserving student; reservation itself does not
               reduce availability.
            5. Use **Search Books** to compare Linear Search, Binary Search,
               HashTable ID lookup and BST title lookup.
            6. Open **Algorithm Visualizer** for data-structure demonstrations and
               bounded performance experiments.
            """
        )

if __name__ == "__main__":
    standalone_page_context()
    render()
