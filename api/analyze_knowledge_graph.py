import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.file_knowledge_graph import FileKnowledgeGraph
import json


def analyze_knowledge_graph():
    """Анализируем текущее состояние графа знаний"""
    kg = FileKnowledgeGraph()

    # Получаем все связи
    relationships = kg.get_relationships()

    # Извлекаем уникальные концепты
    concepts = set()
    for rel in relationships:
        concepts.add(rel['source'])
        concepts.add(rel['target'])

    print("📊 CURRENT KNOWLEDGE GRAPH ANALYSIS")
    print(f"Total concepts: {len(concepts)}")
    print(f"Total relationships: {len(relationships)}")
    print("\nConcepts:")
    for i, concept in enumerate(sorted(concepts)):
        print(f"  {i + 1}. {concept}")

    print("\nRelationship types:")
    rel_types = set(rel['type'] for rel in relationships)
    for rel_type in sorted(rel_types):
        count = sum(1 for rel in relationships if rel['type'] == rel_type)
        print(f"  {rel_type}: {count} relationships")

    return list(concepts), relationships


def add_missing_concepts():
    """Добавляем недостающие концепты для тестирования Phase 3A"""
    kg = FileKnowledgeGraph()

    missing_concepts = [
        'Neural_Networks', 'Auto_Learning', 'Data_Preprocessing',
        'Model_Training', 'Image_Recognition', 'Model_Evaluation'
    ]

    added_count = 0
    for concept in missing_concepts:
        try:
            # Проверяем существует ли концепт
            existing = kg.get_concept(concept)
            if not existing:
                kg.add_concept(concept, {"type": "technology", "domain": "AI"})
                added_count += 1
                print(f"✅ Добавлен концепт: {concept}")
            else:
                print(f"ℹ️ Концепт уже существует: {concept}")
        except Exception as e:
            print(f"❌ Ошибка добавления {concept}: {e}")

    print(f"\n✅ Добавлено {added_count} новых концептов")
    return kg


if __name__ == "__main__":
    concepts, relationships = analyze_knowledge_graph()
    print("\n" + "=" * 50)
    add_missing_concepts()
