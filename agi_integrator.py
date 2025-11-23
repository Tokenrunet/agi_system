# agi_integrator.py

import os
import json
import requests
import subprocess
from pathlib import Path

# --- Конфигурация ---
# Укажите путь к корню вашего проекта
PROJECT_ROOT = Path("/Users/amur/Projects/agi_system")
OLLAMA_API_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL_NAME = "qwen3-coder:480b-cloud"
API_KEY = "d1567e3d14b941829be9ec30f8664286.1guyGfpAsxENvKEj-utE9zc6"
# --- Конец Конфигурации ---

def read_file(file_path):
    """Читает содержимое файла."""
    try:
        with open(PROJECT_ROOT / file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return f"Файл {file_path} не найден."
    except Exception as e:
        return f"Ошибка при чтении {file_path}: {e}"

def write_file(file_path, content):
    """Записывает содержимое в файл."""
    try:
        full_path = PROJECT_ROOT / file_path
        os.makedirs(full_path.parent, exist_ok=True) # Создает директории при необходимости
        with open(full_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return f"Файл {file_path} успешно записан."
    except Exception as e:
        return f"Ошибка при записи {file_path}: {e}"

def get_file_list():
    """Возвращает список файлов в проекте, исключая .venv, .git и __pycache__."""
    try:
        files = []
        for root, dirs, filenames in os.walk(PROJECT_ROOT):
             # Пропускаем системные и служебные папки
             # dirs[:] = [...] изменяет список dirs *на месте*, влияя на os.walk
             # ВАЖНО: проверьте, что '.venv' действительно находится в PROJECT_ROOT
             # и что это имя папки совпадает (оно чувствительно к регистру).
             # Если папка называется иначе (например, venv), измените здесь.
             dirs[:] = [d for d in dirs if d not in ['.git', '__pycache__', '.venv']]
             for filename in filenames:
                 filepath = os.path.relpath(os.path.join(root, filename), PROJECT_ROOT)
                 files.append(filepath)
        # Объединяем список файлов в одну строку с разделителем \n
        return "\n".join(files)
    except Exception as e:
        return f"Ошибка при получении списка файлов: {e}"

def query_ollama(prompt, system_prompt="Вы - помощник по программированию."):
    """Отправляет запрос к Ollama API."""
    headers = {
        "Content-Type": "application/json",
        # "Authorization": f"Bearer {API_KEY}" # Ollama обычно не требует Bearer токена, но если ваша настройка требует - раскомментируйте
    }
    data = {
        "model": OLLAMA_MODEL_NAME,
        "prompt": prompt,
        "system": system_prompt,
        "stream": False # Получаем полный ответ сразу
    }

    try:
        response = requests.post(OLLAMA_API_URL, headers=headers, json=data)
        response.raise_for_status() # Вызывает исключение для кодов ошибок HTTP
        result = response.json()
        return result.get('response', 'Ответ не найден в ответе Ollama.')
    except requests.exceptions.RequestException as e:
        return f"Ошибка при запросе к Ollama API: {e}"
    except Exception as e:
        return f"Неизвестная ошибка при запросе к Ollama: {e}"

def run_tests(test_script_path):
    """Запускает тестовый скрипт."""
    try:
        result = subprocess.run(
            ["python", str(PROJECT_ROOT / test_script_path)],
            capture_output=True,
            text=True,
            cwd=PROJECT_ROOT
        )
        return f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}\nReturn Code: {result.returncode}"
    except Exception as e:
        return f"Ошибка при запуске тестов {test_script_path}: {e}"

# Дополнительная функция для обработки команд
def process_command(command_text):
    """Простой парсер команд."""
    command_text = command_text.strip()
    if command_text.startswith("Прочитай "):
        file_path = command_text[len("Прочитай "):].strip()
        return read_file(file_path)
    elif command_text.startswith("Запиши в "):
        # Формат: Запиши в путь/к/файлу
        # Следующая строка - содержимое
        lines = command_text.split('\n', 1)
        if len(lines) < 2:
             return "Ошибка: Команда 'Запиши в' требует путь к файлу и новое содержимое."
        file_path = lines[0][len("Запиши в "):].strip()
        content = lines[1]
        return write_file(file_path, content)
    elif command_text == "Список файлов":
        return get_file_list()
    elif command_text.startswith("Анализ "):
        prompt = command_text[len("Анализ "):].strip()
        full_prompt = f"{prompt}\n\nФайлы проекта:\n{get_file_list()}"
        return query_ollama(full_prompt)
    else:
        # Если команда не распознана, отправляем как запрос к Ollama
        return query_ollama(command_text)

# Эта часть кода выполнится, только если файл запускается напрямую
# if __name__ == "__main__":
#     print("Интеграционный скрипт AGI запущен.")
#     print("Доступные команды: read_file, write_file, get_file_list, query_ollama, run_tests")
#     # Пример вызова query_ollama
#     sample_prompt = "Проанализируй следующую структуру проекта Python и кратко опиши её основные компоненты: " + get_file_list()
#     analysis_result = query_ollama(sample_prompt, "Вы - помощник по анализу кода на Python.")
#     print("\nРезультат анализа от Ollama:")
#     print(analysis_result)