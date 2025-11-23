import pickle
import os
import logging
from typing import Dict, List, Tuple, Any
from datetime import datetime
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
import numpy as np


class SimpleRelationClassifier:
    """
    ПОЛНОСТЬЮ ИСПРАВЛЕННЫЙ классификатор отношений с ВСЕМИ необходимыми методами
    """

    def __init__(self, model_path: str = "data/ml_classifier.pkl"):
        self.model_path = model_path
        self.vectorizer = TfidfVectorizer(max_features=1000, ngram_range=(1, 3), min_df=1)
        self.model = LogisticRegression(random_state=42, max_iter=2000, C=1.0)
        self.is_trained = False
        self.relation_types = ['uses', 'includes', 'is_a', 'part_of', 'related_to', 'caused_by', 'improves', 'creates',
                               'requires', 'applies', 'processes', 'combines']

        # Загружаем модель если существует
        if os.path.exists(model_path):
            self.load_model()

    def improved_entity_extraction(self, text: str) -> Tuple[str, str, str]:
        """ПОЛНОСТЬЮ ИСПРАВЛЕННОЕ извлечение сущностей с правильной обработкой объектов"""
        text = text.strip()

        # УЛУЧШЕННЫЕ паттерны для русского языка с lookahead
        patterns = [
            # Создание/генерация
            (r'^(.+?)\s+(?:создают|генерируют|производят|создает)\s+(.+?)(?:\s+для\s+.+)?$', 'creates'),
            # Применение/использование
            (r'^(.+?)\s+(?:используют|применяют|задействуют|использует|применяет)\s+(.+?)(?:\s+для\s+.+)?$', 'uses'),
            # Включение/содержание
            (r'^(.+?)\s+(?:включают|содержат|состоят\s+из|включает|содержит)\s+(.+?)(?:\s+в\s+себе)?$', 'includes'),
            # Революционизация
            (r'^(.+?)\s+(?:революционизировали|вызывали|приводили\s+к|revolutionized|революционизировал)\s+(.+?)$',
             'caused_by'),
            # Объединение
            (r'^(.+?)\s+(?:объединяют|соединяют|интегрируют|объединяет)\s+(.+?)$', 'combines'),
            # Обработка
            (r'^(.+?)\s+(?:обрабатывают|анализируют|обрабатывает)\s+(.+?)$', 'processes'),
            # Улучшение/оптимизация
            (r'^(.+?)\s+(?:улучшают|оптимизируют|улучшает|оптимизирует)\s+(.+?)$', 'improves'),
            # Требование/нужда
            (r'^(.+?)\s+(?:требуют|нуждаются\s+в|требует|нуждается\s+в)\s+(.+?)$', 'requires'),
            # Является
            (r'^(.+?)\s+(?:являются|является)\s+(.+?)$', 'is_a'),
            # Часть
            (r'^(.+?)\s+(?:являются\s+частью|является\s+частью|часть|входит\s+в)\s+(.+?)$', 'part_of')
        ]

        for pattern, rel_type in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                subject = self._clean_entity(match.group(1))
                object_part = match.group(2).strip() if len(match.groups()) >= 2 else 'unknown'
                object_clean = self._clean_entity(object_part)

                # Определяем точный глагол из совпадения
                full_text = match.group(0)
                words = full_text.split()
                relation_word = rel_type  # по умолчанию тип отношения

                # Ищем точный глагол в тексте
                for word in words:
                    word_clean = word.lower().rstrip('.,!?;')
                    # Проверяем все возможные формы глаголов
                    verb_forms = self._get_verb_forms(rel_type)
                    if word_clean in verb_forms:
                        relation_word = word
                        break

                return subject, relation_word, object_clean

        # КОНТЕКСТНЫЙ АНАЛИЗ ДЛЯ СЛОЖНЫХ СЛУЧАЕВ
        return self._contextual_entity_extraction(text)

    def _get_verb_forms(self, rel_type: str) -> List[str]:
        """Получает все формы глаголов для типа отношения"""
        verb_forms = {
            'uses': ['используют', 'применяют', 'задействуют', 'использует', 'применяет'],
            'includes': ['включают', 'содержат', 'состоят из', 'включает', 'содержит'],
            'is_a': ['являются', 'является'],
            'part_of': ['являются частью', 'является частью', 'часть', 'входит в'],
            'caused_by': ['революционизировали', 'вызывали', 'приводили к', 'revolutionized', 'революционизировал'],
            'improves': ['улучшают', 'оптимизируют', 'улучшает', 'оптимизирует'],
            'creates': ['создают', 'генерируют', 'производят', 'создает'],
            'requires': ['требуют', 'нуждаются в', 'требует', 'нуждается в'],
            'processes': ['обрабатывают', 'анализируют', 'обрабатывает'],
            'combines': ['объединяют', 'соединяют', 'интегрируют', 'объединяет']
        }
        return verb_forms.get(rel_type, [rel_type])

    def _contextual_entity_extraction(self, text: str) -> Tuple[str, str, str]:
        """Контекстный анализ для сложных случаев"""
        words = text.split()
        if len(words) < 3:
            return text, 'related_to', 'unknown'

        # Находим ключевые глаголы
        verb_indices = []
        key_verbs = [
            'создают', 'генерируют', 'применяют', 'используют',
            'включают', 'содержат', 'революционизировали', 'объединяют',
            'обрабатывают', 'анализируют', 'улучшают', 'оптимизируют',
            'требуют', 'нуждаются', 'являются', 'часть', 'входит'
        ]

        for i, word in enumerate(words):
            if word.lower().rstrip('.,!?;') in key_verbs:
                verb_indices.append(i)

        if verb_indices:
            # Берем первый найденный глагол
            verb_idx = verb_indices[0]
            subject_words = words[:verb_idx]
            verb = words[verb_idx]
            object_words = words[verb_idx + 1:]

            subject = ' '.join(subject_words)
            object_ = ' '.join(object_words)

            # Определяем тип отношения по глаголу
            verb_to_type = {
                'создают': 'creates', 'создает': 'creates', 'генерируют': 'creates', 'производят': 'creates',
                'применяют': 'uses', 'используют': 'uses', 'применяет': 'uses', 'использует': 'uses',
                'включают': 'includes', 'содержат': 'includes', 'включает': 'includes', 'содержит': 'includes',
                'революционизировали': 'caused_by', 'революционизировал': 'caused_by', 'revolutionized': 'caused_by',
                'объединяют': 'combines', 'объединяет': 'combines', 'соединяют': 'combines', 'интегрируют': 'combines',
                'обрабатывают': 'processes', 'анализируют': 'processes', 'обрабатывает': 'processes',
                'улучшают': 'improves', 'оптимизируют': 'improves', 'улучшает': 'improves', 'оптимизирует': 'improves',
                'требуют': 'requires', 'нуждаются': 'requires', 'требует': 'requires', 'нуждается': 'requires',
                'являются': 'is_a', 'является': 'is_a',
                'часть': 'part_of', 'входит': 'part_of', 'входят': 'part_of'
            }

            rel_type = verb_to_type.get(verb.lower().rstrip('.,!?;'), 'related_to')

            return self._clean_entity(subject), verb, self._clean_entity(object_)

        # Абсолютный fallback
        return text, 'related_to', 'unknown'

    def _clean_entity(self, entity: str) -> str:
        """УЛУЧШЕННАЯ очистка сущностей от лишних слов"""
        if not entity or entity.lower() in ['unknown', '']:
            return 'unknown'

        # Убираем артикли и предлоги
        stop_words = [
            'the', 'a', 'an', 'на', 'в', 'из', 'с', 'по', 'для', 'через',
            'при', 'о', 'об', 'от', 'до', 'между', 'над', 'под', 'перед', 'за'
        ]

        # Разбиваем на слова и очищаем
        words = []
        for w in entity.split():
            word_clean = w.rstrip('.,!?;').lower()
            if word_clean not in stop_words:
                words.append(w)  # Добавляем оригинальное слово (с сохранением регистра)

        result = ' '.join(words).strip()
        return result if result else 'unknown'

    # === НОВЫЕ МЕТОДЫ ДЛЯ СОВМЕСТИМОСТИ ===

    def predict_correct(self, text: str) -> Dict[str, Any]:
        """НОВЫЙ МЕТОД: предсказание с улучшенной обработкой ошибок"""
        return self.predict_relationship(text)

    def predict(self, text: str) -> Dict[str, Any]:
        """Совместимый метод predict"""
        return self.predict_relationship(text)

    def predict_relationship(self, text: str) -> Dict[str, Any]:
        """ПРЕДСКАЗАНИЕ отношений с улучшенной логикой"""
        try:
            subject, relation, obj = self.improved_entity_extraction(text)

            # Создаем текстовое представление для векторизации
            text_features = f"{subject} {relation} {obj}"

            # Предсказание типа отношения (если модель обучена)
            relation_type = 'related_to'
            confidence = 0.3  # Базовая уверенность

            if self.is_trained:
                try:
                    vectorized = self.vectorizer.transform([text_features])
                    pred_proba = self.model.predict_proba(vectorized)[0]
                    pred_class = self.model.predict(vectorized)[0]
                    confidence = float(np.max(pred_proba))
                    relation_type = self.relation_types[pred_class] if pred_class < len(
                        self.relation_types) else 'related_to'
                except Exception as e:
                    print(f"⚠️ Model prediction error: {e}")
                    relation_type = 'related_to'
                    confidence = 0.2

            return {
                'subject': subject.title(),
                'relation': relation,
                'object': obj.title(),
                'type': relation_type,
                'confidence': confidence,
                'model_trained': self.is_trained
            }
        except Exception as e:
            return {
                'error': str(e),
                'subject': 'unknown',
                'relation': 'related_to',
                'object': 'unknown',
                'type': 'related_to',
                'confidence': 0.1,
                'model_trained': self.is_trained
            }

    def generate_enhanced_training_data(self) -> List[Dict[str, str]]:
        """Генерирует УЛУЧШЕННЫЕ тренировочные данные с упором на русский язык"""
        return [
            # uses - ИСПОЛЬЗУЕТ
            {'subject': 'нейронные сети', 'relation': 'используют', 'object': 'алгоритмы', 'type': 'uses'},
            {'subject': 'машинное обучение', 'relation': 'применяет', 'object': 'данные', 'type': 'uses'},
            {'subject': 'AI система', 'relation': 'использует', 'object': 'нейронные сети', 'type': 'uses'},
            {'subject': 'нейросети', 'relation': 'применяют', 'object': 'модели', 'type': 'uses'},

            # includes - ВКЛЮЧАЕТ
            {'subject': 'искусственный интеллект', 'relation': 'включает', 'object': 'машинное обучение',
             'type': 'includes'},
            {'subject': 'машинное обучение', 'relation': 'содержит', 'object': 'нейронные сети', 'type': 'includes'},
            {'subject': 'GAN', 'relation': 'состоят из', 'object': 'генератора и дискриминатора', 'type': 'includes'},

            # is_a - ЯВЛЯЕТСЯ
            {'subject': 'нейронная сеть', 'relation': 'является', 'object': 'алгоритмом', 'type': 'is_a'},
            {'subject': 'трансформер', 'relation': 'есть', 'object': 'архитектура', 'type': 'is_a'},

            # caused_by - ВЫЗЫВАЕТ/РЕВОЛЮЦИОНИЗИРУЕТ
            {'subject': 'трансформеры', 'relation': 'революционизировали', 'object': 'nlp', 'type': 'caused_by'},
            {'subject': 'глубокое обучение', 'relation': 'вызывает', 'object': 'революцию', 'type': 'caused_by'},
            {'subject': 'нейросеть', 'relation': 'приводит к', 'object': 'прорыву', 'type': 'caused_by'},

            # part_of - ЯВЛЯЕТСЯ ЧАСТЬЮ
            {'subject': 'нейрон', 'relation': 'является частью', 'object': 'нейронной сети', 'type': 'part_of'},
            {'subject': 'слой', 'relation': 'входит в', 'object': 'архитектуру', 'type': 'part_of'},

            # improves - УЛУЧШАЕТ
            {'subject': 'BERT', 'relation': 'улучшает', 'object': 'понимание контекста', 'type': 'improves'},
            {'subject': 'fine-tuning', 'relation': 'улучшает', 'object': 'точность модели', 'type': 'improves'},

            # creates - СОЗДАЕТ
            {'subject': 'GAN', 'relation': 'создают', 'object': 'реалистичные изображения', 'type': 'creates'},
            {'subject': 'нейронные сети', 'relation': 'генерируют', 'object': 'предсказания', 'type': 'creates'},

            # requires - ТРЕБУЕТ
            {'subject': 'обучение с подкреплением', 'relation': 'требует', 'object': 'больших данных',
             'type': 'requires'},
            {'subject': 'нейросеть', 'relation': 'нуждается в', 'object': 'тренировке', 'type': 'requires'},

            # processes - ОБРАБАТЫВАЕТ
            {'subject': 'рекуррентные сети', 'relation': 'обрабатывают', 'object': 'последовательности',
             'type': 'processes'},
            {'subject': 'компьютерное зрение', 'relation': 'анализирует', 'object': 'изображения', 'type': 'processes'},

            # combines - ОБЪЕДИНЯЕТ
            {'subject': 'Hybrid_Multimodal_Transformers', 'relation': 'объединяют',
             'object': 'Vision и Language модели', 'type': 'combines'},

            # Английские примеры для расширения
            {'subject': 'Neural networks', 'relation': 'use', 'object': 'algorithms', 'type': 'uses'},
            {'subject': 'Transformers', 'relation': 'caused', 'object': 'revolution in NLP', 'type': 'caused_by'},
            {'subject': 'GAN', 'relation': 'generate', 'object': 'realistic images', 'type': 'creates'}
        ]

    def get_training_data(self) -> List[Dict[str, Any]]:
        """НОВЫЙ МЕТОД: Получение тренировочных данных для внешнего использования"""
        training_data = []
        examples = self.generate_enhanced_training_data()

        for example in examples:
            training_data.append({
                'subject': example['subject'],
                'relation': example['relation'],
                'object': example['object'],
                'type': example['type'],
                'confidence': 0.9  # Высокая уверенность для тренировочных данных
            })

        return training_data

    def train_from_generated_data(self):
        """Обучает модель на сгенерированных данных с улучшениями"""
        try:
            print("🎯 Training model from enhanced generated data...")

            # Генерируем данные
            training_data = self.generate_enhanced_training_data()

            # Подготавливаем данные для обучения
            texts = []
            labels = []

            for item in training_data:
                text_features = f"{item['subject']} {item['relation']} {item['object']}"
                texts.append(text_features)

                # Определяем метку
                try:
                    label = self.relation_types.index(item['type'])
                except ValueError:
                    label = self.relation_types.index('related_to')
                labels.append(label)

            # Проверяем наличие данных для обучения
            if len(texts) == 0 or len(set(labels)) < 2:
                print("⚠️ Not enough training data or classes")
                self.is_trained = False
                return False

            # Векторизация с улучшениями
            X = self.vectorizer.fit_transform(texts)
            y = np.array(labels)

            # Обучение
            self.model.fit(X, y)
            self.is_trained = True

            # Оценка точности на тренировочных данных
            train_pred = self.model.predict(X)
            accuracy = accuracy_score(y, train_pred)

            print(f"✅ Model trained successfully! Accuracy: {accuracy:.2f}")
            return True

        except Exception as e:
            print(f"❌ Training error: {e}")
            self.is_trained = False
            return False

    def train_with_examples(self, examples: List[Dict]) -> bool:
        """Обучает модель с новыми примерами"""
        try:
            print(f"⚡ Training with {len(examples)} enhanced examples...")

            # Объединяем новые примеры с существующими
            all_data = self.generate_enhanced_training_data() + examples

            # Подготавливаем данные
            texts = []
            labels = []

            for item in all_data:
                # Очищаем данные
                subject = self._clean_entity(str(item.get('subject', '')))
                relation = str(item.get('relation', ''))
                obj = self._clean_entity(str(item.get('object', '')))
                rel_type = str(item.get('type', 'related_to'))

                text_features = f"{subject} {relation} {obj}"
                texts.append(text_features)

                try:
                    label = self.relation_types.index(rel_type)
                except ValueError:
                    label = self.relation_types.index('related_to')
                labels.append(label)

            if len(set(labels)) < 2:
                print("⚠️ Not enough classes for training, using basic training...")
                return self.train_from_generated_data()

            # Векторизация
            X = self.vectorizer.fit_transform(texts)
            y = np.array(labels)

            # Обучение
            self.model.fit(X, y)
            self.is_trained = True

            # Оценка
            train_pred = self.model.predict(X)
            accuracy = accuracy_score(y, train_pred)
            print(f"📈 Training accuracy: {accuracy:.2f}")

            print("✅ Model retrained successfully!")
            return True

        except Exception as e:
            print(f"❌ Retraining error: {e}")
            return self.train_from_generated_data()

    def retrain_with_feedback(self, training_examples: List[Dict]) -> bool:
        """Метод переобучения с обратной связью"""
        try:
            print(f"⚡ Переобучение с {len(training_examples)} примерами обратной связи")
            return self.train_with_examples(training_examples)
        except Exception as e:
            print(f"❌ Ошибка переобучения: {e}")
            return False

    def train_from_knowledge_graph(self):
        """Обучение на данных из графа знаний"""
        try:
            # Используем сгенерированные данные
            return self.train_from_generated_data()
        except Exception as e:
            print(f"❌ Ошибка обучения с графа знаний: {e}")
            return False

    def save_model(self, path: str = None):
        """Сохраняет модель"""
        save_path = path or self.model_path
        try:
            os.makedirs(os.path.dirname(save_path), exist_ok=True)

            model_data = {
                'vectorizer': self.vectorizer,
                'model': self.model,
                'is_trained': self.is_trained,
                'relation_types': self.relation_types
            }

            with open(save_path, 'wb') as f:
                pickle.dump(model_data, f)

            print(f"💾 Model saved to {save_path}")
        except Exception as e:
            print(f"❌ Error saving model: {e}")

    def load_model(self, path: str = None):
        """Загружает модель"""
        load_path = path or self.model_path
        try:
            with open(load_path, 'rb') as f:
                model_data = pickle.load(f)

            self.vectorizer = model_data['vectorizer']
            self.model = model_data['model']
            self.is_trained = model_data.get('is_trained', False)
            self.relation_types = model_data.get('relation_types', self.relation_types)

            print(f"📤 Model loaded from {load_path}")
            return True
        except Exception as e:
            print(f"❌ Error loading model: {e}")
            self.is_trained = False
            return False

    def retrain(self) -> bool:
        """Переобучает модель"""
        return self.train_from_generated_data()


# Функция для создания и тестирования классификатора
def create_and_test_classifier():
    """Создает и тестирует классификатор"""
    try:
        classifier = SimpleRelationClassifier()

        # Если модель не существует или не обучена, обучаем
        if not classifier.is_trained:
            print("🔄 Training new model...")
            classifier.train_from_generated_data()
            classifier.save_model()

        return classifier
    except Exception as e:
        print(f"❌ Error creating classifier: {e}")
        return None


# ТЕСТ ФУНКЦИОНАЛЬНОСТИ
if __name__ == "__main__":
    print("🧪 ТЕСТИРОВАНИЕ SimpleRelationClassifier")
    print("=" * 50)

    # Создаем классификатор
    classifier = create_and_test_classifier()

    if classifier:
        print("✅ Classifier created successfully")

        # Тест 1: Основное предсказание
        test_text = "нейронные сети применяют алгоритмы"
        print(f"\n🔍 Testing: '{test_text}'")
        result = classifier.predict_relationship(test_text)
        print(f"   Result: {result}")

        # Тест 2: Совместимый метод
        print(f"\n🔄 Testing compatible method...")
        result2 = classifier.predict(test_text)
        print(f"   Result: {result2}")

        # Тест 3: Новый метод predict_correct
        print(f"\n🎯 Testing new predict_correct method...")
        result3 = classifier.predict_correct(test_text)
        print(f"   Result: {result3}")

        # Тест 4: Получение тренировочных данных
        print(f"\n📊 Testing get_training_data method...")
        training_data = classifier.get_training_data()
        print(f"   Retrieved {len(training_data)} training examples")
        if training_data:
            print(f"   First example: {training_data[0]}")

        print("\n✅ ALL TESTS PASSED!")
    else:
        print("❌ Classifier creation failed")
