import pytest
from fastapi.testclient import TestClient
from main import app
import sort


client = TestClient(app)


class TestSortingAlgorithms:
    def test_quicksort_empty(self):
        assert sort.quicksort([]) == []

    def test_quicksort_single(self):
        assert sort.quicksort([1]) == [1]

    def test_quicksort_random(self):
        arr = [3, 1, 4, 1, 5, 9, 2, 6]
        result = sort.quicksort(arr)
        assert result == [1, 1, 2, 3, 4, 5, 6, 9]

    def test_quicksort_duplicates(self):
        arr = [2, 2, 2, 1, 1]
        result = sort.quicksort(arr)
        assert result == [1, 1, 2, 2, 2]

    def test_mergesort_empty(self):
        assert sort.mergesort([]) == []

    def test_mergesort_single(self):
        assert sort.mergesort([1]) == [1]

    def test_mergesort_random(self):
        arr = [3, 1, 4, 1, 5]
        result = sort.mergesort(arr)
        assert result == [1, 1, 3, 4, 5]

    def test_mergesort_duplicates(self):
        arr = [2, 2, 1, 1]
        result = sort.mergesort(arr)
        assert result == [1, 1, 2, 2]

    def test_heapsort_empty(self):
        assert sort.heapsort([]) == []

    def test_heapsort_single(self):
        assert sort.heapsort([1]) == [1]

    def test_heapsort_random(self):
        arr = [3, 1, 4, 1, 5]
        result = sort.heapsort(arr)
        assert result == [1, 1, 3, 4, 5]

    def test_bubblesort_empty(self):
        assert sort.bubblesort([]) == []

    def test_bubblesort_single(self):
        assert sort.bubblesort([1]) == [1]

    def test_bubblesort_random(self):
        arr = [3, 1, 2]
        result = sort.bubblesort(arr)
        assert result == [1, 2, 3]


class TestSortEndpoint:
    @pytest.mark.parametrize("algorithm", ["quicksort", "mergesort", "heapsort", "bubblesort", "builtinsort"])
    def test_sort_valid_algorithms(self, algorithm):
        response = client.get(f"/sort?size=10&algorithm={algorithm}")
        assert response.status_code == 200
        data = response.json()
        assert "sorted" in data
        assert "time_ms" in data
        assert "algorithm" in data
        assert "size" in data
        assert data["algorithm"] == algorithm
        assert data["size"] == 10
        assert len(data["sorted"]) == 10
        assert data["sorted"] == sorted(data["sorted"])

    @pytest.mark.parametrize("size", [1, 10, 100, 1000])
    def test_sort_different_sizes(self, size):
        response = client.get(f"/sort?size={size}&algorithm=quicksort")
        assert response.status_code == 200
        data = response.json()
        assert len(data["sorted"]) == size

    def test_sort_invalid_size(self):
        response = client.get("/sort?size=abc&algorithm=quicksort")
        assert response.status_code == 422

    def test_sort_invalid_algorithm(self):
        response = client.get("/sort?size=10&algorithm=invalid")
        assert response.status_code == 400

    def test_sort_negative_size(self):
        response = client.get("/sort?size=-1&algorithm=quicksort")
        assert response.status_code == 422

    def test_sort_zero_size(self):
        response = client.get("/sort?size=0&algorithm=quicksort")
        assert response.status_code == 422
