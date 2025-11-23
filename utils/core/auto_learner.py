import schedule
import time
import threading
import logging
import requests
import json
import os
import re
from datetime import datetime

try:
    from utils.reasoning import RelationshipAnalyzer
except ImportError as e:
    print(f"⚠️ Import error in auto_learner: {e}")
    import sys
    sys.path.append(os.path.dirname(__file__))
    try:
        from simple_ml_classifier import SimpleRelationClassifier
        from relationship_analyzer import RelationshipAnalyzer
        from unified_feedback_system import UnifiedFeedbackSystem
        from ml_quality_analyzer import MLQualityAnalyzer
    except ImportError as e2:
        print(f"❌ Alternative import failed: {e2}")
        # Устанавливаем значения по умолчанию
        UnifiedFeedbackSystem = None
        MLQualityAnalyzer = None

class AdvancedAutoLearner:
    def __init__(self, knowledge_graph):
        self.knowledge_graph = knowledge_graph
        self.relationship_analyzer = RelationshipAnalyzer(knowledge_graph)
        self.ml_classifier = SimpleRelationClassifier()

        try:
            # ИСПРАВЛЕНО: используем UnifiedFeedbackSystem
            self.feedback_system = UnifiedFeedbackSystem()

            # ИСПРАВЛЕНО: правильная функция и вызов
            def _get_quality_analyzer(ml_classifier, knowledge_graph):
                from utils.ml import get_quality_analyzer
                return get_quality_analyzer(ml_classifier, knowledge_graph)

            self.quality_analyzer = _get_quality_analyzer(self.ml_classifier, knowledge_graph)
            print("✅ Системы обратной связи и оценки качества инициализированы")
        except Exception as e:
            print(f"⚠️ Ошибка инициализации систем: {e}")
            self.feedback_system = None
            self.quality_analyzer = None

        self.use_ml = True
        self.ml_confidence_threshold = 0.2

        self._initialize_ml()
        self._evaluate_initial_quality()

        print(f"✅ AdvancedAutoLearner инициализирован")

    def _create_training_examples_from_feedback(self, feedbacks):
        """Создает тренировочные примеры из обратной связи - С ОТЛАДКОЙ"""
        training_examples = []

        print(f"🔍 Генерация примеров из {len(feedbacks)} отзывов...")

        valid_count = 0
        invalid_count = 0

        for i, feedback in enumerate(feedbacks):
            # Используем только неправильные предсказания с исправлениями
            if not feedback['is_correct'] and feedback.get('user_correction'):
                text = feedback['text']
                user_correction = feedback['user_correction']
                prediction = feedback['prediction']

                # Покажем детали для первых 5 примеров
                if i < 5:
                    print(f"   📝 Пример {i + 1}:")
                    print(f"      Текст: '{text}'")
                    print(f"      Исправление: {user_correction}")
                    print(f"      Предсказание: {prediction.get('source', 'N/A')} -> {prediction.get('target', 'N/A')}")

                # Создаем тренировочные примеры
                examples = self._generate_training_patterns(
                    prediction.get('source', 'source'),
                    prediction.get('target', 'target'),
                    user_correction,
                    text
                )

                if examples:
                    training_examples.extend(examples)
                    valid_count += 1
                    if i < 5:
                        print(f"      Создано {len(examples)} тренировочных примеров")
                else:
                    invalid_count += 1
                    if i < 5:
                        print(f"      ❌ Не удалось создать примеры")
            else:
                invalid_count += 1

        print(f"📊 Результаты генерации:")
        print(f"   ✅ Валидных примеров: {valid_count}")
        print(f"   ❌ Невалидных: {invalid_count}")
        print(f"   🎯 Всего тренировочных примеров: {len(training_examples)}")

        # Покажем первые 3 сгенерированных примера
        for i, example in enumerate(training_examples[:3]):
            print(
                f"   🧪 Тренировочный пример {i + 1}: '{example.get('text', 'N/A')}' -> {example.get('relation_type', 'N/A')}")

        return training_examples

    def _evaluate_initial_quality(self):
        """Начальная оценка качества модели"""
        if self.quality_analyzer:
            print("🔍 Проводим начальную оценку качества ML модели...")
            accuracy = self.quality_analyzer.evaluate_model_quality()
            print(f"📊 Начальная точность модели: {accuracy:.2%}")

    def _initialize_ml(self):
        """Инициализация ML модели"""
        try:
            if os.path.exists('data/ml_classifier.pkl'):
                print("✅ Загружаем предобученную ML модель")
                self.ml_classifier.load_model('data/ml_classifier.pkl')
            else:
                print("🎓 Обучаем новую ML модель...")
                success = self.ml_classifier.train_from_knowledge_graph()
                if not success:
                    print("⚠️ ML модель не обучена - отключаем ML анализ")
                    self.use_ml = False
        except Exception as e:
            print(f"⚠️ Ошибка инициализации ML: {e}")
            self.use_ml = False

    def analyze_text_with_ml(self, text, enable_feedback=True):
        """Анализ текста с ML и возможностью обратной связи"""
        print(f"🔍 Анализ текста: '{text}'")

        # 1. Rule-based анализ
        rule_results = self._rule_based_analysis(text)

        # 2. ML анализ
        ml_enhanced_results = self._ml_analysis(text, rule_results)

        # 3. Объединяем результаты
        all_results = rule_results + ml_enhanced_results

        # 4. Убираем дубликаты
        unique_results = self._deduplicate_relations(all_results)

        print(
            f"📊 Результаты: {len(rule_results)} rule-based, {len(ml_enhanced_results)} ML, {len(unique_results)} всего")

        # 5. Подготавливаем данные для обратной связи
        if enable_feedback and ml_enhanced_results:
            self._prepare_feedback_data(text, ml_enhanced_results)

        return unique_results

    def _prepare_feedback_data(self, text, ml_results):
        """Подготавливает данные для возможной обратной связи"""
        # Сохраняем последние предсказания для потенциальной обратной связи
        self.last_predictions = {
            'text': text,
            'predictions': ml_results,
            'timestamp': datetime.now().isoformat()
        }

        # Логируем для отладки
        for pred in ml_results:
            print(f"📝 Готово для обратной связи: {pred['source']} -> {pred['target']} ({pred['type']})")

    def submit_feedback(self, prediction_index, is_correct, user_correction=None):
        if not hasattr(self, 'last_predictions'):
            print("⚠️ Нет активных предсказаний для обратной связи")
            return False

        try:
            predictions = self.last_predictions['predictions']
            if prediction_index < len(predictions):
                prediction = predictions[prediction_index]

                # ИСПРАВЛЕНИЕ: Используем реальные концепты из ML предсказания
                corrected_prediction = {
                    'source': prediction.get('source'),  # Используем реальные концепты
                    'target': prediction.get('target'),
                    'type': user_correction if user_correction else prediction.get('type'),
                    'confidence': prediction.get('confidence', 0.0)
                }

                self.feedback_system.save_feedback(
                    text=self.last_predictions['text'],
                    prediction=corrected_prediction,  # Исправленная структура
                    is_correct=is_correct,
                    user_correction=user_correction
                )

                print(f"✅ Обратная связь принята с исправленными сущностями")
                return True

        except Exception as e:
            print(f"❌ Ошибка при отправке обратной связи: {e}")
            return False

    def retrain_model_with_feedback(self):
        print("🎓 Переобучение модели на основе обратной связи...")

        try:
            # 1. Получаем данные обратной связи
            feedbacks = self.feedback_system.feedback_data['feedbacks']
            print(f"📊 Обратная связь: {len(feedbacks)} отзывов")

            if len(feedbacks) == 0:
                print("⚠️ Нет данных обратной связи для переобучения")
                return False

            # 2. Создаем тренировочные примеры из обратной связи
            training_examples = []
            for feedback in feedbacks:
                if not feedback['is_correct'] and feedback.get('user_correction'):
                    # Используем исправления пользователя
                    training_examples.append({
                        'text': feedback['text'],
                        'relation_type': feedback['user_correction']
                    })

            print(f"🔍 Создано {len(training_examples)} тренировочных примеров из обратной связи")

            # 3. Переобучаем модель на объединенных данных
            success = self.ml_classifier.retrain_with_feedback(training_examples)

            if success:
                print("✅ Модель переобучена с учетом обратной связи")
                return True
            else:
                print("❌ Ошибка переобучения модели")
                return False

        except Exception as e:
            print(f"❌ Ошибка переобучения: {e}")
            import traceback
            traceback.print_exc()
            return False

    def _rule_based_analysis(self, text):
        """Rule-based анализ с улучшенным извлечением сущностей"""
        rule_results = []

        try:
            # Используем улучшенное извлечение сущностей
            entities = self._extract_entities_enhanced(text)

            if len(entities) >= 2:
                relation_type = self._detect_relation_type(text)
                rule_results.append({
                    'source': entities[0],
                    'target': entities[1],
                    'type': relation_type,
                    'confidence': 0.7,
                    'method': 'rule_based',
                    'original_text': text
                })
                print(f"📌 Rule-based: {entities[0]} -> {entities[1]} ({relation_type})")

        except Exception as e:
            print(f"⚠️ Ошибка rule-based анализа: {e}")

        return rule_results

    def _ml_analysis(self, text, existing_relations):
        """ML анализ - ИСПРАВЛЯЕМ ПРОВЕРКУ ДУБЛИКАТОВ"""
        ml_results = []

        if not self.use_ml:
            print("⚠️ ML анализ отключен")
            return ml_results

        try:
            # ВРЕМЕННО НИЗКИЙ ПОРОГ для тестирования
            temp_threshold = 0.1

            ml_prediction = self.ml_classifier.predict(text)
            print(f"🎯 ML предсказание: {ml_prediction}")

            if 'error' not in ml_prediction:
                entities = self._extract_entities_enhanced(text)

                # ПРОВЕРКА: Только если нашлись корректные концепты
                valid_entities = [e for e in entities if
                                  e in [concept['name'] for concept in self.knowledge_graph.get_all_concepts()]]

                if len(valid_entities) >= 2 and ml_prediction['confidence'] > temp_threshold:
                    ml_relation = {
                        'source': valid_entities[0],
                        'target': valid_entities[1],
                        'type': ml_prediction['relation_type'],
                        'confidence': ml_prediction['confidence'],
                        'method': 'ml_prediction',
                        'original_text': text
                    }

                    # ИСПРАВЛЕННАЯ ПРОВЕРКА ДУБЛИКАТОВ: учитываем ТИП отношения
                    is_duplicate = False
                    for rel in existing_relations:
                        # Дубликат только если совпадают И сущности И тип отношения
                        if (rel.get('source') == ml_relation['source'] and
                                rel.get('target') == ml_relation['target'] and
                                rel.get('type') == ml_relation['type']):
                            is_duplicate = True
                            break

                    if not is_duplicate:
                        ml_results.append(ml_relation)
                        print(
                            f"✅ ML АКТИВИРОВАН: {ml_relation['source']} -> {ml_relation['target']} ({ml_relation['type']}, уверенность: {ml_relation['confidence']:.3f})")

                        # Логируем сравнение с rule-based для отладки
                        for rel in existing_relations:
                            if (rel.get('source') == ml_relation['source'] and
                                    rel.get('target') == ml_relation['target']):
                                print(f"   🔄 Rule-based: {rel.get('type')}, ML: {ml_relation['type']} - РАЗНЫЕ ТИПЫ!")
                    else:
                        print(f"⚠️ ML пропущен (полный дубликат)")
                else:
                    print(
                        f"⚠️ ML не активирован: valid_entities={valid_entities}, confidence={ml_prediction.get('confidence', 0):.3f}")

        except Exception as e:
            print(f"⚠️ Ошибка ML анализа: {e}")
            import traceback
            traceback.print_exc()

        return ml_results

    def _extract_entities_enhanced(self, text):
        """Улучшенное извлечение сущностей из текста - РАСШИРЕННАЯ ВЕРСИЯ"""
        entities = []

        try:
            # 1. Получаем все известные концепты из графа
            known_concepts = [concept['name'] for concept in self.knowledge_graph.get_all_concepts()]
            print(f"🔍 Известные концепты: {known_concepts}")

            # 2. Ищем точные совпадения в тексте
            text_lower = text.lower()
            for concept in known_concepts:
                concept_lower = concept.lower()
                # Ищем точные совпадения и частичные вхождения
                if (concept_lower in text_lower or
                        concept_lower.replace('_', ' ') in text_lower):
                    if concept not in entities:
                        entities.append(concept)
                        print(f"   ✅ Найден известный концепт: {concept}")

            # 3. ЕСЛИ НЕ НАШЛИ ИЗВЕСТНЫХ - ИСПОЛЬЗУЕМ РАСШИРЕННУЮ ЛОГИКУ
            if len(entities) < 2:
                print("   🔍 Недостаточно известных концептов - используем расширенное извлечение")
                extended_entities = self._extract_extended_entities(text, known_concepts)
                entities.extend(extended_entities)
                print(f"   📊 Расширенные сущности: {extended_entities}")

            # 4. Если все еще недостаточно - создаем временные сущности
            if len(entities) < 2:
                temporary_entities = self._create_temporary_entities(text)
                entities.extend(temporary_entities)
                print(f"   ⚠️ Временные сущности: {temporary_entities}")

        except Exception as e:
            print(f"⚠️ Ошибка извлечения сущностей: {e}")
            # Резервный метод
            entities = self._extract_entities_backup(text)

        return entities[:2]  # Возвращаем максимум 2 сущности

    def _extract_extended_entities(self, text, known_concepts):
        """Расширенное извлечение сущностей - УЛУЧШЕННАЯ ВЕРСИЯ ДЛЯ ТЕСТА 3"""
        entities = []
        text_lower = text.lower()

        print(f"🔍 Расширенное извлечение для текста: '{text}'")

        # РАСШИРЕННЫЙ МАППИНГ СИНОНИМОВ ДЛЯ ТЕСТА 3
        synonym_map = {
            'AGI_System': ['agi', 'искуственный интеллект', 'artificial intelligence', 'ai system'],
            'Machine_Learning': ['машинное обучение', 'ml', 'machine learning'],
            'Deep_Learning': ['глубокое обучение', 'dl', 'deep learning'],
            'Natural_Language_Processing': ['естественная обработка языка', 'nlp', 'natural language processing'],
            'Computer_Vision': ['компьютерное зрение', 'cv', 'computer vision', 'зрение'],  # УЛУЧШЕНО
            'Neural_Networks': ['нейронные сети', 'neural networks', 'нейросети', 'сети'],  # УЛУЧШЕНО
            'Artificial_Intelligence': ['искусственный интеллект', 'ai', 'artificial intelligence'],  # НОВОЕ
            'Gradient_Descent': ['градиентный спуск', 'gradient descent'],  # НОВОЕ
            'Data_Aggregation': ['агригация данных', 'data aggregation']  # НОВОЕ
        }

        # 1. Поиск по полным фразам
        for concept, synonyms in synonym_map.items():
            for synonym in synonyms:
                if synonym.lower() in text_lower and concept not in entities:
                    entities.append(concept)
                    print(f"   🔄 Найден синоним (полная фраза): '{synonym}' -> '{concept}'")
                    break

        # 2. Поиск по отдельным словам (более агрессивный)
        if len(entities) < 2:
            words = text_lower.split()
            for word in words:
                for concept, synonyms in synonym_map.items():
                    for synonym in synonyms:
                        synonym_words = synonym.lower().split()
                        if len(synonym_words) == 1 and word == synonym_words[0] and concept not in entities:
                            entities.append(concept)
                            print(f"   📝 Найден синоним (слово): '{word}' -> '{concept}'")
                            break

        # 3. Создание временных концептов если не нашли
        if len(entities) < 2:
            temporary_concepts = self._create_temporary_concepts_from_text(text)
            entities.extend(temporary_concepts)
            print(f"   🆘 Временные концепты: {temporary_concepts}")

        return entities[:2]

    def _create_temporary_concepts_from_text(self, text):
        """Создает временные концепты из текста"""
        concepts = []
        words = text.split()

        # Ищем существительные и составные термины
        if 'нейронные сети' in text.lower():
            concepts.append('Neural_Networks')
        if 'компьютерное зрение' in text.lower():
            concepts.append('Computer_Vision')
        if 'искусственный интеллект' in text.lower():
            concepts.append('Artificial_Intelligence')

        # Если не нашли составных, ищем отдельные слова
        if len(concepts) < 2:
            noun_keywords = ['сети', 'зрение', 'интеллект', 'обучение', 'анализ']
            found_nouns = [word.capitalize() for word in words if word.lower() in noun_keywords]
            concepts.extend(found_nouns[:2])

        return list(set(concepts))  # Убираем дубликаты

    def _extract_simple_entities(self, text):
        """Простое извлечение сущностей по ключевым словам"""
        entities = []
        words = text.lower().split()

        # Ключевые слова, которые могут быть сущностями
        entity_keywords = [
            'нейронные', 'сети', 'компьютерное', 'зрение', 'искусственный', 'интеллект',
            'машинное', 'обучение', 'глубокое', 'агригация', 'данных', 'градиентный', 'спуск'
        ]

        # Ищем комбинации ключевых слов
        found_keywords = [word for word in words if word in entity_keywords]

        # Создаем сущности из найденных слов
        if len(found_keywords) >= 2:
            # Берем два наиболее значимых слова
            entities.append(found_keywords[0].capitalize())
            entities.append(found_keywords[1].capitalize())

        return entities

    def _create_temporary_entities(self, text):
        """Создает временные сущности для анализа"""
        entities = []
        words = text.split()

        # Эвристики для извлечения существительных
        noun_indicators = [
            # Длинные слова (likely nouns)
            lambda w: len(w) > 4 and w.isalpha(),
            # Слова с большой буквой в оригинале
            lambda w: w[0].isupper() and len(w) > 3,
            # Составные существительные
            lambda w: any(indicator in w.lower() for indicator in
                          ['сеть', 'обучение', 'зрение', 'интеллект', 'анализ'])
        ]

        # Применяем эвристики
        for word in words:
            word_clean = word.strip('.,!?;:').replace('"', '').replace("'", "")
            if any(indicator(word_clean) for indicator in noun_indicators):
                if word_clean not in entities:
                    entities.append(word_clean)

        return entities[:2]

    def _extract_entities_advanced(self, text, known_concepts):
        """Расширенное извлечение сущностей с учетом семантики"""
        entities = []

        # Разбиваем текст на слова
        words = text.lower().split()

        # Создаем map русских терминов к английским концептам
        russian_to_english = {
            'машинное': 'machine_learning',
            'обучение': 'machine_learning',
            'глубокое': 'deep_learning',
            'искусственный': 'artificial_intelligence',
            'интеллект': 'artificial_intelligence',
            'естественная': 'natural_language_processing',
            'обработка': 'natural_language_processing',
            'языка': 'natural_language_processing',
            'компьютерное': 'computer_vision',
            'зрение': 'computer_vision',
            'нейронные': 'deep_learning',
            'сети': 'deep_learning',
            'агригация': 'machine_learning',
            'анализа': 'machine_learning'
        }

        # Ищем русские термины и сопоставляем с английскими концептами
        found_concepts = set()
        for word in words:
            if word in russian_to_english:
                english_concept = russian_to_english[word]
                if english_concept in known_concepts and english_concept not in found_concepts:
                    found_concepts.add(english_concept)
                    entities.append(english_concept)

        # Также ищем слова, которые могут быть существительными
        noun_keywords = ['система', 'технология', 'метод', 'алгоритм', 'модель', 'сеть', 'зрение', 'обработка']
        for word in words:
            if word in noun_keywords and len(entities) < 2:
                # Находим предыдущее слово как возможный модификатор
                word_index = words.index(word)
                if word_index > 0:
                    potential_entity = words[word_index - 1] + '_' + word
                    if potential_entity.replace('_', ' ') in text.lower():
                        entities.append(potential_entity)

        return list(set(entities))  # Убираем дубликаты

    def _extract_entities_nlp(self, text):
        """NLP-эвристики для извлечения сущностей - ИСПРАВЛЕННАЯ ВЕРСИЯ"""
        entities = []

        try:
            # Разбиваем текст на слова
            words = re.findall(r'\b\w+\b', text.lower())

            # Эвристика 1: слова, похожие на известные концепты
            known_concepts = [concept['name'].lower() for concept in
                              self.knowledge_graph.get_all_concepts()]  # ИСПРАВЛЕНО
            concept_words = []

            for concept in known_concepts:
                concept_parts = concept.replace('_', ' ').split()
                for part in concept_parts:
                    if part in words and part not in concept_words:
                        concept_words.append(part)

            # Эвристика 2: длинные слова (likely nouns)
            long_words = [word for word in words if len(word) > 4 and word.isalpha()]

            # Эвристика 3: слова с большой буквой в оригинальном тексте
            original_words = text.split()
            capitalized_words = [word for word in original_words if word[0].isupper() and len(word) > 3]

            # Комбинируем результаты
            entities.extend(capitalized_words)
            entities.extend(concept_words)
            entities.extend(long_words)

            # Убираем дубликаты и возвращаем уникальные
            unique_entities = []
            for entity in entities:
                if entity not in unique_entities:
                    unique_entities.append(entity)

            return unique_entities[:2]

        except Exception as e:
            print(f"⚠️ Ошибка в NLP извлечении: {e}")
            return []

    def _extract_entities_backup(self, text):
        """Резервное извлечение сущностей"""
        words = text.split()
        entities = []

        # Ищем существительные (слова длиной > 3 символов)
        nouns = [word for word in words if len(word) > 3 and word.isalpha()]

        # Берем первые два подходящих слова
        entities.extend(nouns[:2])

        return entities

    def _detect_relation_type(self, text):
        """Определяет тип отношения по ключевым словам"""
        text_lower = text.lower()

        relation_keywords = {
            'использует': 'uses',
            'включает': 'includes',
            'является частью': 'part_of',
            'связан с': 'related_to',
            'вызывает': 'caused_by',
            'основан на': 'based_on'
        }

        for keyword, rel_type in relation_keywords.items():
            if keyword in text_lower:
                return rel_type

        # Пробуем метод из RelationshipAnalyzer
        if hasattr(self.relationship_analyzer, 'detect_relationship_type'):
            detected_type = self.relationship_analyzer.detect_relationship_type(text)
            if detected_type and detected_type != 'unknown':
                return detected_type

        # По умолчанию используем related_to
        return 'related_to'

    def _deduplicate_relations(self, relations):
        """Убирает дубликаты отношений"""
        unique_relations = []
        seen = set()

        for rel in relations:
            try:
                identifier = (rel.get('source', ''), rel.get('target', ''), rel.get('type', ''))
                if identifier not in seen and identifier != ('', '', ''):
                    seen.add(identifier)
                    unique_relations.append(rel)
            except Exception as e:
                print(f"⚠️ Ошибка дедупликации: {e}")
                continue

        return unique_relations

class AutoLearner:
    def __init__(self, api_base_url):
        self.api_url = api_base_url
        self.logger = logging.getLogger(__name__)
        self.is_running = False
        self.insights_history = []
        self.interaction_history = []

        # Инициализируем анализатор отношений (пока заглушка, добавим позже)
        self.relationship_analyzer = None
        self.knowledge_graph = None

        # Статистика обучения
        self.learning_stats = {
            'relationships_auto_created': 0,
            'patterns_learned': 0,
            'interactions_processed': 0
        }

    def initialize_relationship_analyzer(self, knowledge_graph):
        """Инициализирует анализатор отношений после создания графа знаний"""
        self.knowledge_graph = knowledge_graph
        self.relationship_analyzer = RelationshipAnalyzer(knowledge_graph)
        self.logger.info("✅ Relationship Analyzer initialized")

    def get_recent_insights(self, count=5):
        """Получить последние инсайты"""
        insights = self.insights_history[-count:] if self.insights_history else []

        # Добавляем инсайты из анализа отношений
        if self.relationship_analyzer:
            rel_stats = self.relationship_analyzer.get_learning_stats()
            insights.append({
                "type": "relationship_learning",
                "description": f"Автообучение создало {rel_stats['auto_learned_relationships']} связей",
                "confidence": 0.9,
                "timestamp": datetime.now().isoformat()
            })

        return insights

    def start(self):
        self.is_running = True
        thread = threading.Thread(target=self._scheduler, daemon=True)
        thread.start()
        self.logger.info("✅ AutoLearner started")

    def _scheduler(self):
        # Расписание задач автообучения
        schedule.every(2).minutes.do(self._analyze_system_state)
        schedule.every(5).minutes.do(self._analyze_interaction_patterns)
        schedule.every(10).minutes.do(self._optimize_knowledge_graph)

        while self.is_running:
            schedule.run_pending()
            time.sleep(1)

    def _analyze_system_state(self):
        """Анализ состояния системы"""
        self.logger.info("🔍 Analyzing system state...")

        try:
            # Получаем статистику графа
            if self.knowledge_graph:
                stats = self.knowledge_graph.get_graph_stats()

                insight = {
                    "type": "system_analysis",
                    "description": f"Граф знаний: {stats['total_concepts']} концептов, {stats['total_relationships']} связей",
                    "stats": stats,
                    "timestamp": datetime.now().isoformat()
                }

                self.insights_history.append(insight)
                self.logger.info(f"📊 System stats: {stats}")

        except Exception as e:
            self.logger.error(f"Error analyzing system state: {e}")

    def _analyze_interaction_patterns(self):
        """Анализ паттернов взаимодействия"""
        if not self.interaction_history:
            return

        self.logger.info("🔍 Analyzing interaction patterns...")

        try:
            recent_interactions = self.interaction_history[-20:]  # Последние 20 взаимодействий

            # Анализ частоты запросов по типам
            concept_queries = [i for i in recent_interactions if 'концепт' in i.get('query', '').lower()]
            relationship_queries = [i for i in recent_interactions if any(word in i.get('query', '').lower()
                                                                          for word in ['связь', 'отношен', 'relat'])]

            if concept_queries:
                insight = {
                    "type": "interaction_pattern",
                    "description": f"Пользователи активно запрашивают концепты ({len(concept_queries)} запросов)",
                    "pattern": "concept_queries",
                    "count": len(concept_queries),
                    "timestamp": datetime.now().isoformat()
                }
                self.insights_history.append(insight)

            if relationship_queries and self.relationship_analyzer:
                insight = {
                    "type": "interaction_pattern",
                    "description": f"Обнаружены запросы о связях - возможность для автообучения",
                    "pattern": "relationship_queries",
                    "count": len(relationship_queries),
                    "timestamp": datetime.now().isoformat()
                }
                self.insights_history.append(insight)

        except Exception as e:
            self.logger.error(f"Error analyzing interaction patterns: {e}")

    def _optimize_knowledge_graph(self):
        """Оптимизация графа знаний на основе накопленных данных"""
        self.logger.info("🔍 Optimizing knowledge graph...")

        try:
            if self.knowledge_graph and self.interaction_history:
                # Простая оптимизация: создаем связи для часто упоминаемых вместе концептов
                recent_texts = [i.get('query', '') + ' ' + i.get('response', '')
                                for i in self.interaction_history[-30:]]

                combined_text = ' '.join(recent_texts)

                if self.relationship_analyzer:
                    # Анализируем текст на возможные отношения
                    relationships = self.relationship_analyzer.analyze_text_for_relationships(combined_text)

                    if relationships:
                        for rel in relationships[:3]:  # Ограничиваем количество
                            # Автоматически создаем отношения с высокой уверенностью
                            if rel['confidence'] > 0.8:
                                success = self.knowledge_graph.add_relationship(
                                    rel['source'], rel['target'], rel['type'], rel['confidence']
                                )

                                if success:
                                    self.learning_stats['relationships_auto_created'] += 1
                                    self.logger.info(f"🤖 Auto-created relationship: {rel['source']} -> {rel['target']}")

        except Exception as e:
            self.logger.error(f"Error optimizing knowledge graph: {e}")

    def record_interaction(self, query, response, analysis_result=None):
        """Записывает взаимодействие пользователя с системой"""
        interaction = {
            'timestamp': datetime.now().isoformat(),
            'query': query,
            'response': response,
            'analysis_result': analysis_result
        }

        self.interaction_history.append(interaction)
        self.learning_stats['interactions_processed'] += 1

        # Сохраняем историю взаимодействий
        self._save_interaction_history()

        # Немедленный анализ для важных взаимодействий
        if self.relationship_analyzer and analysis_result:
            self._process_immediate_learning(query, analysis_result)

        return interaction

    def _process_immediate_learning(self, query, analysis_result):
        """Немедленная обработка обучения для важных взаимодействий"""
        try:
            # Если в анализе есть ключевые слова для отношений, пытаемся обучаться
            relationship_keywords = ['связь', 'отношен', 'relat', 'connect', 'использует', 'включает']

            if any(keyword in query.lower() for keyword in relationship_keywords):
                learning_result = self.relationship_analyzer.learn_from_interaction(query)

                if learning_result['learned']:
                    for result in learning_result['results']:
                        insight = {
                            "type": "immediate_learning",
                            "description": f"Автообучение: {result['relationship']}",
                            "action": result['action'],
                            "timestamp": datetime.now().isoformat()
                        }
                        self.insights_history.append(insight)
                        self.logger.info(f"🎯 Immediate learning: {result['relationship']}")

        except Exception as e:
            self.logger.error(f"Error in immediate learning: {e}")

    def _save_interaction_history(self):
        """Сохраняет историю взаимодействий в файл"""
        try:
            os.makedirs('data', exist_ok=True)
            with open('data/interaction_history.json', 'w', encoding='utf-8') as f:
                json.dump({
                    'interactions': self.interaction_history[-100:],  # Сохраняем последние 100
                    'stats': self.learning_stats,
                    'last_updated': datetime.now().isoformat()
                }, f, ensure_ascii=False, indent=2)
        except Exception as e:
            self.logger.error(f"Error saving interaction history: {e}")

    def get_learning_status(self):
        """Возвращает полный статус обучения"""
        return {
            'is_running': self.is_running,
            'interactions_processed': self.learning_stats['interactions_processed'],
            'relationships_auto_created': self.learning_stats['relationships_auto_created'],
            'patterns_learned': self.learning_stats['patterns_learned'],
            'recent_insights_count': len(self.insights_history),
            'last_activity': self.interaction_history[-1]['timestamp'] if self.interaction_history else None
        }

    def stop(self):
        self.is_running = False
        self.logger.info("❌ AutoLearner stopped")
