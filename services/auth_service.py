import hashlib
import secrets
from pathlib import Path

from config import DATABASE_PATH
from database.connection import get_connection


PBKDF2_ITERATIONS = 600_000


def hash_password(password: str) -> str:
    if not password:
        raise ValueError("Password cannot be empty.")

    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("ascii"), PBKDF2_ITERATIONS
    )
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        scheme, iteration_text, salt, expected_hex = stored_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        iterations = int(iteration_text)
        actual = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt.encode("ascii"), iterations
        )
        return secrets.compare_digest(actual.hex(), expected_hex)
    except (ValueError, TypeError):
        return False


def authenticate(
    username: str,
    password: str,
    db_path: str | Path = DATABASE_PATH,
) -> dict[str, int | str] | None:
    """Authenticate an administrator without exposing login failure details."""
    if not username or not password:
        return None
    with get_connection(db_path) as connection:
        row = connection.execute(
            """
            SELECT admin_id, username, password_hash
            FROM admins WHERE username = ?
            """,
            (username.strip(),),
        ).fetchone()
    if row is None:
        return None
    if not verify_password(password, row["password_hash"]):
        return None
    return {
        "admin_id": row["admin_id"],
        "username": row["username"],
    }


def change_password(
    admin_id: int,
    current_password: str,
    new_password: str,
    db_path: str | Path = DATABASE_PATH,
) -> None:
    if len(new_password) < 8:
        raise ValueError("New password must be at least 8 characters.")
    if new_password == current_password:
        raise ValueError("New password must differ from the current password.")

    with get_connection(db_path) as connection:
        row = connection.execute(
            "SELECT password_hash FROM admins WHERE admin_id = ?", (admin_id,)
        ).fetchone()
        if row is None:
            raise LookupError("Administrator was not found.")
        if not verify_password(current_password, row["password_hash"]):
            raise ValueError("Current password is incorrect.")
        connection.execute(
            "UPDATE admins SET password_hash = ? WHERE admin_id = ?",
            (hash_password(new_password), admin_id),
        )

