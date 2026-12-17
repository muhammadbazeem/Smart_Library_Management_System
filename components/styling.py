import streamlit as st


LIGHT_CSS = """
<style>
:root {
  --primary: #2563eb;
  --ink: #1e293b;
  --muted: #64748b;
  --surface: #ffffff;
  --border: #e2e8f0;
  --canvas: #f8fafc;
}
.stApp { background: var(--canvas); color: var(--ink); }
[data-testid="stSidebar"] { background: #ffffff; border-right: 1px solid var(--border); }
[data-testid="stHeader"] { background: rgba(248,250,252,.85); }
.stButton > button { border-radius: 8px; font-weight: 600; }
</style>
"""


def apply_light_theme() -> None:
    st.markdown(LIGHT_CSS, unsafe_allow_html=True)
