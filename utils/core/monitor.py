import psutil
import logging
from datetime import datetime
import json
import threading
import time
from typing import Dict, Any, List  # Добавляем List импорт


class SystemMonitor:
    """
    Системный мониторинг производительности AGI системы
    """

    def __init__(self, log_file: str = "logs/system_metrics.log"):
        self.log_file = log_file
        self.logger = logging.getLogger(__name__)
        self.metrics_history = []
        self.is_monitoring = False

        # Настройка логирования метрик
        self._setup_metrics_logging()

    def _setup_metrics_logging(self):
        """Настройка логирования метрик"""
        # Создаем директорию для логов если её нет
        import os
        log_dir = os.path.dirname(self.log_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)

        handler = logging.FileHandler(self.log_file)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)
        self.logger.setLevel(logging.INFO)

    def start_monitoring(self, interval: int = 60):
        """Запуск мониторинга в фоновом режиме"""
        self.is_monitoring = True

        def monitor_loop():
            while self.is_monitoring:
                try:
                    metrics = self.collect_system_metrics()
                    self.log_metrics(metrics)
                    self.metrics_history.append(metrics)

                    # Ограничиваем историю
                    if len(self.metrics_history) > 1000:
                        self.metrics_history = self.metrics_history[-100:]

                    time.sleep(interval)
                except Exception as e:
                    self.logger.error(f"Monitoring error: {e}")
                    time.sleep(60)

        monitor_thread = threading.Thread(target=monitor_loop, daemon=True)
        monitor_thread.start()
        self.logger.info("System monitoring started")

    def stop_monitoring(self):
        """Остановка мониторинга"""
        self.is_monitoring = False
        self.logger.info("System monitoring stopped")

    def collect_system_metrics(self) -> Dict[str, Any]:
        """
        Сбор системных метрик
        """
        metrics = {
            'timestamp': datetime.now().isoformat(),
            'cpu': {},
            'memory': {},
            'disk': {},
            'network': {},
            'process': {}
        }

        try:
            # CPU метрики
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_count = psutil.cpu_count()
            cpu_freq = psutil.cpu_freq()

            metrics['cpu'] = {
                'percent': cpu_percent,
                'count': cpu_count,
                'frequency': cpu_freq.current if cpu_freq else 0,
                'load_avg': psutil.getloadavg() if hasattr(psutil, 'getloadavg') else (0, 0, 0)
            }

            # Memory метрики
            memory = psutil.virtual_memory()
            swap = psutil.swap_memory()

            metrics['memory'] = {
                'total_mb': memory.total / (1024 * 1024),
                'available_mb': memory.available / (1024 * 1024),
                'used_mb': memory.used / (1024 * 1024),
                'percent': memory.percent,
                'swap_used_mb': swap.used / (1024 * 1024) if swap.used else 0,
                'swap_percent': swap.percent if swap.percent else 0
            }

            # Disk метрики
            disk = psutil.disk_usage('/')

            metrics['disk'] = {
                'total_gb': disk.total / (1024 * 1024 * 1024),
                'used_gb': disk.used / (1024 * 1024 * 1024),
                'free_gb': disk.free / (1024 * 1024 * 1024),
                'percent': disk.percent
            }

            # Network метрики
            net_io = psutil.net_io_counters()

            metrics['network'] = {
                'bytes_sent_mb': net_io.bytes_sent / (1024 * 1024),
                'bytes_recv_mb': net_io.bytes_recv / (1024 * 1024),
                'packets_sent': net_io.packets_sent,
                'packets_recv': net_io.packets_recv
            }

            # Process метрики
            current_process = psutil.Process()
            process_memory = current_process.memory_info()

            metrics['process'] = {
                'pid': current_process.pid,
                'memory_mb': process_memory.rss / (1024 * 1024),
                'cpu_percent': current_process.cpu_percent(),
                'threads': current_process.num_threads(),
                'uptime_seconds': time.time() - current_process.create_time()
            }

        except Exception as e:
            self.logger.error(f"Error collecting system metrics: {e}")
            metrics['error'] = str(e)

        return metrics

    def log_metrics(self, metrics: Dict[str, Any]):
        """
        Логирование метрик
        """
        try:
            # Форматируем метрики для логирования
            cpu_info = metrics.get('cpu', {})
            memory_info = metrics.get('memory', {})
            disk_info = metrics.get('disk', {})

            log_message = (
                f"SYSTEM_METRICS | "
                f"CPU: {cpu_info.get('percent', 0):.1f}% | "
                f"Memory: {memory_info.get('percent', 0):.1f}% | "
                f"Disk: {disk_info.get('percent', 0):.1f}% | "
                f"Process Memory: {metrics.get('process', {}).get('memory_mb', 0):.1f}MB"
            )

            self.logger.info(log_message)
        except Exception as e:
            self.logger.error(f"Error logging metrics: {e}")

    def get_current_status(self) -> Dict[str, Any]:
        """
        Получение текущего статуса системы
        """
        metrics = self.collect_system_metrics()

        # Определяем уровень здоровья системы
        cpu_percent = metrics.get('cpu', {}).get('percent', 0)
        memory_percent = metrics.get('memory', {}).get('percent', 0)
        disk_percent = metrics.get('disk', {}).get('percent', 0)

        # Рассчитываем общий уровень здоровья (0-100)
        health_score = 100 - (
                max(0, cpu_percent - 70) * 2 +  # CPU выше 70% - проблема
                max(0, memory_percent - 80) * 3 +  # Memory выше 80% - серьезная проблема
                max(0, disk_percent - 90) * 4  # Disk выше 90% - критическая проблема
        )

        health_score = max(0, min(100, health_score))  # Ограничиваем 0-100

        # Определяем статус
        if health_score >= 80:
            status = "healthy"
        elif health_score >= 60:
            status = "warning"
        else:
            status = "critical"

        return {
            'timestamp': metrics['timestamp'],
            'health_score': round(health_score, 1),
            'status': status,
            'metrics': metrics,
            'recommendations': self._generate_recommendations(metrics)
        }

    def _generate_recommendations(self, metrics: Dict[str, Any]) -> List[str]:  # Исправлено
        """
        Генерация рекомендаций по улучшению производительности
        """
        recommendations = []  # type: List[str]  # Явно указываем тип

        try:
            cpu_percent = metrics.get('cpu', {}).get('percent', 0)
            memory_percent = metrics.get('memory', {}).get('percent', 0)
            disk_percent = metrics.get('disk', {}).get('percent', 0)
            memory_mb = metrics.get('memory', {}).get('used_mb', 0)

            if cpu_percent > 80:
                recommendations.append("High CPU usage detected. Consider scaling up or optimizing processes.")

            if memory_percent > 85:
                recommendations.append(f"High memory usage ({memory_percent:.1f}%). Consider memory optimization.")

            if disk_percent > 90:
                recommendations.append(f"Low disk space ({disk_percent:.1f}% used). Clean up unused files.")

            if memory_mb > 1000:  # Более 1GB
                recommendations.append("High memory consumption. Consider implementing caching strategies.")

        except Exception as e:
            self.logger.error(f"Error generating recommendations: {e}")

        return recommendations

    def get_metrics_history(self, limit: int = 100) -> List[Dict[str, Any]]:  # Исправлено
        """
        Получение истории метрик
        """
        return self.metrics_history[-limit:] if self.metrics_history else []

    def get_performance_report(self) -> Dict[str, Any]:
        """
        Получение отчета о производительности
        """
        if not self.metrics_history:
            return {'error': 'No metrics history available'}

        # Анализируем последние 10 метрик
        recent_metrics = self.metrics_history[-10:] if len(self.metrics_history) >= 10 else self.metrics_history

        # Рассчитываем средние значения
        avg_cpu = sum(m.get('cpu', {}).get('percent', 0) for m in recent_metrics) / len(recent_metrics)
        avg_memory = sum(m.get('memory', {}).get('percent', 0) for m in recent_metrics) / len(recent_metrics)
        avg_disk = sum(m.get('disk', {}).get('percent', 0) for m in recent_metrics) / len(recent_metrics)

        # Рассчитываем тренды
        if len(recent_metrics) >= 2:
            first_cpu = recent_metrics[0].get('cpu', {}).get('percent', 0)
            last_cpu = recent_metrics[-1].get('cpu', {}).get('percent', 0)
            cpu_trend = "increasing" if last_cpu > first_cpu else "decreasing" if last_cpu < first_cpu else "stable"
        else:
            cpu_trend = "unknown"

        return {
            'report_generated': datetime.now().isoformat(),
            'period_analyzed': f"Last {len(recent_metrics)} readings",
            'average_metrics': {
                'cpu_percent': round(avg_cpu, 1),
                'memory_percent': round(avg_memory, 1),
                'disk_percent': round(avg_disk, 1)
            },
            'trends': {
                'cpu_trend': cpu_trend
            },
            'total_readings': len(self.metrics_history)
        }
