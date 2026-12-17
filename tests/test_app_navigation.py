from pathlib import Path

import config
from streamlit.testing.v1 import AppTest


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_app_opens_directly_on_dashboard_without_authentication(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "app.db")

    app = AppTest.from_file(str(PROJECT_ROOT / "app.py")).run()

    assert not app.exception
    assert [title.value for title in app.title] == ["Library Dashboard"]
    assert len(app.text_input) == 0
    assert not any(
        "login" in button.label.lower() or "logout" in button.label.lower()
        for button in app.button
    )
