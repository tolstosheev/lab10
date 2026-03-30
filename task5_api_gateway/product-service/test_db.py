import pytest
import sqlite3
import os


@pytest.fixture
def test_db():
    db_path = os.path.join(os.path.dirname(__file__), "test_products.db")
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
        assert os.path.exists(test_db), "products.db should exist"

    def test_database_has_products_table(self, test_db):
        conn = sqlite3.connect(test_db)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='products'")
        result = cursor.fetchone()
        conn.close()
        assert result is not None, "products table should exist"

    def test_database_schema(self, test_db):
        conn = sqlite3.connect(test_db)
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(products)")
        columns = cursor.fetchall()
        conn.close()
        column_names = [col[1] for col in columns]
        assert "id" in column_names, "should have id column"
        assert "name" in column_names, "should have name column"
        assert "price" in column_names, "should have price column"
        assert "stock" in column_names, "should have stock column"

    def test_can_insert_and_query(self, test_db):
        conn = sqlite3.connect(test_db)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO products (name, price, stock) VALUES ('TestProduct', 99.99, 10)")
        conn.commit()
        cursor.execute("SELECT name, price, stock FROM products WHERE name='TestProduct'")
        row = cursor.fetchone()
        conn.close()
        assert row == ("TestProduct", 99.99, 10)
