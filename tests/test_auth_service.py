import pytest

from database.connection import get_connection
from database.initialization import initialize_database
from services.auth_service import authenticate, change_password, hash_password, verify_password


@pytest.fixture
def db_path(tmp_path):
    return initialize_database(tmp_path / "auth.db")


def create_admin(db_path, username="library-admin", password="StrongPassword123"):
    with get_connection(db_path) as connection:
        cursor = connection.execute(
            "INSERT INTO admins (username, password_hash) VALUES (?, ?)",
            (username, hash_password(password)),
        )
        return cursor.lastrowid


def test_password_hash_round_trip():
    stored = hash_password("StrongPassword123")
    assert stored != "StrongPassword123"
    assert verify_password("StrongPassword123", stored)
    assert not verify_password("wrong", stored)


def test_successful_and_invalid_login(db_path):
    create_admin(db_path)
    admin = authenticate("library-admin", "StrongPassword123", db_path)
    assert admin["username"] == "library-admin"
    assert "password_hash" not in admin
    assert authenticate("library-admin", "wrong", db_path) is None
    assert authenticate("missing", "StrongPassword123", db_path) is None


def test_password_change(db_path):
    create_admin(db_path)
    admin = authenticate("library-admin", "StrongPassword123", db_path)
    change_password(
        admin["admin_id"], "StrongPassword123", "NewPassword123", db_path
    )

    updated = authenticate("library-admin", "NewPassword123", db_path)
    assert updated is not None
    assert authenticate("library-admin", "StrongPassword123", db_path) is None


def test_password_change_validation(db_path):
    create_admin(db_path)
    admin = authenticate("library-admin", "StrongPassword123", db_path)
    with pytest.raises(ValueError):
        change_password(admin["admin_id"], "StrongPassword123", "short", db_path)
    with pytest.raises(ValueError):
        change_password(admin["admin_id"], "wrong", "NewPassword123", db_path)

