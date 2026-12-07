import os
import sqlite3
from pathlib import Path

from dotenv import load_dotenv


load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATABASE_PATH = Path(
    os.getenv(
        "INSURANCE_DB_PATH",
        str(PROJECT_ROOT / "Mock_api_insurance" / "Sqllite" / "insurance.db"),
    )
)
DB_PATH = str(DATABASE_PATH)


def get_connection(database_path: str | Path | None = None) -> sqlite3.Connection:
    # extracting the db path
    path = Path(database_path).expanduser().resolve() if database_path else DB_PATH
    if not path.is_file():
        raise RuntimeError(
            f"Insurance database not found at {path}. "
            "Create it using Mock_api_insurance/Sqllite/schema.sql."
        )

    connection = sqlite3.connect(str(path))
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection
