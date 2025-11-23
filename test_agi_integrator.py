# test_agi_integrator.py

import sys
from pathlib import Path

# Добавляем путь к проекту, чтобы можно было импортировать agi_integrator
sys.path.insert(0, str(Path("/Users/amur/Projects/agi_system").resolve()))

# Импортируем функции из agi_integrator.py
from agi_integrator import get_file_list, process_command, query_ollama

def test_get_file_list():
    print("--- Тест: get_file_list ---")
    result = get_file_list()
    print("Тип результата:", type(result))
    print("Длина результата:", len(result))
    print("Содержит .venv?", ".venv" in result)
    print("Содержит api/server.py?", "api/server.py" in result)
    print("Первые 500 символов (или до конца):")
    print(repr(result[:500])) # repr показывает \n и другие спецсимволы
    print("Последние 500 символов (или от начала):")
    print(repr(result[-500:]))
    print("--------------------------\n")

def test_process_command_list():
    print("--- Тест: process_command('Список файлов') ---")
    result = process_command("Список файлов")
    print("Тип результата:", type(result))
    print("Длина результата:", len(result))
    print("Содержит .venv?", ".venv" in result)
    print("Содержит api/server.py?", "api/server.py" in result)
    print("Первые 500 символов (или до конца):")
    print(repr(result[:500]))
    print("Последние 500 символов (или от начала):")
    print(repr(result[-500:]))
    print("--------------------------\n")

def test_query_ollama():
    print("--- Тест: query_ollama (простой тест) ---")
    # Попробуем короткий запрос
    try:
        result = query_ollama("Привет, как дела?", "Ты помощник.")
        print("Ответ Ollama (первые 100 символов):", result[:100])
    except Exception as e:
        print(f"Ошибка при запросе к Ollama: {e}")
    print("--------------------------\n")

if __name__ == "__main__":
    print("Запуск тестов для agi_integrator.py...\n")
    test_get_file_list()
    test_process_command_list()
    test_query_ollama()
    print("Тесты завершены.")
