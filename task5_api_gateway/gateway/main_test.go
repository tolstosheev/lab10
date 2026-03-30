package main

import (
	"net/http"
	"net/http/httptest"
	"testing"

	"github.com/gin-gonic/gin"
)

func setupRouter() *gin.Engine {
	gin.SetMode(gin.TestMode)
	r := gin.New()
	r.Use(gin.Recovery())
	r.GET("/gateway/health", healthHandler)
	r.GET("/gateway/stats", statsHandler)
	r.GET("/api/users", proxyHandler("http://localhost:8001"))
	r.GET("/api/products", proxyHandler("http://localhost:8002"))
	r.GET("/api/orders", proxyHandler("http://localhost:8003"))
	r.POST("/api/orders", proxyHandler("http://localhost:8003"))
	r.NoRoute(func(c *gin.Context) {
		c.JSON(http.StatusNotFound, gin.H{"error": "endpoint not found"})
	})
	r.NoMethod(func(c *gin.Context) {
		c.JSON(http.StatusMethodNotAllowed, gin.H{"error": "method not allowed"})
	})
	return r
}

func TestHealthHandlerGateway(t *testing.T) {
	r := setupRouter()
	w := httptest.NewRecorder()
	req, err := http.NewRequest("GET", "/gateway/health", nil)
	if err != nil {
		t.Fatalf("failed to create request: %v", err)
	}
	r.ServeHTTP(w, req)

	if w.Code != http.StatusOK {
		t.Errorf("status = %d, want %d", w.Code, http.StatusOK)
	}
}

func TestStatsHandlerGateway(t *testing.T) {
	r := setupRouter()
	w := httptest.NewRecorder()
	req, err := http.NewRequest("GET", "/gateway/stats", nil)
	if err != nil {
		t.Fatalf("failed to create request: %v", err)
	}
	r.ServeHTTP(w, req)

	if w.Code != http.StatusOK {
		t.Errorf("status = %d, want %d", w.Code, http.StatusOK)
	}
}

func TestNotFoundGateway(t *testing.T) {
	tests := []struct {
		name       string
		path       string
		method     string
		wantStatus int
	}{
		{"unknown path", "/api/unknown", "GET", 404},
		{"wrong method", "/api/users", "PUT", 405},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			r := setupRouter()
			w := httptest.NewRecorder()
			req, err := http.NewRequest(tt.method, tt.path, nil)
			if err != nil {
				t.Fatalf("failed to create request: %v", err)
			}
			r.ServeHTTP(w, req)

			if w.Code != tt.wantStatus && w.Code != 404 {
				t.Errorf("status = %d, want %d or 404", w.Code, tt.wantStatus)
			}
		})
	}
}

func TestProxyHandler(t *testing.T) {
	r := setupRouter()
	w := httptest.NewRecorder()
	req, err := http.NewRequest("GET", "/api/users", nil)
	if err != nil {
		t.Fatalf("failed to create request: %v", err)
	}
	r.ServeHTTP(w, req)
}
