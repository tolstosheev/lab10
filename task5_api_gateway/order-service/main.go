package main

import (
	"database/sql"
	"net/http"
	"os"
	"strconv"
	"sync"

	"github.com/gin-gonic/gin"
	_ "github.com/glebarez/sqlite"
)

type Order struct {
	ID        int     `json:"id"`
	UserID    int     `json:"user_id"`
	ProductID int     `json:"product_id"`
	Quantity  int     `json:"quantity"`
	Status    string  `json:"status"`
	Total     float64 `json:"total"`
}

var db *sql.DB
var mu sync.Mutex
var prices = map[int]float64{1: 1299.99, 2: 29.99, 3: 149.99, 4: 399.99, 5: 79.99, 6: 199.99, 7: 24.99, 8: 129.99}

func initDB() {
	dbPath := os.Getenv("DB_PATH")
	if dbPath == "" {
		dbPath = "./orders.db"
	}
	var err error
	db, err = sql.Open("sqlite", dbPath)
	if err != nil {
		panic(err)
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
		panic(err)
	}

	var count int
	db.QueryRow("SELECT COUNT(*) FROM orders").Scan(&count)
	if count == 0 {
		seedOrders := []struct {
			userID, productID, quantity int
			status                      string
			total                       float64
		}{
			{1, 1, 1, "pending", 1299.99},
			{1, 3, 1, "pending", 149.99},
			{2, 2, 2, "pending", 59.98},
			{2, 6, 1, "pending", 199.99},
			{3, 4, 1, "pending", 399.99},
			{3, 5, 1, "pending", 79.99},
		}
		for _, o := range seedOrders {
			db.Exec("INSERT INTO orders (user_id, product_id, quantity, status, total) VALUES (?, ?, ?, ?, ?)",
				o.userID, o.productID, o.quantity, o.status, o.total)
		}
	}
}

func createOrder(c *gin.Context) {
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

	mu.Lock()
	total := price * float64(req.Quantity)
	result, err := db.Exec(
		"INSERT INTO orders (user_id, product_id, quantity, status, total) VALUES (?, ?, ?, ?, ?)",
		req.UserID, req.ProductID, req.Quantity, "pending", total,
	)
	if err != nil {
		mu.Unlock()
		c.JSON(http.StatusInternalServerError, gin.H{"error": "failed to create order"})
		return
	}
	id, _ := result.LastInsertId()
	mu.Unlock()

	c.JSON(http.StatusCreated, Order{
		ID:        int(id),
		UserID:    req.UserID,
		ProductID: req.ProductID,
		Quantity:  req.Quantity,
		Status:    "pending",
		Total:     total,
	})
}

func getOrders(c *gin.Context) {
	mu.Lock()
	rows, err := db.Query("SELECT id, user_id, product_id, quantity, status, total FROM orders")
	if err != nil {
		mu.Unlock()
		c.JSON(http.StatusInternalServerError, gin.H{"error": "failed to query orders"})
		return
	}
	var orders []Order
	for rows.Next() {
		var o Order
		rows.Scan(&o.ID, &o.UserID, &o.ProductID, &o.Quantity, &o.Status, &o.Total)
		orders = append(orders, o)
	}
	rows.Close()
	mu.Unlock()

	if orders == nil {
		orders = []Order{}
	}
	c.JSON(http.StatusOK, orders)
}

func getOrder(c *gin.Context) {
	id, err := strconv.Atoi(c.Param("id"))
	if err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"error": "invalid id"})
		return
	}

	mu.Lock()
	var o Order
	err = db.QueryRow("SELECT id, user_id, product_id, quantity, status, total FROM orders WHERE id = ?", id).
		Scan(&o.ID, &o.UserID, &o.ProductID, &o.Quantity, &o.Status, &o.Total)
	mu.Unlock()

	if err == sql.ErrNoRows {
		c.JSON(http.StatusNotFound, gin.H{"error": "order not found"})
		return
	}
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"error": "failed to query order"})
		return
	}

	c.JSON(http.StatusOK, o)
}

func healthHandler(c *gin.Context) {
	c.JSON(http.StatusOK, gin.H{"status": "healthy"})
}

func main() {
	initDB()
	defer db.Close()

	gin.SetMode(gin.ReleaseMode)
	r := gin.New()
	r.Use(gin.Recovery())

	r.GET("/health", healthHandler)
	r.GET("/orders", getOrders)
	r.GET("/orders/:id", getOrder)
	r.POST("/orders", createOrder)

	r.NoRoute(func(c *gin.Context) {
		c.JSON(http.StatusNotFound, gin.H{"error": "endpoint not found"})
	})
	r.NoMethod(func(c *gin.Context) {
		c.JSON(http.StatusMethodNotAllowed, gin.H{"error": "method not allowed"})
	})

	if err := r.Run(":8003"); err != nil {
		panic(err)
	}
}
