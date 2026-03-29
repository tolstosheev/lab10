package main

import (
	"net/http"
	"net/http/httptest"
	"testing"

	"github.com/gin-gonic/gin"
)

func TestFibonacci(t *testing.T) {
	tests := []struct {
		name string
		n    int
		want int
	}{
		{"zero", 0, 0},
		{"one", 1, 1},
		{"two", 2, 1},
		{"three", 3, 2},
		{"five", 5, 5},
		{"ten", 10, 55},
		{"twenty", 20, 6765},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			got := fibonacci(tt.n)
			if got != tt.want {
				t.Errorf("fibonacci(%d) = %d, want %d", tt.n, got, tt.want)
			}
		})
	}
}

func TestFibHandler(t *testing.T) {
	tests := []struct {
		name       string
		query      string
		wantStatus int
	}{
		{"ten", "?n=10", 200},
		{"zero", "?n=0", 200},
		{"invalid", "?n=abc", 400},
		{"negative", "?n=-1", 400},
		{"overflow", "?n=100", 400},
	}

	gin.SetMode(gin.TestMode)
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			w := httptest.NewRecorder()
			req, err := http.NewRequest("GET", "/fib"+tt.query, nil)
			if err != nil {
				t.Fatalf("failed to create request: %v", err)
			}
			r := gin.New()
			r.GET("/fib", fibHandler)
			r.ServeHTTP(w, req)

			if w.Code != tt.wantStatus {
				t.Errorf("status = %d, want %d", w.Code, tt.wantStatus)
			}
		})
	}
}
