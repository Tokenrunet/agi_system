"""
🧠 Прорывной Reasoning Engine 3.0 с объяснениями и мета-рассуждениями
"""

import logging
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from dataclasses import dataclass
import json
from enum import Enum  # <- ДОБАВЛЯЕМ ИМПОРТ

logger = logging.getLogger(__name__)


class ReasoningType(Enum):
    TRANSITIVE = "transitive"
    SYMMETRY = "symmetry"
    HIERARCHICAL = "hierarchical"
    CAUSAL = "causal"
    ANALOGICAL = "analogical"
    COUNTERFACTUAL = "counterfactual"
    ABSTRACT = "abstract"

    def to_dict(self):
        """Преобразование в словарь для сериализации"""
        return self.value


@dataclass
class ReasoningStep:
    """Шаг рассуждения с объяснением"""
    step_id: str
    reasoning_type: ReasoningType
    input_facts: List[str]
    conclusion: str
    confidence: float
    explanation: str
    supporting_evidence: List[str]
    alternative_paths: List[str]
    computational_complexity: str

    def to_dict(self):
        """Преобразование в словарь для сериализации"""
        return {
            'step_id': self.step_id,
            'reasoning_type': self.reasoning_type.value,  # Преобразуем Enum в строку
            'input_facts': self.input_facts,
            'conclusion': self.conclusion,
            'confidence': self.confidence,
            'explanation': self.explanation,
            'supporting_evidence': self.supporting_evidence,
            'alternative_paths': self.alternative_paths,
            'computational_complexity': self.computational_complexity
        }


class MetaReasoner:
    """Мета-рассуждающий движок для саморефлексии"""

    def __init__(self):
        self.reasoning_history = []
        self.effectiveness_metrics = {}
        self.strategy_preferences = {}

    def analyze_reasoning_quality(self, reasoning_steps: List[ReasoningStep]) -> Dict[str, Any]:
        """Анализ качества рассуждений"""
        return {
            'logical_consistency': self._check_consistency(reasoning_steps),
            'explanation_quality': self._evaluate_explanations(reasoning_steps),
            'computational_efficiency': self._assess_efficiency(reasoning_steps),
            'confidence_calibration': self._calibrate_confidence(reasoning_steps)
        }

    def _check_consistency(self, reasoning_steps: List[ReasoningStep]) -> float:
        """Проверка логической согласованности"""
        if not reasoning_steps:
            return 0.0

        # Простая проверка: чем больше шагов с высокой уверенностью, тем выше согласованность
        high_confidence_steps = len([step for step in reasoning_steps if step.confidence > 0.8])
        return min(1.0, high_confidence_steps / max(1, len(reasoning_steps)))

    def _evaluate_explanations(self, reasoning_steps: List[ReasoningStep]) -> float:
        """Оценка качества объяснений"""
        if not reasoning_steps:
            return 0.0

        # Проверяем наличие объяснений
        steps_with_explanations = len([step for step in reasoning_steps if step.explanation])
        return min(1.0, steps_with_explanations / max(1, len(reasoning_steps)))

    def _assess_efficiency(self, reasoning_steps: List[ReasoningStep]) -> float:
        """Оценка вычислительной эффективности"""
        if not reasoning_steps:
            return 0.0

        # Оцениваем по сложности вычислений
        low_complexity_steps = len([step for step in reasoning_steps if step.computational_complexity == "low"])
        return min(1.0, low_complexity_steps / max(1, len(reasoning_steps)))

    def _calibrate_confidence(self, reasoning_steps: List[ReasoningStep]) -> float:
        """Калибровка уверенности"""
        if not reasoning_steps:
            return 0.0

        # Средняя уверенность
        confidences = [step.confidence for step in reasoning_steps if step.confidence is not None]
        if not confidences:
            return 0.0

        return sum(confidences) / len(confidences)

    def optimize_reasoning_strategy(self, problem_type: str) -> ReasoningType:
        """Оптимизация стратегии рассуждений"""
        # Простая реализация - возвращаем наиболее подходящий тип
        strategy_map = {
            'causal': ReasoningType.CAUSAL,
            'procedural': ReasoningType.HIERARCHICAL,
            'factual': ReasoningType.TRANSITIVE,
            'comparative': ReasoningType.ANALOGICAL,
            'general': ReasoningType.ABSTRACT
        }

        return strategy_map.get(problem_type, ReasoningType.TRANSITIVE)


class EnhancedReasoningEngine:
    """
    🚀 Прорывной движок рассуждений с 7 уровнями интеллекта:
    1. Логические выводы
    2. Контрфактические рассуждения
    3. Абстрактное мышление
    4. Аналогии и метафоры
    5. Креативное решение
    6. Мета-рассуждения
    7. Саморефлексия
    """

    def __init__(self, knowledge_graph):
        self.kg = knowledge_graph
        self.meta_reasoner = MetaReasoner()
        self.confidence_threshold = 0.85
        self.reasoning_context = {}

        # Продвинутые паттерны рассуждений
        self.reasoning_patterns = {
            'causal_chains': self._causal_reasoning,
            'analogy_mapping': self._analogical_reasoning,
            'hierarchical_analysis': self._hierarchical_reasoning,
            'counterfactual_simulation': self._counterfactual_reasoning
        }

        logger.info("✅ EnhancedReasoningEngine инициализирован")

    def comprehensive_analysis(self, query: str = None, context: Dict = None) -> Dict[str, Any]:
        """
        🎯 Комплексный анализ с 7 уровнями рассуждений
        """
        if context is None:
            context = {}

        logger.info(f"🚀 Запуск комплексного анализа: {query}")

        results = {
            'timestamp': datetime.now().isoformat(),
            'query': query,
            'reasoning_steps': [],
            'confidence_analysis': {},
            'meta_insights': {},
            'explanations': []
        }

        try:
            # 1. УРОВЕНЬ: Логические выводы
            logical_results = self._execute_logical_reasoning(query, context)
            # Преобразуем шаги в словари для сериализации
            serialized_steps = [step.to_dict() for step in logical_results['steps']]
            results['reasoning_steps'].extend(serialized_steps)
            results['explanations'].extend(logical_results['explanations'])

            # 2. УРОВЕНЬ: Контрфактические рассуждения
            counterfactual_results = self._execute_counterfactual_reasoning(query, context)
            # Преобразуем шаги в словари для сериализации
            serialized_counterfactual_steps = [step.to_dict() for step in counterfactual_results['steps']]
            results['reasoning_steps'].extend(serialized_counterfactual_steps)

            # 3. УРОВЕНЬ: Абстрактное мышление
            abstract_results = self._execute_abstract_reasoning(query, context)
            results['explanations'].extend(abstract_results['insights'])

            # 4. УРОВЕНЬ: Аналогии и метафоры
            analogy_results = self._execute_analogical_reasoning(query, context)
            results['explanations'].extend(analogy_results['analogies'])

            # 5. УРОВЕНЬ: Креативное решение
            creative_results = self._execute_creative_reasoning(query, context)
            results['explanations'].extend(creative_results['solutions'])

            # 6. УРОВЕНЬ: Мета-рассуждения
            meta_results = self.meta_reasoner.analyze_reasoning_quality(
                [self._dict_to_reasoning_step(step) for step in results['reasoning_steps']]
            )
            results['meta_insights'] = meta_results

            # 7. УРОВЕНЬ: Саморефлексия и оптимизация
            optimization_suggestions = self.meta_reasoner.optimize_reasoning_strategy(
                self._classify_problem_type(query)
            )
            # Преобразуем Enum в строку для сериализации
            if isinstance(optimization_suggestions, Enum):
                results['optimization_suggestions'] = optimization_suggestions.value
            else:
                results['optimization_suggestions'] = str(optimization_suggestions)

            # Анализ уверенности
            results['confidence_analysis'] = self._analyze_overall_confidence(results)

        except Exception as e:
            logger.error(f"❌ Ошибка комплексного анализа: {e}")
            results['error'] = str(e)

        return results

    def _dict_to_reasoning_step(self, step_dict: Dict) -> ReasoningStep:
        """Преобразование словаря в объект ReasoningStep"""
        try:
            return ReasoningStep(
                step_id=step_dict.get('step_id', ''),
                reasoning_type=ReasoningType(step_dict.get('reasoning_type', 'transitive')),
                input_facts=step_dict.get('input_facts', []),
                conclusion=step_dict.get('conclusion', ''),
                confidence=float(step_dict.get('confidence', 0.0)),
                explanation=step_dict.get('explanation', ''),
                supporting_evidence=step_dict.get('supporting_evidence', []),
                alternative_paths=step_dict.get('alternative_paths', []),
                computational_complexity=step_dict.get('computational_complexity', 'low')
            )
        except:
            # Возвращаем минимальный шаг в случае ошибки
            return ReasoningStep(
                step_id='error_step',
                reasoning_type=ReasoningType.TRANSITIVE,
                input_facts=[],
                conclusion='error',
                confidence=0.0,
                explanation='Error in step conversion',
                supporting_evidence=[],
                alternative_paths=[],
                computational_complexity='low'
            )

    def _execute_logical_reasoning(self, query: str, context: Dict) -> Dict[str, Any]:
        """1 уровень: Логические выводы"""
        steps = []
        explanations = []

        try:
            # Транзитивный анализ
            transitive_results = self._transitive_analysis_with_explanations()
            steps.extend(transitive_results['steps'])
            explanations.extend(transitive_results['explanations'])

            # Симметричный анализ
            symmetry_results = self._symmetry_analysis_with_explanations()
            steps.extend(symmetry_results['steps'])
            explanations.extend(symmetry_results['explanations'])
        except Exception as e:
            logger.error(f"❌ Ошибка логического анализа: {e}")

        return {
            'steps': steps,
            'explanations': explanations
        }

    def _execute_counterfactual_reasoning(self, query: str, context: Dict) -> Dict[str, Any]:
        steps = []

        try:
            # Что если бы... сценарии
            scenarios = self._generate_counterfactual_scenarios(query)
            for scenario in scenarios:
                simulation_result = self._simulate_scenario(scenario)
                step = ReasoningStep(
                    step_id=f"counterfactual_{len(steps)}",
                    reasoning_type=ReasoningType.COUNTERFACTUAL,
                    input_facts=[scenario['condition']],
                    conclusion=simulation_result['outcome'],
                    confidence=simulation_result['confidence'],
                    explanation=f"Если бы {scenario['condition']}, то {simulation_result['outcome']}",
                    supporting_evidence=simulation_result['evidence'],
                    alternative_paths=simulation_result['alternatives'],
                    computational_complexity="medium"
                )
                steps.append(step)
        except Exception as e:
            logger.error(f"❌ Ошибка контрфактного анализа: {e}")

        return {'steps': steps}

    def _execute_abstract_reasoning(self, query: str, context: Dict) -> Dict[str, Any]:
        """3 уровень: Абстрактное мышление"""
        insights = []

        try:
            # Выявление абстрактных паттернов
            patterns = self._identify_abstract_patterns(query)
            for pattern in patterns:
                insight = {
                    'type': 'abstract_pattern',
                    'pattern': pattern['description'],
                    'significance': pattern['significance'],
                    'applications': pattern['applications'],
                    'confidence': pattern['confidence']
                }
                insights.append(insight)
        except Exception as e:
            logger.error(f"❌ Ошибка абстрактного анализа: {e}")

        return {'insights': insights}

    def _execute_analogical_reasoning(self, query: str, context: Dict) -> Dict[str, Any]:
        """4 уровень: Аналогии и метафоры"""
        analogies = []

        try:
            # Поиск аналогий в знаниях
            similar_cases = self._find_analogous_situations(query)
            for case in similar_cases:
                analogy = {
                    'source_domain': case['source'],
                    'target_domain': query,
                    'mapping': case['mapping'],
                    'insight': case['insight'],
                    'confidence': case['confidence'],
                    'strength': case['strength']
                }
                analogies.append(analogy)
        except Exception as e:
            logger.error(f"❌ Ошибка аналогического анализа: {e}")

        return {'analogies': analogies}

    def _execute_creative_reasoning(self, query: str, context: Dict) -> Dict[str, Any]:
        """5 уровень: Креативное решение"""
        solutions = []

        try:
            # Генерация креативных решений
            creative_ideas = self._generate_creative_solutions(query)
            for idea in creative_ideas:
                solution = {
                    'approach': idea['method'],
                    'description': idea['description'],
                    'innovation_level': idea['innovation_score'],
                    'feasibility': idea['feasibility'],
                    'confidence': idea['confidence'],
                    'implementation_path': idea['steps']
                }
                solutions.append(solution)
        except Exception as e:
            logger.error(f"❌ Ошибка креативного анализа: {e}")

        return {'solutions': solutions}

    def _transitive_analysis_with_explanations(self) -> Dict[str, Any]:
        """Транзитивный анализ с подробными объяснениями"""
        try:
            # Получаем все отношения
            all_relations = self.kg.get_all_relations()
            transitive_relations = []
            steps = []
            explanations = []

            # Ищем транзитивные цепочки
            for rel1 in all_relations:
                for rel2 in all_relations:
                    # Проверяем транзитивность: A->B и B->C => A->C
                    if (rel1.get('target') == rel2.get('source') and
                            rel1.get('type') == rel2.get('type')):

                        # Вычисляем уверенность на основе цепочки
                        # Исправляем доступ к confidence - используем get с дефолтным значением
                        conf1 = float(rel1.get('confidence', rel1.get('weight', 0.5)))
                        conf2 = float(rel2.get('confidence', rel2.get('weight', 0.5)))
                        chain_confidence = conf1 * conf2 * 0.9

                        if chain_confidence >= self.confidence_threshold:
                            new_relation = {
                                'source': rel1.get('source'),
                                'target': rel2.get('target'),
                                'type': rel1.get('type'),
                                'confidence': chain_confidence,
                                'inferred_from': [rel1, rel2]
                            }

                            transitive_relations.append(new_relation)

                            # Создаем шаг рассуждения
                            step = ReasoningStep(
                                step_id=f"transitive_{len(steps)}",
                                reasoning_type=ReasoningType.TRANSITIVE,
                                input_facts=[
                                    f"{rel1.get('source')} {rel1.get('type')} {rel1.get('target')}",
                                    f"{rel2.get('source')} {rel2.get('type')} {rel2.get('target')}"
                                ],
                                conclusion=f"{rel1.get('source')} {rel1.get('type')} {rel2.get('target')}",
                                confidence=chain_confidence,
                                explanation=f"Транзитивный вывод: если {rel1.get('source')} связан с {rel1.get('target')}, а {rel2.get('source')} связан с {rel2.get('target')}, и {rel1.get('target')} = {rel2.get('source')}, то {rel1.get('source')} связан с {rel2.get('target')}",
                                supporting_evidence=[
                                    f"Связь 1: {rel1.get('description', 'Нет описания')}",
                                    f"Связь 2: {rel2.get('description', 'Нет описания')}"
                                ],
                                alternative_paths=[],
                                computational_complexity="low"
                            )
                            steps.append(step)

                            # Добавляем объяснение
                            explanation = {
                                'type': 'transitive_inference',
                                'chain': f"{rel1.get('source')} → {rel1.get('target')} → {rel2.get('target')}",
                                'confidence': chain_confidence,
                                'logical_basis': 'Транзитивность отношений'
                            }
                            explanations.append(explanation)

            logger.info(f"🔗 Найдено {len(transitive_relations)} транзитивных отношений")
            return {
                'relations': transitive_relations,
                'steps': steps,
                'explanations': explanations
            }

        except Exception as e:
            logger.error(f"❌ Ошибка транзитивного анализа: {e}")
            return {'relations': [], 'steps': [], 'explanations': []}

    def _symmetry_analysis_with_explanations(self) -> Dict[str, Any]:
        """Симметричный анализ с объяснениями"""
        try:
            all_relations = self.kg.get_all_relations()
            symmetric_relations = []
            steps = []
            explanations = []

            # Определяем симметричные типы отношений
            symmetric_types = {
                'related_to', 'similar_to', 'connected_with', 'associated_with'
            }

            for rel in all_relations:
                if rel.get('type') in symmetric_types:
                    # Создаем симметричное отношение
                    # Исправляем доступ к confidence
                    rel_confidence = float(rel.get('confidence', rel.get('weight', 0.5)))

                    symmetric_rel = {
                        'source': rel.get('target'),
                        'target': rel.get('source'),
                        'type': rel.get('type'),
                        'confidence': rel_confidence,
                        'inferred_from': [rel]
                    }

                    symmetric_relations.append(symmetric_rel)

                    # Шаг рассуждения
                    step = ReasoningStep(
                        step_id=f"symmetry_{len(steps)}",
                        reasoning_type=ReasoningType.SYMMETRY,
                        input_facts=[f"{rel.get('source')} {rel.get('type')} {rel.get('target')}"],
                        conclusion=f"{rel.get('target')} {rel.get('type')} {rel.get('source')}",
                        confidence=rel_confidence,
                        explanation=f"Симметричный вывод: если {rel.get('source')} {rel.get('type')} {rel.get('target')}, то по определению {rel.get('target')} {rel.get('type')} {rel.get('source')}",
                        supporting_evidence=[f"Определение симметрии для отношения '{rel.get('type')}'"],
                        alternative_paths=[],
                        computational_complexity="low"
                    )
                    steps.append(step)

                    # Объяснение
                    explanation = {
                        'type': 'symmetry_inference',
                        'original': f"{rel.get('source')} {rel.get('type')} {rel.get('target')}",
                        'symmetric': f"{rel.get('target')} {rel.get('type')} {rel.get('source')}",
                        'confidence': rel_confidence,
                        'logical_basis': 'Свойство симметрии'
                    }
                    explanations.append(explanation)

            logger.info(f"🔄 Найдено {len(symmetric_relations)} симметричных отношений")
            return {
                'relations': symmetric_relations,
                'steps': steps,
                'explanations': explanations
            }

        except Exception as e:
            logger.error(f"❌ Ошибка симметричного анализа: {e}")
            return {'relations': [], 'steps': [], 'explanations': []}

    def _analyze_overall_confidence(self, results: Dict) -> Dict[str, Any]:
        """Анализ общей уверенности в результатах"""
        try:
            steps = results.get('reasoning_steps', [])
            if not steps:
                return {'overall_confidence': 0.0, 'analysis': 'No reasoning steps'}

            # Вычисляем среднюю уверенность
            confidences = []
            for step in steps:
                if isinstance(step, dict):
                    # Для словарей (уже сериализованных шагов)
                    confidence = step.get('confidence')
                    if confidence is not None:
                        confidences.append(float(confidence))
                elif hasattr(step, 'confidence'):
                    # Для объектов ReasoningStep
                    if step.confidence is not None:
                        confidences.append(float(step.confidence))

            if not confidences:
                return {'overall_confidence': 0.0, 'analysis': 'No confidence values'}

            avg_confidence = sum(confidences) / len(confidences)

            # Анализ распределения уверенности
            high_conf = len([c for c in confidences if c >= 0.9])
            medium_conf = len([c for c in confidences if 0.7 <= c < 0.9])
            low_conf = len([c for c in confidences if c < 0.7])

            # Оценка качества рассуждений
            reasoning_quality = "excellent" if avg_confidence >= 0.9 else \
                "good" if avg_confidence >= 0.8 else \
                    "acceptable" if avg_confidence >= 0.7 else "needs_improvement"

            return {
                'overall_confidence': round(avg_confidence, 3),
                'confidence_distribution': {
                    'high': high_conf,
                    'medium': medium_conf,
                    'low': low_conf
                },
                'quality_assessment': reasoning_quality,
                'recommendations': self._confidence_recommendations(avg_confidence)
            }

        except Exception as e:
            logger.error(f"❌ Ошибка анализа уверенности: {e}")
            return {'overall_confidence': 0.0, 'error': str(e)}

    def _confidence_recommendations(self, avg_confidence: float) -> List[str]:
        """Рекомендации по улучшению уверенности"""
        recommendations = []

        if avg_confidence < 0.7:
            recommendations.extend([
                "Увеличить порог уверенности для фильтрации выводов",
                "Добавить больше обучающих данных для ML компонента",
                "Расширить базу знаний дополнительными фактами"
            ])
        elif avg_confidence < 0.8:
            recommendations.extend([
                "Оптимизировать алгоритмы рассуждений",
                "Добавить больше контекстуальной информации",
                "Реализовать механизм объяснений для повышения доверия"
            ])
        elif avg_confidence >= 0.9:
            recommendations.extend([
                "Система демонстрирует высокую уверенность",
                "Рекомендуется регулярная калибровка уверенности",
                "Рассмотреть расширение области применения"
            ])

        return recommendations

    def _classify_problem_type(self, query: str) -> str:
        """Классификация типа проблемы для оптимизации рассуждений"""
        if not query:
            return 'general'

        # Простая классификация на основе ключевых слов
        query_lower = query.lower()
        if any(word in query_lower for word in ['почему', 'причина', 'потому что']):
            return 'causal'
        elif any(word in query_lower for word in ['как', 'способ', 'метод']):
            return 'procedural'
        elif any(word in query_lower for word in ['что', 'кто', 'где']):
            return 'factual'
        elif any(word in query_lower for word in ['лучше', 'лучший', 'оптимальный']):
            return 'comparative'
        else:
            return 'general'

    def multi_layer_reasoning(self, text: str, context: Dict = None) -> Dict[str, Any]:
        """
        Многоуровневый анализ текста (для совместимости)
        """
        if context is None:
            context = {}

        # Выполняем комплексный анализ
        result = self.comprehensive_analysis(text, context)

        # Добавляем совместимые поля
        result['overall_confidence'] = result.get('confidence_analysis', {}).get('overall_confidence', 0.5)
        result['analysis_summary'] = {
            'total_steps': len(result.get('reasoning_steps', [])),
            'total_explanations': len(result.get('explanations', []))
        }

        return result

    def analyze_text(self, text: str, context: Dict = None) -> Dict[str, Any]:
        """
        Анализ текста (для совместимости с базовым движком)
        """
        return self.multi_layer_reasoning(text, context)

    # Заглушки для нереализованных методов
    def _causal_reasoning(self, facts: List[str]) -> List[ReasoningStep]:
        return []

    def _analogical_reasoning(self, source_domain: str, target_domain: str) -> List[ReasoningStep]:
        return []

    def _hierarchical_reasoning(self, concepts: List[str]) -> List[ReasoningStep]:
        return []

    def _counterfactual_reasoning(self, scenario: str) -> List[ReasoningStep]:
        return []

    def _generate_counterfactual_scenarios(self, query: str) -> List[Dict]:
        return []

    def _simulate_scenario(self, scenario: Dict) -> Dict:
        return {'outcome': 'simulated', 'confidence': 0.8, 'evidence': [], 'alternatives': []}

    def _identify_abstract_patterns(self, query: str) -> List[Dict]:
        return []

    def _find_analogous_situations(self, query: str) -> List[Dict]:
        return []

    def _generate_creative_solutions(self, query: str) -> List[Dict]:
        return []


# Экспорт для использования в системе
__all__ = ['EnhancedReasoningEngine', 'ReasoningStep', 'ReasoningType', 'MetaReasoner']
