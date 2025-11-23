"""
🧠 Quality Assessor - Интеллектуальная оценка качества рассуждений
"""

import logging
from typing import Dict, List, Any
from datetime import datetime

logger = logging.getLogger(__name__)


class ReasoningQualityAssessor:
    """Оценщик качества рассуждений"""

    def __init__(self):
        self.quality_weights = {
            'logical_consistency': 0.3,
            'explanation_quality': 0.25,
            'confidence_calibration': 0.25,
            'computational_efficiency': 0.2
        }

    def assess_overall_quality(self, meta_insights: Dict[str, Any]) -> Dict[str, Any]:
        """Комплексная оценка качества рассуждений"""
        scores = {}
        total_weighted = 0.0
        total_weights = 0.0

        for metric, weight in self.quality_weights.items():
            value = meta_insights.get(metric, 0.0)
            if isinstance(value, (int, float)):
                scores[metric] = value
                total_weighted += value * weight
                total_weights += weight

        overall_quality = total_weighted / total_weights if total_weights > 0 else 0.0

        return {
            'overall_quality': round(overall_quality, 3),
            'component_scores': scores,
            'quality_level': self._classify_quality(overall_quality),
            'improvement_needed': overall_quality < 0.8,
            'timestamp': datetime.now().isoformat()
        }

    def _classify_quality(self, quality_score: float) -> str:
        """Классификация качества"""
        if quality_score >= 0.9:
            return "excellent"
        elif quality_score >= 0.8:
            return "good"
        elif quality_score >= 0.7:
            return "acceptable"
        elif quality_score >= 0.6:
            return "needs_improvement"
        else:
            return "poor"

    def generate_improvement_recommendations(self, quality_assessment: Dict[str, Any]) -> List[str]:
        """Генерация рекомендаций по улучшению"""
        recommendations = []
        scores = quality_assessment.get('component_scores', {})

        # Рекомендации по компонентам
        if scores.get('logical_consistency', 0) < 0.7:
            recommendations.extend([
                "Улучшить логическую согласованность выводов",
                "Добавить проверку противоречий в рассуждениях",
                "Реализовать контрфактические рассуждения"
            ])

        if scores.get('confidence_calibration', 0) < 0.7:
            recommendations.extend([
                "Калибровать систему уверенности",
                "Добавить больше обучающих данных",
                "Реализовать механизм самооценки уверенности"
            ])

        if scores.get('explanation_quality', 0) < 0.8:
            recommendations.extend([
                "Улучшить качество объяснений",
                "Добавить контекстуальные пояснения",
                "Реализовать многоуровневые объяснения"
            ])

        # Общие рекомендации
        if quality_assessment.get('overall_quality', 0) < 0.8:
            recommendations.extend([
                "Запустить цикл самоулучшения системы",
                "Обновить тренировочные данные",
                "Оптимизировать архитектуру рассуждений"
            ])

        return recommendations


# Создаем глобальный экземпляр
quality_assessor = ReasoningQualityAssessor()

__all__ = ['ReasoningQualityAssessor', 'quality_assessor']
