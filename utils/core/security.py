import os
import secrets
import hashlib
from datetime import datetime, timedelta
import json
import logging

logger = logging.getLogger(__name__)


class APIAuthManager:
    def __init__(self, keys_file="data/api_keys.json"):
        self.keys_file = keys_file
        self._ensure_keys_file()
        self.api_keys = self._load_api_keys()

    def _ensure_keys_file(self):
        """Создает файл API ключей если не существует"""
        if not os.path.exists(self.keys_file):
            os.makedirs(os.path.dirname(self.keys_file), exist_ok=True)
            # Создаем дефолтный ключ для разработки
            default_key = self._generate_api_key()
            default_data = {
                "keys": {
                    default_key: {
                        "name": "Development Key",
                        "created": datetime.now().isoformat(),
                        "last_used": None,
                        "is_active": True,
                        "rate_limit": 1000,  # запросов в час
                        "permissions": ["read", "write", "admin"]
                    }
                },
                "metadata": {
                    "created": datetime.now().isoformat(),
                    "version": "1.0"
                }
            }
            self._save_keys(default_data)
            logger.info(f"🔑 Created default API key: {default_key}")

    def _generate_api_key(self):
        """Генерирует новый API ключ"""
        return f"agi_{secrets.token_urlsafe(32)}"

    def _load_api_keys(self):
        """Загружает API ключи из файла"""
        try:
            with open(self.keys_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading API keys: {e}")
            return {"keys": {}, "metadata": {}}

    def _save_keys(self, data):
        """Сохраняет API ключи в файл"""
        try:
            with open(self.keys_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"Error saving API keys: {e}")

    def validate_api_key(self, api_key):
        """Проверяет валидность API ключа"""
        if api_key not in self.api_keys.get("keys", {}):
            return False

        key_data = self.api_keys["keys"][api_key]

        # Проверяем активность ключа
        if not key_data.get("is_active", True):
            return False

        # Обновляем время последнего использования
        key_data["last_used"] = datetime.now().isoformat()
        self._save_keys(self.api_keys)

        return True

    def get_key_permissions(self, api_key):
        """Возвращает права доступа для ключа"""
        if api_key in self.api_keys.get("keys", {}):
            return self.api_keys["keys"][api_key].get("permissions", [])
        return []

    def create_api_key(self, name, permissions=None, rate_limit=100):
        """Создает новый API ключ"""
        if permissions is None:
            permissions = ["read"]

        new_key = self._generate_api_key()

        self.api_keys["keys"][new_key] = {
            "name": name,
            "created": datetime.now().isoformat(),
            "last_used": None,
            "is_active": True,
            "rate_limit": rate_limit,
            "permissions": permissions
        }

        self._save_keys(self.api_keys)
        logger.info(f"🔑 Created new API key for: {name}")
        return new_key

    def revoke_api_key(self, api_key):
        """Отзывает API ключ"""
        if api_key in self.api_keys.get("keys", {}):
            self.api_keys["keys"][api_key]["is_active"] = False
            self._save_keys(self.api_keys)
            logger.info(f"🔑 Revoked API key: {api_key}")
            return True
        return False

    def get_keys_list(self):
        """Возвращает список всех API ключей (без самих ключей)"""
        keys_info = []
        for key, data in self.api_keys.get("keys", {}).items():
            keys_info.append({
                "name": data["name"],
                "created": data["created"],
                "last_used": data["last_used"],
                "is_active": data["is_active"],
                "rate_limit": data["rate_limit"],
                "permissions": data["permissions"]
            })
        return keys_info


class RequestLogger:
    def __init__(self, log_file="data/request_log.json"):
        self.log_file = log_file

    def log_request(self, endpoint, method, api_key, ip_address, user_agent, status_code):
        """Логирует запрос"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "endpoint": endpoint,
            "method": method,
            "api_key": api_key[:8] + "..." if api_key else "unauthorized",
            "ip_address": ip_address,
            "user_agent": user_agent[:100] if user_agent else "",
            "status_code": status_code
        }

        try:
            # Простое логирование - в production используйте профессиональное решение
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry) + '\n')
        except Exception as e:
            logger.error(f"Error logging request: {e}")


class RateLimiter:
    def __init__(self):
        self.request_counts = {}

    def check_rate_limit(self, api_key, endpoint):
        """Проверяет rate limiting для ключа и эндпоинта"""
        # Базовая реализация - в production используйте Redis
        current_time = datetime.now()
        hour_key = f"{api_key}:{endpoint}:{current_time.strftime('%Y-%m-%d-%H')}"

        if hour_key not in self.request_counts:
            self.request_counts[hour_key] = 0

        self.request_counts[hour_key] += 1

        # Получаем лимит для ключа (заглушка)
        rate_limit = 100  # По умолчанию

        return self.request_counts[hour_key] <= rate_limit


# Глобальные экземпляры
auth_manager = APIAuthManager()
request_logger = RequestLogger()
rate_limiter = RateLimiter()