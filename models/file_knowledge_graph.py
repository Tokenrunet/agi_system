# models/file_knowledge_graph.py
"""
🧠 FileKnowledgeGraph - Граф знаний на основе файлов
"""

import json
import os
import re
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

class FileKnowledgeGraph:
    def __init__(self, data_file="data/knowledge_graph.json"):
        self.data_file = data_file
        self._ensure_data_file()
        logger.info("✅ FileKnowledgeGraph инициализирован")

    def _ensure_data_file(self):
        """Создает файл данных если не существует"""
        if not os.path.exists(self.data_file):
            os.makedirs(os.path.dirname(self.data_file), exist_ok=True)
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump({
                    "concepts": [],
                    "relationships": [],
                    "metadata": {
                        "created": datetime.now().isoformat(),
                        "version": "2.0"
                    }
                }, f, ensure_ascii=False, indent=2)

    def get_all_concepts(self) -> List[Dict[str, Any]]:
        """Возвращает все концепты"""
        try:
            data = self._load_full_data()
            return data.get("concepts", [])
        except Exception as e:
            logger.error(f"Ошибка получения концептов: {e}")
            return []

    def get_concept(self, name: str) -> Optional[Dict[str, Any]]:
        """Возвращает конкретный концепт"""
        concepts = self.get_all_concepts()
        for concept in concepts:
            if concept["name"] == name:
                return concept
        return None

    def add_concept(self, name: str, concept_type: str, description: str = "") -> bool:
        """Добавляет концепт"""
        data = self._load_full_data()
        concepts = data.get("concepts", [])

        # Проверяем, существует ли уже концепт
        if any(c["name"] == name for c in concepts):
            return False

        concepts.append({
            "name": name,
            "type": concept_type,
            "description": description,
            "created": datetime.now().isoformat()
        })

        data["concepts"] = concepts
        self._save_data(data)
        return True

    def delete_concept(self, name: str) -> bool:
        """Удаляет концепт и связанные с ним отношения"""
        data = self._load_full_data()

        # Удаляем концепт
        data["concepts"] = [c for c in data.get("concepts", []) if c["name"] != name]

        # Удаляем отношения, связанные с этим концептом
        data["relationships"] = [r for r in data.get("relationships", [])
                                 if r["source"] != name and r["target"] != name]

        self._save_data(data)
        return True

    # МЕТОДЫ ДЛЯ ОТНОШЕНИЙ
    def add_relationship(self, source: str, target: str, relationship_type: str, weight: float = 1.0) -> bool:
        """Добавляет отношение между концептами"""
        data = self._load_full_data()

        # Проверяем, что оба концепта существуют
        if not self.get_concept(source) or not self.get_concept(target):
            logger.warning(f"Один из концептов не существует: {source} или {target}")
            return False

        # Проверяем, не существует ли уже такое отношение
        existing_rels = data.get("relationships", [])
        if any(r["source"] == source and r["target"] == target and r["type"] == relationship_type
               for r in existing_rels):
            return False

        relationship = {
            "source": source,
            "target": target,
            "type": relationship_type,
            "weight": weight,
            "created": datetime.now().isoformat()
        }

        existing_rels.append(relationship)
        data["relationships"] = existing_rels
        self._save_data(data)
        return True

    def get_relationships(self, concept_name: str = None, relationship_type: str = None) -> List[Dict[str, Any]]:
        """Возвращает отношения с фильтрацией"""
        data = self._load_full_data()
        relationships = data.get("relationships", [])

        if concept_name:
            relationships = [r for r in relationships
                             if r["source"] == concept_name or r["target"] == concept_name]

        if relationship_type:
            relationships = [r for r in relationships if r["type"] == relationship_type]

        return relationships

    def delete_relationship(self, source: str, target: str, relationship_type: str) -> bool:
        """Удаляет конкретное отношение"""
        data = self._load_full_data()

        initial_count = len(data.get("relationships", []))
        data["relationships"] = [r for r in data.get("relationships", [])
                                 if not (r["source"] == source and
                                         r["target"] == target and
                                         r["type"] == relationship_type)]

        if len(data.get("relationships", [])) < initial_count:
            self._save_data(data)
            return True
        return False

    def get_related_concepts(self, concept_name: str, max_depth: int = 1) -> List[Dict[str, Any]]:
        """Возвращает связанные концепты (рекурсивно)"""
        if max_depth <= 0:
            return []

        direct_relationships = self.get_relationships(concept_name)
        related = []

        for rel in direct_relationships:
            other_concept = rel["target"] if rel["source"] == concept_name else rel["source"]
            related.append({
                "concept": other_concept,
                "relationship": rel,
                "depth": 1
            })

            # Рекурсивно получаем концепты следующего уровня
            if max_depth > 1:
                deeper_related = self.get_related_concepts(other_concept, max_depth - 1)
                for item in deeper_related:
                    item["depth"] += 1
                    related.append(item)

        return related

        # НОВЫЙ МЕТОД ДЛЯ СОВМЕСТИМОСТИ С PatternAnalyzer

    def extract_entities(self, text: str) -> List[str]:
        """
        Извлекает сущности из текста, сравнивая с существующими концептами
        """
        entities = []
        text_lower = text.lower()

        # Ищем совпадения с существующими концептами
        concepts = self.get_all_concepts()
        for concept in concepts:
            concept_name = concept.get('name', '')
            if concept_name.lower() in text_lower:
                entities.append(concept_name)

        # Также извлекаем потенциальные сущности из текста
        # Ищем слова с заглавной буквы (предположительно имена собственные)
        potential_entities = re.findall(r'\b[A-Z][a-zA-Zа-яА-Я]*\b', text)
        for entity in potential_entities:
            if len(entity) > 2 and entity not in entities:
                entities.append(entity)

        return list(set(entities))  # Убираем дубликаты

        # ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ

    def _load_full_data(self) -> Dict[str, Any]:
        """Загружает полные данные графа"""
        try:
            with open(self.data_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                # Гарантируем наличие всех ключей
                if "concepts" not in data:
                    data["concepts"] = []
                if "relationships" not in data:
                    data["relationships"] = []
                return data
        except Exception as e:
            logger.error(f"Ошибка загрузки данных: {e}")
            return {"concepts": [], "relationships": []}

    def _save_data(self, data: Dict[str, Any]) -> None:
        """Сохраняет данные в файл"""
        try:
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"Ошибка сохранения данных: {e}")

    def get_graph_stats(self) -> Dict[str, Any]:
        """Возвращает статистику графа"""
        data = self._load_full_data()
        relationships = data.get("relationships", [])
        return {
            "total_concepts": len(data.get("concepts", [])),
            "total_relationships": len(relationships),
            "relationship_types": list(set(r["type"] for r in relationships))
        }

        # НОВЫЙ МЕТОД ДЛЯ СОВМЕСТИМОСТИ

    def get_all_relations(self) -> List[Dict[str, Any]]:
        """Возвращает все отношения в графе"""
        return self.get_relationships()

    # Создаем глобальный экземпляр для совместимости


file_knowledge_graph = None


def get_file_knowledge_graph() -> FileKnowledgeGraph:
    """Получает глобальный экземпляр графа знаний"""
    global file_knowledge_graph
    if file_knowledge_graph is None:
        file_knowledge_graph = FileKnowledgeGraph()
    return file_knowledge_graph


__all__ = ['FileKnowledgeGraph', 'get_file_knowledge_graph']