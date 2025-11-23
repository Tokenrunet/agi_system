try:
    from prometheus_client import Counter, Gauge, Histogram, Summary

    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False


    # Создаем заглушки
    class DummyMetric:
        def __init__(self, *args, **kwargs): pass

        def inc(self, *args, **kwargs): pass

        def observe(self, *args, **kwargs): pass

        def set(self, *args, **kwargs): pass

        def labels(self, *args, **kwargs): return self


    Counter = Gauge = Histogram = Summary = DummyMetric

import time
from typing import Dict, Any


class PrometheusMetrics:
    """
    Интеграция с Prometheus для мониторинга
    """

    def __init__(self):
        if not PROMETHEUS_AVAILABLE:
            print("⚠️ Prometheus client not available, using dummy metrics")
            return

        # Счетчики
        self.requests_total = Counter('agi_requests_total', 'Total requests', ['method', 'endpoint', 'status'])
        self.ml_predictions_total = Counter('agi_ml_predictions_total', 'Total ML predictions', ['type'])
        self.reasoning_inferences_total = Counter('agi_reasoning_inferences_total', 'Total reasoning inferences',
                                                  ['type'])

        # Гауги (измерения)
        self.system_cpu_percent = Gauge('agi_system_cpu_percent', 'CPU usage percent')
        self.system_memory_percent = Gauge('agi_system_memory_percent', 'Memory usage percent')
        self.system_disk_percent = Gauge('agi_system_disk_percent', 'Disk usage percent')
        self.active_goals = Gauge('agi_active_goals', 'Number of active goals')
        self.knowledge_concepts = Gauge('agi_knowledge_concepts', 'Number of knowledge concepts')

        # Гистограммы (распределения)
        self.request_duration_seconds = Histogram('agi_request_duration_seconds', 'Request duration in seconds',
                                                  ['method', 'endpoint'])
        self.ml_prediction_duration = Histogram('agi_ml_prediction_duration_seconds', 'ML prediction duration')
        self.reasoning_analysis_duration = Histogram('agi_reasoning_analysis_duration_seconds',
                                                     'Reasoning analysis duration')

        # Сводки (средние значения)
        self.system_health_score = Summary('agi_system_health_score', 'System health score (0-100)')

    def record_request(self, method: str, endpoint: str, status: int, duration: float):
        """Запись метрик запроса"""
        if not PROMETHEUS_AVAILABLE:
            return
        self.requests_total.labels(method=method, endpoint=endpoint, status=status).inc()
        self.request_duration_seconds.labels(method=method, endpoint=endpoint).observe(duration)

    def record_ml_prediction(self, prediction_type: str, duration: float):
        """Запись метрик ML предсказания"""
        if not PROMETHEUS_AVAILABLE:
            return
        self.ml_predictions_total.labels(type=prediction_type).inc()
        self.ml_prediction_duration.observe(duration)

    def record_reasoning_inference(self, inference_type: str, duration: float):
        """Запись метрик логического вывода"""
        if not PROMETHEUS_AVAILABLE:
            return
        self.reasoning_inferences_total.labels(type=inference_type).inc()
        self.reasoning_analysis_duration.observe(duration)

    def update_system_metrics(self, cpu_percent: float, memory_percent: float, disk_percent: float):
        """Обновление системных метрик"""
        if not PROMETHEUS_AVAILABLE:
            return
        self.system_cpu_percent.set(cpu_percent)
        self.system_memory_percent.set(memory_percent)
        self.system_disk_percent.set(disk_percent)

    def update_agi_metrics(self, active_goals_count: int, concepts_count: int, health_score: float):
        """Обновление метрик AGI системы"""
        if not PROMETHEUS_AVAILABLE:
            return
        self.active_goals.set(active_goals_count)
        self.knowledge_concepts.set(concepts_count)
        self.system_health_score.observe(health_score)


# Создание глобального экземпляра метрик
prometheus_metrics = PrometheusMetrics()
