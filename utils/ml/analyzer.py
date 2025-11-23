"""
🤖 ML Text Analyzer - Анализатор текста с использованием ML
"""

import logging
from typing import List, Dict, Any, Optional
import json
import os
from datetime import datetime

# Импортируем напрямую из модуля, а не из пакета чтобы избежать циклических импортов
from .simple_ml_classifier import SimpleRelationClassifier
from models.file_knowledge_graph import FileKnowledgeGraph

logger = logging.getLogger(__name__)


class MLTextAnalyzer:
    """Анализатор текста с использованием ML"""

    def __init__(self, model_path: str = None):
        self.ml_model = SimpleRelationClassifier()  # Используем напрямую
        self.use_ml = True
        self.analysis_stats = {
            "total_analyses": 0,
            "ml_predictions": 0,
            "feedback_submissions": 0
        }
        logger.info("✅ MLTextAnalyzer инициализирован")

    def analyze_text_with_ml(self, text: str) -> Dict[str, Any]:
        """Анализ текста с использованием ML"""
        if not self.use_ml:
            return {
                "text": text,
                "predictions": [],
                "ml_enabled": False
            }

        try:
            predictions = self.ml_model.predict(text)
            self.analysis_stats["total_analyses"] += 1
            self.analysis_stats["ml_predictions"] += len(predictions)

            return {
                "text": text,
                "predictions": predictions,
                "ml_enabled": True,
                "statistics": self.analysis_stats
            }
        except Exception as e:
            logger.error(f"Ошибка ML анализа: {e}")
            return {
                "text": text,
                "predictions": [],
                "ml_enabled": False,
                "error": str(e)
            }

    def submit_feedback(self, text: str, correct_prediction: Dict) -> bool:
        """Отправка обратной связи"""
        try:
            # В реальной системе здесь будет обучение модели
            self.analysis_stats["feedback_submissions"] += 1
            logger.info(f"Обратная связь получена для: {text[:50]}...")
            return True
        except Exception as e:
            logger.error(f"Ошибка отправки обратной связи: {e}")
            return False

    def get_analysis_statistics(self) -> Dict[str, int]:
        """Получение статистики анализа"""
        return self.analysis_stats.copy()

    def reset_analysis_statistics(self) -> None:
        """Сброс статистики анализа"""
        self.analysis_stats = {
            "total_analyses": 0,
            "ml_predictions": 0,
            "feedback_submissions": 0
        }


__all__ = ['MLTextAnalyzer']
