"""
Производственная конфигурация AGI системы
"""


class ProductionConfig:
    """Класс конфигурации для production окружения"""

    # Flask настройки
    SECRET_KEY = 'production-secret-key-change-in-production'
    DEBUG = False
    TESTING = False

    # API настройки
    API_HOST = '0.0.0.0'
    API_PORT = 5000

    # Безопасность
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'

    # Мониторинг
    MONITORING_INTERVAL = 30

    # Производительность
    MAX_CONCURRENT_REQUESTS = 100
    RESPONSE_TIMEOUT = 30

    # Системные параметры
    KNOWLEDGE_GRAPH_AUTO_BACKUP = True
    BACKUP_INTERVAL_MINUTES = 60

    # Безопасность
    API_RATE_LIMITING = True
    MAX_REQUESTS_PER_MINUTE = 1000
    AUTHENTICATION_REQUIRED = False

    # Оптимизация
    SELF_IMPROVEMENT_INTERVAL_HOURS = 24
    PERFORMANCE_OPTIMIZATION_ENABLED = True
    KNOWLEDGE_GRAPH_OPTIMIZATION = True

    # Логирование
    ERROR_LOGGING_LEVEL = "INFO"
    SYSTEM_HEALTH_CHECKS = True


# Создаем экземпляр конфигурации
PRODUCTION_CONFIG = ProductionConfig()

