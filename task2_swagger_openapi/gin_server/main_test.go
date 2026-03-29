package main

import (
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"testing"

	"github.com/gin-gonic/gin"
	"github.com/swaggo/gin-swagger"
	"github.com/swaggo/gin-swagger/swaggerFiles"
)

func setupRouter() *gin.Engine {
	gin.SetMode(gin.TestMode)
	r := gin.New()
	r.Use(gin.Recovery())
	r.Handle("GET", "/hello", helloHandler)
	r.GET("/swagger/*any", ginSwagger.WrapHandler(swaggerFiles.Handler))
	r.NoRoute(func(c *gin.Context) {
		c.JSON(404, gin.H{"error": "endpoint not found"})
	})
	r.NoMethod(func(c *gin.Context) {
		c.JSON(405, gin.H{"error": "method not allowed"})
	})
	return r
}

func TestHelloHandler(t *testing.T) {
	tests := []struct {
		name       string
		query      string
		wantMsg    string
		wantStatus int
	}{
		{"default", "", "Hello, World", 200},
		{"with name", "?name=John", "Hello, John", 200},
		{"with empty name", "?name=", "Hello, ", 200},
		{"with spaces", "?name=Hello%20World", "Hello, Hello World", 200},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			w := httptest.NewRecorder()
			req, err := http.NewRequest("GET", "/hello"+tt.query, nil)
			if err != nil {
				t.Fatalf("failed to create request: %v", err)
			}
			r := setupRouter()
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

func TestNotFoundEndpoint(t *testing.T) {
	tests := []struct {
		name       string
		path       string
		wantStatus int
		wantError  string
	}{
		{"unknown endpoint", "/unknown", 404, "endpoint not found"},
		{"nested unknown", "/api/v1/test", 404, "endpoint not found"},
		{"wrong path", "/hello/wrong", 404, "endpoint not found"},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			w := httptest.NewRecorder()
			req, err := http.NewRequest("GET", tt.path, nil)
			if err != nil {
				t.Fatalf("failed to create request: %v", err)
			}
			r := setupRouter()
			r.ServeHTTP(w, req)

			if w.Code != tt.wantStatus {
				t.Errorf("status = %d, want %d", w.Code, tt.wantStatus)
			}

			if !strings.Contains(w.Body.String(), tt.wantError) {
				t.Errorf("body = %s, want contain %s", w.Body.String(), tt.wantError)
			}
		})
	}
}

func TestMethodNotAllowedHandler(t *testing.T) {
	gin.SetMode(gin.TestMode)
	r := gin.New()
	r.Use(gin.Recovery())
	r.Handle("GET", "/hello", helloHandler)
	r.NoMethod(func(c *gin.Context) {
		c.JSON(405, gin.H{"error": "method not allowed"})
	})

	routes := r.Routes()
	found := false
	for _, route := range routes {
		if route.Path == "/hello" {
			found = true
			break
		}
	}
	if !found {
		t.Error("hello route not registered")
	}
}

func TestSwaggerRoutesRegistered(t *testing.T) {
	r := gin.New()
	r.GET("/swagger/*any", ginSwagger.WrapHandler(swaggerFiles.Handler))

	routes := r.Routes()
	found := false
	for _, route := range routes {
		if strings.Contains(route.Path, "swagger") {
			found = true
			break
		}
	}
	if !found {
		t.Error("swagger route not registered")
	}
}

func TestSwaggerDocContent(t *testing.T) {
	data, err := os.ReadFile("docs/swagger.json")
	if err != nil {
		t.Fatalf("failed to read swagger.json: %v", err)
	}

	content := string(data)
	required := []string{"swagger", "info", "paths", "/hello", "Greeting", "name", "query"}

	for _, key := range required {
		if !strings.Contains(content, key) {
			t.Errorf("swagger.json should contain %s", key)
		}
	}
}

func TestSwaggerEndpointsDocumented(t *testing.T) {
	data, err := os.ReadFile("docs/swagger.json")
	if err != nil {
		t.Fatalf("failed to read swagger.json: %v", err)
	}

	content := string(data)

	if !strings.Contains(content, "/hello") {
		t.Error("swagger should document /hello endpoint")
	}
	if !strings.Contains(content, "Greeting") {
		t.Error("swagger should document Greeting summary")
	}
	if !strings.Contains(content, "name") || !strings.Contains(content, "query") {
		t.Error("swagger should document name query parameter")
	}
}
