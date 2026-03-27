# Prompt Log
## Задание 1: Сравнить скорость ответа FastAPI и Gin под нагрузкой (ab).
**Инструмент:** opencode (big-pickle).
### Промпт 1
**Промпт:** "Сравни скорость ответа FastAPI и Gin под нагрузкой. Серверы с эндпоинтом для вычисления простых чисел (решето Эратосфена). Код чистый без комментариев, тесты на обоих языках."

**Результат:** Создана структура проекта с двумя серверами (FastAPI + Gin) и скриптом бенчмарка через ab. Два сервера с идентичной логикой (решето Эратосфена). Go: table-driven тесты, обработка ошибок, gin.ReleaseMode. Python: pytest тесты, async endpoint, Query validation. Бенчмарк-скрипт с ab, автопоиск ab.exe, парсинг rps/latency. Все тесты проходят (Go: 8 passed, Python: 4 passed). Gin лидирует в бенчмарке (~98.1% быстрее FastAPI).

### Промпт 2
**Промпт:** "Улучши тестовое покрытие, добавь параметризацию в pytest, чтобы benchmark.py выводил результаты в отдельный JSON файл."

**Результат:** Python: добавлен @pytest.mark.parametrize для count_primes и test_primes_endpoint, добавлены edge cases (0, 1, 2, 10, 100, 1000, 1M). Go: расширены table-driven тесты, добавлен тест на million. Benchmark: добавлено сохранение результатов в benchmark_results.json с полями fastapi, gin, winner, speedup, убран вывод в консоль. Все тесты проходят (Go: 14 passed, Python: 11 passed).
