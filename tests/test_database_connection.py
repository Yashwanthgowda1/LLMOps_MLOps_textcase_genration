
from pathlib import Path
import sqlite3
import tempfile


def test_database_connection(tmp_path):

    # Arrange: Create an isolated temporary database
    database_path = tmp_path / "insurance.db"

    conn = sqlite3.connect(database_path)
    conn.row_factory = sqlite3.Row

    try:
        # Create test table
        conn.execute("CREATE TABLE probe (value INTEGER)")

        # Insert test data
        conn.execute("INSERT INTO probe VALUES (42)")
        conn.commit()

        # Verify database connection and data
        value = conn.execute(
            "SELECT value FROM probe"
        ).fetchone()
        print(value["value"])

        assert value["value"] == 42

    finally:
        conn.close()

    
if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp_dir:
        test_database_connection(Path(temp_dir))