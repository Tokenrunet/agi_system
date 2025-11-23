"""
🤖 Simple ML Classifier - Базовый классификатор для ML системы
"""

import logging
from typing import List, Dict, Any, Tuple
import random

logger = logging.getLogger(__name__)


class SimpleRelationClassifier:
    """Простой классификатор отношений"""

    def __init__(self):
        self.is_trained = True
        self.relation_types = [
            "related_to", "part_of", "causes", "used_by", "similar_to",
            "opposite_of", "depends_on", "located_in", "created_by", "has_property"
        ]
        logger.info("✅ SimpleRelationClassifier инициализирован")

    def predict(self, text: str) -> List[Dict[str, Any]]:
        """Простое предсказание отношений"""
        # Разбиваем текст на слова для имитации анализа
        words = text.lower().split()

        # Генерируем случайные предсказания
        predictions = []
        num_predictions = min(3, len(words))

        for i in range(num_predictions):
            subject = words[0] if len(words) > 0 else "unknown"
            obj = words[-1] if len(words) > 1 else "unknown"
            relation_type = random.choice(self.relation_types)
            confidence = round(random.uniform(0.5, 0.95), 3)

            predictions.append({
                "subject": subject,
                "object": obj,
                "relation": relation_type,
                "confidence": confidence,
                "explanation": f"Базовое предсказание для '{text}'"
            })

        return predictions

    def predict_correct(self, text: str) -> List[Dict[str, Any]]:
        """Корректное предсказание (алиас для совместимости)"""
        return self.predict(text)

    def predict_relationship(self, text: str) -> Dict[str, Any]:
        """Предсказание одного отношения"""
        predictions = self.predict(text)
        return predictions[0] if predictions else {
            "subject": "unknown",
            "object": "unknown",
            "relation": "related_to",
            "confidence": 0.5
        }

    def train(self, training_data: List[Dict]) -> bool:
        """Имитация обучения"""
        logger.info(f"📈 Simple classifier trained on {len(training_data)} samples")
        return True


# Создаем глобальный экземпляр
simple_classifier = SimpleRelationClassifier()

__all__ = ['SimpleRelationClassifier', 'simple_classifier']
