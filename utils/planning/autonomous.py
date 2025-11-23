import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import json
import os
import time

# Попытка импортировать psutil для реального мониторинга
try:
    import psutil

    HAS_REAL_MONITORING = True
except ImportError:
    HAS_REAL_MONITORING = False
    print("⚠️ psutil не установлен. Будет использована симуляция ресурсов.")


class SystemResourceMonitor:
    """
    Реальный мониторинг системных ресурсов компьютера
    """

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.start_time = time.time()

    def get_system_resources(self) -> Dict[str, Any]:
        """
        Получение реальных системных ресурсов
        """
        if not HAS_REAL_MONITORING:
            return self._get_simulated_resources()

        try:
            # CPU Usage (0-100%)
            cpu_percent = psutil.cpu_percent(interval=0.1)

            # Memory Usage
            memory = psutil.virtual_memory()
            memory_percent = memory.percent

            # Время работы системы
            uptime_seconds = time.time() - self.start_time

            return {
                'cpu_usage': cpu_percent,
                'memory_usage': memory_percent,
                'uptime_seconds': uptime_seconds,
                'timestamp': datetime.now().isoformat()
            }

        except Exception as e:
            self.logger.error(f"Error getting system resources: {e}")
            return self._get_simulated_resources()

    def _get_simulated_resources(self) -> Dict[str, Any]:
        """Симуляция ресурсов если psutil недоступен"""
        return {
            'cpu_usage': 15.0,
            'memory_usage': 45.0,
            'uptime_seconds': time.time() - self.start_time,
            'timestamp': datetime.now().isoformat()
        }

    def get_resource_availability_score(self) -> float:
        """
        Рассчитывает доступность системы для выполнения задач (0.0 - 1.0)
        """
        resources = self.get_system_resources()

        # Нормализуем каждую метрику (чем меньше использование, тем лучше)
        cpu_score = max(0, (100 - resources['cpu_usage']) / 100)
        memory_score = max(0, (100 - resources['memory_usage']) / 100)

        # Средний балл доступности системы
        availability = (cpu_score + memory_score) / 2
        return round(availability, 3)


class AutonomousPlanner:
    """
    Автономная система планирования для AGI системы с реальным мониторингом
    - ИСПРАВЛЕНА загрузка состояния
    - Добавлена защита от "смертельной спирали"
    - Улучшена обработка статусов
    """

    def __init__(self, knowledge_graph, reasoning_engine, storage_file='data/planning_state.json'):
        self.kg = knowledge_graph
        self.reasoning_engine = reasoning_engine
        self.logger = logging.getLogger(__name__)
        self.storage_file = storage_file

        # Инициализация монитора ресурсов
        self.system_monitor = SystemResourceMonitor()

        # Инициализация состояния ресурсов
        self._initialize_resources()

        # Инициализируем историю выполнения
        self.execution_history = []

        # Загружаем сохраненное состояние с обработкой ошибок
        self._safe_load_state()

    def _initialize_resources(self):
        """Инициализация ресурсов с учетом реальной системы"""
        if HAS_REAL_MONITORING:
            real_resources = self.system_monitor.get_system_resources()
            availability = self.system_monitor.get_resource_availability_score()

            # Преобразуем реальные ресурсы в систему планирования (0-100)
            self.available_resources = {
                'computation': max(10, int((100 - real_resources['cpu_usage']) * availability)),
                'memory': max(10, int((100 - real_resources['memory_usage']) * availability)),
                'time_units': 100,  # Абстрактное время
                'last_update': time.time(),
                'real_system_metrics': real_resources
            }
        else:
            # Симуляция при отсутствии psutil
            self.available_resources = {
                'computation': 100,
                'memory': 100,
                'time_units': 100,
                'last_update': time.time(),
                'real_system_metrics': self.system_monitor.get_system_resources()
            }

    def _update_resources_if_needed(self):
        """Обновление ресурсов если прошло достаточно времени"""
        current_time = time.time()

        # Всегда восстанавливаем ресурсы если прошло более 30 секунд
        if current_time - self.available_resources.get('last_update', 0) > 30:
            if HAS_REAL_MONITORING:
                real_resources = self.system_monitor.get_system_resources()
                availability = self.system_monitor.get_resource_availability_score()

                # Обновляем только если есть реальные данные
                self.available_resources.update({
                    'computation': max(10, int((100 - real_resources['cpu_usage']) * availability)),
                    'memory': max(10, int((100 - real_resources['memory_usage']) * availability)),
                    'last_update': current_time,
                    'real_system_metrics': real_resources
                })
            else:
                # При симуляции медленное восстановление ресурсов
                for resource in ['computation', 'memory', 'time_units']:
                    current = self.available_resources.get(resource, 50)
                    # Восстановление 5-10% каждые 30 секунд
                    recovery = min(10, max(5, int((100 - current) * 0.1)))
                    self.available_resources[resource] = min(100, current + recovery)
                self.available_resources['last_update'] = current_time

            print(f"♻️ Ресурсы обновлены: {self.available_resources}")

    def periodic_resource_recovery(self):
        """Периодическое восстановление ресурсов"""
        try:
            print("🔄 Периодическое восстановление ресурсов...")

            # Восстанавливаем 10-20% каждого ресурса
            recovery_rate = 0.15

            for resource in ['computation', 'memory', 'time_units']:
                if resource in self.available_resources:
                    current = self.available_resources[resource]
                    recovery = int((100 - current) * recovery_rate)
                    new_value = min(100, current + recovery)
                    self.available_resources[resource] = new_value
                    if recovery > 0:
                        print(f"   {resource}: +{recovery} → {new_value}")

            self.available_resources['last_update'] = time.time()
            self._save_state()

            print("✅ Периодическое восстановление завершено")

        except Exception as e:
            print(f"❌ Ошибка периодического восстановления: {e}")

    def _safe_load_state(self):
        """Безопасная загрузка состояния с обработкой ошибок"""
        try:
            if os.path.exists(self.storage_file):
                # Проверяем, что файл не пустой
                if os.path.getsize(self.storage_file) == 0:
                    print("⚠️ Файл состояния пустой, используем значения по умолчанию")
                    self._initialize_default_state()
                    return

                with open(self.storage_file, 'r', encoding='utf-8') as f:
                    content = f.read().strip()
                    if not content:
                        print("⚠️ Файл состояния пуст, используем значения по умолчанию")
                        self._initialize_default_state()
                        return

                    data = json.loads(content)

                # Восстанавливаем данные
                self.active_goals = data.get('active_goals', [])
                self.completed_goals = data.get('completed_goals', [])
                self.failed_goals = data.get('failed_goals', [])

                # Восстанавливаем ресурсы с учетом реальной системы
                saved_resources = data.get('available_resources', {})
                if saved_resources:
                    self.available_resources = saved_resources
                    # Обновляем ресурсы при загрузке
                    self._update_resources_if_needed()
                else:
                    self._initialize_resources()

                self.planning_history = data.get('planning_history', [])
                self.execution_history = data.get('execution_history', [])

                # Конвертируем строки в datetime объекты
                self._convert_datetime_objects()

                print(f"✅ Planning state loaded from {self.storage_file}")
            else:
                print("ℹ️ Нет сохраненного состояния планирования, используем значения по умолчанию")
                self._initialize_default_state()
        except json.JSONDecodeError as e:
            print(f"⚠️ Ошибка декодирования JSON файла состояния: {e}")
            print("ℹ️ Используем значения по умолчанию")
            self._initialize_default_state()
        except Exception as e:
            print(f"⚠️ Ошибка загрузки состояния планирования: {e}")
            self._initialize_default_state()

    def _convert_datetime_objects(self):
        """Конвертация строк в datetime объекты"""
        try:
            # Конвертируем datetime в активных целях
            for goal_list in [self.active_goals, self.completed_goals, self.failed_goals]:
                for goal in goal_list:
                    if 'created_at' in goal and isinstance(goal['created_at'], str):
                        try:
                            goal['created_at'] = datetime.fromisoformat(goal['created_at'])
                        except:
                            goal['created_at'] = datetime.now()
                    if 'deadline' in goal and isinstance(goal['deadline'], str):
                        try:
                            goal['deadline'] = datetime.fromisoformat(goal['deadline'])
                        except:
                            goal.pop('deadline', None)  # Удаляем некорректный deadline
        except Exception as e:
            print(f"⚠️ Ошибка конвертации datetime объектов: {e}")

    def _initialize_default_state(self):
        """Инициализация дефолтного состояния"""
        self.active_goals = []
        self.completed_goals = []
        self.failed_goals = []
        self.planning_history = []
        self.execution_history = []
        self._initialize_resources()

    def _save_state(self):
        """Сохранение текущего состояния в файл"""
        try:
            # Обновляем ресурсы перед сохранением
            self._update_resources_if_needed()

            # Подготавливаем данные для сохранения
            state_to_save = {
                'active_goals': self._serialize_goals(self.active_goals),
                'completed_goals': self._serialize_goals(self.completed_goals),
                'failed_goals': self._serialize_goals(self.failed_goals),
                'available_resources': self.available_resources,
                'planning_history': self.planning_history,
                'execution_history': self.execution_history if hasattr(self, 'execution_history') else [],
                'last_updated': datetime.now().isoformat()
            }

            # Создаем директорию если её нет
            os.makedirs(os.path.dirname(self.storage_file) if os.path.dirname(self.storage_file) else '.',
                        exist_ok=True)

            with open(self.storage_file, 'w', encoding='utf-8') as f:
                json.dump(state_to_save, f, ensure_ascii=False, indent=2, default=str)

            print(f"💾 Состояние успешно сохранено")

        except Exception as e:
            print(f"⚠️ Ошибка сохранения состояния: {e}")

    def _serialize_goals(self, goals):
        """Сериализация целей для сохранения"""
        serialized_goals = []
        for goal in goals:
            serialized_goal = goal.copy()
            # Конвертируем datetime в строки
            if 'created_at' in serialized_goal and isinstance(serialized_goal['created_at'], datetime):
                serialized_goal['created_at'] = serialized_goal['created_at'].isoformat()
            if 'deadline' in serialized_goal and isinstance(serialized_goal['deadline'], datetime):
                serialized_goal['deadline'] = serialized_goal['deadline'].isoformat()
            serialized_goals.append(serialized_goal)
        return serialized_goals

    def set_goal(self, goal_description: str, priority: int = 5,
                 deadline: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Установка новой цели для системы
        """
        goal_id = f"goal_{len(self.active_goals) + 1}_{datetime.now().strftime('%H%M%S')}"

        goal = {
            'id': goal_id,
            'description': goal_description,
            'priority': priority,
            'deadline': deadline,
            'status': 'active',
            'created_at': datetime.now(),
            'resources_allocated': {},
            'actions_planned': [],
            'progress': 0.0
        }

        # Анализируем цель через reasoning engine
        goal_analysis = self.analyze_goal_feasibility(goal)
        goal['feasibility_score'] = goal_analysis['feasibility_score']
        goal['required_resources'] = goal_analysis['required_resources']
        goal['prerequisites'] = goal_analysis['prerequisites']

        self.active_goals.append(goal)
        self.logger.info(f"Новая цель установлена: {goal_description} (ID: {goal_id})")

        # Сохраняем состояние
        self._save_state()

        return goal

    def analyze_goal_feasibility(self, goal: Dict) -> Dict[str, Any]:
        """
        Анализ достижимости цели через reasoning систему
        """
        analysis = {
            'feasibility_score': 0.0,
            'required_resources': {},
            'prerequisites': [],
            'risks': [],
            'opportunities': []
        }

        try:
            goal_text = goal['description']

            # Оценка ресурсов
            analysis['required_resources'] = {
                'computation': self._estimate_computation_cost(goal_text),
                'memory': self._estimate_memory_cost(goal_text),
                'time_units': self._estimate_time_cost(goal_text)
            }

            # Оценка достижимости
            feasibility_factors = [
                self._assess_resource_availability(analysis['required_resources']),
                self._assess_knowledge_coverage(goal_text),
                self._assess_temporal_constraints(goal)
            ]

            analysis['feasibility_score'] = sum(feasibility_factors) / len(feasibility_factors)

        except Exception as e:
            self.logger.error(f"Ошибка анализа достижимости цели: {e}")
            analysis['feasibility_score'] = 0.3

        return analysis

    def generate_action_plan(self, goal_id: str) -> Dict[str, Any]:
        """
        Генерация плана действий для достижения цели
        """
        goal = self._find_goal_by_id(goal_id)
        if not goal:
            return {'error': 'Цель не найдена'}

        action_plan = {
            'goal_id': goal_id,
            'actions': [],
            'estimated_duration': 0,
            'resource_requirements': {},
            'success_probability': 0.0
        }

        # Разбиваем цель на подзадачи
        subgoals = self._decompose_goal(goal['description'])

        # Генерируем действия для каждой подзадачи с более реалистичными затратами
        for i, subgoal in enumerate(subgoals):
            # Более реалистичные затраты ресурсов
            base_computation = max(5, min(30, len(subgoal.split()) * 2))
            base_memory = max(3, min(20, len(subgoal.split())))

            action = {
                'id': f"action_{i + 1}",
                'description': subgoal,
                'prerequisites': [],
                'estimated_duration': max(1, len(subgoal.split()) // 2),  # Более реалистичная продолжительность
                'resource_cost': {
                    'computation': base_computation,
                    'memory': base_memory,
                    'time_units': max(1, len(subgoal.split()) // 4)
                },
                'status': 'pending'
            }

            action_plan['actions'].append(action)

        # Оптимизируем последовательность действий
        action_plan['actions'] = self._optimize_action_sequence(action_plan['actions'])

        # Оцениваем общую продолжительность и ресурсы
        action_plan['estimated_duration'] = sum(action['estimated_duration'] for action in action_plan['actions'])
        action_plan['resource_requirements'] = self._calculate_total_resources(action_plan['actions'])
        action_plan['success_probability'] = self._estimate_success_probability(goal, action_plan)

        goal['actions_planned'] = action_plan['actions']
        goal['status'] = 'planned'

        # Сохраняем состояние
        self._save_state()

        return action_plan

    # Вспомогательные методы
    def _estimate_computation_cost(self, goal_text: str) -> int:
        return min(50, max(5, len(goal_text.split()) * 3))

    def _estimate_memory_cost(self, goal_text: str) -> int:
        return min(30, max(3, len(goal_text.split()) * 1.5))

    def _estimate_time_cost(self, goal_text: str) -> int:
        return min(25, max(2, len(goal_text.split())))

    def _assess_resource_availability(self, required: Dict) -> float:
        # Обновляем ресурсы перед оценкой
        self._update_resources_if_needed()

        available = self.available_resources
        score = 0.0

        for resource, amount in required.items():
            if resource in available:
                if available[resource] >= amount:
                    score += 1.0
                else:
                    score += available[resource] / amount

        return score / len(required) if required else 0.5

    def _assess_knowledge_coverage(self, goal_text: str) -> float:
        concepts = self.kg.get_relationships()
        concept_count = len(set([r['source'] for r in concepts] + [r['target'] for r in concepts]))
        return min(1.0, concept_count / 20)

    def _assess_temporal_constraints(self, goal: Dict) -> float:
        if goal.get('deadline'):
            if isinstance(goal['deadline'], str):
                try:
                    deadline_dt = datetime.fromisoformat(goal['deadline'])
                except:
                    return 0.7
            else:
                deadline_dt = goal['deadline']

            days_remaining = (deadline_dt - datetime.now()).days
            return min(1.0, max(0.1, days_remaining / 30))
        return 0.7

    def _decompose_goal(self, goal_description: str) -> List[str]:
        words = goal_description.lower().split()
        actions = []

        if 'improve' in words or 'enhance' in words or 'optimize' in words:
            actions.append("Analyze current system capabilities and performance metrics")
            actions.append("Identify specific areas for improvement and optimization opportunities")
            actions.append("Design and implement targeted enhancements")
            actions.append("Test improvements and validate results")

        elif 'expand' in words or 'add' in words:
            actions.append("Assess current system capabilities and expansion requirements")
            actions.append("Design new components and features architecture")
            actions.append("Implement new functionality with proper integration")
            actions.append("Validate integration and test new features")

        elif 'learn' in words or 'understand' in words:
            actions.append("Research and gather relevant information and knowledge")
            actions.append("Analyze and process acquired knowledge")
            actions.append("Integrate new knowledge into existing framework")
            actions.append("Validate understanding through testing")

        else:
            actions.append(f"Research and understand {goal_description}")
            actions.append(f"Plan detailed implementation approach for {goal_description}")
            actions.append(f"Execute implementation of {goal_description}")
            actions.append(f"Validate and test results of {goal_description}")

        return actions

    def _optimize_action_sequence(self, actions: List[Dict]) -> List[Dict]:
        # Более реалистичная оптимизация: учитываем продолжительность и ресурсы
        return sorted(actions, key=lambda x: (x['estimated_duration'],
                                              x['resource_cost']['computation'] + x['resource_cost']['memory']))

    def _calculate_total_resources(self, actions: List[Dict]) -> Dict:
        total = {'computation': 0, 'memory': 0, 'time_units': 0}
        for action in actions:
            for resource, cost in action['resource_cost'].items():
                total[resource] += cost
        return total

    def _estimate_success_probability(self, goal: Dict, plan: Dict) -> float:
        base_score = goal.get('feasibility_score', 0.5)
        resource_score = self._assess_resource_availability(plan['resource_requirements'])
        return (base_score + resource_score) / 2

    def _find_goal_by_id(self, goal_id: str) -> Optional[Dict]:
        """Поиск цели по ID во всех списках"""
        for goal in self.active_goals:
            if goal['id'] == goal_id:
                return goal
        for goal in self.completed_goals:
            if goal['id'] == goal_id:
                return goal
        for goal in self.failed_goals:
            if goal['id'] == goal_id:
                return goal
        return None

    def get_goals_status(self) -> Dict[str, Any]:
        """
        Получение статуса всех целей с реальными системными метриками
        """
        # Обновляем ресурсы перед получением статуса
        self._update_resources_if_needed()

        # Подсчитываем историю действий ИЗ ВСЕХ ИСТОЧНИКОВ
        total_actions_completed = 0
        total_actions_failed = 0

        # Считаем действия во ВСЕХ текущих целях
        all_current_goals = []
        all_current_goals.extend(self.active_goals)
        all_current_goals.extend(self.completed_goals)
        all_current_goals.extend(self.failed_goals)

        for goal in all_current_goals:
            if goal.get('actions_planned'):
                for action in goal['actions_planned']:
                    if action.get('status') == 'completed':
                        total_actions_completed += 1
                    elif action.get('status') == 'failed':
                        total_actions_failed += 1

        # Также учитываем историю выполнения
        if hasattr(self, 'execution_history') and self.execution_history:
            for item in self.execution_history:
                if item.get('status') == 'completed':
                    total_actions_completed += 1
                elif item.get('status') == 'failed':
                    total_actions_failed += 1

        # Получаем реальные системные метрики
        real_metrics = self.available_resources.get('real_system_metrics', {})

        return {
            'active_goals': len(self.active_goals),
            'completed_goals': len(self.completed_goals),
            'failed_goals': len(self.failed_goals),
            'available_resources': {
                'computation': self.available_resources.get('computation', 100),
                'memory': self.available_resources.get('memory', 100),
                'time_units': self.available_resources.get('time_units', 100)
            },
            'real_system_metrics': real_metrics,
            'planning_history_count': total_actions_completed + total_actions_failed,
            'total_actions_completed': total_actions_completed,
            'total_actions_failed': total_actions_failed
        }

    def get_active_goals(self) -> List[Dict]:
        """
        Получение списка активных целей (включая частично выполненные)
        """
        print(f"🔍 DEBUG get_active_goals called")
        print(f"   Active goals in memory: {len(self.active_goals)}")

        # Показываем все активные цели
        for goal in self.active_goals:
            print(f"   Goal ID: {goal.get('id')}, Status: {goal.get('status')}")

        return self.active_goals.copy()

    def execute_plan(self, goal_id: str, action_index: int = None) -> Dict[str, Any]:
        """
        Выполнение плана действий для достижения цели
        - ДОБАВЛЕНА защита от "смертельной спирали"
        - УЛУЧШЕНА обработка ошибок
        """
        goal = self._find_goal_by_id(goal_id)
        if not goal:
            return {'error': 'Goal not found', 'success': False}

        if not goal.get('actions_planned'):
            return {'error': 'No action plan available', 'success': False}

        actions = goal['actions_planned']

        execution_report = {
            'goal_id': goal_id,
            'execution_time': datetime.now().isoformat(),
            'actions_executed': [],
            'resources_consumed': {},
            'issues_encountered': [],
            'success': False,
            'message': ''
        }

        try:
            # 🔥 ВЫПОЛНЯЕМ ТОЛЬКО ОДНО ДЕЙСТВИЕ ЗА РАЗ!
            if action_index is None:
                # ИЩЕМ ПЕРВОЕ НЕВЫПОЛНЕННОЕ ДЕЙСТВИЕ
                target_action_index = None
                for i, action in enumerate(actions):
                    if action.get('status') != 'completed':
                        target_action_index = i
                        break

                if target_action_index is None:
                    return {'error': 'All actions already completed', 'success': False}

                action_index = target_action_index

            # Выполняем ТОЛЬКО ОДНО конкретное действие
            if 0 <= action_index < len(actions):
                action = actions[action_index]

                # ПРОВЕРЯЕМ ЧТО ДЕЙСТВИЕ НЕ ВЫПОЛНЕНО
                if action.get('status') == 'completed':
                    return {'error': f'Action {action_index} already completed', 'success': False}

                # 🔥 ВЫПОЛНЯЕМ ТОЛЬКО ЭТО ОДНО ДЕЙСТВИЕ
                result = self._execute_single_action(action, goal)
                execution_report['actions_executed'].append(result)
                execution_report['success'] = result.get('success', False)

                # ⚠️ НЕ ЦИКЛ! НЕ ВЫПОЛНЯЕМ ВСЕ ОСТАЛЬНЫЕ!
            else:
                return {'error': 'Invalid action index', 'success': False}

        except Exception as e:
            execution_report['error'] = str(e)
            execution_report['success'] = False
            execution_report['message'] = f'Execution failed: {str(e)}'

        # Сохраняем состояние после выполнения
        self._save_state()

        return execution_report

    def _move_goal_between_lists(self, goal_id: str, from_status: str, to_status: str) -> bool:
        """Правильное перемещение цели между списками"""
        print(f"🚚 Перемещение цели {goal_id} из {from_status} в {to_status}")

        goal_to_move = None

        # Ищем цель в активных
        for i, goal in enumerate(self.active_goals):
            if goal['id'] == goal_id:
                goal_to_move = self.active_goals.pop(i)
                print(f"🔍 Найдена в активных, удалена")
                break

        # Если не нашли в активных, ищем в завершенных
        if not goal_to_move:
            for i, goal in enumerate(self.completed_goals):
                if goal['id'] == goal_id:
                    goal_to_move = self.completed_goals.pop(i)
                    print(f"🔍 Найдена в завершенных, удалена")
                    break

        # Если не нашли в завершенных, ищем в проваленных
        if not goal_to_move:
            for i, goal in enumerate(self.failed_goals):
                if goal['id'] == goal_id:
                    goal_to_move = self.failed_goals.pop(i)
                    print(f"🔍 Найдена в проваленных, удалена")
                    break

        if not goal_to_move:
            print(f"❌ Цель {goal_id} не найдена!")
            return False

        # Обновляем статус
        goal_to_move['status'] = to_status
        print(f"🔄 Статус обновлен на {to_status}")

        # Добавляем в правильный список
        if to_status.lower() == 'completed':
            self.completed_goals.append(goal_to_move)
            print(f"📦 Добавлена в завершенные")
        elif to_status.lower() == 'failed':
            self.failed_goals.append(goal_to_move)
            print(f"📦 Добавлена в проваленные")
        else:
            # Все остальные статусы идут в активные
            self.active_goals.append(goal_to_move)
            print(f"📦 Добавлена в активные с статусом {to_status}")

        # Сохраняем состояние
        self._save_state()
        print(f"✅ Перемещение завершено успешно")
        return True

    def _execute_single_action(self, action: Dict, goal: Dict) -> Dict[str, Any]:
        """
        Выполнение одного действия из плана с реальным учетом ресурсов
        - ДОБАВЛЕН таймаут для защиты от зависаний
        """
        try:
            action_id = action.get('id', 'unknown')
            description = action.get('description', 'Unknown action')

            # Обновляем ресурсы перед выполнением
            self._update_resources_if_needed()

            # Проверяем доступность ресурсов
            resource_cost = action.get('resource_cost', {})
            can_execute = True
            insufficient_resources = []

            for resource, required_amount in resource_cost.items():
                if resource in self.available_resources:
                    if self.available_resources[resource] < required_amount:
                        can_execute = False
                        insufficient_resources.append(resource)
                else:
                    can_execute = False
                    insufficient_resources.append(resource)

            if not can_execute:
                return {
                    'action_id': action_id,
                    'description': description,
                    'success': False,
                    'error': f'Insufficient resources: {", ".join(insufficient_resources)}',
                    'resources_required': resource_cost,
                    'resources_available': {k: self.available_resources.get(k, 0) for k in resource_cost.keys()},
                    'real_system_resources': self.available_resources.get('real_system_metrics', {})
                }

            # Выполняем действие (снижаем ресурсы)
            print(f"⚡ Executing action {action_id}: consuming resources {resource_cost}")
            for resource, amount in resource_cost.items():
                if resource in self.available_resources:
                    old_value = self.available_resources[resource]
                    self.available_resources[resource] = max(0, self.available_resources[resource] - amount)
                    print(f"   {resource}: {old_value} -> {self.available_resources[resource]}")

            # Добавляем реалистичную задержку выполнения с таймаутом
            estimated_duration = action.get('estimated_duration', 1)
            # Имитируем время выполнения (0.1-0.5 секунд на единицу продолжительности)
            execution_time = min(estimated_duration * 0.2, 2.0)  # Максимум 2 секунды
            print(f"⏳ Sleeping for {execution_time:.2f} seconds...")
            time.sleep(execution_time)  # Безопасная задержка

            # Обновляем статус действия
            action['status'] = 'completed'
            action['completed_at'] = datetime.now().isoformat()

            # ВАЖНО: Восстанавливаем часть ресурсов после выполнения (реалистично - 10-20%)
            recovery_rate = 0.15
            print(f"♻️ Recovering resources at {recovery_rate * 100}% rate...")
            resources_recovered = {}
            for resource, amount in resource_cost.items():
                if resource in self.available_resources:
                    recovery = int(amount * recovery_rate)
                    self.available_resources[resource] = min(
                        100,
                        self.available_resources[resource] + recovery
                    )
                    resources_recovered[resource] = recovery
                    if recovery > 0:
                        print(f"   {resource}: +{recovery} recovered -> {self.available_resources[resource]}")

            # ПРИНУДИТЕЛЬНО ОБНОВЛЯЕМ СТАТУС ЦЕЛИ ПОСЛЕ ВЫПОЛНЕНИЯ ДЕЙСТВИЯ
            self._update_goal_status_after_action(goal)

            # СОХРАНЯЕМ В ИСТОРИЮ ПОСЛЕ УСПЕШНОГО ВЫПОЛНЕНИЯ
            if not hasattr(self, 'execution_history'):
                self.execution_history = []

            self.execution_history.append({
                'timestamp': datetime.now().isoformat(),
                'goal_id': goal.get('id', 'unknown'),
                'action_id': action_id,
                'action_description': description,
                'status': 'completed',  # ✅ ПОСЛЕ УСПЕШНОГО ВЫПОЛНЕНИЯ
                'resources_consumed': resource_cost,
                'resources_recovered': resources_recovered,
                'execution_time_seconds': execution_time
            })

            # ВОЗВРАЩАЕМ РЕЗУЛЬТАТ
            return {
                'action_id': action_id,
                'description': description,
                'success': True,  # ✅
                'message': f'Action "{description}" completed successfully',
                'resources_consumed': resource_cost,
                'resources_recovered': resources_recovered,
                'execution_time_seconds': execution_time,
                'real_system_resources': self.available_resources.get('real_system_metrics', {}),
                'completed_at': action['completed_at']
            }

        except Exception as e:
            # ОШИБКА ВЫПОЛНЕНИЯ
            success = False  # ✅ ОПРЕДЕЛЯЕМ ПЕРЕМЕННУЮ
            error_message = str(e)

            # СОХРАНЯЕМ ОШИБКУ В ИСТОРИЮ
            if not hasattr(self, 'execution_history'):
                self.execution_history = []

            self.execution_history.append({
                'timestamp': datetime.now().isoformat(),
                'goal_id': goal.get('id', 'unknown'),
                'action_id': action.get('id', 'unknown'),
                'action_description': action.get('description', 'Unknown action'),
                'status': 'failed',  # ✅ ПРИ ОШИБКЕ
                'error': error_message,
                'resources_consumed': {},
                'resources_recovered': {},
                'execution_time_seconds': 0
            })

            self._save_state()

            return {
                'action_id': action.get('id', 'unknown'),
                'description': action.get('description', 'Unknown action'),
                'success': False,  # ✅
                'error': error_message,  # ✅
                'message': f'Action execution failed: {error_message}',
                'real_system_resources': self.available_resources.get('real_system_metrics', {})
            }

    def _update_goal_status_after_action(self, goal: Dict):
        """Обновление статуса цели после выполнения действия"""
        try:
            if not goal.get('actions_planned'):
                return

            total_actions = len(goal['actions_planned'])
            if total_actions == 0:
                return

            completed_actions = sum(1 for action in goal['actions_planned']
                                    if action.get('status') == 'completed')

            # Обновляем прогресс
            new_progress = completed_actions / total_actions
            old_progress = goal.get('progress', 0)
            goal['progress'] = new_progress

            # Определяем правильный статус
            old_status = goal.get('status', 'active')
            new_status = old_status

            if completed_actions == total_actions:
                new_status = 'Completed'  # ВАЖНО: Заглавная буква!
            elif completed_actions > 0:
                new_status = 'partially_completed'
            else:
                new_status = 'active'

            # ПЕРЕМЕЩАЕМ ЦЕЛЬ ЕСЛИ СТАТУС ИЗМЕНИЛСЯ
            if old_status != new_status:
                goal['status'] = new_status
                print(f"🔄 Goal {goal['id']} status updated: {old_status} -> {new_status}")

                # Автоматически перемещаем между списками
                self._move_goal_between_lists(goal['id'], old_status, new_status)
            elif old_progress != new_progress:
                print(f"📈 Goal {goal['id']} progress updated: {old_progress:.2f} -> {new_progress:.2f}")

        except Exception as e:
            print(f"⚠️ Warning: Could not update goal status: {e}")

    def refresh_all_goal_statuses(self):
        """Принудительное обновление статусов всех целей"""
        print("🔍 Refreshing all goal statuses...")

        # ПЕРЕД ОБНОВЛЕНИЕМ - ПРИНУДИТЕЛЬНО ПЕРЕЗАГРУЖАЕМ СОСТОЯНИЕ
        self._safe_load_state()

        updated_count = 0

        # Работаем с копиями списков для безопасной итерации
        all_goals_data = []

        # Собираем все цели из всех списков
        for goal in self.active_goals[:]:
            all_goals_data.append((goal, 'active'))
        for goal in self.completed_goals[:]:
            all_goals_data.append((goal, 'completed'))
        for goal in self.failed_goals[:]:
            all_goals_data.append((goal, 'failed'))

        print(f"📊 Found {len(all_goals_data)} goals to check")

        for goal, current_list in all_goals_data:
            if goal.get('actions_planned'):
                total_actions = len(goal['actions_planned'])
                if total_actions > 0:
                    completed_actions = sum(1 for action in goal['actions_planned']
                                            if action.get('status') == 'completed')
                    failed_actions = sum(1 for action in goal['actions_planned']
                                         if action.get('status') == 'failed')

                    # Рассчитываем прогресс
                    new_progress = completed_actions / total_actions
                    progress_changed = abs(goal.get('progress', 0) - new_progress) > 0.001

                    if progress_changed:
                        goal['progress'] = new_progress
                        print(f"📈 Goal {goal['id']} progress updated: {goal['progress']:.2f}")
                        updated_count += 1

                    # Определяем новый статус
                    old_status = goal.get('status', current_list)
                    new_status = old_status

                    if completed_actions == total_actions:
                        new_status = 'Completed'  # ВАЖНО: Заглавная буква!
                    elif failed_actions == total_actions:
                        new_status = 'failed'
                    elif completed_actions > 0 or failed_actions > 0:
                        new_status = 'partially_completed'
                    else:
                        new_status = 'active'

                    # Перемещаем если статус изменился
                    if old_status != new_status:
                        print(f"🔄 Moving goal {goal['id']}: {old_status} -> {new_status}")
                        # Обновляем статус в оригинальной цели
                        goal['status'] = new_status
                        # Перемещаем между списками
                        self._move_goal_between_lists(goal['id'], old_status, new_status)
                        updated_count += 1

        if updated_count > 0:
            self._save_state()
            print(f"✅ Refreshed {updated_count} items")
        else:
            print("ℹ️ No changes needed")

        return updated_count

    def get_system_health_report(self) -> Dict[str, Any]:
        """
        Получение полного отчета о состоянии системы
        """
        self._update_resources_if_needed()

        real_metrics = self.available_resources.get('real_system_metrics', {})
        availability_score = self.system_monitor.get_resource_availability_score() if HAS_REAL_MONITORING else 0.5

        return {
            'timestamp': datetime.now().isoformat(),
            'system_availability_score': availability_score,
            'available_resources': {
                'computation': self.available_resources.get('computation', 100),
                'memory': self.available_resources.get('memory', 100),
                'time_units': self.available_resources.get('time_units', 100)
            },
            'real_system_metrics': real_metrics,
            'goals_status': {
                'active': len(self.active_goals),
                'completed': len(self.completed_goals),
                'failed': len(self.failed_goals)
            },
            'execution_history': {
                'total_actions': len(self.execution_history),
                'completed_actions': len([h for h in self.execution_history if h.get('status') == 'completed']),
                'failed_actions': len([h for h in self.execution_history if h.get('status') == 'failed'])
            }
        }

    def refresh_goal_statuses(self):
        """
        Обновление статусов всех целей (публичный метод для API)
        """
        return self.refresh_all_goal_statuses()

    def execute_full_plan(self, goal_id):
        """
        Выполнение полного плана для цели (по всем действиям)
        - ЗАЩИТА от бесконечного выполнения
        """
        goal = self._find_goal_by_id(goal_id)
        if not goal:
            return {'error': 'Goal not found', 'success': False}

        if not goal.get('actions_planned'):
            return {'error': 'No action plan available', 'success': False}

        execution_results = []
        total_actions = len(goal['actions_planned'])
        completed_actions = 0

        # Выполняем все невыполненные действия по порядку с защитой от зависания
        max_actions_to_execute = min(5, total_actions)  # Максимум 5 действий за раз
        executed_count = 0

        for i, action in enumerate(goal['actions_planned']):
            if action.get('status') != 'completed' and executed_count < max_actions_to_execute:
                print(f"▶️ Executing action {i + 1}/{total_actions}: {action.get('description', 'Unknown')}")
                result = self._execute_single_action(action, goal)
                execution_results.append(result)

                if result.get('success'):
                    completed_actions += 1
                else:
                    # При ошибке останавливаем выполнение
                    break

                executed_count += 1
                time.sleep(0.1)  # Небольшая пауза между действиями

        # Обновляем прогресс цели
        self._update_goal_status_after_action(goal)

        # Сохраняем состояние
        self._save_state()

        success = completed_actions == executed_count
        return {
            'goal_id': goal_id,
            'total_actions': total_actions,
            'executed_actions': executed_count,
            'completed_actions': completed_actions,
            'success': success,
            'execution_results': execution_results,
            'message': f'Executed {executed_count}/{max_actions_to_execute} actions (limited for safety)'
        }


# Создаем глобальную функцию для внешнего доступа
def force_resources_recovery():
    """Глобальная функция для принудительного восстановления ресурсов"""
    try:
        # Пытаемся получить доступ к планировщику через server
        import sys
        import os
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))

        from api.server import autonomous_planner

        if autonomous_planner:
            print("🧠 Доступ к планировщику получен")
            autonomous_planner.periodic_resource_recovery()
            return True
        else:
            print("❌ Планировщик недоступен")
            return False

    except Exception as e:
        print(f"❌ Ошибка доступа к планировщику: {e}")
        return False