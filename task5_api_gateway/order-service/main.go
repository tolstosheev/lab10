package main

import (
	"net/http"
	"strconv"
	"sync"

	"github.com/gin-gonic/gin"
)

type Order struct {
	ID        int     `json:"id"`
	UserID    int     `json:"user_id"`
	ProductID int     `json:"product_id"`
	Quantity  int     `json:"quantity"`
	Status    string  `json:"status"`
	Total     float64 `json:"total"`
}

var (
	orders = make(map[int]*Order)
	nextID = 1
	mu     sync.Mutex
	prices = map[int]float64{1: 999.99, 2: 599.99, 3: 399.99}
)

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
	order := &Order{
		ID:        nextID,
		UserID:    req.UserID,
		ProductID: req.ProductID,
		Quantity:  req.Quantity,
		Status:    "pending",
		Total:     price * float64(req.Quantity),
	}
	orders[nextID] = order
	nextID++
	mu.Unlock()

	c.JSON(http.StatusCreated, order)
}

func getOrders(c *gin.Context) {
	result := make([]*Order, 0, len(orders))
	for _, o := range orders {
		result = append(result, o)
	}
	c.JSON(http.StatusOK, result)
}

func getOrder(c *gin.Context) {
	id, err := strconv.Atoi(c.Param("id"))
	if err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"error": "invalid id"})
		return
	}

	order, ok := orders[id]
	if !ok {
		c.JSON(http.StatusNotFound, gin.H{"error": "order not found"})
		return
	}

	c.JSON(http.StatusOK, order)
}

func healthHandler(c *gin.Context) {
	c.JSON(http.StatusOK, gin.H{"status": "healthy"})
}

func main() {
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
