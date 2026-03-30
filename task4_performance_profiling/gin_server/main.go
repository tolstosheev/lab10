package main

import (
	"net/http"
	"runtime"
	"strconv"
	"time"

	"github.com/gin-gonic/gin"
)

type SortResponse struct {
	Sorted    []int   `json:"sorted"`
	TimeMs    float64 `json:"time_ms"`
	Algorithm string  `json:"algorithm"`
	Size      int     `json:"size"`
}

func sortHandler(c *gin.Context) {
	sizeStr := c.Query("size")
	algorithm := c.Query("algorithm")

	size, err := strconv.Atoi(sizeStr)
	if err != nil || size < 1 {
		c.JSON(http.StatusBadRequest, gin.H{"error": "invalid size parameter"})
		return
	}

	if algorithm == "" {
		algorithm = "quicksort"
	}

	validAlgorithms := map[string]bool{
		"quicksort":   true,
		"mergesort":   true,
		"heapsort":    true,
		"bubblesort":  true,
		"builtinsort": true,
	}

	if !validAlgorithms[algorithm] {
		c.JSON(http.StatusBadRequest, gin.H{"error": "invalid algorithm"})
		return
	}

	arr := GenerateRandomArray(size)

	start := time.Now()
	var sorted []int
	switch algorithm {
	case "quicksort":
		sorted = QuickSort(arr)
	case "mergesort":
		sorted = MergeSort(arr)
	case "heapsort":
		sorted = HeapSort(arr)
	case "bubblesort":
		sorted = BubbleSort(arr)
	case "builtinsort":
		sorted = BuiltInSort(arr)
	}
	elapsed := time.Since(start)

	response := SortResponse{
		Sorted:    sorted,
		TimeMs:    float64(elapsed.Microseconds()) / 1000.0,
		Algorithm: algorithm,
		Size:      size,
	}

	c.JSON(http.StatusOK, response)
}

func memoryHandler(c *gin.Context) {
	var m runtime.MemStats
	runtime.ReadMemStats(&m)
	c.JSON(http.StatusOK, gin.H{
		"heap_alloc_kb":  m.HeapAlloc / 1024,
		"total_alloc_kb": m.TotalAlloc / 1024,
		"sys_kb":         m.Sys / 1024,
	})
}

func main() {
	gin.SetMode(gin.ReleaseMode)
	r := gin.New()
	r.Use(gin.Recovery())
	r.GET("/sort", sortHandler)
	r.GET("/memory", memoryHandler)
	r.NoRoute(func(c *gin.Context) {
		c.JSON(http.StatusNotFound, gin.H{"error": "not found"})
	})
	r.NoMethod(func(c *gin.Context) {
		c.JSON(http.StatusMethodNotAllowed, gin.H{"error": "method not allowed"})
	})
	if err := r.Run(":8080"); err != nil {
		panic(err)
	}
}
