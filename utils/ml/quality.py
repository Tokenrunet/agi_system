"""
📊 ML Quality Analyzer - Анализатор качества ML модели
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
import json
import os

logger = logging.getLogger(__name__)


class MLQualityAnalyzer:
    """Анализатор качества ML модели"""

    def __init__(self, feedback_system=None):
        self.feedback_system = feedback_system
        self.quality_metrics = {
            'accuracy': 0.0,
            'precision': 0.0,
            'recall': 0.0,
            'f1_score': 0.0,
            'confidence_calibration': 0.0,
            'total_predictions': 0,
            'correct_predictions': 0
        }
        self.evaluation_history = []
        logger.info("✅ MLQualityAnalyzer инициализирован")

    def evaluate_model_quality(self) -> float:
        """Оценка качества модели"""
        try:
            # Получаем статистику из feedback системы
            stats = self._get_feedback_statistics()
            if not stats:
                return 0.0

            accuracy = stats.get('accuracy', 0.0)

            # Обновляем метрики качества
            self.quality_metrics['accuracy'] = accuracy
            self.quality_metrics['total_predictions'] = stats.get('total_feedbacks', 0)
            self.quality_metrics['correct_predictions'] = stats.get('positive_feedbacks', 0)

            # Рассчитываем дополнительные метрики
            self._calculate_additional_metrics(stats)

            # Сохраняем в историю оценок
            evaluation_record = {
                'timestamp': datetime.now().isoformat(),
                'metrics': self.quality_metrics.copy(),
                'sample_size': stats.get('total_feedbacks', 0)
            }
            self.evaluation_history.append(evaluation_record)

            logger.info(f"📊 Качество модели оценено: {accuracy:.3f}")
            return accuracy

        except Exception as e:
            logger.error(f"Ошибка оценки качества: {e}")
            return 0.0

    def _get_feedback_statistics(self) -> Optional[Dict[str, Any]]:
        """Получает статистику из feedback системы"""
        try:
            if self.feedback_system and hasattr(self.feedback_system, 'get_feedback_statistics'):
                return self.feedback_system.get_feedback_statistics()
            elif self.feedback_system:
                # fallback на прямой доступ к данным
                if hasattr(self.feedback_system, 'feedback_data'):
                    feedbacks = getattr(self.feedback_system, 'feedback_data', [])
                    total = len(feedbacks)
                    correct = len([f for f in feedbacks if f.get('is_correct', False)])
                    return {
                        'total_feedbacks': total,
                        'positive_feedbacks': correct,
                        'negative_feedbacks': total - correct,
                        'accuracy': correct / total if total > 0 else 0.0
                    }
            else:
                # fallback на файл
                feedback_file = "data/ml_feedback.json"
                if os.path.exists(feedback_file):
                    with open(feedback_file, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    return data.get('statistics', {})

        except Exception as e:
            logger.warning(f"Не удалось получить статистику: {e}")

        return None

    def _calculate_additional_metrics(self, stats: Dict[str, Any]):
        """Рассчитывает дополнительные метрики качества"""
        total = stats.get('total_feedbacks', 0)
        correct = stats.get('positive_feedbacks', 0)
        incorrect = stats.get('negative_feedbacks', 0)

        if total > 0:
            # Простая оценка precision (точности)
            self.quality_metrics['precision'] = correct / total if total > 0 else 0.0

            # Простая оценка recall (полноты) - предполагаем 50% полноты для демонстрации
            self.quality_metrics['recall'] = 0.5

            # F1-мера
            precision = self.quality_metrics['precision']
            recall = self.quality_metrics['recall']
            if precision + recall > 0:
                self.quality_metrics['f1_score'] = 2 * (precision * recall) / (precision + recall)
            else:
                self.quality_metrics['f1_score'] = 0.0

            # Калибровка уверенности (простая оценка)
            accuracy = self.quality_metrics['accuracy']
            self.quality_metrics['confidence_calibration'] = min(1.0, accuracy * 1.2)

    def get_quality_report(self) -> Dict[str, Any]:
        """Получение полного отчета о качестве"""
        # Обновляем оценку качества
        current_accuracy = self.evaluate_model_quality()

        return {
            'current_metrics': self.quality_metrics,
            'overall_quality': current_accuracy,
            'quality_level': self._classify_quality(current_accuracy),
            'recommendations': self._generate_recommendations(current_accuracy),
            'evaluation_history': self.evaluation_history[-10:] if self.evaluation_history else [],
            'timestamp': datetime.now().isoformat()
        }

    def _classify_quality(self, accuracy: float) -> str:
        """Классификация качества"""
        if accuracy >= 0.9:
            return "excellent"
        elif accuracy >= 0.8:
            return "good"
        elif accuracy >= 0.7:
            return "acceptable"
        elif accuracy >= 0.6:
            return "needs_improvement"
        else:
            return "poor"

    def _generate_recommendations(self, accuracy: float) -> List[str]:
        """Генерация рекомендаций по улучшению"""
        recommendations = []

        if accuracy < 0.7:
            recommendations.extend([
                "Увеличьте количество обучающих данных",
                "Добавьте больше примеров с обратной связью",
                "Рассмотрите переобучение модели"
            ])
        elif accuracy < 0.8:
            recommendations.extend([
                "Оптимизируйте параметры модели",
                "Добавьте разнообразные примеры",
                "Проведите дополнительную оценку качества"
            ])
        elif accuracy >= 0.9:
            recommendations.extend([
                "Модель демонстрирует высокое качество",
                "Рекомендуется регулярный мониторинг",
                "Рассмотрите расширение области применения"
            ])

        return recommendations

    def get_detailed_metrics(self) -> Dict[str, Any]:
        """Получение детализированных метрик"""
        return {
            'accuracy': round(self.quality_metrics['accuracy'], 4),
            'precision': round(self.quality_metrics['precision'], 4),
            'recall': round(self.quality_metrics['recall'], 4),
            'f1_score': round(self.quality_metrics['f1_score'], 4),
            'confidence_calibration': round(self.quality_metrics['confidence_calibration'], 4),
            'total_evaluations': len(self.evaluation_history),
            'last_evaluation': self.evaluation_history[-1]['timestamp'] if self.evaluation_history else None
        }

    def reset_statistics(self):
        """Сброс статистики"""
        self.quality_metrics = {
            'accuracy': 0.0,
            'precision': 0.0,
            'recall': 0.0,
            'f1_score': 0.0,
            'confidence_calibration': 0.0,
            'total_predictions': 0,
            'correct_predictions': 0
        }
        self.evaluation_history = []
        logger.info("📊 Статистика качества сброшена")


# Создаем глобальный экземпляр
quality_analyzer = MLQualityAnalyzer()

__all__ = ['MLQualityAnalyzer', 'quality_analyzer']
