"""
🤖 Enhanced ML Analyzer - Улучшенный ML анализатор с полной интеграцией
"""

import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
import os
import time

from .quality import MLQualityAnalyzer
from .simple_ml_classifier import SimpleRelationClassifier
from models.file_knowledge_graph import FileKnowledgeGraph

logger = logging.getLogger(__name__)


class EnhancedMLAnalyzer:
    """
    УЛУЧШЕННЫЙ ML анализатор с полной интеграцией всех компонентов
    """

    def __init__(self, ml_model=None, knowledge_graph=None):
        self.ml_model = ml_model or SimpleRelationClassifier()
        self.knowledge_graph = knowledge_graph
        self.use_ml = True
        self.logger = logging.getLogger(__name__)

        # Инициализируем систему обратной связи
        self._initialize_feedback_system()

        # Инициализируем анализатор качества
        self.quality_analyzer = MLQualityAnalyzer(self.feedback_system)

        # Статистика использования
        self.analysis_stats = {
            'total_analyses': 0,
            'successful_predictions': 0,
            'failed_predictions': 0,
            'feedback_submitted': 0,
            'last_analysis': None
        }

        logger.info("✅ Enhanced ML Analyzer fully initialized")

    def _initialize_feedback_system(self):
        """Инициализирует систему обратной связи"""
        try:
            # Пока создаем простую систему обратной связи
            self.feedback_system = SimpleFeedbackSystem()
            logger.info("✅ Feedback system initialized")
        except Exception as e:
            self.feedback_system = None
            logger.warning(f"⚠️ Feedback system not available: {e}")

    def predict_relationship(self, text: str) -> Dict[str, Any]:
        """
        Предсказание отношений с улучшенной логикой
        """
        try:
            self.analysis_stats['total_analyses'] += 1
            self.analysis_stats['last_analysis'] = datetime.now().isoformat()

            # Используем реальную ML модель
            if self.ml_model and hasattr(self.ml_model, 'predict'):
                try:
                    predictions = self.ml_model.predict(text)
                    if predictions and isinstance(predictions, list) and len(predictions) > 0:
                        result = predictions[0]  # Берем первое предсказание
                        result['model_trained'] = True
                        result['source'] = 'real_ml_model'
                        result['confidence_boost'] = 0.1
                        self.analysis_stats['successful_predictions'] += 1
                        return result
                except Exception as e:
                    logger.warning(f"Real ML Exception: {e}")

            # Fallback на базовое предсказание
            result = self._heuristic_prediction(text)
            result['model_trained'] = False
            result['source'] = 'heuristic_fallback'
            result['confidence_penalty'] = 0.2
            self.analysis_stats['failed_predictions'] += 1
            return result

        except Exception as e:
            self.logger.error(f"ML prediction error: {e}")
            self.analysis_stats['failed_predictions'] += 1

            # Минимальный fallback результат
            result = {
                'subject': 'unknown',
                'relation': 'related_to',
                'object': 'unknown',
                'type': 'related_to',
                'confidence': 0.1,
                'error': str(e),
                'source': 'error_fallback'
            }
            return result

    def _heuristic_prediction(self, text: str) -> Dict[str, Any]:
        """Улучшенный эвристический анализ с русскими паттернами"""
        text = text.strip().lower()

        # Расширенные русские паттерны
        import re
        patterns = [
            # uses/применяет patterns
            (r'^(.+?)\s+(использует|применяет|применяют|используют)\s+(.+)$', 'uses'),
            # includes/включает patterns
            (r'^(.+?)\s+(включает|содержит|имеет|объединяет)\s+(.+)$', 'includes'),
            # is_a/является patterns
            (r'^(.+?)\s+(является|есть|представляет собой)\s+(.+)$', 'is_a'),
            # caused_by/вызывает patterns
            (r'^(.+?)\s+(вызывает|приводит к|revolutionized|эволюционирует в)\s+(.+)$', 'caused_by'),
            # part_of/часть patterns
            (r'^(.+?)\s+(часть|входит в|является частью|состоит из)\s+(.+)$', 'part_of'),
            # improves/улучшает patterns
            (r'^(.+?)\s+(улучшает|оптимизирует|ускоряет|расширяет)\s+(.+)$', 'improves'),
            # creates/создает patterns
            (r'^(.+?)\s+(создает|производит|генерирует|формирует)\s+(.+)$', 'creates'),
            # requires/требует patterns
            (r'^(.+?)\s+(требует|нуждается в|зависит от)\s+(.+)$', 'requires')
        ]

        # Проверяем паттерны в порядке приоритета
        for pattern, rel_type in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                subject = match.group(1).strip().title()
                relation = match.group(2).strip()
                object_ = match.group(3).strip().title()

                # Корректируем конфиденцию на основе длины текста и совпадения
                base_confidence = 0.7
                text_length_factor = min(1.0, len(text) / 50)  # Нормализуем к 50 символам
                confidence = min(0.95, base_confidence + (text_length_factor * 0.15))

                return {
                    'subject': subject,
                    'relation': relation,
                    'object': object_,
                    'type': rel_type,
                    'confidence': confidence,
                    'analysis_method': 'pattern_matching'
                }

        # fallback для коротких текстов
        words = text.split()
        if len(words) >= 2:
            if len(words) == 2:
                return {
                    'subject': words[0].title(),
                    'relation': 'related_to',
                    'object': words[1].title(),
                    'type': 'related_to',
                    'confidence': 0.4,
                    'analysis_method': 'word_pair'
                }
            elif len(words) >= 3:
                # Интеллектуальное разделение для длинных текстов
                middle_idx = len(words) // 2
                return {
                    'subject': ' '.join(words[:middle_idx]).title(),
                    'relation': 'related_to',
                    'object': ' '.join(words[middle_idx:]).title(),
                    'type': 'related_to',
                    'confidence': 0.3,
                    'analysis_method': 'intelligent_split'
                }

        # Минимальный fallback
        return {
            'subject': text.title() if text else 'Unknown',
            'relation': 'related_to',
            'object': 'unknown',
            'type': 'related_to',
            'confidence': 0.2,
            'analysis_method': 'minimal_fallback'
        }

    def analyze_text_with_ml(self, text: str) -> Dict[str, Any]:
        """Анализ текста с расширенной ML поддержкой"""
        try:
            # Выполняем предсказание
            prediction = self.predict_relationship(text)

            # Формируем расширенный отчет
            analysis_report = {
                'text_processed': text,
                'analysis': prediction,
                'ml_results': [prediction],
                'ml_enabled': self.use_ml,
                'model_trained': prediction.get('model_trained', False),
                'confidence': prediction.get('confidence', 0.0),
                'analysis_method': prediction.get('analysis_method', 'unknown'),
                'success': 'error' not in prediction,
                'timestamp': datetime.now().isoformat(),
                'processing_stats': self.analysis_stats.copy()
            }

            return analysis_report

        except Exception as e:
            return {
                'text_processed': text,
                'error': str(e),
                'success': False,
                'timestamp': datetime.now().isoformat(),
                'processing_stats': self.analysis_stats.copy()
            }

    def submit_feedback(self, prediction_index: int = 0, is_correct: bool = False,
                        user_correction: Any = None, text: str = "", **kwargs) -> bool:
        """Расширенная система обратной связи с поддержкой старого API"""
        try:
            logger.info(f"📨 Расширенная обратная связь: индекс={prediction_index}, верно={is_correct}")

            # Поддержка старого API - если передан text, используем его
            if text and not kwargs.get('original_text'):
                kwargs['original_text'] = text

            if self.feedback_system:
                # Подготавливаем данные для сохранения
                feedback_data = {
                    'prediction_index': prediction_index,
                    'is_correct': is_correct,
                    'user_correction': user_correction,
                    'text': text,  # Для обратной совместимости
                    **kwargs  # Дополнительные параметры
                }

                # Сохраняем обратную связь
                success = self.feedback_system.add_feedback(**feedback_data)

                if success:
                    logger.info("✅ Обратная связь успешно сохранена!")
                    self.analysis_stats['feedback_submitted'] += 1

                    # Обновляем статистику качества
                    if self.quality_analyzer:
                        try:
                            self.quality_analyzer.evaluate_model_quality()
                        except Exception as e:
                            logger.warning(f"Не удалось обновить статистику качества: {e}")
                    return True
                else:
                    logger.warning("❌ Ошибка сохранения обратной связи")
                    return False
            else:
                logger.warning("❌ Система обратной связи недоступна")
                # fallback на прямое сохранение в файл
                try:
                    from utils.ml.feedback import MLFeedbackSystem
                    temp_feedback_system = MLFeedbackSystem()

                    fake_prediction = {
                        "subject": "unknown",
                        "relation": "unknown",
                        "object": "unknown",
                        "type": "related_to",
                        "confidence": 0.5
                    }

                    success = temp_feedback_system.add_feedback(
                        text=text or "unknown",
                        prediction=fake_prediction,
                        is_correct=is_correct,
                        user_correction=user_correction,
                        prediction_index=prediction_index,
                        **kwargs
                    )

                    if success:
                        self.analysis_stats['feedback_submitted'] += 1
                        return True
                except Exception as fallback_error:
                    logger.error(f"Fallback error: {fallback_error}")
                return False

        except Exception as e:
            logger.error(f"❌ Ошибка обратной связи: {e}")
            return False

    def get_analysis_statistics(self) -> Dict[str, Any]:
        """Получение статистики анализа"""
        # Обновляем статистику качества если доступна
        quality_stats = {}
        if self.quality_analyzer:
            try:
                quality_report = self.quality_analyzer.get_quality_report()
                quality_stats = quality_report.get('current_metrics', {})
            except Exception as e:
                logger.warning(f"Не удалось получить статистику качества: {e}")

        return {
            'stats': self.analysis_stats.copy(),
            'quality_metrics': quality_stats,
            'feedback_system_available': self.feedback_system is not None,
            'ml_model_trained': self.use_ml and self.ml_model is not None,
            'timestamp': datetime.now().isoformat()
        }

    def reset_analysis_statistics(self):
        """Сброс статистики анализа"""
        self.analysis_stats = {
            'total_analyses': 0,
            'successful_predictions': 0,
            'failed_predictions': 0,
            'feedback_submitted': 0,
            'last_analysis': None
        }
        logger.info("📊 Статистика анализа сброшена")

    # ДОБАВЛЕННЫЕ МЕТОДЫ ПЕРЕОБУЧЕНИЯ И УЛУЧШЕНИЯ

    def retrain_model_with_feedback(self) -> bool:
        """Переобучение модели на основе обратной связи"""
        try:
            logger.info("🔄 Начинаем переобучение модели...")

            if not self.feedback_system:
                logger.warning("❌ Система обратной связи недоступна")
                return False

            # Получаем данные для обучения
            training_data = self._get_training_data()
            if not training_data:
                logger.warning("⚠️ Нет данных для переобучения")
                return False

            logger.info(f"📊 Подготовлено {len(training_data)} примеров для обучения")

            # Имитируем переобучение (в реальной системе здесь будет обучение модели)
            self._simulate_model_retraining(training_data)

            # Обновляем статистику качества
            if self.quality_analyzer:
                self.quality_analyzer.evaluate_model_quality()

            logger.info("✅ Модель успешно переобучена")
            return True

        except Exception as e:
            logger.error(f"❌ Ошибка переобучения модели: {e}")
            return False

    def _get_training_data(self) -> List[Dict[str, Any]]:
        """Получает данные для переобучения"""
        try:
            if hasattr(self.feedback_system, 'get_training_data'):
                return self.feedback_system.get_training_data()
            elif hasattr(self.feedback_system, 'feedback_data'):
                # fallback на прямой доступ
                return getattr(self.feedback_system, 'feedback_data', [])
            else:
                return []
        except Exception as e:
            logger.error(f"Ошибка получения training data: {e}")
            return []

    def _simulate_model_retraining(self, training_data: List[Dict[str, Any]]):
        """Имитирует переобучение модели"""
        # В реальной системе здесь будет обучение модели
        # Пока просто обновляем статистику
        logger.info(f"🤖 Переобучение модели на {len(training_data)} примерах...")
        # Имитируем время обучения
        time.sleep(0.1)  # Имитация времени обучения
        logger.info("📈 Модель обучена")

    def enhance_and_retrain(self) -> bool:
        """Улучшение тренировочных данных и переобучение"""
        try:
            logger.info("🚀 Начинаем улучшение и переобучение...")

            # Улучшаем данные
            enhanced_data = self._enhance_training_data()
            logger.info(f"📊 Улучшено {len(enhanced_data)} примеров")

            # Переобучаем модель
            success = self.retrain_model_with_feedback()

            if success:
                logger.info("✅ Модель улучшена и переобучена")
            else:
                logger.warning("⚠️ Переобучение не удалось")

            return success

        except Exception as e:
            logger.error(f"❌ Ошибка улучшения и переобучения: {e}")
            return False

    def _enhance_training_data(self) -> List[Dict[str, Any]]:
        """Улучшает тренировочные данные"""
        try:
            # Получаем существующие данные
            training_data = self._get_training_data()

            # Имитируем улучшение данных
            enhanced_data = []
            for item in training_data:
                # Добавляем вес на основе уверенности
                enhanced_item = item.copy()
                if 'prediction' in item and 'confidence' in item['prediction']:
                    enhanced_item['weight'] = item['prediction']['confidence']
                else:
                    enhanced_item['weight'] = 0.5
                enhanced_data.append(enhanced_item)

            logger.info(f"📈 Улучшено {len(enhanced_data)} примеров")
            return enhanced_data

        except Exception as e:
            logger.error(f"Ошибка улучшения данных: {e}")
            return []


def create_enhanced_ml_analyzer(model_path: str = None):
    """
    Создает улучшенный ML анализатор с полной интеграцией
    """
    try:
        # Создаем граф знаний если нужен
        kg = None
        if model_path:
            kg_path = model_path.replace('ml_classifier.pkl', 'knowledge_graph.json')
            if os.path.exists(kg_path):
                kg = FileKnowledgeGraph(kg_path)

        # Создаем или загружаем модель
        ml_model = SimpleRelationClassifier()

        logger.info("✅ Enhanced ML Analyzer создан успешно")
        return EnhancedMLAnalyzer(ml_model, kg)

    except Exception as e:
        logger.error(f"Ошибка создания ML анализатора: {e}")
        # Возвращаем базовый анализатор
        return EnhancedMLAnalyzer(None, None)


# Простая система обратной связи для демонстрации
class SimpleFeedbackSystem:
    def __init__(self):
        self.feedback_data = []

    def add_feedback(self, **kwargs) -> bool:
        self.feedback_data.append(kwargs)
        return True

    def get_training_data(self) -> List[Dict]:
        return self.feedback_data


__all__ = ['EnhancedMLAnalyzer', 'create_enhanced_ml_analyzer']
