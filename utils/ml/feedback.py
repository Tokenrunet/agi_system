"""
📊 ML Feedback System - Система обратной связи для ML
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Any


class MLFeedbackSystem:
    """Система обратной связи для ML модели"""

    def __init__(self, feedback_file: str = "data/ml_feedback.json"):
        self.feedback_file = feedback_file
        self.ensure_feedback_file()
        # Автоматическая очистка при запуске
        self.clean_duplicate_feedback()
        print("✅ MLFeedbackSystem инициализирован")

    def ensure_feedback_file(self):
        """Создает файл обратной связи если его нет с унифицированной структурой"""
        if not os.path.exists(self.feedback_file):
            os.makedirs(os.path.dirname(self.feedback_file), exist_ok=True)

            initial_data = {
                "feedbacks": [],
                "statistics": {
                    "total_feedbacks": 0,
                    "positive_feedbacks": 0,
                    "negative_feedbacks": 0,
                    "accuracy": 0.0,
                    "last_updated": datetime.now().isoformat()
                },
                "version": "3.0"
            }

            with open(self.feedback_file, 'w', encoding='utf-8') as f:
                json.dump(initial_data, f, ensure_ascii=False, indent=2)
            print(f"📝 Создан новый файл обратной связи: {self.feedback_file}")

    def add_feedback(self, text: str, prediction: Dict[str, Any],
                     is_correct: bool, user_correction: Any = None,
                     prediction_index: int = 0, **kwargs) -> bool:
        """Добавляет обратную связь"""
        try:
            print(f"💾 Сохраняем обратную связь для: '{text[:50]}...'")

            # Извлекаем дополнительные параметры если переданы
            analysis_method = kwargs.get('analysis_method', 'unknown')
            confidence = kwargs.get('confidence', prediction.get('confidence', 0.0))

            # Загружаем существующие данные
            with open(self.feedback_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # Создаем запись обратной связи
            feedback_entry = {
                "id": f"ml_fb_{len(data['feedbacks']) + 1}_{int(datetime.now().timestamp())}",
                "timestamp": datetime.now().isoformat(),
                "text": text,
                "prediction": {
                    "subject": prediction.get('subject', ''),
                    "relation": prediction.get('relation', ''),
                    "object": prediction.get('object', ''),
                    "type": prediction.get('relationship_type') or prediction.get('type', 'related_to'),
                    "confidence": confidence,
                    "index": prediction_index,
                    "analysis_method": analysis_method
                },
                "is_correct": is_correct,
                "user_correction": self._normalize_user_correction(user_correction),
                "source": "ml_system",
                "metadata": kwargs
            }

            # Добавляем в список
            data['feedbacks'].append(feedback_entry)

            # Обновляем статистику
            self._update_statistics(data)

            # Сохраняем
            with open(self.feedback_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            print(f"✅ Обратная связь #{len(data['feedbacks'])} сохранена!")
            return True

        except Exception as e:
            print(f"❌ Ошибка сохранения обратной связи: {e}")
            return False

    def _normalize_user_correction(self, user_correction: Any) -> Dict[str, Any]:
        """Нормализует пользовательское исправление"""
        if isinstance(user_correction, str):
            # Простая строка - это тип отношения
            normalized_type = self._normalize_relation_type(user_correction)
            return {
                "relationship_type": normalized_type,
                "type": "simple_type_correction",
                "confidence_boost": 0.1
            }
        elif isinstance(user_correction, dict):
            # Словарь с полями - полное исправление
            subject = str(user_correction.get('subject', '')).strip()
            relation = str(user_correction.get('relation', '')).strip()
            object_ = str(user_correction.get('object', '')).strip()
            rel_type = str(user_correction.get('relationship_type', 'related_to')).strip()

            # ВАЛИДАЦИЯ ДАННЫХ
            if not subject or not object_ or not relation:
                # fallback на тип отношения
                return {
                    "relationship_type": self._normalize_relation_type(rel_type),
                    "type": "type_only_correction",
                    "confidence_boost": 0.05
                }

            return {
                "subject": subject,
                "relation": relation,
                "object": object_,
                "relationship_type": self._normalize_relation_type(rel_type),
                "type": "full_correction",
                "confidence_boost": 0.15
            }
        else:
            return {"type": "unknown", "data": user_correction, "confidence_boost": 0.0}

    def _normalize_relation_type(self, rel_type: str) -> str:
        """Нормализует тип отношения"""
        type_mapping = {
            'использует': 'uses',
            'применяет': 'uses',
            'включает': 'includes',
            'содержит': 'includes',
            'является': 'is_a',
            'часть': 'part_of',
            'является частью': 'part_of',
            'входит в': 'part_of',
            'связан с': 'related_to',
            'связано_с': 'related_to',
            'вызывает': 'caused_by',
            'приводит к': 'caused_by',
            'revolutionized': 'caused_by',
            'революционизировал': 'caused_by',
            'революционизировали': 'caused_by',
            'улучшает': 'improves',
            'оптимизирует': 'improves',
            'создает': 'creates',
            'генерирует': 'creates',
            'требует': 'requires',
            'нуждается': 'requires',
            'объединяет': 'combines',
            'соединяет': 'combines'
        }

        # Пробуем найти точное совпадение
        normalized = type_mapping.get(rel_type.lower().strip())
        if normalized:
            return normalized

        # Пробуем частичное совпадение
        for russian, english in type_mapping.items():
            if russian in rel_type.lower():
                return english

        return 'related_to'  # fallback

    def clean_duplicate_feedback(self) -> int:
        """Очищает дублирующие записи обратной связи"""
        try:
            with open(self.feedback_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            original_count = len(data.get('feedbacks', []))

            # Удаляем дубликаты по тексту и результату
            seen = set()
            unique_feedbacks = []

            for feedback in data.get('feedbacks', []):
                # Создаем уникальный ключ
                text = feedback.get('text', '').strip().lower()
                is_correct = feedback.get('is_correct', False)
                prediction_type = feedback.get('prediction', {}).get('type', '')

                key = f"{text}|{is_correct}|{prediction_type}"

                if key not in seen:
                    seen.add(key)
                    unique_feedbacks.append(feedback)

            # Обновляем данные
            data['feedbacks'] = unique_feedbacks
            self._update_statistics(data)

            # Сохраняем
            with open(self.feedback_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            removed_count = original_count - len(unique_feedbacks)
            print(f"🗑️ Удалено {removed_count} дублирующих записей")

            return removed_count

        except Exception as e:
            print(f"❌ Ошибка очистки дубликатов: {e}")
            return 0

    def _update_statistics(self, data: Dict):
        """Обновляет статистику обратной связи"""
        if 'statistics' not in data:
            data['statistics'] = {}

        stats = data['statistics']
        feedbacks = data.get('feedbacks', [])

        stats['total_feedbacks'] = len(feedbacks)
        stats['positive_feedbacks'] = len([f for f in feedbacks if f.get('is_correct', False)])
        stats['negative_feedbacks'] = len([f for f in feedbacks if not f.get('is_correct', True)])
        stats['last_updated'] = datetime.now().isoformat()

        # Вычисляем точность
        if stats['total_feedbacks'] > 0:
            stats['accuracy'] = stats['positive_feedbacks'] / stats['total_feedbacks']

    def get_feedback_statistics(self) -> Dict[str, Any]:
        """Возвращает статистику обратной связи"""
        try:
            with open(self.feedback_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return data.get('statistics', self._get_default_statistics())
        except Exception as e:
            print(f"⚠️ Ошибка получения статистики: {e}")
            return self._get_default_statistics()

    def _get_default_statistics(self) -> Dict[str, Any]:
        """Возвращает статистику по умолчанию"""
        return {
            "total_feedbacks": 0,
            "positive_feedbacks": 0,
            "negative_feedbacks": 0,
            "accuracy": 0.0,
            "last_updated": datetime.now().isoformat()
        }

    def get_training_data(self) -> List[Dict[str, Any]]:
        """Генерирует данные для переобучения модели"""
        try:
            with open(self.feedback_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            feedbacks = data.get('feedbacks', [])
            training_data = []

            for feedback in feedbacks:
                # Только некорректные предсказания с исправлениями
                if not feedback.get('is_correct', True) and feedback.get('user_correction'):
                    training_data.append({
                        'text': feedback['text'],
                        'user_correction': feedback['user_correction'],
                        'original_prediction': feedback.get('prediction', {}),
                        'timestamp': feedback['timestamp']
                    })

            print(f"📊 Подготовлено {len(training_data)} примеров для обучения")
            return training_data

        except Exception as e:
            print(f"⚠️ Ошибка получения training data: {e}")
            return []

    def get_all_feedback(self) -> List[Dict[str, Any]]:
        """Получает все записи обратной связи"""
        try:
            with open(self.feedback_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return data.get('feedbacks', [])
        except Exception as e:
            print(f"⚠️ Ошибка получения всех feedback: {e}")
            return []


# Создаем глобальный экземпляр для совместимости
feedback_system = MLFeedbackSystem()

# Проверяем, что это правильный тип
if not isinstance(feedback_system, MLFeedbackSystem):
    print(f"⚠️  ВНИМАНИЕ: feedback_system имеет неправильный тип: {type(feedback_system)}")
    # Создаем правильный экземпляр
    feedback_system = MLFeedbackSystem()

# Также создаем функцию для получения системы
def get_feedback_system():
    global feedback_system
    if not isinstance(feedback_system, MLFeedbackSystem):
        feedback_system = MLFeedbackSystem()
    return feedback_system

# Экспортируем нужные компоненты
__all__ = ['MLFeedbackSystem', 'feedback_system', 'get_feedback_system']
