"""
🤖 ML Training Manager - Менеджер обучения ML моделей
"""

import json
import random
import os
from datetime import datetime
from typing import List, Dict, Any


class MLTrainingManager:
    """Менеджер обучения ML моделей"""

    def __init__(self, knowledge_graph=None):
        self.kg = knowledge_graph
        self.generator = EnhancedTrainingGenerator(knowledge_graph) if knowledge_graph else None
        print("✅ MLTrainingManager инициализирован")

    def generate_training_data(self, count: int = 100) -> List[Dict[str, Any]]:
        """Генерирует тренировочные данные"""
        if self.generator:
            enhanced_data = self.generator.generate_enhanced_training_data()
            # Преобразуем в нужный формат
            training_data = []
            for text, rel_type in enhanced_data[:count]:
                training_data.append({
                    'text': text,
                    'label': rel_type
                })
            return training_data
        else:
            # fallback генерация
            return self._generate_fallback_data(count)

    def _generate_fallback_data(self, count: int) -> List[Dict[str, Any]]:
        """Генерирует fallback тренировочные данные"""
        fallback_data = [
            {'text': 'нейронные сети используют алгоритмы', 'label': 'uses'},
            {'text': 'машинное обучение включает нейронные сети', 'label': 'includes'},
            {'text': 'трансформер является архитектурой', 'label': 'is_a'},
            {'text': 'GAN создает изображения', 'label': 'creates'},
            {'text': 'BERT улучшает понимание', 'label': 'improves'},
            {'text': 'сверточные сети часть глубокого обучения', 'label': 'part_of'},
            {'text': 'рекуррентные сети связаны с последовательностями', 'label': 'related_to'},
            {'text': 'автоэнкодеры способны к сжатию', 'label': 'capability_of'}
        ]

        # Расширяем данные
        extended_data = []
        for _ in range(count):
            extended_data.extend(fallback_data)

        return extended_data[:count]

    def train_model(self, model, training_data: List[Dict[str, Any]]) -> bool:
        """Обучает модель на данных"""
        try:
            if hasattr(model, 'train_with_examples'):
                return model.train_with_examples(training_data)
            elif hasattr(model, 'train'):
                texts = [item['text'] for item in training_data]
                labels = [item['label'] for item in training_data]
                return model.train(texts, labels)
            else:
                print("⚠️ Модель не поддерживает обучение")
                return False
        except Exception as e:
            print(f"❌ Ошибка обучения модели: {e}")
            return False

    def save_training_data(self, data: List[Dict[str, Any]], filename: str = 'data/training_data.json') -> bool:
        """Сохраняет тренировочные данные"""
        try:
            os.makedirs(os.path.dirname(filename), exist_ok=True)
            training_data = {
                'generated_at': datetime.now().isoformat(),
                'total_examples': len(data),
                'examples': data
            }

            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(training_data, f, ensure_ascii=False, indent=2)

            print(f"✅ Тренировочные данные сохранены в {filename}")
            return True
        except Exception as e:
            print(f"❌ Ошибка сохранения тренировочных данных: {e}")
            return False


# Сохраняем существующий класс для обратной совместимости
class EnhancedTrainingGenerator:
    def __init__(self, knowledge_graph):
        self.kg = knowledge_graph
        print("✅ EnhancedTrainingGenerator инициализирован")

    def generate_enhanced_training_data(self):
        """Генерирует улучшенные тренировочные данные"""
        print("🔧 Генерация улучшенных тренировочных данных...")

        concepts = self.kg.get_all_concepts()
        relationships = []

        # Собираем все отношения из графа
        for concept in concepts:
            rels = self.kg.get_relationships(concept['name'])
            relationships.extend(rels)

        print(f"📊 Найдено {len(concepts)} концептов и {len(relationships)} отношений")

        enhanced_data = []

        # 1. Улучшаем существующие отношения
        enhanced_data.extend(self._enhance_existing_relationships(relationships))

        # 2. Генерируем новые паттерны
        enhanced_data.extend(self._generate_new_patterns(concepts, relationships))

        # 3. Добавляем негативные примеры
        enhanced_data.extend(self._generate_negative_examples(concepts, relationships))

        print(f"📊 Сгенерировано {len(enhanced_data)} улучшенных тренировочных примеров")
        return enhanced_data

    def _enhance_existing_relationships(self, relationships):
        """Улучшает существующие отношения разнообразными паттернами"""
        enhanced_examples = []

        for rel in relationships:
            source = rel['source']
            target = rel['target']
            rel_type = rel['type']

            # Русские паттерны
            russian_patterns = self._generate_russian_patterns(source, target, rel_type)
            enhanced_examples.extend(russian_patterns)

            # Английские паттерны
            english_patterns = self._generate_english_patterns(source, target, rel_type)
            enhanced_examples.extend(english_patterns)

            # Смешанные паттерны
            mixed_patterns = self._generate_mixed_patterns(source, target, rel_type)
            enhanced_examples.extend(mixed_patterns)

        print(f"   Улучшено {len(relationships)} отношений -> {len(enhanced_examples)} примеров")
        return enhanced_examples

    def _generate_russian_patterns(self, source, target, rel_type):
        """Генерирует русские текстовые паттерны"""
        patterns = []

        # Русские синонимы для типов отношений
        russian_synonyms = {
            'uses': ['использует', 'применяет', 'задействует', 'используется в'],
            'includes': ['включает', 'содержит', 'охватывает', 'включает в себя'],
            'part_of': ['является частью', 'входит в состав', 'составляет часть', 'часть'],
            'related_to': ['связан с', 'взаимосвязан с', 'имеет отношение к', 'коррелирует с'],
            'is_a': ['является', 'представляет собой', 'это', 'относится к'],
            'capability_of': ['способен к', 'имеет возможность', 'может', 'умеет']
        }

        if rel_type in russian_synonyms:
            synonyms = russian_synonyms[rel_type]

            # Разные порядки слов и конструкции
            for synonym in synonyms:
                patterns.append(f"{source} {synonym} {target}")
                patterns.append(f"{target} {self._get_reverse_synonym(synonym, rel_type)} {source}")
                patterns.append(f"связь между {source} и {target} можно описать как {synonym}")
                patterns.append(f"{source} демонстрирует свою связь с {target} через {synonym}")

        return [(pattern, rel_type) for pattern in patterns]

    def _generate_english_patterns(self, source, target, rel_type):
        """Генерирует английские текстовые паттерны"""
        patterns = []

        english_synonyms = {
            'uses': ['uses', 'employs', 'utilizes', 'makes use of'],
            'includes': ['includes', 'contains', 'encompasses', 'incorporates'],
            'part_of': ['is part of', 'belongs to', 'is a component of', 'forms part of'],
            'related_to': ['is related to', 'is connected to', 'is associated with', 'correlates with'],
            'is_a': ['is a', 'represents a', 'can be classified as', 'falls under'],
            'capability_of': ['is capable of', 'has the ability to', 'can perform', 'is able to']
        }

        if rel_type in english_synonyms:
            synonyms = english_synonyms[rel_type]

            for synonym in synonyms:
                patterns.append(f"{source} {synonym} {target}")
                patterns.append(f"{target} {self._get_reverse_synonym(synonym, rel_type)} {source}")
                patterns.append(f"the relationship between {source} and {target} can be described as {synonym}")
                patterns.append(f"{source} demonstrates its connection to {target} through {synonym}")

        return [(pattern, rel_type) for pattern in patterns]

    def _generate_mixed_patterns(self, source, target, rel_type):
        """Генерирует смешанные русско-английские паттерны"""
        patterns = []

        mixed_patterns = [
            f"{source} uses {target} (использует)",
            f"{target} является частью {source} (is part of)",
            f"{source} и {target} связаны (are related)",
            f"отношение между {source} и {target} можно описать как {rel_type}"
        ]

        return [(pattern, rel_type) for pattern in mixed_patterns]

    def _get_reverse_synonym(self, synonym, original_type):
        """Возвращает обратный синоним для отношения"""
        reverse_map = {
            'uses': 'used by',
            'использует': 'используется',
            'includes': 'included in',
            'включает': 'включен в',
            'part_of': 'has part',
            'является частью': 'имеет часть'
        }

        # Простое преобразование для демонстрации
        if 'использует' in synonym:
            return 'используется'
        elif 'uses' in synonym:
            return 'is used by'
        elif 'включает' in synonym:
            return 'включен в'
        elif 'includes' in synonym:
            return 'is included in'

        return synonym  # Для симметричных отношений возвращаем тот же синоним

    def _generate_new_patterns(self, concepts, existing_relationships):
        """Генерирует новые паттерны на основе семантики концептов"""
        new_examples = []

        # Берем случайные пары концептов
        random.shuffle(concepts)
        pairs_to_generate = min(20, len(concepts) * 2)  # Ограничиваем количество

        generated_pairs = 0

        for i in range(len(concepts)):
            for j in range(i + 1, len(concepts)):
                if generated_pairs >= pairs_to_generate:
                    break

                source = concepts[i]['name']
                target = concepts[j]['name']

                # Пропускаем пары, которые уже связаны
                is_related = any(rel['source'] == source and rel['target'] == target
                                 for rel in existing_relationships)

                if not is_related:
                    # Определяем вероятный тип отношения на основе типов концептов
                    probable_type = self._guess_relationship_type(concepts[i], concepts[j])

                    if probable_type:
                        patterns = self._generate_russian_patterns(source, target, probable_type)
                        new_examples.extend(patterns[:2])  # Берем 2 паттерна на пару
                        generated_pairs += 1

        print(f"   Сгенерировано {generated_pairs} новых пар концептов")
        return new_examples

    def _guess_relationship_type(self, concept1, concept2):
        """Пытается угадать тип отношения на основе типов концептов"""
        type1 = concept1['type'].lower()
        type2 = concept2['type'].lower()

        # Эвристические правила
        if 'system' in type1 and 'technology' in type2:
            return 'uses'
        elif 'technology' in type1 and 'method' in type2:
            return 'includes'
        elif 'concept' in type1 and 'concept' in type2:
            return 'related_to'
        elif 'capability' in type1 and 'technology' in type2:
            return 'capability_of'

        return 'related_to'  # fallback

    def _generate_negative_examples(self, concepts, existing_relationships):
        """Генерирует негативные примеры (отсутствующие отношения)"""
        negative_examples = []

        # Создаем список всех связанных пар
        related_pairs = set()
        for rel in existing_relationships:
            related_pairs.add((rel['source'], rel['target']))

        # Берем случайные несвязанные пары
        all_concept_names = [c['name'] for c in concepts]
        negative_count = min(30, len(all_concept_names) * 2)  # Ограничиваем

        generated = 0
        attempts = 0
        max_attempts = 100

        while generated < negative_count and attempts < max_attempts:
            source = random.choice(all_concept_names)
            target = random.choice(all_concept_names)

            if source != target and (source, target) not in related_pairs:
                # Создаем негативные паттерны
                negative_patterns = [
                    f"{source} не использует {target}",
                    f"{source} и {target} не связаны",
                    f"нет отношения между {source} и {target}",
                    f"{source} не включает {target}"
                ]

                for pattern in negative_patterns:
                    negative_examples.append((pattern, 'no_relation'))

                generated += 1
                related_pairs.add((source, target))  # Помечаем как обработанную

            attempts += 1

        print(f"   Сгенерировано {generated} негативных примеров")
        return negative_examples

    def save_training_data(self, filename='data/enhanced_training_data.json'):
        """Сохраняет сгенерированные данные в файл"""
        try:
            enhanced_data = self.generate_enhanced_training_data()

            training_data = {
                'generated_at': datetime.now().isoformat(),
                'total_examples': len(enhanced_data),
                'examples': enhanced_data
            }

            os.makedirs('data', exist_ok=True)
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(training_data, f, ensure_ascii=False, indent=2)

            print(f"✅ Улучшенные тренировочные данные сохранены в {filename}")
            return True

        except Exception as e:
            print(f"❌ Ошибка сохранения тренировочных данных: {e}")
            return False


# Экспортируем нужные компоненты
__all__ = ['MLTrainingManager', 'EnhancedTrainingGenerator']
