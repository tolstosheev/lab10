package main

import (
	"log"
	"time"

	"github.com/gin-gonic/gin"
)

func LoggingMiddleware() gin.HandlerFunc {
	return func(c *gin.Context) {
		start := time.Now()
		path := c.Request.URL.Path
		query := c.Request.URL.RawQuery
		method := c.Request.Method
		ip := c.ClientIP()
		ua := c.Request.UserAgent()
		requestID := c.GetHeader("X-Request-ID")
		if requestID == "" {
			requestID = "-"
		}

		c.Next()

		latency := time.Since(start)
		status := c.Writer.Status()
		fullPath := path
		if query != "" {
			fullPath = path + "?" + query
		}

		log.Printf("%s | %s | %s | status=%d | latency=%s | ip=%s | ua=%s | request_id=%s",
			method, fullPath, time.Now().Format("2006-01-02 15:04:05"), status, latency, ip, ua, requestID)
	}
}
