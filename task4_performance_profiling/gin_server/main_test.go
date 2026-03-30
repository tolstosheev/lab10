package main

import (
	"net/http"
	"net/http/httptest"
	"strconv"
	"testing"

	"github.com/gin-gonic/gin"
)

func TestQuickSort(t *testing.T) {
	tests := []struct {
		name     string
		input    []int
		expected []int
	}{
		{"empty", []int{}, []int{}},
		{"single", []int{1}, []int{1}},
		{"already sorted", []int{1, 2, 3, 4, 5}, []int{1, 2, 3, 4, 5}},
		{"reverse sorted", []int{5, 4, 3, 2, 1}, []int{1, 2, 3, 4, 5}},
		{"random", []int{3, 1, 4, 1, 5, 9, 2, 6}, []int{1, 1, 2, 3, 4, 5, 6, 9}},
		{"duplicates", []int{2, 2, 2, 1, 1}, []int{1, 1, 2, 2, 2}},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			result := QuickSort(tt.input)
			for i := range result {
				if result[i] != tt.expected[i] {
					t.Errorf("QuickSort(%v) = %v, want %v", tt.input, result, tt.expected)
					return
				}
			}
		})
	}
}

func TestMergeSort(t *testing.T) {
	tests := []struct {
		name     string
		input    []int
		expected []int
	}{
		{"empty", []int{}, []int{}},
		{"single", []int{1}, []int{1}},
		{"random", []int{3, 1, 4, 1, 5}, []int{1, 1, 3, 4, 5}},
		{"duplicates", []int{2, 2, 1, 1}, []int{1, 1, 2, 2}},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			result := MergeSort(tt.input)
			for i := range result {
				if result[i] != tt.expected[i] {
					t.Errorf("MergeSort(%v) = %v, want %v", tt.input, result, tt.expected)
					return
				}
			}
		})
	}
}

func TestHeapSort(t *testing.T) {
	tests := []struct {
		name     string
		input    []int
		expected []int
	}{
		{"empty", []int{}, []int{}},
		{"single", []int{1}, []int{1}},
		{"random", []int{3, 1, 4, 1, 5}, []int{1, 1, 3, 4, 5}},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			result := HeapSort(tt.input)
			for i := range result {
				if result[i] != tt.expected[i] {
					t.Errorf("HeapSort(%v) = %v, want %v", tt.input, result, tt.expected)
					return
				}
			}
		})
	}
}

func TestBubbleSort(t *testing.T) {
	tests := []struct {
		name     string
		input    []int
		expected []int
	}{
		{"empty", []int{}, []int{}},
		{"single", []int{1}, []int{1}},
		{"random", []int{3, 1, 2}, []int{1, 2, 3}},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			result := BubbleSort(tt.input)
			for i := range result {
				if result[i] != tt.expected[i] {
					t.Errorf("BubbleSort(%v) = %v, want %v", tt.input, result, tt.expected)
					return
				}
			}
		})
	}
}

func TestSortHandler(t *testing.T) {
	router := setupRouter()

	tests := []struct {
		name       string
		size       string
		algorithm  string
		wantStatus int
	}{
		{"valid quicksort", "10", "quicksort", http.StatusOK},
		{"valid mergesort", "10", "mergesort", http.StatusOK},
		{"valid heapsort", "10", "heapsort", http.StatusOK},
		{"valid bubblesort", "10", "bubblesort", http.StatusOK},
		{"invalid size", "abc", "quicksort", http.StatusBadRequest},
		{"invalid algorithm", "10", "invalid", http.StatusBadRequest},
		{"negative size", "-1", "quicksort", http.StatusBadRequest},
		{"zero size", "0", "quicksort", http.StatusBadRequest},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			url := "/sort?size=" + tt.size + "&algorithm=" + tt.algorithm
			req, err := http.NewRequest("GET", url, nil)
			if err != nil {
				t.Fatalf("failed to create request: %v", err)
			}
			w := httptest.NewRecorder()
			router.ServeHTTP(w, req)

			if w.Code != tt.wantStatus {
				t.Errorf("got status %d, want %d", w.Code, tt.wantStatus)
			}
		})
	}
}

func TestSortHandlerLargeInput(t *testing.T) {
	router := setupRouter()
	arrSize := 10000

	req, err := http.NewRequest("GET", "/sort?size="+strconv.Itoa(arrSize)+"&algorithm=quicksort", nil)
	if err != nil {
		t.Fatalf("failed to create request: %v", err)
	}
	w := httptest.NewRecorder()
	router.ServeHTTP(w, req)

	if w.Code != http.StatusOK {
		t.Errorf("got status %d, want %d", w.Code, http.StatusOK)
	}
}

func setupRouter() *gin.Engine {
	gin.SetMode(gin.TestMode)
	r := gin.New()
	r.GET("/sort", sortHandler)
	r.NoRoute(func(c *gin.Context) {
		c.JSON(http.StatusNotFound, gin.H{"error": "not found"})
	})
	r.NoMethod(func(c *gin.Context) {
		c.JSON(http.StatusMethodNotAllowed, gin.H{"error": "method not allowed"})
	})
	return r
}
