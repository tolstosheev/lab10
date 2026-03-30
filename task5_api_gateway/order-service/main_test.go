package main

import (
	"bytes"
	"database/sql"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"os"
	"testing"

	"github.com/gin-gonic/gin"
	_ "github.com/glebarez/sqlite"
)

func setupTestDB(t *testing.T) *sql.DB {
	os.Remove("./orders_test.db")
	db, err := sql.Open("sqlite", "./orders_test.db")
	if err != nil {
		t.Fatalf("failed to open test db: %v", err)
	}
	_, err = db.Exec(`
		CREATE TABLE IF NOT EXISTS orders (
			id INTEGER PRIMARY KEY AUTOINCREMENT,
			user_id INTEGER NOT NULL,
			product_id INTEGER NOT NULL,
			quantity INTEGER NOT NULL,
			status TEXT NOT NULL,
			total REAL NOT NULL
		)
	`)
	if err != nil {
		t.Fatalf("failed to create table: %v", err)
	}
	return db
}

func setupRouter(db *sql.DB) *gin.Engine {
	gin.SetMode(gin.TestMode)
	r := gin.New()
	r.Use(gin.Recovery())
	r.GET("/health", healthHandler)
	r.GET("/orders", func(c *gin.Context) {
		rows, _ := db.Query("SELECT id, user_id, product_id, quantity, status, total FROM orders")
		var orders []Order
		for rows.Next() {
			var o Order
			rows.Scan(&o.ID, &o.UserID, &o.ProductID, &o.Quantity, &o.Status, &o.Total)
			orders = append(orders, o)
		}
		rows.Close()
		if orders == nil {
			orders = []Order{}
		}
		c.JSON(http.StatusOK, orders)
	})
	r.GET("/orders/:id", func(c *gin.Context) {
		var o Order
		err := db.QueryRow("SELECT id, user_id, product_id, quantity, status, total FROM orders WHERE id = ?", c.Param("id")).
			Scan(&o.ID, &o.UserID, &o.ProductID, &o.Quantity, &o.Status, &o.Total)
		if err == sql.ErrNoRows {
			c.JSON(http.StatusNotFound, gin.H{"error": "order not found"})
			return
		}
		if err != nil {
			c.JSON(http.StatusInternalServerError, gin.H{"error": "failed to query order"})
			return
		}
		c.JSON(http.StatusOK, o)
	})
	r.POST("/orders", func(c *gin.Context) {
		var req struct {
			UserID    int `json:"user_id" binding:"required"`
			ProductID int `json:"product_id" binding:"required"`
			Quantity  int `json:"quantity" binding:"required,gt=0"`
		}
		if err := c.ShouldBindJSON(&req); err != nil {
			c.JSON(http.StatusBadRequest, gin.H{"error": "invalid request"})
			return
		}
		price, ok := prices[req.ProductID]
		if !ok {
			c.JSON(http.StatusBadRequest, gin.H{"error": "invalid product_id"})
			return
		}
		total := price * float64(req.Quantity)
		result, err := db.Exec(
			"INSERT INTO orders (user_id, product_id, quantity, status, total) VALUES (?, ?, ?, ?, ?)",
			req.UserID, req.ProductID, req.Quantity, "pending", total,
		)
		if err != nil {
			c.JSON(http.StatusInternalServerError, gin.H{"error": "failed to create order"})
			return
		}
		id, _ := result.LastInsertId()
		c.JSON(http.StatusCreated, Order{
			ID:        int(id),
			UserID:    req.UserID,
			ProductID: req.ProductID,
			Quantity:  req.Quantity,
			Status:    "pending",
			Total:     total,
		})
	})
	return r
}

func TestHealthHandler(t *testing.T) {
	db := setupTestDB(t)
	defer db.Close()
	defer os.Remove("./orders_test.db")

	r := setupRouter(db)
	w := httptest.NewRecorder()
	req, err := http.NewRequest("GET", "/health", nil)
	if err != nil {
		t.Fatalf("failed to create request: %v", err)
	}
	r.ServeHTTP(w, req)

	if w.Code != http.StatusOK {
		t.Errorf("status = %d, want %d", w.Code, http.StatusOK)
	}
}

func TestGetOrdersEmpty(t *testing.T) {
	db := setupTestDB(t)
	defer db.Close()
	defer os.Remove("./orders_test.db")

	r := setupRouter(db)
	w := httptest.NewRecorder()
	req, err := http.NewRequest("GET", "/orders", nil)
	if err != nil {
		t.Fatalf("failed to create request: %v", err)
	}
	r.ServeHTTP(w, req)

	if w.Code != http.StatusOK {
		t.Errorf("status = %d, want %d", w.Code, http.StatusOK)
	}
}

func TestGetOrderNotFound(t *testing.T) {
	db := setupTestDB(t)
	defer db.Close()
	defer os.Remove("./orders_test.db")

	r := setupRouter(db)
	w := httptest.NewRecorder()
	req, err := http.NewRequest("GET", "/orders/999", nil)
	if err != nil {
		t.Fatalf("failed to create request: %v", err)
	}
	r.ServeHTTP(w, req)

	if w.Code != http.StatusNotFound {
		t.Errorf("status = %d, want %d", w.Code, http.StatusNotFound)
	}
}

func TestCreateOrder(t *testing.T) {
	tests := []struct {
		name       string
		userID     int
		productID  int
		quantity   int
		wantStatus int
		wantTotal  float64
	}{
		{"valid order", 1, 1, 2, 201, 1999.98},
		{"valid order phone", 2, 2, 3, 201, 1799.97},
		{"invalid product", 1, 999, 1, 400, 0},
		{"zero quantity", 1, 1, 0, 400, 0},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			db := setupTestDB(t)
			defer db.Close()
			defer os.Remove("./orders_test.db")

			r := setupRouter(db)
			w := httptest.NewRecorder()

			body := map[string]int{
				"user_id":    tt.userID,
				"product_id": tt.productID,
				"quantity":   tt.quantity,
			}
			jsonBody, _ := json.Marshal(body)
			req, err := http.NewRequest("POST", "/orders", bytes.NewBuffer(jsonBody))
			if err != nil {
				t.Fatalf("failed to create request: %v", err)
			}
			req.Header.Set("Content-Type", "application/json")
			r.ServeHTTP(w, req)

			if w.Code != tt.wantStatus {
				t.Errorf("status = %d, want %d", w.Code, tt.wantStatus)
			}

			if tt.wantStatus == 201 {
				var order Order
				json.Unmarshal(w.Body.Bytes(), &order)
				if order.Total != tt.wantTotal {
					t.Errorf("total = %v, want %v", order.Total, tt.wantTotal)
				}
			}
		})
	}
}

func TestGetOrder(t *testing.T) {
	db := setupTestDB(t)
	defer db.Close()
	defer os.Remove("./orders_test.db")

	db.Exec("INSERT INTO orders (user_id, product_id, quantity, status, total) VALUES (1, 1, 2, 'pending', 1999.98)")

	r := setupRouter(db)
	w := httptest.NewRecorder()
	req, err := http.NewRequest("GET", "/orders/1", nil)
	if err != nil {
		t.Fatalf("failed to create request: %v", err)
	}
	r.ServeHTTP(w, req)

	if w.Code != http.StatusOK {
		t.Errorf("status = %d, want %d", w.Code, http.StatusOK)
	}

	var order Order
	json.Unmarshal(w.Body.Bytes(), &order)
	if order.UserID != 1 {
		t.Errorf("user_id = %d, want 1", order.UserID)
	}
	if order.Quantity != 2 {
		t.Errorf("quantity = %d, want 2", order.Quantity)
	}
}
