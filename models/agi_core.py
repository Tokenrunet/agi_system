# models/agi_core.py
"""
🧠 AGI Core — Центральное Ядро Искусственного Общего Интеллекта (AGI)

Объединяет:
- Граф знаний (Knowledge Graph)
- Логический вывод (Reasoning Engine)
- Гибридный анализ (ML + Логика)
- Автономное планирование
- Самообучение и самоулучшение
- Мультимодальную интеграцию
- Рефлексию и самонаблюдение

Автор: AGI System Developer
"""

import logging
from datetime import datetime
from typing import Dict, Any, Optional, List
from models.file_knowledge_graph import FileKnowledgeGraph
from utils.reasoning import ReasoningEngine
from utils.reasoning import HybridAnalyzer
from utils.planning import AutonomousPlanner
from utils.planning import SelfImprovementEngine
from utils.multi_modal_integrator import MultiModalIntegrator
from utils.ml import EnhancedMLAnalyzer

logger = logging.getLogger(__name__)


class AGICore:
    """
    Главный модуль разума AGI — объединяет все компоненты
    """

    def __init__(self,
                 knowledge_graph: FileKnowledgeGraph,
                 reasoning_engine: ReasoningEngine,
                 ml_analyzer: EnhancedMLAnalyzer,
                 hybrid_analyzer: HybridAnalyzer,
                 autonomous_planner: AutonomousPlanner,
                 self_improvement_engine: SelfImprovementEngine,
                 multi_modal_integrator: MultiModalIntegrator):
        """
        Инициализирует AGI-ядро с компонентами
        """
        self.kg = knowledge_graph
        self.reasoner = reasoning_engine
        self.ml_analyzer = ml_analyzer
        self.hybrid_analyzer = hybrid_analyzer
        self.planner = autonomous_planner
        self.improver = self_improvement_engine
        self.integrator = multi_modal_integrator

        # Состояние работы ядра
        self.system_intelligence = 0.0
        self.operational_status = "booting"
        self.last_operation = None
        self.session_timestamp = datetime.now()

        # История операций
        self.operation_history = []

        logger.info("🧠 AGI Core инициализирован")

    def process(self, task: str, priority: int = 5) -> Dict[str, Any]:
        """
        Центральный метод обработки задачи через AGI Core

        Этапы:
        1. Восприятие (анализ текста)
        2. Рассуждение (логика)
        3. Планирование (цели и действия)
        4. Исполнение (выполнение)
        5. Отражение (рефлексия)
        6. Самообучение (улучшение)
        """
        try:
            logger.info(f"🔄 AGI Core processing task: {task[:60]}...")

            # 1. Восприятие: анализ текста
            perception = self.analyze(task)

            # 2. Рассуждение: логический вывод
            reasoning = self.reason(perception)

            # 3. Планирование: создание цели и плана
            plan_result = self.plan(reasoning, task, priority)

            # 4. Исполнение: выполнение действий
            execution = self.execute(plan_result)

            # 5. Отражение: внутренний анализ эффективности
            reflection = self.reflect(execution)

            # 6. Самообучение: улучшение системы
            self.learn()

            # Рассчитываем уровень интеллекта (для демонстрации)
            self.system_intelligence = self._calculate_intelligence_level()

            # Запись в историю
            self._log_operation({
                'task': task,
                'perception': perception,
                'reasoning': reasoning,
                'planning': plan_result,
                'execution': execution,
                'reflection': reflection,
                'timestamp': datetime.now().isoformat()
            })

            return {
                'success': True,
                'agi_response': {
                    'task': task,
                    'perception': perception.get('text_analysis', {}),
                    'reasoning_insights': len(reasoning.get('reasoning_results', {})),
                    'plan_created': 'goal_id' in plan_result,
                    'execution': execution.get('success', False),
                    'reflection': reflection,
                    'system_intelligence': self.system_intelligence
                },
                'timestamp': datetime.now().isoformat()
            }

        except Exception as e:
            error_msg = f"❌ AGI Core error processing task: {str(e)}"
            logger.error(error_msg)
            return {
                'success': False,
                'error': str(e),
                'task': task,
                'timestamp': datetime.now().isoformat()
            }

    def analyze(self, task: str) -> Dict[str, Any]:
        """
        🧠 Восприятие: гибридный анализ текста
        """
        logger.info("🔍 AGI Core: Восприятие задачи...")
        return self.hybrid_analyzer.enhanced_analysis(task)

    def reason(self, perception: Dict[str, Any]) -> Dict[str, Any]:
        """
        🧠 Рассуждение: логический вывод и инференс
        """
        logger.info("🧠 AGI Core: Рассуждение...")
        return self.reasoner.run_complete_analysis()

    def plan(self, reasoning: Dict[str, Any], task: str, priority: int) -> Dict[str, Any]:
        """
        🧠 Планирование: создание цели и генерация плана
        """
        logger.info("🎯 AGI Core: Планирование...")
        goal = self.planner.set_goal(task, priority)
        if goal:
            plan = self.planner.generate_action_plan(goal['id'])
            return {
                'goal_id': goal['id'],
                'goal': goal,
                'plan': plan
            }
        else:
            return {'error': 'Goal setup failed'}

    def execute(self, plan_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        🧠 Исполнение: выполнение плана
        """
        logger.info("⚙️ AGI Core: Исполнение...")
        if 'goal_id' in plan_result:
            # Выполнить первое действие
            execution_result = self.planner.execute_plan(plan_result['goal_id'])
            return execution_result
        else:
            return {'success': False, 'message': 'No plan to execute'}

    def reflect(self, execution: Dict[str, Any]) -> Dict[str, Any]:
        """
        🧠 Отражение: анализ эффективности выполненного
        """
        logger.info("🔍 AGI Core: Саморефлексия...")
        success = execution.get('success', False)
        reflection = {
            'execution_success': success,
            'reflection_timestamp': datetime.now().isoformat(),
            'adaptive_adjustment': 'adaptive' if success else 'fallback',
            'confidence_level': 0.85 if success else 0.4
        }
        return reflection

    def learn(self):
        """
        🧠 Самообучение: запуск цикла оптимизации
        """
        logger.info("🎓 AGI Core: Самообучение и оптимизация...")
        try:
            improvement_result = self.improver.autonomous_self_optimization()
            self._log_operation({
                'type': 'self_improvement',
                'result': improvement_result,
                'timestamp': datetime.now().isoformat()
            })
        except Exception as e:
            logger.warning(f"⚠️ Self-improvement failed: {e}")

    def get_overview(self) -> Dict[str, Any]:
        """
        📊 Получить обзор состояния AGI
        """
        try:
            goals_status = self.planner.get_goals_status()
            learning_progress = {
                'cycles': self.improver.learning_cycles,
                'history_size': len(self.improver.improvement_history)
            }

            return {
                'system_intelligence': self.system_intelligence,
                'goals': goals_status,
                'learning': learning_progress,
                'last_operation': self.last_operation,
                'session_start': self.session_timestamp.isoformat(),
                'status': self.operational_status
            }
        except Exception as e:
            return {'error': str(e)}

    def _calculate_intelligence_level(self) -> float:
        """
        🔢 Рассчитывает уровень интеллекта системы
        """
        try:
            # Базовые показатели
            concepts = len(self.kg.get_all_concepts())
            relations = len(self.kg.get_relationships())
            goals_active = len(self.planner.active_goals) if self.planner else 0
            learning_cycles = self.improver.learning_cycles if self.improver else 0

            # Нормализация (до 1.0 каждый)
            knowledge_score = min(1.0, concepts / 200)
            relation_score = min(1.0, relations / 500)
            goal_score = min(1.0, goals_active / 10)
            learning_score = min(1.0, learning_cycles / 20)

            # Средний интеллект
            intelligence = (knowledge_score + relation_score + goal_score + learning_score) / 4
            return round(intelligence, 3)
        except:
            return 0.1

    def _log_operation(self, operation: Dict[str, Any]):
        """
        📝 Логирует операцию в историю
        """
        operation['timestamp'] = datetime.now().isoformat()
        self.operation_history.append(operation)
        if len(self.operation_history) > 100:
            self.operation_history = self.operation_history[-50:]

    def get_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        📚 Получить последние операции
        """
        return self.operation_history[-limit:]

    def get_system_health(self) -> Dict[str, Any]:
        """
        🏥 Получить состояние здоровья системы
        """
        components = {
            'knowledge_graph': self.kg is not None,
            'reasoning_engine': self.reasoner is not None,
            'ml_analyzer': self.ml_analyzer is not None,
            'planner': self.planner is not None,
            'improver': self.improver is not None,
            'integrator': self.integrator is not None
        }

        healthy_components = sum(1 for healthy in components.values() if healthy)
        total_components = len(components)

        return {
            'healthy': healthy_components == total_components,
            'components': components,
            'health_score': healthy_components / total_components if total_components > 0 else 0,
            'timestamp': datetime.now().isoformat()
        }

# END OF AGI CORE
