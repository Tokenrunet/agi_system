"""
🔗 Relationship Analyzer - Анализатор отношений для AutoLearner
"""

import logging
from typing import List, Dict, Any, Optional
from models.file_knowledge_graph import FileKnowledgeGraph

logger = logging.getLogger(__name__)


class RelationshipAnalyzer:
    """Анализатор отношений для автоматического обучения"""

    def __init__(self, knowledge_graph: FileKnowledgeGraph):
        self.kg = knowledge_graph
        self.analysis_history = []
        logger.info("✅ RelationshipAnalyzer инициализирован")

    def analyze_text_for_relationships(self, text: str) -> List[Dict[str, Any]]:
        """Анализ текста для извлечения потенциальных отношений"""
        # Простой анализ - разбиваем текст на слова и ищем потенциальные связи
        words = text.lower().split()
        relationships = []

        # Имитация извлечения отношений
        if len(words) >= 3:
            # Пытаемся найти простые паттерны типа "A связан с B"
            for i in range(len(words) - 2):
                if words[i + 1] in ['is', 'are', 'was', 'were', 'has', 'have', 'related', 'connected']:
                    subject = words[i]
                    obj = words[i + 2] if i + 2 < len(words) else "something"
                    relationship_type = "related_to"
                    confidence = 0.6

                    relationships.append({
                        'subject': subject,
                        'object': obj,
                        'type': relationship_type,
                        'confidence': confidence,
                        'source_text': text
                    })

        logger.debug(f"Анализ отношений для текста '{text[:50]}...': найдено {len(relationships)} отношений")
        return relationships

    def validate_relationship(self, relationship: Dict[str, Any]) -> bool:
        """Проверка валидности отношения"""
        required_fields = ['subject', 'object', 'type']
        return all(field in relationship for field in required_fields)

    def get_potential_new_relationships(self) -> List[Dict[str, Any]]:
        """Получение потенциальных новых отношений"""
        # В реальной системе здесь будет сложная логика
        # Пока возвращаем пустой список
        return []

    def analyze_knowledge_graph_density(self) -> Dict[str, Any]:
        """Анализ плотности графа знаний"""
        concepts = self.kg.get_all_concepts()
        relationships = self.kg.get_relationships()

        if len(concepts) == 0:
            density = 0
        else:
            density = len(relationships) / len(concepts)

        return {
            'total_concepts': len(concepts),
            'total_relationships': len(relationships),
            'graph_density': round(density, 3),
            'needs_enrichment': density < 0.5
        }

    def suggest_relationship_enrichment(self) -> List[Dict[str, Any]]:
        """Предложение обогащения отношений"""
        analysis = self.analyze_knowledge_graph_density()
        suggestions = []

        if analysis['needs_enrichment']:
            suggestions.append({
                'type': 'enrichment_suggestion',
                'message': f'Низкая плотность графа ({analysis["graph_density"]}). Рекомендуется добавить больше отношений.',
                'priority': 'medium'
            })

        return suggestions


# Создаем глобальный экземпляр для совместимости
relationship_analyzer = None

__all__ = ['RelationshipAnalyzer', 'relationship_analyzer']
