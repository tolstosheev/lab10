# Lab 10
## Толстошеев Д. О. студент группы 220032-11. Вариант: 6. Сложность: повышенная.
## Задание 1: Сравнение FastAPI и Gin под нагрузкой

Сравнение производительности веб-фреймворков FastAPI (Python) и Gin (Go) с использованием Apache Bench.

### Структура
```
task1_api_benchmark/
├── benchmark.py           # Скрипт запуска бенчмарков
├── benchmark_results.json # Результаты бенчмарка
├── gin_server/           # Go сервер (Gin)
│   ├── main.go
│   ├── main_test.go
│   ├── go.mod
│   └── go.sum
└── fastapi_server/       # Python сервер (FastAPI)
    ├── main.py
    ├── test_main.py
    └── requirements.txt
```

### Запуск тестов

**Go:**
```bash
cd task1_api_benchmark/gin_server
go test ./...
```

**Python:**
```bash
cd task1_api_benchmark/fastapi_server
pytest
```

### Запуск бенчмарка
```bash
cd task1_api_benchmark
python benchmark.py
```

### Результаты бенчмарка
См. `task1_api_benchmark/benchmark_results.json`
