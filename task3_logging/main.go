package main

import (
	"net/http"
	"strconv"

	"github.com/gin-gonic/gin"
)

func fibonacci(n int) int {
	if n <= 1 {
		return n
	}
	a, b := 0, 1
	for i := 2; i <= n; i++ {
		a, b = b, a+b
	}
	return b
}

func fibHandler(c *gin.Context) {
	nStr := c.Query("n")
	n, err := strconv.Atoi(nStr)
	if err != nil || n < 0 || n > 92 {
		c.JSON(http.StatusBadRequest, gin.H{"error": "invalid n parameter (0-92)"})
		return
	}
	result := fibonacci(n)
	c.JSON(http.StatusOK, gin.H{"result": result})
}

func main() {
	InitLogging()
	gin.SetMode(gin.ReleaseMode)
	r := gin.New()
	r.Use(gin.Recovery())
	r.Use(LoggingMiddleware())
	r.GET("/fib", fibHandler)
	r.NoMethod(func(c *gin.Context) {
		c.JSON(405, gin.H{"error": "method not allowed"})
	})
	r.NoRoute(func(c *gin.Context) {
		c.JSON(404, gin.H{"error": "endpoint not found"})
	})
	if err := r.Run(":8080"); err != nil {
		panic(err)
	}
}
