package main

import (
	"net/http"
	"strconv"

	"github.com/gin-gonic/gin"
)

func countPrimes(limit int) int {
	if limit < 2 {
		return 0
	}
	sieve := make([]bool, limit+1)
	for i := 2; i <= limit; i++ {
		sieve[i] = true
	}
	for i := 2; i*i <= limit; i++ {
		if sieve[i] {
			for j := i * i; j <= limit; j += i {
				sieve[j] = false
			}
		}
	}
	count := 0
	for i := 2; i <= limit; i++ {
		if sieve[i] {
			count++
		}
	}
	return count
}

func primesHandler(c *gin.Context) {
	limitStr := c.Query("limit")
	limit, err := strconv.Atoi(limitStr)
	if err != nil || limit < 1 {
		c.JSON(http.StatusBadRequest, gin.H{"error": "invalid limit parameter"})
		return
	}
	count := countPrimes(limit)
	c.JSON(http.StatusOK, gin.H{"count": count})
}

func main() {
	gin.SetMode(gin.ReleaseMode)
	r := gin.New()
	r.Use(gin.Recovery())
	r.GET("/primes", primesHandler)
	if err := r.Run(":8080"); err != nil {
		panic(err)
	}
}
