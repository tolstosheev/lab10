package main

import (
	"encoding/json"
	"log"
	"os"
	"sync"
	"time"

	"github.com/gin-gonic/gin"
)

type LogEntry struct {
	Method    string `json:"method"`
	Path      string `json:"path"`
	Timestamp string `json:"timestamp"`
	Status    int    `json:"status"`
	Latency   string `json:"latency"`
	IP        string `json:"ip"`
	UserAgent string `json:"user_agent"`
	RequestID string `json:"request_id"`
	Response  string `json:"response,omitempty"`
}

var (
	logFileName = "access.json"
	logMutex    sync.Mutex
)

func InitLogging() {
	data, merr := json.MarshalIndent([]LogEntry{}, "", "  ")
	if merr != nil {
		log.Printf("logging: marshal error: %v", merr)
		return
	}
	werr := os.WriteFile(logFileName, data, 0644)
	if werr != nil {
		log.Printf("logging: write file error: %v", werr)
	}
}

type responseWriter struct {
	gin.ResponseWriter
	body []byte
}

func (w *responseWriter) Write(b []byte) (int, error) {
	w.body = append(w.body, b...)
	return w.ResponseWriter.Write(b)
}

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

		w := &responseWriter{ResponseWriter: c.Writer}
		c.Writer = w

		c.Next()

		latency := time.Since(start)
		status := w.Status()
		fullPath := path
		if query != "" {
			fullPath = path + "?" + query
		}

		entry := LogEntry{
			Method:    method,
			Path:      fullPath,
			Timestamp: time.Now().Format("2006-01-02 15:04:05"),
			Status:    status,
			Latency:   latency.String(),
			IP:        ip,
			UserAgent: ua,
			RequestID: requestID,
			Response:  string(w.body),
		}

		logMutex.Lock()
		defer logMutex.Unlock()

		data, err := os.ReadFile(logFileName)
		if err != nil {
			entries := []LogEntry{entry}
			data, merr := json.MarshalIndent(entries, "", "  ")
			if merr != nil {
				log.Printf("logging: marshal error: %v", merr)
				return
			}
			werr := os.WriteFile(logFileName, data, 0644)
			if werr != nil {
				log.Printf("logging: write file error: %v", werr)
			}
			return
		}

		var entries []LogEntry
		if len(data) > 0 {
			if err := json.Unmarshal(data, &entries); err != nil {
				entries = []LogEntry{}
			}
		}

		entries = append(entries, entry)

		data, err = json.MarshalIndent(entries, "", "  ")
		if err != nil {
			log.Printf("logging: marshal error: %v", err)
			return
		}

		err = os.WriteFile(logFileName, data, 0644)
		if err != nil {
			log.Printf("logging: write file error: %v", err)
			return
		}
	}
}
