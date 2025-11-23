"""
🧠 PatternAnalyzer - Анализ паттернов рассуждений
"""

import re
import logging
from typing import List, Dict, Any, Tuple
from collections import Counter

logger = logging.getLogger(__name__)


class PatternAnalyzer:
    """Анализатор паттернов рассуждений"""

    def __init__(self, knowledge_graph=None):
        self.kg = knowledge_graph
        self.relationship_patterns = self._initialize_patterns()
        self._initialize_concept_patterns()
        logger.info("✅ PatternAnalyzer инициализирован")

    def _initialize_patterns(self) -> Dict[str, List[str]]:
        """Инициализация паттернов отношений"""
        return {
            'uses': [
                r'использует', r'применяет', r'задействует', r'используется в',
                r'uses', r'employs', r'utilizes', r'makes use of'
            ],
            'includes': [
                r'включает', r'содержит', r'охватывает', r'включает в себя',
                r'includes', r'contains', r'encompasses', r'incorporates'
            ],
            'part_of': [
                r'является частью', r'входит в состав', r'составляет часть', r'часть',
                r'is part of', r'belongs to', r'is a component of', r'forms part of'
            ],
            'related_to': [
                r'связан с', r'взаимосвязан с', r'имеет отношение к', r'коррелирует с',
                r'is related to', r'is connected to', r'is associated with', r'correlates with'
            ],
            'is_a': [
                r'является', r'представляет собой', r'это', r'относится к',
                r'is a', r'represents a', r'can be classified as', r'falls under'
            ],
            'capability_of': [
                r'способен к', r'имеет возможность', r'может', r'умеет',
                r'is capable of', r'has the ability to', r'can perform', r'is able to'
            ],
            'caused_by': [
                r'вызывает', r'приводит к', r'revolutionized', r'революционизировал',
                r'causes', r'leads to', r'results in', r'triggers'
            ],
            'improves': [
                r'улучшает', r'оптимизирует', r'enhances', r'improves', r'optimizes'
            ],
            'creates': [
                r'создает', r'генерирует', r'creates', r'generates', r'produces'
            ]
        }

    def _initialize_concept_patterns(self):
        """Инициализация паттернов для извлечения концептов"""
        self.concept_patterns = [
            r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b',  # Слова с заглавной буквы
            r'"([^"]+)"',  # Текст в кавычках
            r"'([^']+)'",  # Текст в одинарных кавычках
        ]

    def analyze_text_for_relationships(self, text: str) -> List[Dict[str, Any]]:
        """
        Анализирует текст для поиска отношений
        Возвращает список найденных отношений
        """
        relationships = []

        # Приводим текст к нижнему регистру для поиска
        text_lower = text.lower()

        # Ищем паттерны отношений
        for rel_type, patterns in self.relationship_patterns.items():
            for pattern in patterns:
                # Используем регулярные выражения для поиска
                matches = re.finditer(pattern, text_lower, re.IGNORECASE)
                for match in matches:
                    # Пытаемся определить субъект и объект
                    context_start = max(0, match.start() - 50)
                    context_end = min(len(text), match.end() + 50)
                    context = text[context_start:context_end]

                    relationships.append({
                        'type': rel_type,
                        'pattern': pattern,
                        'position': match.span(),
                        'context': context,
                        'confidence': 0.8,
                        'subject': '',  # Будет заполнено позже
                        'object': ''  # Будет заполнено позже
                    })

        return relationships

    def extract_concepts_from_text(self, text: str) -> List[Dict[str, Any]]:
        """
        Извлекает концепты из текста
        """
        concepts = []

        # Используем паттерны для извлечения концептов
        for pattern in self.concept_patterns:
            matches = re.finditer(pattern, text)
            for match in matches:
                concept_text = match.group(1) if len(match.groups()) > 0 else match.group(0)
                if len(concept_text.strip()) > 2:  # Минимальная длина
                    concepts.append({
                        'name': concept_text.strip(),
                        'position': match.span(),
                        'confidence': 0.7,
                        'type': 'extracted'
                    })

        # Если граф знаний доступен, проверяем существующие концепты
        if self.kg:
            try:
                # Проверяем, есть ли метод extract_entities
                if hasattr(self.kg, 'extract_entities') and callable(getattr(self.kg, 'extract_entities')):
                    kg_concepts = self.kg.extract_entities(text)
                    for concept_name in kg_concepts:
                        if not any(c['name'].lower() == concept_name.lower() for c in concepts):
                            concepts.append({
                                'name': concept_name,
                                'confidence': 0.9,
                                'type': 'knowledge_graph',
                                'source': 'kg_lookup'
                            })
                else:
                    logger.debug("Метод extract_entities отсутствует в графе знаний")
            except Exception as e:
                logger.warning(f"Ошибка поиска концептов в графе знаний: {e}")

        return concepts

    def extract_patterns(self, text: str) -> Dict[str, Any]:
        """
        Извлекает паттерны из текста
        """
        # Анализ логических конструкций
        logical_indicators = {
            'cause_effect': len(re.findall(r'(потому что|because|since|as a result)', text, re.IGNORECASE)),
            'comparison': len(re.findall(r'(по сравнению|compared to|similar to|different from)', text, re.IGNORECASE)),
            'condition': len(re.findall(r'(если|if|when|while|provided that)', text, re.IGNORECASE)),
            'conclusion': len(re.findall(r'(следовательно|therefore|thus|consequently)', text, re.IGNORECASE))
        }

        # Анализ структуры предложения
        sentence_count = len(re.findall(r'[.!?]+', text))
        word_count = len(text.split())

        return {
            'logical_indicators': logical_indicators,
            'sentence_count': sentence_count,
            'word_count': word_count,
            'complexity_score': min(word_count / max(sentence_count, 1), 20.0)
        }

    def extract_entities(self, text: str) -> List[str]:
        """Извлекает сущности из текста"""
        # Простое извлечение сущностей (можно улучшить)
        # Ищем слова длиной более 3 символов
        words = re.findall(r'\b[a-zA-Zа-яА-Я]{4,}\b', text)
        return list(set(words))  # Убираем дубликаты

    def analyze_reasoning_patterns(self, text: str) -> Dict[str, Any]:
        """Анализирует паттерны рассуждений в тексте"""
        # Анализ логических конструкций
        logical_indicators = {
            'cause_effect': len(re.findall(r'(потому что|because|since|as a result)', text, re.IGNORECASE)),
            'comparison': len(re.findall(r'(по сравнению|compared to|similar to|different from)', text, re.IGNORECASE)),
            'condition': len(re.findall(r'(если|if|when|while|provided that)', text, re.IGNORECASE)),
            'conclusion': len(re.findall(r'(следовательно|therefore|thus|consequently)', text, re.IGNORECASE))
        }

        # Анализ структуры предложения
        sentence_count = len(re.findall(r'[.!?]+', text))
        word_count = len(text.split())

        return {
            'logical_indicators': logical_indicators,
            'sentence_count': sentence_count,
            'word_count': word_count,
            'complexity_score': min(word_count / max(sentence_count, 1), 20.0),
            'relationships': self.analyze_text_for_relationships(text)
        }

    def find_similar_patterns(self, text1: str, text2: str) -> float:
        """Находит схожесть паттернов в двух текстах"""
        patterns1 = self.analyze_text_for_relationships(text1)
        patterns2 = self.analyze_text_for_relationships(text2)

        if not patterns1 or not patterns2:
            return 0.0

        # Сравниваем типы отношений
        types1 = set(p['type'] for p in patterns1)
        types2 = set(p['type'] for p in patterns2)

        # Коэффициент Жаккара
        intersection = len(types1.intersection(types2))
        union = len(types1.union(types2))

        return intersection / union if union > 0 else 0.0


class ReasoningPatterns:
    """Паттерны рассуждений"""

    def __init__(self):
        self.pattern_analyzer = PatternAnalyzer()
        self.known_patterns = {}
        logger.info("✅ ReasoningPatterns инициализированы")

    def add_pattern(self, pattern_name: str, pattern_data: Dict[str, Any]):
        """Добавляет новый паттерн"""
        self.known_patterns[pattern_name] = pattern_data

    def get_pattern_analyzer(self) -> PatternAnalyzer:
        """Возвращает анализатор паттернов"""
        return self.pattern_analyzer

    def analyze_text(self, text: str) -> Dict[str, Any]:
        """Анализирует текст на предмет паттернов рассуждений"""
        return self.pattern_analyzer.analyze_reasoning_patterns(text)


# Глобальный экземпляр
reasoning_patterns = ReasoningPatterns()


def get_pattern_analyzer() -> PatternAnalyzer:
    """Получение анализатора паттернов"""
    return reasoning_patterns.get_pattern_analyzer()


__all__ = ['PatternAnalyzer', 'ReasoningPatterns', 'reasoning_patterns', 'get_pattern_analyzer']
