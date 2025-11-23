# utils/ml/__init__.py
"""
🤖 ML Package Init - Инициализация ML компонентов
"""

# Импортируем в правильном порядке, чтобы избежать циклических зависимостей
from .simple_ml_classifier import SimpleRelationClassifier

# Теперь можно безопасно импортировать остальные компоненты
try:
    from .classifier import EnhancedRelationClassifier
except ImportError:
    # Создаем заглушку если класс не найден
    class EnhancedRelationClassifier:
        def __init__(self):
            self.is_trained = False
            self.relation_types = []

        def predict(self, text):
            return []

# Импортируем в правильном порядке
from .feedback import MLFeedbackSystem, feedback_system, get_feedback_system
from .training import MLTrainingManager, EnhancedTrainingGenerator
from .analyzer import MLTextAnalyzer
from .quality import MLQualityAnalyzer
from .enhanced_ml_analyzer import EnhancedMLAnalyzer, create_enhanced_ml_analyzer

__all__ = [
    'SimpleRelationClassifier',  # Должен быть первым
    'EnhancedRelationClassifier',
    'MLFeedbackSystem',
    'feedback_system',
    'get_feedback_system',
    'MLTrainingManager',
    'EnhancedTrainingGenerator',
    'MLTextAnalyzer',
    'MLQualityAnalyzer',
    'EnhancedMLAnalyzer',
    'create_enhanced_ml_analyzer'
]
