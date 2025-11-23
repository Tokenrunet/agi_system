import threading
import time
import logging
from datetime import datetime


class AutonomousExecutionManager:
    """
    Менеджер автономного выполнения задач
    """

    def __init__(self, autonomous_planner):
        self.planner = autonomous_planner
        self.logger = logging.getLogger(__name__)
        self.is_running = False

    def start_autonomous_execution(self):
        """Запуск автономного выполнения задач"""
        self.is_running = True

        def execution_loop():
            while self.is_running:
                try:
                    # Проверяем, что планировщик существует
                    if self.planner is None:
                        self.logger.warning("⚠️ Планировщик не доступен")
                        time.sleep(60)
                        continue

                    # Принудительно перезагружаем состояние из файла
                    try:
                        self.planner._load_state()
                    except Exception as e:
                        self.logger.debug(f"Не удалось перезагрузить состояние: {e}")

                    # Получаем все активные задачи
                    try:
                        goals = self.planner.get_active_goals()
                        self.logger.debug(f"🔍 Найдено активных задач: {len(goals)}")
                    except Exception as e:
                        self.logger.error(f"❌ Ошибка получения задач: {e}")
                        time.sleep(60)
                        continue

                    executed_count = 0
                    for goal in goals:
                        try:
                            # 🔧 ИСПРАВЛЕНИЕ: Выполняем задачи с прогрессом < 100%
                            # НЕЗАВИСИМО ОТ СТАТУСА!
                            if goal.get('progress', 0) < 1.0:
                                # Проверяем есть ли план действий
                                if goal.get('actions_planned') and len(goal.get('actions_planned', [])) > 0:
                                    self.logger.info(f"🤖 Автоматическое выполнение: {goal['description']}")

                                    # Выполняем следующее действие
                                    result = self.planner.execute_plan(goal['id'])

                                    if result.get('success'):
                                        self.logger.info(f"✅ Действие выполнено для: {goal['id']}")
                                        executed_count += 1
                                    else:
                                        self.logger.warning(
                                            f"⚠️ Ошибка выполнения для {goal['id']}: {result.get('error')}")
                        except Exception as goal_error:
                            self.logger.error(f"❌ Ошибка обработки задачи {goal.get('id', 'unknown')}: {goal_error}")

                    if executed_count > 0:
                        self.logger.info(f"📊 Выполнено {executed_count} действий")
                    else:
                        self.logger.debug("💤 Нет задач для выполнения")

                    # Ждем 2 минуты между циклами
                    time.sleep(120)

                except Exception as e:
                    self.logger.error(f"❌ Критическая ошибка автономного выполнения: {e}")
                    time.sleep(60)  # Ждем минуту при ошибке

        execution_thread = threading.Thread(target=execution_loop, daemon=True)
        execution_thread.start()
        self.logger.info("✅ Автономный исполнитель задач запущен")

    def stop_autonomous_execution(self):
        """Остановка автономного выполнения"""
        self.is_running = False
        self.logger.info("⏹️ Автономный исполнитель задач остановлен")
