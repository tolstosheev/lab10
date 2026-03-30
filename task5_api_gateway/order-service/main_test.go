package main

import (
	"bytes"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"testing"

	"github.com/gin-gonic/gin"
)

func setupRouter() *gin.Engine {
	gin.SetMode(gin.TestMode)
	r := gin.New()
	r.Use(gin.Recovery())
	r.GET("/health", healthHandler)
	r.GET("/orders", getOrders)
	r.GET("/orders/:id", getOrder)
	r.POST("/orders", createOrder)
	return r
}

func TestHealthHandler(t *testing.T) {
	r := setupRouter()
	w := httptest.NewRecorder()
	req, _ := http.NewRequest("GET", "/health", nil)
	r.ServeHTTP(w, req)

	if w.Code != http.StatusOK {
		t.Errorf("status = %d, want %d", w.Code, http.StatusOK)
	}
}

func TestGetOrdersEmpty(t *testing.T) {
	orders = make(map[int]*Order)
	r := setupRouter()
	w := httptest.NewRecorder()
	req, _ := http.NewRequest("GET", "/orders", nil)
	r.ServeHTTP(w, req)

	if w.Code != http.StatusOK {
		t.Errorf("status = %d, want %d", w.Code, http.StatusOK)
	}
}

func TestGetOrderNotFound(t *testing.T) {
	orders = make(map[int]*Order)
	r := setupRouter()
	w := httptest.NewRecorder()
	req, _ := http.NewRequest("GET", "/orders/999", nil)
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
			orders = make(map[int]*Order)
			nextID = 1

			r := setupRouter()
			w := httptest.NewRecorder()

			body := map[string]int{
				"user_id":    tt.userID,
				"product_id": tt.productID,
				"quantity":   tt.quantity,
			}
			jsonBody, _ := json.Marshal(body)
			req, _ := http.NewRequest("POST", "/orders", bytes.NewBuffer(jsonBody))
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
	orders = make(map[int]*Order)
	nextID = 1
	orders[1] = &Order{ID: 1, UserID: 1, ProductID: 1, Quantity: 2, Status: "pending", Total: 1999.98}

	r := setupRouter()
	w := httptest.NewRecorder()
	req, _ := http.NewRequest("GET", "/orders/1", nil)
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
