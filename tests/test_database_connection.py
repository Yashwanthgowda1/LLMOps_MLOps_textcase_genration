import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from Api_mock import database


class DatabaseConnectionTests(unittest.TestCase):
    def test_default_database_path_opens_connection(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "insurance.db"
            sqlite3.connect(database_path).close()

            with patch.object(database, "DB_PATH", str(database_path)):
                connection = database.get_connection()
                try:
                    result = connection.execute("SELECT 1").fetchone()[0]
                finally:
                    connection.close()

            self.assertEqual(result, 1)


if __name__ == "__main__":
    unittest.main()