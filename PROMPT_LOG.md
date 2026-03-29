# Prompt Log
## Задание 1: Сравнить скорость ответа FastAPI и Gin под нагрузкой (ab).
**Инструмент:** opencode (big-pickle).
### Промпт 1
**Промпт:** "Сравни скорость ответа FastAPI и Gin под нагрузкой. Серверы с эндпоинтом для вычисления простых чисел (решето Эратосфена). Код чистый без комментариев, тесты на обоих языках."

**Результат:** Создана структура проекта с двумя серверами (FastAPI + Gin) и скриптом бенчмарка через ab. Два сервера с идентичной логикой (решето Эратосфена). Go: table-driven тесты, обработка ошибок, gin.ReleaseMode. Python: pytest тесты, async endpoint, Query validation. Бенчмарк-скрипт с ab, автопоиск ab.exe, парсинг rps/latency. Все тесты проходят (Go: 8 passed, Python: 4 passed). Gin лидирует в бенчмарке (~98.1% быстрее FastAPI).

### Промпт 2
**Промпт:** "Улучши тестовое покрытие, добавь параметризацию в pytest, чтобы benchmark.py выводил результаты в отдельный JSON файл."

**Результат:** Python: добавлен @pytest.mark.parametrize для count_primes и test_primes_endpoint, добавлены edge cases (0, 1, 2, 10, 100, 1000, 1M). Go: расширены table-driven тесты, добавлен тест на million. Benchmark: добавлено сохранение результатов в benchmark_results.json с полями fastapi, gin, winner, speedup, убран вывод в консоль. Все тесты проходят (Go: 15 passed, Python: 11 passed).

### Итого
- Количество промптов: 2
- Что пришлось исправлять вручную: Устанавливал Apache (Apache Lounge) для получения ab.exe. Вручную запускал `go mod tidy` для загрузки gin и зависимостей. Делал код чище, убирал неиспользуемые импорты.
- Время: ~60 мин (проблемы с установкой Apache и зависимостей)

---

## Задание 2: Swagger для FastAPI и OpenAPI для Gin
**Инструмент:** opencode (big-pickle).
### Промпт 1
**Промпт:** "Добавь Swagger для FastAPI и OpenAPI для Gin. Два эндпоинта: /hello (возвращает Hello) и /hello?name= (возвращает Hello, name)."

**Результат:** FastAPI: добавлены metadata (title, version, description), эндпоинты /hello, /docs, /openapi.json. Gin: добавлена библиотека gin-swagger v1.3.3 с swag init, эндпоинты /hello, /swagger/*, /swagger/doc.json. Тесты на обоих языках проверяют эндпоинты и документацию. Все тесты проходят (Go: 3 passed, Python: 4 passed). Требуется реализовать: обработка ошибок 404 для несуществующих эндпоинтов, 400 для невалидных параметров.

### Промпт 2
**Промпт:** "Улучши тестовое покрытие. Для Python добавь параметризацию в pytest, проверку swagger_ui, openapi_json, ошибок 404/405. Для Go добавь table-driven тесты, проверку swagger документации, ошибок 404/405. Обработка ошибок 404 и 405 в Gin."

**Результат:** FastAPI: добавлена параметризация pytest (@pytest.mark.parametrize для name, path, method), тесты на swagger_ui, openapi_json, ошибки 404/405. Gin: добавлена обработка ошибок 404 (r.NoRoute) и 405 (r.NoMethod), table-driven тесты для hello, 404 ошибок, swagger документации. Все тесты проходят (Go: 13 passed, Python: 14 passed).

### Итого
- Количество промптов: 2
- Что пришлось исправлять вручную: Установка gin-swagger (`go get -u github.com/swaggo/gin-swagger` и `go get -u github.com/swaggo/swag/cmd/swag`). Перезапуск `swag init` после добавления аннотаций. Добавление `r.Use(gin.Recovery())` перед регистрацией маршрутов.
- Время: ~30 мин

---

## Задание 3: Middleware для логирования в Go
**Инструмент:** opencode (big-pickle)

### Промпт 1
**Промпт:** "Создай middleware для логирования HTTP-запросов в Gin. Логировать: метод, путь, timestamp, статус, latency, IP клиента, User-Agent, X-Request-ID. Эндпоинт: вычисление n-го числа Фибоначчи (/fib?n=10). Table-driven тесты в Go."

**Результат:** Создан подпроект task3_logging с Gin-сервером. Middleware логирует все указанные поля. Эндпоинт /fib принимает n (0-92), возвращает число Фибоначчи. Table-driven тесты: TestFibonacci и TestFibHandler. Тесты проходят. Логирование осуществляется в консоль.