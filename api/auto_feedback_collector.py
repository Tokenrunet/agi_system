import requests
import time
import json
import sys
import os

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)


class AutoFeedbackCollector:
    def __init__(self, base_url="http://localhost:5000"):
        self.base_url = base_url
        self.session = requests.Session()

    def analyze_text(self, text):
        """Анализирует текст через API"""
        try:
            response = self.session.post(
                f"{self.base_url}/api/analyze_with_ml",
                json={"text": text}
            )
            return response.json()
        except Exception as e:
            print(f"❌ Ошибка анализа: {e}")
            return None

    def submit_feedback(self, prediction_index, is_correct, user_correction=None, text=""):
        """Отправляет обратную связь"""
        try:
            feedback_data = {
                "prediction_index": prediction_index,
                "is_correct": is_correct,
                "text": text
            }

            if user_correction:
                feedback_data["user_correction"] = user_correction

            response = self.session.post(
                f"{self.base_url}/api/ml/feedback",
                json=feedback_data
            )
            return response.json()
        except Exception as e:
            print(f"❌ Ошибка обратной связи: {e}")
            return None

    def retrain_model(self):
        """Переобучает модель"""
        try:
            response = self.session.post(f"{self.base_url}/api/ml/retrain")
            return response.json()
        except Exception as e:
            print(f"❌ Ошибка переобучения: {e}")
            return None

    def collect_feedback_batch(self, text, target_relation, count=10):
        """Собирает пакет обратной связи для одного текста"""
        print(f"🔁 Сбор {count} оценок для: '{text}' -> {target_relation}")

        feedback_count = 0

        for i in range(count):
            print(f"📊 Цикл {i + 1}/{count}")

            # 1. Анализируем текст
            analysis_result = self.analyze_text(text)
            if not analysis_result or not analysis_result.get('success'):
                print("❌ Ошибка анализа, пропускаем цикл")
                continue

            # 2. Ищем ML предсказание
            ml_predictions = [r for r in analysis_result.get('analysis', [])
                              if r.get('method') == 'ml_prediction']

            if not ml_predictions:
                print("⚠️ ML предсказаний нет, пропускаем цикл")
                continue

            # 3. Отправляем обратную связь (всегда "неверно" с исправлением)
            feedback_result = self.submit_feedback(
                prediction_index=0,  # Первое ML предсказание
                is_correct=False,
                user_correction=target_relation,
                text=text
            )

            if feedback_result and feedback_result.get('success'):
                feedback_count += 1
                print(f"✅ Обратная связь #{feedback_count} отправлена")
            else:
                print("❌ Ошибка отправки обратной связи")

            # 4. Небольшая пауза между запросами
            time.sleep(0.5)

        print(f"🎯 Собрано {feedback_count}/{count} оценок")
        return feedback_count

    def run_training_campaign(self, training_configs, retrain_after=50):
        """Запускает кампанию обучения"""
        total_feedback = 0

        for config in training_configs:
            text = config['text']
            target_relation = config['target_relation']
            count = config.get('count', 10)

            # Собираем обратную связь для текущего текста
            collected = self.collect_feedback_batch(text, target_relation, count)
            total_feedback += collected

            # Переобучаем после набора определенного количества
            if total_feedback >= retrain_after:
                print(f"🎓 Переобучаем после {total_feedback} оценок...")
                retrain_result = self.retrain_model()
                if retrain_result and retrain_result.get('success'):
                    print("✅ Модель переобучена!")
                else:
                    print("❌ Ошибка переобучения")

                total_feedback = 0  # Сбрасываем счетчик

                # Пауза после переобучения
                time.sleep(2)

        # Финальное переобучение
        if total_feedback > 0:
            print(f"🎓 Финальное переобучение после {total_feedback} оценок...")
            self.retrain_model()


def main():
    """Основная функция автоматического обучения"""

    # Конфигурация обучения
    TRAINING_CONFIGS = [
        {
            'text': 'машинное обучение включает глубокое обучение',
            'target_relation': 'includes',
            'count': 50  # 50 оценок для "включает"
        },
        {
            'text': 'машинное обучение использует глубокое обучение',
            'target_relation': 'uses',
            'count': 50  # 50 оценок для "использует"
        },
        {
            'text': 'глубокое обучение является частью AI',
            'target_relation': 'part_of',
            'count': 50  # 50 оценок для "является частью"
        }
    ]

    collector = AutoFeedbackCollector()

    print("🚀 ЗАПУСК АВТОМАТИЧЕСКОГО ОБУЧЕНИЯ")
    print("=" * 50)
    print(f"📊 Всего будет собрано: {sum(c['count'] for c in TRAINING_CONFIGS)} оценок")
    print("⏱️  Примерное время: 5-10 минут")
    print("=" * 50)

    # Запускаем кампанию обучения
    collector.run_training_campaign(TRAINING_CONFIGS, retrain_after=30)

    print("🎉 АВТОМАТИЧЕСКОЕ ОБУЧЕНИЕ ЗАВЕРШЕНО!")


if __name__ == "__main__":
    main()
