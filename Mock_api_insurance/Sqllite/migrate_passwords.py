import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from Api_mock.password_utils import hash_password, is_password_hash


HERE = Path(__file__).resolve().parent
DEFAULT_DB_PATH = HERE / "insurance.db"


def migrate_passwords(database_path=DEFAULT_DB_PATH):
    connection = sqlite3.connect(database_path)
    migrated_count = 0
    try:
        with connection:
            rows = connection.execute(
                "SELECT user_id, password_hash FROM users"
            ).fetchall()
            for user_id, stored_password in rows:
                if is_password_hash(stored_password):
                    continue
                connection.execute(
                    "UPDATE users SET password_hash = ? WHERE user_id = ?",
                    (hash_password(stored_password), user_id),
                )
                migrated_count += 1
    finally:
        connection.close()
    return migrated_count


if __name__ == "__main__":
    print(f"Migrated {migrate_passwords()} password(s) to hashed storage.")
