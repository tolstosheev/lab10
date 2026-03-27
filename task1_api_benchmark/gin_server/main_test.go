package main

import (
	"net/http"
	"net/http/httptest"
	"testing"

	"github.com/gin-gonic/gin"
)

func TestCountPrimes(t *testing.T) {
	tests := []struct {
		name  string
		limit int
		want  int
	}{
		{"zero", 0, 0},
		{"one", 1, 0},
		{"two", 2, 1},
		{"ten", 10, 4},
		{"hundred", 100, 25},
		{"thousand", 1000, 168},
		{"million", 1000000, 78498},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			got := countPrimes(tt.limit)
			if got != tt.want {
				t.Errorf("countPrimes(%d) = %d, want %d", tt.limit, got, tt.want)
			}
		})
	}
}

func TestPrimesHandler(t *testing.T) {
	tests := []struct {
		name       string
		query      string
		wantStatus int
	}{
		{"ten", "?limit=10", 200},
		{"hundred", "?limit=100", 200},
		{"thousand", "?limit=1000", 200},
		{"million", "?limit=1000000", 200},
		{"invalid", "?limit=abc", 400},
		{"negative", "?limit=-1", 400},
	}

	gin.SetMode(gin.TestMode)
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			w := httptest.NewRecorder()
			req, err := http.NewRequest("GET", "/primes"+tt.query, nil)
			if err != nil {
				t.Fatalf("failed to create request: %v", err)
			}
			r := gin.New()
			r.GET("/primes", primesHandler)
			r.ServeHTTP(w, req)

			if w.Code != tt.wantStatus {
				t.Errorf("status = %d, want %d", w.Code, tt.wantStatus)
			}
		})
	}
}
