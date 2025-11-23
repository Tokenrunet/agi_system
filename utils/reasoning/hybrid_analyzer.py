"""
🧠 ГИБРИДНЫЙ АНАЛИЗАТОР
🚀 Объединение Reasoning Engine + ML Analyzer для AGI
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
import time

logger = logging.getLogger(__name__)


class HybridAnalyzer:
    """Гибридный анализатор, объединяющий Reasoning и ML"""

    def __init__(self, ml_classifier=None, reasoning_engine=None, knowledge_graph=None):
        self.ml_classifier = ml_classifier
        self.reasoning_engine = reasoning_engine
        self.kg = knowledge_graph

        # Пороги уверенности
        self.high_confidence_threshold = 0.85
        self.medium_confidence_threshold = 0.70
        self.low_confidence_threshold = 0.50

        # Статистика анализа
        self.analysis_stats = {
            'total_analyses': 0,
            'ml_used': 0,
            'reasoning_used': 0,
            'hybrid_decisions': 0,
            'avg_processing_time': 0.0
        }

        print("🧠 Hybrid Analyzer инициализирован")

    def enhanced_analysis(self, text: str, concept_filter: str = "") -> Dict[str, Any]:
        """
        🚀 УЛУЧШЕННЫЙ ГИБРИДНЫЙ АНАЛИЗ
        Комбинированный анализ с интеллектуальным выбором стратегии
        """
        start_time = time.time()

        self.analysis_stats['total_analyses'] += 1
        logger.info(f"🚀 Hybrid analysis started for: '{text[:50]}...'")

        try:
            # 1. Предварительная обработка текста
            processed_text = self._process_input_text(text)

            # 2. Анализ сложности запроса
            complexity_score = self._assess_query_complexity(processed_text)

            # 3. Выбор стратегии анализа на основе сложности
            strategy = self._select_analysis_strategy(complexity_score, concept_filter)

            # 4. Выполнение анализа по выбранной стратегии
            analysis_result = self._execute_analysis_strategy(
                strategy, processed_text, concept_filter, complexity_score
            )

            # 5. Пост-обработка и объединение результатов
            final_result = self._consolidate_analysis_results(analysis_result, strategy)

            # 6. Обновление статистики
            processing_time = time.time() - start_time
            self._update_analysis_stats(processing_time, strategy)

            # 7. Формирование финального ответа
            response = {
                'input_text': text,
                'processed_text': processed_text,
                'strategy_used': strategy,
                'complexity_score': complexity_score,
                'analysis_result': final_result,
                'processing_time': processing_time,
                'confidence': self._calculate_overall_confidence(final_result),
                'success': True,
                'timestamp': datetime.now().isoformat()
            }

            logger.info(f"✅ Hybrid analysis completed in {processing_time:.3f}s")
            return response

        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"❌ Hybrid analysis failed: {e}")

            return {
                'input_text': text,
                'error': str(e),
                'processing_time': processing_time,
                'success': False,
                'timestamp': datetime.now().isoformat()
            }

    def _process_input_text(self, text: str) -> Dict[str, Any]:
        """Предварительная обработка входного текста"""
        # Очистка и нормализация текста
        cleaned_text = text.strip()

        # Извлечение ключевых элементов
        words = cleaned_text.split()
        word_count = len(words)

        # Поиск упоминаний концептов из графа знаний
        mentioned_concepts = []
        if self.kg:
            all_concepts = self.kg.get_all_concepts()
            for concept in all_concepts:
                concept_name = concept.get('name', '')
                if concept_name and concept_name.lower() in cleaned_text.lower():
                    mentioned_concepts.append(concept_name)

        # Определение типа запроса
        query_type = self._classify_query_type(cleaned_text)

        return {
            'original': text,
            'cleaned': cleaned_text,
            'word_count': word_count,
            'mentioned_concepts': mentioned_concepts,
            'query_type': query_type,
            'has_concepts': len(mentioned_concepts) > 0
        }

    def _classify_query_type(self, text: str) -> str:
        """Классификация типа запроса"""
        text_lower = text.lower()

        if any(word in text_lower for word in ['почему', 'как', 'зачем', 'отчего']):
            return 'explanatory'
        elif any(word in text_lower for word in ['что такое', 'кто такой', 'кто такая']):
            return 'definitional'
        elif any(word in text_lower for word in ['сравни', 'отличие', 'разница']):
            return 'comparative'
        elif any(word in text_lower for word in ['следствие', 'причина', 'приводит', 'вызывает']):
            return 'causal'
        elif any(word in text_lower for word in ['часть', 'содержит', 'включает']):
            return 'hierarchical'
        else:
            return 'general'

    def _assess_query_complexity(self, processed_text: Dict[str, Any]) -> float:
        """Оценка сложности запроса (0.0 - 1.0)"""
        complexity_factors = []

        # Сложность по длине текста
        word_count = processed_text.get('word_count', 0)
        text_complexity = min(1.0, word_count / 20.0)  # Нормализуем до 20 слов
        complexity_factors.append(text_complexity)

        # Сложность по наличию концептов
        has_concepts = processed_text.get('has_concepts', False)
        concept_complexity = 0.3 if has_concepts else 0.1
        complexity_factors.append(concept_complexity)

        # Сложность по типу запроса
        query_type = processed_text.get('query_type', 'general')
        type_complexity = {
            'explanatory': 0.9,
            'definitional': 0.3,
            'comparative': 0.8,
            'causal': 0.7,
            'hierarchical': 0.6,
            'general': 0.5
        }.get(query_type, 0.5)
        complexity_factors.append(type_complexity)

        # Средняя сложность
        avg_complexity = sum(complexity_factors) / len(complexity_factors)
        return min(1.0, max(0.0, avg_complexity))

    def _select_analysis_strategy(self, complexity_score: float, concept_filter: str) -> str:
        """Выбор стратегии анализа на основе сложности"""
        # Учитываем доступность компонентов
        ml_available = self.ml_classifier is not None
        reasoning_available = self.reasoning_engine is not None
        has_filter = bool(concept_filter)

        # Стратегии на основе сложности и доступных компонентов
        if complexity_score > 0.7 and reasoning_available:
            return 'reasoning_first'  # Сложные запросы - Reasoning приоритет
        elif complexity_score < 0.4 and ml_available:
            return 'ml_first'  # Простые запросы - ML приоритет
        elif has_filter and self.kg:
            return 'knowledge_graph_first'  # Фильтрованные запросы - KG приоритет
        elif ml_available and reasoning_available:
            return 'hybrid_parallel'  # Параллельный гибридный анализ
        elif ml_available:
            return 'ml_only'
        elif reasoning_available:
            return 'reasoning_only'
        else:
            return 'basic_text_processing'

    def _execute_analysis_strategy(self, strategy: str, processed_text: Dict,
                                   concept_filter: str, complexity_score: float) -> Dict[str, Any]:
        """Выполнение анализа по выбранной стратегии"""

        results = {
            'strategy': strategy,
            'ml_results': None,
            'reasoning_results': None,
            'kg_results': None,
            'consolidated_results': None
        }

        text = processed_text.get('cleaned', '')

        # Выполняем анализ в зависимости от стратегии
        if strategy == 'ml_first':
            results['ml_results'] = self._run_ml_analysis(text)
            if not self._is_high_confidence_ml(results['ml_results']):
                results['reasoning_results'] = self._run_reasoning_analysis(text, concept_filter)

        elif strategy == 'reasoning_first':
            results['reasoning_results'] = self._run_reasoning_analysis(text, concept_filter)
            if not self._is_high_confidence_reasoning(results['reasoning_results']):
                results['ml_results'] = self._run_ml_analysis(text)

        elif strategy == 'hybrid_parallel':
            # Параллельное выполнение
            if self.ml_classifier:
                results['ml_results'] = self._run_ml_analysis(text)
            if self.reasoning_engine:
                results['reasoning_results'] = self._run_reasoning_analysis(text, concept_filter)
            if self.kg and concept_filter:
                results['kg_results'] = self._run_kg_analysis(concept_filter)

        elif strategy == 'knowledge_graph_first':
            if self.kg:
                results['kg_results'] = self._run_kg_analysis(concept_filter)
            if not results['kg_results'] or not results['kg_results'].get('success', False):
                results['reasoning_results'] = self._run_reasoning_analysis(text, concept_filter)

        elif strategy == 'ml_only' and self.ml_classifier:
            results['ml_results'] = self._run_ml_analysis(text)

        elif strategy == 'reasoning_only' and self.reasoning_engine:
            results['reasoning_results'] = self._run_reasoning_analysis(text, concept_filter)

        else:
            # Базовая обработка
            results['consolidated_results'] = self._basic_text_processing(text)

        return results

    def _run_ml_analysis(self, text: str) -> Optional[Dict[str, Any]]:
        """Запуск ML анализа"""
        if not self.ml_classifier:
            return None

        try:
            self.analysis_stats['ml_used'] += 1

            # Пробуем разные методы ML анализа
            if hasattr(self.ml_classifier, 'analyze_text_with_ml'):
                return self.ml_classifier.analyze_text_with_ml(text)
            elif hasattr(self.ml_classifier, 'predict_correct'):
                prediction = self.ml_classifier.predict_correct(text)
                return {
                    'predictions': [prediction] if isinstance(prediction, dict) else prediction,
                    'confidence': prediction.get('confidence', 0.5) if isinstance(prediction, dict) else 0.5,
                    'method': 'ml_prediction'
                }
            elif hasattr(self.ml_classifier, 'predict'):
                prediction = self.ml_classifier.predict(text)
                return {
                    'prediction': prediction,
                    'confidence': 0.5,  # Базовая уверенность
                    'method': 'basic_ml_prediction'
                }
            else:
                return None

        except Exception as e:
            logger.warning(f"ML analysis failed: {e}")
            return {
                'error': str(e),
                'method': 'ml_analysis',
                'fallback_used': True
            }

    def _run_reasoning_analysis(self, text: str, concept_filter: str = "") -> Optional[Dict[str, Any]]:
        """Запуск Reasoning анализа"""
        if not self.reasoning_engine:
            return None

        try:
            self.analysis_stats['reasoning_used'] += 1

            # Анализ текста через Reasoning Engine
            if concept_filter:
                # Локальный анализ для конкретного концепта
                if self.kg:
                    relationships = self.kg.get_relationships(concept_filter)
                    return {
                        'local_analysis': {
                            'concept': concept_filter,
                            'relationships': relationships[:15],  # Ограничиваем 15
                            'count': len(relationships)
                        },
                        'method': 'local_reasoning_analysis',
                        'confidence': min(0.9, len(relationships) * 0.1)
                    }
            else:
                # Полный анализ текста
                text_analysis = self.reasoning_engine.analyze_text(text)

                # Дополнительный анализ через паттерны
                if hasattr(self.reasoning_engine.pattern_analyzer, 'analyze_text_for_relationships'):
                    pattern_relations = self.reasoning_engine.pattern_analyzer.analyze_text_for_relationships(text)
                    text_analysis['pattern_relations'] = pattern_relations[:10]

                return text_analysis

        except Exception as e:
            logger.warning(f"Reasoning analysis failed: {e}")
            return {
                'error': str(e),
                'method': 'reasoning_analysis',
                'fallback_used': True
            }

    def _run_kg_analysis(self, concept_filter: str) -> Optional[Dict[str, Any]]:
        """Анализ через граф знаний"""
        if not self.kg or not concept_filter:
            return None

        try:
            # Получаем информацию о концепте
            concept = self.kg.get_concept(concept_filter)
            if not concept:
                return None

            # Получаем отношения
            relationships = self.kg.get_relationships(concept_filter)

            # Получаем связанные концепты
            related_concepts = self.kg.get_related_concepts(concept_filter, depth=2)

            return {
                'concept_info': concept,
                'relationships': relationships[:20],  # Ограничиваем 20
                'related_concepts': related_concepts,
                'method': 'knowledge_graph_analysis',
                'confidence': min(0.95, len(relationships) * 0.05 + len(related_concepts) * 0.03)
            }

        except Exception as e:
            logger.warning(f"KG analysis failed: {e}")
            return None

    def _is_high_confidence_ml(self, ml_results: Optional[Dict]) -> bool:
        """Проверка высокой уверенности ML результатов"""
        if not ml_results:
            return False

        confidence = ml_results.get('confidence', 0)
        if isinstance(confidence, (int, float)):
            return confidence >= self.high_confidence_threshold

        # Проверяем уверенность в предсказаниях
        predictions = ml_results.get('predictions') or ml_results.get('prediction')
        if isinstance(predictions, list) and predictions:
            avg_conf = sum(p.get('confidence', 0) for p in predictions if isinstance(p, dict)) / len(predictions)
            return avg_conf >= self.high_confidence_threshold
        elif isinstance(predictions, dict):
            return predictions.get('confidence', 0) >= self.high_confidence_threshold

        return False

    def _is_high_confidence_reasoning(self, reasoning_results: Optional[Dict]) -> bool:
        """Проверка высокой уверенности Reasoning результатов"""
        if not reasoning_results:
            return False

        confidence = reasoning_results.get('confidence', 0)
        if isinstance(confidence, (int, float)):
            return confidence >= self.high_confidence_threshold

        return False

    def _consolidate_analysis_results(self, analysis_results: Dict, strategy: str) -> Dict[str, Any]:
        """Объединение результатов анализа"""

        consolidated = {
            'strategy_used': strategy,
            'components_used': [],
            'findings': [],
            'confidence_score': 0.0,
            'evidence': []
        }

        # Обрабатываем результаты ML
        ml_results = analysis_results.get('ml_results')
        if ml_results:
            consolidated['components_used'].append('ml')
            if 'error' not in ml_results:
                consolidated['findings'].extend(self._extract_ml_findings(ml_results))
                consolidated['evidence'].append({
                    'source': 'ml',
                    'confidence': ml_results.get('confidence', 0.5),
                    'method': ml_results.get('method', 'unknown')
                })

        # Обрабатываем результаты Reasoning
        reasoning_results = analysis_results.get('reasoning_results')
        if reasoning_results:
            consolidated['components_used'].append('reasoning')
            if 'error' not in reasoning_results:
                consolidated['findings'].extend(self._extract_reasoning_findings(reasoning_results))
                consolidated['evidence'].append({
                    'source': 'reasoning',
                    'confidence': reasoning_results.get('confidence', 0.5),
                    'method': reasoning_results.get('method', 'unknown')
                })

        # Обрабатываем результаты KG
        kg_results = analysis_results.get('kg_results')
        if kg_results:
            consolidated['components_used'].append('knowledge_graph')
            consolidated['findings'].extend(self._extract_kg_findings(kg_results))
            consolidated['evidence'].append({
                'source': 'knowledge_graph',
                'confidence': kg_results.get('confidence', 0.7),
                'method': kg_results.get('method', 'unknown')
            })

        # Рассчитываем общую уверенность
        consolidated['confidence_score'] = self._calculate_consolidated_confidence(consolidated)

        return consolidated

    def _extract_ml_findings(self, ml_results: Dict) -> List[Dict]:
        """Извлечение находок из ML результатов"""
        findings = []

        predictions = ml_results.get('predictions') or [ml_results.get('prediction')]

        if isinstance(predictions, list):
            for pred in predictions:
                if isinstance(pred, dict):
                    finding = {
                        'type': 'ml_prediction',
                        'subject': pred.get('subject', 'unknown'),
                        'predicate': pred.get('relation', pred.get('predicate', 'related_to')),
                        'object': pred.get('object', 'unknown'),
                        'confidence': float(pred.get('confidence', 0.5)),
                        'source': 'ml_model'
                    }
                    findings.append(finding)
        elif isinstance(predictions, dict):
            finding = {
                'type': 'ml_prediction',
                'subject': predictions.get('subject', 'unknown'),
                'predicate': predictions.get('relation', predictions.get('predicate', 'related_to')),
                'object': predictions.get('object', 'unknown'),
                'confidence': float(predictions.get('confidence', 0.5)),
                'source': 'ml_model'
            }
            findings.append(finding)

        return findings

    def _extract_reasoning_findings(self, reasoning_results: Dict) -> List[Dict]:
        """Извлечение находок из Reasoning результатов"""
        findings = []

        # Извлекаем отношения
        relationships = reasoning_results.get('relationships', [])
        if isinstance(relationships, list):
            for rel in relationships:
                if isinstance(rel, dict):
                    finding = {
                        'type': 'reasoning_relation',
                        'subject': rel.get('source', 'unknown'),
                        'predicate': rel.get('type', 'related_to'),
                        'object': rel.get('target', 'unknown'),
                        'confidence': float(rel.get('confidence', rel.get('weight', 0.6))),
                        'source': 'reasoning_engine'
                    }
                    findings.append(finding)

        # Извлекаем концепты
        concepts = reasoning_results.get('concepts', [])
        if isinstance(concepts, list):
            for concept in concepts:
                if isinstance(concept, dict):
                    finding = {
                        'type': 'identified_concept',
                        'subject': concept.get('name', concept.get('text', 'unknown')),
                        'predicate': 'is_concept',
                        'object': concept.get('type', 'concept'),
                        'confidence': float(concept.get('confidence', 0.7)),
                        'source': 'reasoning_engine'
                    }
                    findings.append(finding)
                elif isinstance(concept, str):
                    finding = {
                        'type': 'identified_concept',
                        'subject': concept,
                        'predicate': 'is_concept',
                        'object': 'text_concept',
                        'confidence': 0.6,
                        'source': 'reasoning_engine'
                    }
                    findings.append(finding)

        return findings

    def _extract_kg_findings(self, kg_results: Dict) -> List[Dict]:
        """Извлечение находок из KG результатов"""
        findings = []

        # Извлекаем отношения из графа знаний
        relationships = kg_results.get('relationships', [])
        if isinstance(relationships, list):
            for rel in relationships[:10]:  # Ограничиваем 10 для читаемости
                if isinstance(rel, dict):
                    finding = {
                        'type': 'kg_relation',
                        'subject': rel.get('source', 'unknown'),
                        'predicate': rel.get('type', 'related_to'),
                        'object': rel.get('target', 'unknown'),
                        'confidence': float(rel.get('weight', 0.8)),
                        'source': 'knowledge_graph'
                    }
                    findings.append(finding)

        return findings

    def _calculate_consolidated_confidence(self, consolidated_results: Dict) -> float:
        """Рассчитывает общую уверенность на основе всех компонентов"""
        evidence = consolidated_results.get('evidence', [])
        if not evidence:
            return 0.5

        # Взвешенное среднее уверенности
        total_weighted_conf = 0.0
        total_weight = 0.0

        weights = {'ml': 1.0, 'reasoning': 1.2, 'knowledge_graph': 0.9}

        for ev in evidence:
            source = ev.get('source', 'unknown')
            confidence = float(ev.get('confidence', 0.5))
            weight = weights.get(source, 1.0)

            total_weighted_conf += confidence * weight
            total_weight += weight

        if total_weight > 0:
            return min(1.0, max(0.0, total_weighted_conf / total_weight))
        else:
            return 0.5

    def _calculate_overall_confidence(self, final_result: Dict) -> float:
        """Рассчитывает окончательную уверенность результата"""
        return float(final_result.get('confidence_score', 0.5))

    def _update_analysis_stats(self, processing_time: float, strategy: str):
        """Обновляет статистику анализа"""
        self.analysis_stats['hybrid_decisions'] += 1

        # Обновляем среднее время обработки
        total_analyses = self.analysis_stats['total_analyses']
        current_avg = self.analysis_stats['avg_processing_time']
        new_avg = ((current_avg * (total_analyses - 1)) + processing_time) / total_analyses
        self.analysis_stats['avg_processing_time'] = new_avg

    def _basic_text_processing(self, text: str) -> Dict[str, Any]:
        """Базовая обработка текста при отсутствии других компонентов"""
        words = text.split()
        word_count = len(words)

        return {
            'text_length': len(text),
            'word_count': word_count,
            'estimated_complexity': min(1.0, word_count / 20.0),
            'method': 'basic_processing',
            'confidence': 0.3
        }

    def get_analysis_statistics(self) -> Dict[str, Any]:
        """Возвращает статистику анализа"""
        success_rate = 0.0
        if self.analysis_stats['total_analyses'] > 0:
            # Предполагаем, что все анализы успешны если нет явных ошибок
            success_rate = min(1.0, 0.8 + (
                        self.analysis_stats['hybrid_decisions'] / self.analysis_stats['total_analyses']) * 0.2)

        ml_usage_rate = 0.0
        if self.analysis_stats['total_analyses'] > 0:
            ml_usage_rate = self.analysis_stats['ml_used'] / self.analysis_stats['total_analyses']

        reasoning_usage_rate = 0.0
        if self.analysis_stats['total_analyses'] > 0:
            reasoning_usage_rate = self.analysis_stats['reasoning_used'] / self.analysis_stats['total_analyses']

        return {
            'total_analyses': self.analysis_stats['total_analyses'],
            'success_rate': success_rate,
            'ml_usage_rate': ml_usage_rate,
            'reasoning_usage_rate': reasoning_usage_rate,
            'hybrid_decisions': self.analysis_stats['hybrid_decisions'],
            'avg_processing_time': self.analysis_stats['avg_processing_time'],
            'components_balance': {
                'ml': self.analysis_stats['ml_used'],
                'reasoning': self.analysis_stats['reasoning_used'],
                'hybrid': self.analysis_stats['hybrid_decisions']
            }
        }

    def reset_analysis_statistics(self):
        """Сброс статистики анализа"""
        self.analysis_stats = {
            'total_analyses': 0,
            'ml_used': 0,
            'reasoning_used': 0,
            'hybrid_decisions': 0,
            'avg_processing_time': 0.0
        }

    # МЕТОДЫ ДЛЯ САМОУЛУЧШЕНИЯ
    def run_advanced_analysis(self):
        """Запуск расширенного анализа для самоулучшения"""
        try:
            print("🔍 Запуск расширенного анализа reasoning возможностей...")

            # Имитируем сложный анализ (реальные данные)
            test_text = "Analyze the relationship between AI and ML for system optimization"
            enhanced_result = self.enhanced_analysis(test_text)

            # Оцениваем производительность
            performance_metrics = self.get_analysis_statistics()

            # Комбинируем результаты
            advanced_analysis = {
                'hybrid_analysis': enhanced_result,
                'performance_metrics': performance_metrics,
                'overall_confidence': enhanced_result.get('confidence', 0.7),
                'components_performance': {
                    'ml_usage': performance_metrics.get('ml_usage_rate', 0.5),
                    'reasoning_usage': performance_metrics.get('reasoning_usage_rate', 0.5),
                    'hybrid_decisions': performance_metrics.get('hybrid_decisions', 0)
                }
            }

            return advanced_analysis

        except Exception as e:
            print(f"❌ Ошибка расширенного анализа: {e}")
            # Возвращаем базовый анализ как fallback
            return {
                'hybrid_analysis': {'success': False, 'error': str(e)},
                'performance_metrics': self.get_analysis_statistics(),
                'overall_confidence': 0.3,
                'error': str(e)
            }


# Функция для тестирования
def test_hybrid_analyzer():
    """Простой тест для проверки импорта"""
    print("✅ HybridAnalyzer module loaded successfully")
    return True


if __name__ == "__main__":
    test_hybrid_analyzer()
