from pathlib import Path

import streamlit as st

from components.navigation import standalone_page_context
from services.report_service import ReportService
from services.library_indexes import LibraryIndexes
from services.student_service import StudentService


def render(db_path: str | Path, indexes: LibraryIndexes) -> None:
    st.title("Student Management")
    service = StudentService(db_path, indexes)
    tab_add, tab_view, tab_edit = st.tabs(["Add Student", "View Students", "Edit or Delete"])

    with tab_add:
        with st.form("add_student", clear_on_submit=True):
            student_id_text = st.text_input("Student ID (optional)")
            name = st.text_input("Full name")
            email = st.text_input("Email")
            department = st.text_input("Department")
            semester = st.number_input("Semester", 1, 20, 1)
            phone = st.text_input("Phone")
            submitted = st.form_submit_button("Add Student")
        if submitted:
            try:
                student_id = int(student_id_text) if student_id_text.strip() else None
                student = service.create_student(
                    name, email, department, int(semester), phone, student_id
                )
                st.success(f"Added '{student['name']}' (ID {student['student_id']}).")
            except (ValueError, LookupError) as error:
                st.error(str(error))

    with tab_view:
        term = st.text_input("Search students", key="student_search")
        departments = sorted({
            student["department"] for student in service.get_all_students()
        })
        department = st.selectbox("Department", ["All departments", *departments])
        students = service.search_students(
            term,
            None if department == "All departments" else department,
        )
        if students:
            st.dataframe([{
                "ID": student["student_id"], "Name": student["name"],
                "Email": student["email"], "Department": student["department"],
                "Semester": student["semester"], "Phone": student["phone"],
            } for student in students], use_container_width=True, hide_index=True)
            selected_history_student = st.selectbox(
                "Borrowing history",
                [student["student_id"] for student in students],
                format_func=lambda student_id: next(
                    f"{student['name']} (ID {student_id})"
                    for student in students if student["student_id"] == student_id
                ),
            )
            history = ReportService(db_path).student_history(selected_history_student)
            if history:
                st.dataframe(
                    [{
                        "Book": row["book_title"],
                        "Issued": row["issue_date"],
                        "Due": row["due_date"],
                        "Returned": row["return_date"] or "Not returned",
                        "Status": row["status"],
                        "Fine (Rs.)": row["fine_amount"],
                    } for row in history],
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.caption("No borrowing history for this student.")
        else:
            st.info("No students match the current search.")

    with tab_edit:
        students = service.get_all_students()
        if not students:
            st.info("Add a student before editing or deleting.")
            return
        selected_id = st.selectbox(
            "Select student", [student["student_id"] for student in students],
            format_func=lambda student_id: next(
                f"{student['student_id']} - {student['name']}"
                for student in students if student["student_id"] == student_id
            ),
        )
        current = next(student for student in students if student["student_id"] == selected_id)
        with st.form("edit_student"):
            name = st.text_input("Full name", current["name"])
            email = st.text_input("Email", current["email"])
            department = st.text_input("Department", current["department"])
            semester = st.number_input("Semester", 1, 20, int(current["semester"]))
            phone = st.text_input("Phone", current["phone"])
            save = st.form_submit_button("Save Changes")
        if save:
            try:
                service.update_student(selected_id, {
                    "name": name, "email": email, "department": department,
                    "semester": int(semester), "phone": phone,
                })
                st.success("Student updated.")
                st.rerun()
            except (ValueError, LookupError) as error:
                st.error(str(error))
        st.divider()
        confirm_delete = st.checkbox("Confirm student deletion")
        if st.button("Delete Selected Student", type="secondary", disabled=not confirm_delete):
            try:
                service.delete_student(selected_id)
                st.success("Student deleted.")
                st.rerun()
            except (ValueError, LookupError) as error:
                st.error(str(error))


if __name__ == "__main__":
    context: tuple[Path, LibraryIndexes] = standalone_page_context()
    render(*context)
