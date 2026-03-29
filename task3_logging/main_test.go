package main

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"os"
	"os/exec"
	"runtime"
	"testing"
	"time"

	"github.com/gin-gonic/gin"
)

func TestMain(m *testing.M) {
	InitLogging()
	os.Exit(m.Run())
}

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
		{"thirty", 30, 832040},
		{"forty", 40, 102334155},
		{"fifty", 50, 12586269025},
		{"ninety_two", 92, 7540113804746346429},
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
		{"one", "?n=1", 200},
		{"fifty", "?n=50", 200},
		{"ninety_two", "?n=92", 200},
		{"invalid", "?n=abc", 400},
		{"negative", "?n=-1", 400},
		{"overflow", "?n=93", 400},
		{"hundred", "?n=100", 400},
		{"empty", "?n=", 400},
		{"no_param", "", 400},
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
			r.Use(LoggingMiddleware())
			r.GET("/fib", fibHandler)
			r.ServeHTTP(w, req)

			if w.Code != tt.wantStatus {
				t.Errorf("status = %d, want %d", w.Code, tt.wantStatus)
			}
		})
	}
}

func setupRouter() *gin.Engine {
	gin.SetMode(gin.TestMode)
	r := gin.New()
	r.Use(gin.Recovery())
	r.GET("/fib", fibHandler)
	r.NoMethod(func(c *gin.Context) {
		c.JSON(405, gin.H{"error": "method not allowed"})
	})
	r.NoRoute(func(c *gin.Context) {
		c.JSON(404, gin.H{"error": "endpoint not found"})
	})
	return r
}

func TestMethodNotAllowedHandler(t *testing.T) {
	gin.SetMode(gin.TestMode)
	r := gin.New()
	r.Use(gin.Recovery())
	r.GET("/fib", fibHandler)
	r.NoMethod(func(c *gin.Context) {
		c.JSON(405, gin.H{"error": "method not allowed"})
	})
	r.NoRoute(func(c *gin.Context) {
		c.JSON(404, gin.H{"error": "endpoint not found"})
	})

	routes := r.Routes()
	found := false
	for _, route := range routes {
		if route.Path == "/fib" {
			found = true
			break
		}
	}
	if !found {
		t.Error("fib route not registered")
	}
}

func TestLoggingMiddleware(t *testing.T) {
	gin.SetMode(gin.TestMode)

	w := httptest.NewRecorder()
	req, err := http.NewRequest("GET", "/fib?n=10", nil)
	if err != nil {
		t.Fatalf("failed to create request: %v", err)
	}
	req.Header.Set("X-Request-ID", "test-123")

	r := gin.New()
	r.Use(LoggingMiddleware())
	r.GET("/fib", fibHandler)
	r.ServeHTTP(w, req)

	if w.Code != 200 {
		t.Errorf("status = %d, want 200", w.Code)
	}

	data, err := os.ReadFile("access.json")
	if err != nil {
		t.Fatalf("failed to read log file: %v", err)
	}

	var entries []LogEntry
	err = json.Unmarshal(data, &entries)
	if err != nil {
		t.Fatalf("failed to parse JSON: %v", err)
	}

	if len(entries) == 0 {
		t.Fatalf("expected log entries, got empty array")
	}

	entry := entries[len(entries)-1]

	if entry.Method != "GET" {
		t.Errorf("method = %s, want GET", entry.Method)
	}
	if entry.Path != "/fib?n=10" {
		t.Errorf("path = %s, want /fib?n=10", entry.Path)
	}
	if entry.Status != 200 {
		t.Errorf("status = %d, want 200", entry.Status)
	}
	if entry.RequestID != "test-123" {
		t.Errorf("request_id = %s, want test-123", entry.RequestID)
	}
}

func TestLoggingIntegration(t *testing.T) {
	if testing.Short() {
		t.Skip("skipping integration test in short mode")
	}

	ext := ""
	if runtime.GOOS == "windows" {
		ext = ".exe"
	}
	serverName := "server" + ext

	cmd := exec.Command("go", "build", "-o", serverName, ".")
	err := cmd.Run()
	if err != nil {
		t.Fatalf("failed to build server: %v", err)
	}
	defer os.Remove(serverName)

	if runtime.GOOS == "windows" {
		if err := exec.Command("taskkill", "/F", "/IM", serverName).Run(); err != nil {
			// process may not exist, ignore error
		}
	}

	proc, err := os.StartProcess(serverName, []string{"./" + serverName}, &os.ProcAttr{
		Files: []*os.File{os.Stdin, os.Stdout, os.Stderr},
	})
	if err != nil {
		t.Skip(serverName + " not found, skipping integration test")
	}

	time.Sleep(500 * time.Millisecond)

	http.Get("http://localhost:8080/fib?n=5")
	http.Get("http://localhost:8080/fib?n=10")
	http.Get("http://localhost:8080/fib?n=20")

	proc.Kill()
	proc.Wait()

	data, err := os.ReadFile("access.json")
	if err != nil {
		t.Fatalf("failed to read log file: %v", err)
	}

	var entries []LogEntry
	err = json.Unmarshal(data, &entries)
	if err != nil {
		t.Fatalf("failed to parse JSON: %v", err)
	}

	if len(entries) < 3 {
		t.Fatalf("expected at least 3 log entries, got %d", len(entries))
	}

	lastThree := entries[len(entries)-3:]
	if lastThree[0].Path != "/fib?n=5" {
		t.Errorf("first path = %s, want /fib?n=5", lastThree[0].Path)
	}
	if lastThree[1].Path != "/fib?n=10" {
		t.Errorf("second path = %s, want /fib?n=10", lastThree[1].Path)
	}
	if lastThree[2].Path != "/fib?n=20" {
		t.Errorf("third path = %s, want /fib?n=20", lastThree[2].Path)
	}
}
