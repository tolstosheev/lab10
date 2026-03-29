package main

import (
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/gin-gonic/gin"
	"github.com/swaggo/gin-swagger"
	"github.com/swaggo/gin-swagger/swaggerFiles"
)

func TestHelloHandler(t *testing.T) {
	gin.SetMode(gin.TestMode)
	tests := []struct {
		name       string
		query      string
		wantMsg    string
		wantStatus int
	}{
		{"default", "", "Hello, World", 200},
		{"with name", "?name=John", "Hello, John", 200},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			w := httptest.NewRecorder()
			req, err := http.NewRequest("GET", "/hello"+tt.query, nil)
			if err != nil {
				t.Fatalf("failed to create request: %v", err)
			}
			r := gin.New()
			r.GET("/hello", helloHandler)
			r.ServeHTTP(w, req)

			if w.Code != tt.wantStatus {
				t.Errorf("status = %d, want %d", w.Code, tt.wantStatus)
			}

			if !strings.Contains(w.Body.String(), tt.wantMsg) {
				t.Errorf("body = %s, want contain %s", w.Body.String(), tt.wantMsg)
			}
		})
	}
}

func TestSwaggerRouteRegistered(t *testing.T) {
	gin.SetMode(gin.TestMode)
	r := gin.New()
	r.GET("/swagger/*any", ginSwagger.WrapHandler(swaggerFiles.Handler))

	path := r.Routes()[0].Path
	if path != "/swagger/*any" {
		t.Errorf("swagger route not registered, got: %s", path)
	}
}
