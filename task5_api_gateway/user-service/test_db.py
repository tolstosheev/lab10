import pytest
import sqlite3
import os


@pytest.fixture
def test_db():
    db_path = os.path.join(os.path.dirname(__file__), "test_users.db")
    os.environ["DB_PATH"] = db_path
    if os.path.exists(db_path):
        os.remove(db_path)
    from main import init_db
    init_db()
    yield db_path
    if os.path.exists(db_path):
        os.remove(db_path)


class TestDatabase:
    def test_database_exists(self, test_db):
        assert os.path.exists(test_db), "users.db should exist"

    def test_database_has_users_table(self, test_db):
        conn = sqlite3.connect(test_db)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
        result = cursor.fetchone()
        conn.close()
        assert result is not None, "users table should exist"

    def test_database_schema(self, test_db):
        conn = sqlite3.connect(test_db)
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(users)")
        columns = cursor.fetchall()
        conn.close()
        column_names = [col[1] for col in columns]
        assert "id" in column_names, "should have id column"
        assert "name" in column_names, "should have name column"
        assert "email" in column_names, "should have email column"

    def test_email_unique_constraint(self, test_db):
        conn = sqlite3.connect(test_db)
        cursor = conn.cursor()
        try:
            cursor.execute("INSERT INTO users (name, email) VALUES ('Test1', 'test@example.com')")
            cursor.execute("INSERT INTO users (name, email) VALUES ('Test2', 'test@example.com')")
            conn.commit()
            assert False, "should not allow duplicate email"
        except sqlite3.IntegrityError:
            pass
        finally:
            conn.close()

    def test_can_insert_and_query(self, test_db):
        conn = sqlite3.connect(test_db)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO users (name, email) VALUES ('TestUser', 'test@example.com')")
        conn.commit()
        cursor.execute("SELECT name, email FROM users WHERE name='TestUser'")
        row = cursor.fetchone()
        conn.close()
        assert row == ("TestUser", "test@example.com")
