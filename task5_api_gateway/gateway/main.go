package main

import (
	"fmt"
	"io"
	"log"
	"net/http"
	"strings"
	"sync/atomic"
	"time"

	"github.com/gin-gonic/gin"
)

type Stats struct {
	Requests     uint64 `json:"requests"`
	HealthChecks uint64 `json:"health_checks"`
	Errors       uint64 `json:"errors"`
}

var stats Stats

type ServiceHealth struct {
	Name    string `json:"name"`
	URL     string `json:"url"`
	Status  string `json:"status"`
	Latency string `json:"latency"`
}

func proxyHandler(serviceURL string) gin.HandlerFunc {
	return func(c *gin.Context) {
		atomic.AddUint64(&stats.Requests, 1)

		path := strings.TrimPrefix(c.Request.URL.Path, "/api")
		url := serviceURL + path
		if c.Request.URL.RawQuery != "" {
			url += "?" + c.Request.URL.RawQuery
		}

		req, err := http.NewRequest(c.Request.Method, url, c.Request.Body)
		if err != nil {
			atomic.AddUint64(&stats.Errors, 1)
			c.JSON(http.StatusInternalServerError, gin.H{"error": "failed to create request"})
			return
		}

		req.Header = c.Request.Header.Clone()

		client := &http.Client{Timeout: 10 * time.Second}
		resp, err := client.Do(req)
		if err != nil {
			atomic.AddUint64(&stats.Errors, 1)
			c.JSON(http.StatusBadGateway, gin.H{"error": "service unavailable"})
			return
		}
		defer resp.Body.Close()

		c.Header("Content-Type", resp.Header.Get("Content-Type"))
		c.Status(resp.StatusCode)

		body, err := io.ReadAll(resp.Body)
		if err != nil {
			atomic.AddUint64(&stats.Errors, 1)
			c.JSON(http.StatusInternalServerError, gin.H{"error": "failed to read response"})
			return
		}
		c.Data(resp.StatusCode, resp.Header.Get("Content-Type"), body)
	}
}

func healthHandler(c *gin.Context) {
	atomic.AddUint64(&stats.HealthChecks, 1)

	services := []ServiceHealth{
		{Name: "user-service", URL: "http://localhost:8001", Status: "unknown", Latency: "0ms"},
		{Name: "product-service", URL: "http://localhost:8002", Status: "unknown", Latency: "0ms"},
		{Name: "order-service", URL: "http://localhost:8003", Status: "unknown", Latency: "0ms"},
	}

	for i := range services {
		start := time.Now()
		resp, err := http.Get(services[i].URL + "/health")
		latency := time.Since(start)

		if err != nil {
			services[i].Status = "down"
		} else {
			defer resp.Body.Close()
			if resp.StatusCode == http.StatusOK {
				services[i].Status = "healthy"
			} else {
				services[i].Status = "unhealthy"
			}
		}
		services[i].Latency = latency.String()
	}

	c.JSON(http.StatusOK, gin.H{
		"gateway":  "healthy",
		"services": services,
	})
}

func statsHandler(c *gin.Context) {
	c.JSON(http.StatusOK, gin.H{
		"requests":     atomic.LoadUint64(&stats.Requests),
		"healthchecks": atomic.LoadUint64(&stats.HealthChecks),
		"errors":       atomic.LoadUint64(&stats.Errors),
	})
}

func loggingMiddleware() gin.HandlerFunc {
	return func(c *gin.Context) {
		start := time.Now()
		path := c.Request.URL.Path
		method := c.Request.Method

		c.Next()

		latency := time.Since(start)
		status := c.Writer.Status()

		fmt.Printf("[%s] %s %s %d %v\n",
			time.Now().Format("2006-01-02 15:04:05"),
			method,
			path,
			status,
			latency,
		)
	}
}

func main() {
	gin.SetMode(gin.ReleaseMode)
	r := gin.New()
	r.Use(gin.Recovery())
	r.Use(loggingMiddleware())

	r.GET("/gateway/health", healthHandler)
	r.GET("/gateway/stats", statsHandler)

	r.GET("/api/users", proxyHandler("http://localhost:8001"))
	r.GET("/api/users/:id", proxyHandler("http://localhost:8001"))

	r.GET("/api/products", proxyHandler("http://localhost:8002"))
	r.GET("/api/products/:id", proxyHandler("http://localhost:8002"))

	r.GET("/api/orders", proxyHandler("http://localhost:8003"))
	r.GET("/api/orders/:id", proxyHandler("http://localhost:8003"))
	r.POST("/api/orders", proxyHandler("http://localhost:8003"))

	r.NoRoute(func(c *gin.Context) {
		c.JSON(http.StatusNotFound, gin.H{"error": "endpoint not found"})
	})
	r.NoMethod(func(c *gin.Context) {
		c.JSON(http.StatusMethodNotAllowed, gin.H{"error": "method not allowed"})
	})

	log.Println("API Gateway starting on :8000")
	if err := r.Run(":8000"); err != nil {
		panic(err)
	}
}
