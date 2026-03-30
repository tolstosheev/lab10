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

---

## Задание 2: Swagger для FastAPI и OpenAPI для Gin

Добавление документации API с использованием Swagger UI (FastAPI) и OpenAPI (Gin).

### Структура
```
task2_swagger_openapi/
├── gin_server/           # Go сервер (Gin)
│   ├── main.go
│   ├── main_test.go
│   ├── go.mod
│   ├── go.sum
│   └── docs/             # Сгенерированная swagger документация
└── fastapi_server/       # Python сервер (FastAPI)
    ├── main.py
    ├── test_main.py
    └── requirements.txt
```

### Эндпоинты

**FastAPI:**
- `GET /hello?name=World` - приветствие (параметр name опционален, по умолчанию World)
- `GET /docs` - Swagger UI
- `GET /openapi.json` - OpenAPI спецификация

**Gin:**
- `GET /hello?name=World` - приветствие (параметр name опционален, по умолчанию World)
- `GET /swagger/*any` - Swagger UI
- `GET /swagger/doc.json` - OpenAPI спецификация

### Запуск тестов

**Go:**
```bash
cd task2_swagger_openapi/gin_server
go test ./...
```

**Python:**
```bash
cd task2_swagger_openapi/fastapi_server
pytest
```

---

## Задание 3: Middleware для логирования в Go

Добавление middleware для логирования HTTP-запросов в Gin с выводом в JSON файл.

### Структура
```
task3_logging/
├── main.go           # Сервер с эндпоинтом /fib
├── main_test.go      # Тесты
├── logging.go        # Middleware для логирования
├── go.mod
└── go.sum
```

### Эндпоинт

- `GET /fib?n=10` — возвращает n-е число Фибоначчи (0-92)

### Запуск

```bash
cd task3_logging
go run .
```

### Тесты
```bash
cd task3_logging
go test ./...
```

### Результат логирования

После запуска тестов создаётся файл `access.json` с массивом всех HTTP-запросов.

---

## Задание 4: Тесты производительности и сравнение потребления памяти

Сравнение производительности и потребления памяти между FastAPI и Gin с использованием сортировки массивов.

### Структура
```
task4_performance_profiling/
├── benchmark.py              # Скрипт профилирования
├── benchmark_results.json   # Результаты
├── gin_server/              # Go сервер (Gin)
│   ├── main.go            # Эндпоинты /sort и /memory
│   ├── sort.go            # Алгоритмы сортировки
│   ├── main_test.go       # Table-driven тесты
│   ├── go.mod
│   └── go.sum
└── fastapi_server/         # Python сервер (FastAPI)
    ├── main.py            # Эндпоинт /sort
    ├── sort.py            # Алгоритмы сортировки
    ├── test_main.py       # Pytest тесты
    └── requirements.txt
```

### Эндпоинты

**Оба сервера:**
- `GET /sort?size=100&algorithm=quicksort` — сортировка массива
- `GET /memory` (только Gin) — потребление памяти

**Параметры:**
- `size`: размер массива (100, 500, 1000, 2000, 5000)
- `algorithm`: quicksort, mergesort, heapsort, bubblesort

### Запуск тестов

**Go:**
```bash
cd task4_performance_profiling/gin_server
go test ./...
```

**Python:**
```bash
cd task4_performance_profiling/fastapi_server
pytest
```

### Запуск профилирования
```bash
cd task4_performance_profiling
python benchmark.py
```

### Результаты профилирования
- Gin: ~5.6ms avg, 269 rps, 18MB memory
- FastAPI: ~640ms avg, 2.8 rps, 53MB memory
- Gin быстрее на 99.1% и использует в 3 раза меньше памяти

---

## Задание 5: API-шлюз с микросервисами и дашборд

Создание API-шлюза на Go (Gin) с маршрутизацией к микросервисам на Python (FastAPI) и Go.

### Структура
```
task5_api_gateway/
├── gateway/              # API-шлюз (Go/Gin)
│   ├── main.go           # Проксирование + health check
│   ├── main_test.go      # Тесты
│   ├── go.mod
│   └── go.sum
├── user-service/         # Микросервис пользователей (Python/FastAPI)
│   ├── main.py
│   ├── test_main.py
│   ├── test_db.py
│   └── requirements.txt
├── product-service/      # Микросервис товаров (Python/FastAPI)
│   ├── main.py
│   ├── test_main.py
│   ├── test_db.py
│   └── requirements.txt
├── order-service/        # Микросервис заказов (Go/Gin)
│   ├── main.go
│   ├── main_test.go
│   ├── db_test.go
│   ├── go.mod
│   └── go.sum
└── dashboard/            # Дашборд (Flask)
    ├── main.py
    └── templates/
        └── index.html
```

### Эндпоинты

**Gateway (port 8000):**
- `GET /gateway/health` — статус всех сервисов
- `GET /gateway/stats` — статистика запросов
- `GET /api/users` — список пользователей
- `GET /api/products` — список товаров
- `GET /api/orders` — список заказов
- `POST /api/orders` — создать заказ

**User Service (port 8001):**
- `GET /users` — список пользователей
- `GET /users/:id` — получить пользователя
- `POST /users` — создать пользователя
- `DELETE /users/:id` — удалить пользователя
- `GET /health` — статус сервиса

**Product Service (port 8002):**
- `GET /products` — список товаров
- `GET /products/:id` — получить товар
- `POST /products` — создать товар
- `GET /health` — статус сервиса

**Order Service (port 8003):**
- `GET /orders` — список заказов
- `GET /orders/:id` — получить заказ
- `POST /orders` — создать заказ
- `GET /health` — статус сервиса

**Dashboard (port 5000):**
- `GET /` — веб-интерфейс (только чтение)

### Запуск сервисов

```bash
# User Service
cd task5_api_gateway/user-service
python -m uvicorn main:app --host 0.0.0.0 --port 8001

# Product Service
cd task5_api_gateway/product-service
python -m uvicorn main:app --host 0.0.0.0 --port 8002

# Order Service
cd task5_api_gateway/order-service
go run .

# Gateway
cd task5_api_gateway/gateway
go run .

# Dashboard
cd task5_api_gateway/dashboard
python main.py
```

### Запуск тестов

**Go:**
```bash
cd task5_api_gateway/gateway
go test ./...

cd task5_api_gateway/order-service
go test ./...
```

**Python:**
```bash
cd task5_api_gateway/user-service
pytest

cd task5_api_gateway/product-service
pytest
```

### Защита БД
- `*.db` в .gitignore
- Переменная окружения `DB_PATH` для изоляции
- Тесты используют отдельные БД (test_*.db)

### Тесты
- Go: 12 passed (gateway 4 + order-service 8)
- Python: 21 passed (user-service 12 + product-service 9)
- **Всего: 33 теста**
