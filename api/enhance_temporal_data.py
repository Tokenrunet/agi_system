import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.file_knowledge_graph import FileKnowledgeGraph


def add_temporal_relationships():
    """Добавляем временные отношения между СУЩЕСТВУЮЩИМИ концептами"""
    kg = FileKnowledgeGraph()

    # Получаем текущие концепты
    relationships = kg.get_relationships()
    current_concepts = set()
    for rel in relationships:
        current_concepts.add(rel['source'])
        current_concepts.add(rel['target'])

    print(f"Доступные концепты: {len(current_concepts)}")
    print(f"Примеры: {list(current_concepts)[:10]}")

    # Используем только существующие концепты
    available_concepts = list(current_concepts)
    if len(available_concepts) < 4:
        print("⚠️ Недостаточно концептов для создания временных отношений")
        return kg

    # Создаем временные отношения между случайными, но существующими концептами
    temporal_relations = [
        {'source': available_concepts[0], 'target': available_concepts[1], 'type': 'precedes', 'weight': 0.7},
        {'source': available_concepts[1], 'target': available_concepts[2], 'type': 'happens_before', 'weight': 0.8},
        {'source': available_concepts[2], 'target': available_concepts[3], 'type': 'occurs_before', 'weight': 0.6},
        {'source': available_concepts[0], 'target': available_concepts[3], 'type': 'enables', 'weight': 0.9}
    ]

    added_count = 0
    for rel in temporal_relations:
        try:
            # Проверяем не существует ли уже такая связь
            existing = kg.get_relationships(rel['source'], rel['target'])
            relationship_exists = any(r['type'] == rel['type'] for r in existing)

            if not relationship_exists:
                success = kg.add_relationship(rel['source'], rel['target'], rel['type'], rel['weight'])
                if success:
                    added_count += 1
                    print(f"✅ Добавлено: {rel['source']} -> {rel['target']} ({rel['type']})")
                else:
                    print(f"⚠️ Не удалось добавить: {rel['source']} -> {rel['target']}")
            else:
                print(f"ℹ️ Отношение уже существует: {rel['source']} -> {rel['target']}")
        except Exception as e:
            print(f"❌ Ошибка добавления: {e}")

    print(f"✅ Всего добавлено {added_count} временных отношений")
    return kg


if __name__ == "__main__":
    add_temporal_relationships()
