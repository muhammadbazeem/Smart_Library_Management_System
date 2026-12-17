from pathlib import Path

from config import DATABASE_PATH
from database.connection import get_connection
from database.schema import SCHEMA_STATEMENTS


def initialize_database(db_path: str | Path = DATABASE_PATH) -> Path:
    """Create the library schema without changing existing records."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with get_connection(path) as connection:
        for statement in SCHEMA_STATEMENTS:
            connection.execute(statement)

    return path

