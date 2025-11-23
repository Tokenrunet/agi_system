import threading
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional


class ExternalDataMonitor:
    """
    Монитор внешних данных с периодическим обновлением
    - ИСПРАВЛЕНА обработка ошибок
    - УЛУЧШЕНО восстановление после ошибок
    - ДОБАВЛЕНА защита от бесконечных циклов
    """

    def __init__(self, external_processor, knowledge_graph):
        self.processor = external_processor
        self.kg = knowledge_graph
        self.logger = logging.getLogger(__name__)

        self.monitoring_active = False
        self.monitoring_interval = 1800  # 30 минут по умолчанию
        self.last_update = None
        self.update_history = []
        self.error_count = 0
        self.max_errors = 10  # Максимум ошибок перед паузой
        self.cooldown_period = 3600  # 1 час паузы при превышении ошибок

        self.logger.info("✅ ExternalDataMonitor initialized")

    def start_monitoring(self, interval_seconds: int = 1800):
        """
        Запуск фонового мониторинга
        """
        # Проверяем минимальный интервал
        self.monitoring_interval = max(300, interval_seconds)  # минимум 5 минут
        self.monitoring_active = True

        def monitor_loop():
            self.logger.info(f"🚀 External data monitoring started with {self.monitoring_interval} second interval")

            while self.monitoring_active:
                try:
                    # Проверяем количество ошибок
                    if self.error_count >= self.max_errors:
                        self.logger.warning(f"⚠️ Too many errors ({self.error_count}), entering cooldown period")
                        self._enter_cooldown()
                        if not self.monitoring_active:
                            break

                    self.logger.info("🔄 Starting periodic knowledge graph enrichment...")

                    # Выполняем обогащение с таймаутом
                    report = self._safe_enrich_knowledge_graph(timeout=300)  # 5 минут таймаут

                    if report and 'error' not in report:
                        self.last_update = datetime.now()
                        self.update_history.append({
                            'timestamp': self.last_update,
                            'report': report,
                            'success': True
                        })
                        self.error_count = 0  # Сбрасываем счетчик ошибок при успехе

                        # Ограничиваем историю
                        if len(self.update_history) > 50:
                            self.update_history = self.update_history[-25:]

                        new_relations = report.get('new_relationships', 0)
                        new_attributes = report.get('new_attributes', 0)
                        self.logger.info(f"✅ Knowledge graph enrichment completed. "
                                         f"New relationships: {new_relations}, "
                                         f"New attributes: {new_attributes}")
                    else:
                        # Обработка ошибок
                        error_msg = report.get('error', 'Unknown error') if report else 'No report returned'
                        self.logger.error(f"❌ Knowledge graph enrichment failed: {error_msg}")
                        self.error_count += 1

                    # Ждем до следующего обновления или проверяем активность
                    if self.monitoring_active:
                        self.logger.debug(f"⏳ Waiting {self.monitoring_interval} seconds for next update...")
                        sleep_time = 0
                        while sleep_time < self.monitoring_interval and self.monitoring_active:
                            time.sleep(min(60, self.monitoring_interval - sleep_time))  # Проверяем каждую минуту
                            sleep_time += 60
                            if not self.monitoring_active:
                                break

                except Exception as e:
                    self.logger.error(f"❌ Monitoring loop error: {e}")
                    self.error_count += 1

                    if self.monitoring_active:
                        # Короткая пауза при ошибке
                        time.sleep(300)  # Ждем 5 минут при ошибке

        monitor_thread = threading.Thread(target=monitor_loop, daemon=True)
        monitor_thread.start()
        self.logger.info("✅ External data monitoring thread started")

    def _enter_cooldown(self):
        """Вход в режим паузы при превышении ошибок"""
        self.logger.info(f"⏸️ Entering cooldown period for {self.cooldown_period} seconds")

        cooldown_end = time.time() + self.cooldown_period
        while time.time() < cooldown_end and self.monitoring_active:
            time.sleep(60)  # Проверяем каждую минуту

        if self.monitoring_active:
            self.error_count = 0  # Сбрасываем счетчик ошибок после паузы
            self.logger.info("▶️ Cooldown period ended, resuming monitoring")

    def _safe_enrich_knowledge_graph(self, timeout: int = 300) -> Optional[Dict[str, Any]]:
        """Безопасное обогащение графа знаний с таймаутом"""
        try:
            if not self.processor:
                return {'error': 'External processor not available'}

            # Создаем таймер для ограничения времени выполнения
            result = [None]
            error = [None]

            def enrich_task():
                try:
                    result[0] = self.processor.auto_enrich_knowledge_graph()
                except Exception as e:
                    error[0] = e

            # Запускаем задачу в отдельном потоке
            task_thread = threading.Thread(target=enrich_task)
            task_thread.start()
            task_thread.join(timeout=timeout)

            if task_thread.is_alive():
                # Задача не завершена - таймаут
                self.logger.warning(f"⏰ Knowledge graph enrichment timeout after {timeout} seconds")
                return {'error': f'Timeout after {timeout} seconds'}

            if error[0]:
                raise error[0]

            return result[0]

        except Exception as e:
            self.logger.error(f"❌ Safe enrichment error: {e}")
            return {'error': str(e)}

    def stop_monitoring(self):
        """Остановка мониторинга"""
        self.monitoring_active = False
        self.logger.info("⏹️ External data monitoring stopped")

    def get_monitoring_status(self) -> Dict[str, Any]:
        """Получение статуса мониторинга"""
        try:
            recent_updates = []
            if self.update_history:
                # Получаем последние 3 обновления
                recent_updates = [update for update in self.update_history[-3:] if isinstance(update, dict)]

            return {
                'active': self.monitoring_active,
                'interval_seconds': self.monitoring_interval,
                'last_update': self.last_update.isoformat() if self.last_update else None,
                'update_history_count': len(self.update_history),
                'recent_updates': recent_updates,
                'error_count': self.error_count,
                'max_errors': self.max_errors,
                'cooldown_active': self.error_count >= self.max_errors
            }
        except Exception as e:
            self.logger.error(f"❌ Error getting monitoring status: {e}")
            return {
                'active': self.monitoring_active,
                'error': str(e)
            }

    def force_update(self) -> Dict[str, Any]:
        """Принудительное обновление"""
        try:
            self.logger.info("⚡ Forcing knowledge graph enrichment...")

            # Проверяем не в режиме ли паузы
            if self.error_count >= self.max_errors:
                return {
                    'success': False,
                    'error': 'Monitoring in cooldown mode due to too many errors',
                    'cooldown_remaining': max(0, self.cooldown_period - (time.time() - (
                        self.update_history[-1]['timestamp'].timestamp() if self.update_history else 0)))
                }

            report = self._safe_enrich_knowledge_graph(timeout=600)  # 10 минут для форсированного обновления

            if report and 'error' not in report:
                self.last_update = datetime.now()
                self.update_history.append({
                    'timestamp': self.last_update,
                    'report': report,
                    'success': True,
                    'forced': True
                })
                self.error_count = 0  # Сбрасываем ошибки при ручном обновлении

                return {
                    'success': True,
                    'report': report,
                    'timestamp': self.last_update.isoformat()
                }
            else:
                error_msg = report.get('error', 'Unknown error') if report else 'No report returned'
                self.error_count += 1
                return {
                    'success': False,
                    'error': error_msg,
                    'timestamp': datetime.now().isoformat()
                }

        except Exception as e:
            self.logger.error(f"❌ Force update error: {e}")
            self.error_count += 1
            return {
                'success': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }

    def reset_error_count(self):
        """Сброс счетчика ошибок"""
        self.error_count = 0
        self.logger.info("📊 Error count reset")

    def set_monitoring_interval(self, interval_seconds: int):
        """Установка нового интервала мониторинга"""
        if interval_seconds >= 300:  # Минимум 5 минут
            self.monitoring_interval = interval_seconds
            self.logger.info(f"🕒 Monitoring interval set to {interval_seconds} seconds")
        else:
            self.logger.warning("⚠️ Monitoring interval must be at least 300 seconds (5 minutes)")


# Создаем глобальную функцию для мониторинга
def create_external_monitor(external_processor, knowledge_graph):
    """Создание монитора внешних данных"""
    try:
        monitor = ExternalDataMonitor(external_processor, knowledge_graph)
        return monitor
    except Exception as e:
        logging.error(f"❌ Failed to create external monitor: {e}")
        return None
