from typing import Dict, List, Any  # Добавляем List импорт
import time
from datetime import datetime


class HealthCheck:
    """
    Расширенная система проверки здоровья AGI системы
    """

    def __init__(self, components: Dict[str, Any]):
        self.components = components
        self.check_history = []

    def run_comprehensive_check(self) -> Dict[str, Any]:
        """
        Запуск полной проверки здоровья системы
        """
        check_result = {
            'timestamp': datetime.now().isoformat(),
            'overall_status': 'unknown',
            'component_checks': {},
            'performance_metrics': {},
            'recommendations': [],
            'last_check_duration': 0
        }

        start_time = time.time()

        try:
            # Проверяем каждый компонент
            for component_name, component in self.components.items():
                component_check = self._check_component(component_name, component)
                check_result['component_checks'][component_name] = component_check

            # Рассчитываем общий статус
            check_result['overall_status'] = self._calculate_overall_status(
                check_result['component_checks']
            )

            # Получаем рекомендации
            check_result['recommendations'] = self._generate_recommendations(
                check_result['component_checks']
            )

            # Добавляем метрики производительности
            check_result['performance_metrics'] = self._collect_performance_metrics()

        except Exception as e:
            check_result['error'] = str(e)
            check_result['overall_status'] = 'error'

        check_result['last_check_duration'] = round(time.time() - start_time, 3)

        # Сохраняем в историю
        self.check_history.append(check_result)
        if len(self.check_history) > 100:
            self.check_history = self.check_history[-100:]

        return check_result

    def _check_component(self, name: str, component: Any) -> Dict[str, Any]:
        """
        Проверка отдельного компонента
        """
        check_result = {
            'status': 'unknown',
            'details': {},
            'response_time': 0
        }

        start_time = time.time()

        try:
            if name == 'knowledge_graph' and component:
                # Проверяем граф знаний
                concepts = component.get_all_concepts()
                relationships = component.get_relationships()

                check_result['status'] = 'healthy'
                check_result['details'] = {
                    'concepts_count': len(concepts),
                    'relationships_count': len(relationships),
                    'last_updated': datetime.now().isoformat()
                }

            elif name == 'reasoning_engine' and component:
                # Проверяем движок рассуждений
                test_analysis = component.run_complete_analysis()

                check_result['status'] = 'healthy'
                check_result['details'] = {
                    'analysis_categories': len(test_analysis),
                    'last_analysis': datetime.now().isoformat()
                }

            elif name == 'ml_analyzer' and component:
                # Проверяем ML анализатор - ИСПРАВЛЕННАЯ ВЕРСИЯ
                try:
                    # Проверяем через глобальный доступ
                    model_trained = False
                    model_available = False

                    if hasattr(component, 'ml_model') and component.ml_model:
                        model_available = True
                        # Проверяем обученность через несколько способов
                        model_trained = (
                            getattr(component.ml_model, 'is_trained', False) or
                            (hasattr(component.ml_model, 'model') and component.ml_model.model is not None) or
                            False
                        )

                    if model_available and model_trained:
                        check_result['status'] = 'healthy'
                        check_result['details'] = {
                            'model_trained': True,
                            'model_available': True,
                            'model_type': type(component.ml_model).__name__ if component.ml_model else 'None'
                        }
                    elif model_available:
                        check_result['status'] = 'degraded'
                        check_result['details'] = {
                            'model_trained': False,
                            'model_available': True,
                            'issue': 'Model loaded but not trained properly'
                        }
                    else:
                        check_result['status'] = 'degraded'
                        check_result['details'] = {
                            'model_trained': False,
                            'model_available': False,
                            'issue': 'ML model not available'
                        }

                except Exception as e:
                    check_result['status'] = 'error'
                    check_result['details'] = {
                        'error': str(e),
                        'component': 'ml_analyzer'
                    }

            elif name == 'autonomous_planner' and component:
                # Проверяем планировщик
                goals_status = component.get_goals_status()

                check_result['status'] = 'healthy'
                check_result['details'] = {
                    'active_goals': goals_status.get('active_goals', 0),
                    'completed_goals': goals_status.get('completed_goals', 0)
                }

            else:
                # Неизвестный или отсутствующий компонент
                check_result['status'] = 'unavailable' if component else 'missing'
                check_result['details'] = {
                    'component_present': component is not None
                }

        except Exception as e:
            check_result['status'] = 'error'
            check_result['details'] = {
                'error': str(e)
            }

        check_result['response_time'] = round(time.time() - start_time, 3)
        return check_result

    def _calculate_overall_status(self, component_checks: Dict[str, Any]) -> str:
        """
        Расчет общего статуса системы
        """
        statuses = [check['status'] for check in component_checks.values()]

        if 'error' in statuses:
            return 'error'
        elif 'degraded' in statuses:
            return 'degraded'
        elif 'unavailable' in statuses or 'missing' in statuses:
            return 'warning'
        elif all(status == 'healthy' for status in statuses):
            return 'healthy'
        else:
            return 'unknown'

    def _generate_recommendations(self, component_checks: Dict[str, Any]) -> List[str]:  # Исправлено
        """
        Генерация рекомендаций по результатам проверки
        """
        recommendations = []  # type: List[str]  # Явно указываем тип

        for component_name, check in component_checks.items():
            status = check['status']

            if status == 'error':
                recommendations.append(f"Component {component_name} has errors that need attention")
            elif status == 'degraded':
                recommendations.append(f"Component {component_name} is degraded and may need optimization")
            elif status == 'unavailable':
                recommendations.append(f"Component {component_name} is unavailable")
            elif status == 'missing':
                recommendations.append(f"Component {component_name} is missing from configuration")

        return recommendations

    def _collect_performance_metrics(self) -> Dict[str, Any]:
        """
        Сбор метрик производительности
        """
        return {
            'check_timestamp': datetime.now().isoformat(),
            'system_uptime': self._get_system_uptime(),
            'total_checks': len(self.check_history)
        }

    def _get_system_uptime(self) -> str:
        """
        Получение времени работы системы
        """
        if self.check_history:
            first_check = self.check_history[0]['timestamp']
            return f"System has been running since {first_check}"
        return "Unknown uptime"

    def get_health_history(self, limit: int = 20) -> List[Dict[str, Any]]:  # Исправлено
        """
        Получение истории проверок здоровья
        """
        return self.check_history[-limit:] if self.check_history else []
