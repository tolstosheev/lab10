package main

import (
	"os"
	"testing"
)

func TestDatabaseExists(t *testing.T) {
	if _, err := os.Stat("./orders.db"); os.IsNotExist(err) {
		t.Error("orders.db should exist")
	}
}

func TestDatabaseHasTable(t *testing.T) {
	initDB()
	defer db.Close()

	rows, err := db.Query("SELECT name FROM sqlite_master WHERE type='table' AND name='orders'")
	if err != nil {
		t.Fatalf("failed to query: %v", err)
	}
	defer rows.Close()

	if !rows.Next() {
		t.Error("orders table should exist")
	}
}

func TestDatabaseSchema(t *testing.T) {
	initDB()
	defer db.Close()

	rows, err := db.Query("PRAGMA table_info(orders)")
	if err != nil {
		t.Fatalf("failed to query: %v", err)
	}
	defer rows.Close()

	var columns []string
	for rows.Next() {
		var col struct {
			cid     int
			name    string
			tp      string
			notnull int
			defval  string
			pk      int
		}
		rows.Scan(&col.cid, &col.name, &col.tp, &col.notnull, &col.defval, &col.pk)
		columns = append(columns, col.name)
	}

	wantColumns := []string{"id", "user_id", "product_id", "quantity", "status", "total"}
	for _, wc := range wantColumns {
		found := false
		for _, c := range columns {
			if c == wc {
				found = true
				break
			}
		}
		if !found {
			t.Errorf("column %s should exist", wc)
		}
	}
}

func TestDatabaseCanInsertAndQuery(t *testing.T) {
	initDB()
	defer db.Close()

	result, err := db.Exec("INSERT INTO orders (user_id, product_id, quantity, status, total) VALUES (?, ?, ?, ?, ?)",
		99, 99, 1, "test", 99.99)
	if err != nil {
		t.Fatalf("failed to insert: %v", err)
	}

	id, _ := result.LastInsertId()

	var order Order
	err = db.QueryRow("SELECT id, user_id, product_id, quantity, status, total FROM orders WHERE id = ?", id).
		Scan(&order.ID, &order.UserID, &order.ProductID, &order.Quantity, &order.Status, &order.Total)
	if err != nil {
		t.Fatalf("failed to query: %v", err)
	}

	if order.UserID != 99 {
		t.Errorf("user_id = %d, want 99", order.UserID)
	}
	if order.ProductID != 99 {
		t.Errorf("product_id = %d, want 99", order.ProductID)
	}

	db.Exec("DELETE FROM orders WHERE id = ?", id)
}
