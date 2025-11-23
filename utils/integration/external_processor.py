import requests
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import time
import re
import os
import json


class ExternalDataProcessor:
    """
    Обработчик внешних данных для AGI системы с поддержкой API ключей
    - ИСПРАВЛЕН rate limiting
    - УЛУЧШЕНА обработка ошибок
    - ДОБАВЛЕНА защита от превышения квот
    """

    def __init__(self, knowledge_graph, reasoning_engine):
        self.kg = knowledge_graph
        self.reasoning_engine = reasoning_engine
        self.logger = logging.getLogger(__name__)

        # API ключи (загружаем из файла или используем переданные)
        self.api_keys = self._load_api_keys()

        # Поддерживаемые источники данных с описаниями
        self.data_sources = {
            'wikipedia': {
                'base_url': 'https://en.wikipedia.org/api/rest_v1/page/summary/',
                'enabled': True,
                'rate_limit': 1,  # УЛУЧШЕН: 1 секунда между запросами
                'description': 'Энциклопедические знания и описания концептов',
                'language': 'en'
            },
            'newsapi': {
                'base_url': 'https://newsapi.org/v2/everything',
                'enabled': True,
                'rate_limit': 2,  # УЛУЧШЕН: 2 секунды между запросами
                'description': 'Актуальные новости и статьи по темам',
                'language': 'en',
                'api_key_required': True
            }
        }

        self.last_request_time = {}
        self.newsapi_disabled_until = None  # Для временного отключения NewsAPI
        self.logger.info("✅ ExternalDataProcessor initialized successfully")

    def _load_api_keys(self) -> Dict[str, str]:
        """Загрузка API ключей из файла"""
        try:
            keys_file = 'data/api_keys_external.json'
            if os.path.exists(keys_file):
                with open(keys_file, 'r', encoding='utf-8') as f:
                    keys = json.load(f)
                    self.logger.info(f"✅ Loaded {len(keys)} API keys")
                    return keys
            else:
                # Создаем файл с примерами
                default_keys = {
                    'newsapi': '',  # Будет заполнен пользователем
                }
                os.makedirs(os.path.dirname(keys_file) if os.path.dirname(keys_file) else '.', exist_ok=True)
                with open(keys_file, 'w', encoding='utf-8') as f:
                    json.dump(default_keys, f, indent=2, ensure_ascii=False)
                self.logger.info("✅ Created default API keys file")
                return default_keys
        except Exception as e:
            self.logger.error(f"Error loading API keys: {e}")
            return {}

    def save_api_key(self, service: str, api_key: str) -> bool:
        """Сохранение API ключа"""
        try:
            if not service or not api_key:
                self.logger.warning("❌ Invalid service or API key provided")
                return False

            self.api_keys[service] = api_key

            # Сохраняем в файл
            keys_file = 'data/api_keys_external.json'
            os.makedirs(os.path.dirname(keys_file) if os.path.dirname(keys_file) else '.', exist_ok=True)
            with open(keys_file, 'w', encoding='utf-8') as f:
                json.dump(self.api_keys, f, indent=2, ensure_ascii=False)

            self.logger.info(f"✅ API key for {service} saved successfully")
            return True
        except Exception as e:
            self.logger.error(f"❌ Error saving API key for {service}: {e}")
            return False

    def get_api_key(self, service: str) -> Optional[str]:
        """Получение API ключа для сервиса"""
        key = self.api_keys.get(service, '')
        return key if key else None

    def process_external_concept(self, concept_name: str) -> Dict[str, Any]:
        """
        Обработка внешних данных для концепта
        """
        results = {
            'concept': concept_name,
            'sources_processed': [],
            'new_relationships': [],
            'updated_attributes': [],
            'success': False
        }

        try:
            # Проверяем можно ли сейчас использовать NewsAPI
            self._check_newsapi_availability()

            # Обрабатываем доступные источники
            processed_count = 0
            for source_name in self.data_sources:
                if self.data_sources[source_name]['enabled']:
                    try:
                        # Проверяем требуется ли API ключ
                        requires_key = self.data_sources[source_name].get('api_key_required', False)
                        api_key = self.get_api_key(source_name)
                        has_key = bool(api_key) if requires_key else True

                        if has_key or not requires_key:
                            data = self._fetch_data_from_source(source_name, concept_name)
                            if data and 'error' not in data:
                                process_result = self._process_source_data(source_name, concept_name, data)
                                if process_result:
                                    results['sources_processed'].append(source_name)
                                    results['new_relationships'].extend(process_result.get('relationships', []))
                                    results['updated_attributes'].extend(process_result.get('attributes', []))
                                    processed_count += 1
                    except Exception as e:
                        self.logger.warning(f"⚠️ Error processing {source_name} for {concept_name}: {e}")
                        continue

            results['success'] = processed_count > 0

        except Exception as e:
            self.logger.error(f"❌ Error processing external data for {concept_name}: {e}")
            results['error'] = str(e)

        return results

    def _fetch_data_from_source(self, source: str, concept_name: str) -> Dict[str, Any]:
        """Получение данных из конкретного источника"""
        if source == 'wikipedia':
            return self._fetch_wikipedia_data(concept_name)
        elif source == 'newsapi':
            return self._fetch_news_data(concept_name)
        else:
            return {'error': f'Unknown source: {source}'}

    def _process_source_data(self, source: str, concept_name: str, data: Dict) -> Dict[str, Any]:
        """Обработка данных из конкретного источника"""
        if source == 'wikipedia':
            return self._process_wikipedia_data(concept_name, data)
        elif source == 'newsapi':
            return self._process_news_data(concept_name, data)
        else:
            return {'relationships': [], 'attributes': []}

    def _rate_limit_check(self, source: str) -> None:
        """Проверка rate limit с улучшенной логикой"""
        current_time = time.time()

        if source in self.last_request_time:
            elapsed = current_time - self.last_request_time[source]
            rate_limit = self.data_sources[source]['rate_limit']

            # Проверяем нужно ли ждать
            if elapsed < rate_limit:
                sleep_time = rate_limit - elapsed
                self.logger.debug(f"⏳ Rate limit sleep for {source}: {sleep_time:.2f}s")
                time.sleep(sleep_time)

        # Обновляем время последнего запроса
        self.last_request_time[source] = current_time

    def _fetch_wikipedia_data(self, concept_name: str) -> Dict[str, Any]:
        try:
            self._rate_limit_check('wikipedia')

            # УЛУЧШЕННАЯ ОЧИСТКА ИМЕН ДЛЯ WIKIPEDIA
            # Попробуем несколько вариантов именования
            name_variants = [
                concept_name.replace('_', ' '),  # "Computer_Vision" -> "Computer Vision"
                concept_name.replace('_', ' ').title(),  # "computer vision" -> "Computer Vision"
                concept_name.replace('_', '-'),  # "Computer_Vision" -> "Computer-Vision"
                concept_name.replace('_', '')  # "Computer_Vision" -> "ComputerVision"
            ]

            last_error = None
            for clean_name in name_variants:
                try:
                    # Кодируем для URL
                    url_name = clean_name.replace(' ', '_')
                    url = f"{self.data_sources['wikipedia']['base_url']}{url_name}"

                    headers = {'User-Agent': 'AGI-System/1.0 (Educational Research)'}
                    response = requests.get(url, headers=headers, timeout=15)

                    if response.status_code == 200:
                        self.logger.debug(f"✅ Wikipedia found for '{concept_name}' as '{clean_name}'")
                        data = response.json()
                        data['_matched_name'] = clean_name  # Сохраняем использованное имя
                        return data
                    elif response.status_code == 404:
                        last_error = 'Page not found'
                        continue
                    elif response.status_code == 429:
                        # Слишком много запросов - ждем дольше
                        self.logger.warning(f"⚠️ Rate limited by Wikipedia for {concept_name}")
                        time.sleep(5)
                        last_error = 'Rate limited'
                        continue
                    else:
                        last_error = f'HTTP {response.status_code}'
                        continue

                except requests.exceptions.Timeout:
                    self.logger.warning(f"⚠️ Wikipedia timeout for {concept_name}")
                    last_error = 'Timeout'
                    time.sleep(2)
                    continue
                except Exception as variant_error:
                    last_error = str(variant_error)
                    time.sleep(1)  # Небольшая пауза между попытками
                    continue

            self.logger.info(f"ℹ️ Wikipedia page not found for: {concept_name} (tried {len(name_variants)} variants)")
            return {'error': f'Page not found after {len(name_variants)} attempts: {last_error}'}

        except Exception as e:
            self.logger.error(f"❌ Wikipedia fetch error for {concept_name}: {e}")
            return {'error': str(e)}

    def _check_newsapi_availability(self):
        """Проверка доступности NewsAPI"""
        if self.newsapi_disabled_until:
            current_time = time.time()
            if current_time < self.newsapi_disabled_until:
                # Еще не время для восстановления
                self.data_sources['newsapi']['enabled'] = False
                remaining_time = int(self.newsapi_disabled_until - current_time)
                self.logger.debug(f"⏸️ NewsAPI still disabled, {remaining_time}s remaining")
                return False
            else:
                # Время истекло - пробуем восстановить
                self.data_sources['newsapi']['enabled'] = True
                self.newsapi_disabled_until = None
                self.logger.info("▶️ Re-enabling NewsAPI after cooldown period")
                return True
        return True

    def _fetch_news_data(self, concept_name: str) -> Dict[str, Any]:
        try:
            # Проверяем доступность NewsAPI
            if not self._check_newsapi_availability():
                return {'error': 'NewsAPI temporarily disabled due to rate limits'}

            self._rate_limit_check('newsapi')

            api_key = self.get_api_key('newsapi')
            if not api_key:
                self.logger.warning(f"❌ No API key for NewsAPI")
                return {'error': 'API key required for NewsAPI'}

            # ОГРАНИЧИТЬ КОЛИЧЕСТВО ЗАПРОСОВ - ТОЛЬКО КЛЮЧЕВЫЕ КОНЦЕПТЫ
            important_concepts = ['Machine_Learning', 'Computer_Vision', 'AGI', 'Deep_Learning', 'AI',
                                  'Neural_Networks']
            if concept_name not in important_concepts:
                self.logger.debug(f"⏭️ Skipping NewsAPI for non-critical concept: {concept_name}")
                return {'error': 'Skipping to preserve quota'}

            url = self.data_sources['newsapi']['base_url']

            params = {
                'q': concept_name,
                'language': 'en',
                'sortBy': 'publishedAt',
                'pageSize': 2  # МИНИМУМ для экономии квоты
            }

            headers = {
                'Authorization': f'Bearer {api_key}'
            }

            self.logger.debug(f"📰 Fetching NewsAPI for critical concept: {concept_name}")
            response = requests.get(url, params=params, headers=headers, timeout=15)

            if response.status_code == 200:
                self.logger.debug(f"✅ NewsAPI data received for: {concept_name}")
                return response.json()
            elif response.status_code == 429:
                self.logger.warning(f"⚠️ NewsAPI quota exceeded for: {concept_name}")
                # ВРЕМЕННО отключаем NewsAPI на 1 час
                self.newsapi_disabled_until = time.time() + 3600  # 1 час
                self.logger.info("⏸️ Temporarily disabling NewsAPI for 1 hour to preserve system resources")
                return {'error': 'Quota exceeded - temporarily disabled'}
            else:
                self.logger.warning(f"⚠️ NewsAPI HTTP {response.status_code} for: {concept_name}")
                return {'error': f'HTTP {response.status_code}'}

        except requests.exceptions.Timeout:
            self.logger.error(f"⏰ NewsAPI timeout for {concept_name}")
            return {'error': 'Request timeout'}
        except Exception as e:
            self.logger.error(f"❌ NewsAPI fetch error for {concept_name}: {e}")
            return {'error': str(e)}

    def _process_wikipedia_data(self, concept_name: str, data: Dict) -> Dict[str, Any]:
        """УЛУЧШЕННАЯ обработка Wikipedia данных с поддержкой русских имен"""
        result = {
            'relationships': [],
            'attributes': []
        }

        try:
            # Добавляем описательные атрибуты
            if 'extract' in data:
                # Обновляем существующий концепт (поддержка любых имен)
                current_concept = self.kg.get_concept(concept_name)
                if current_concept:
                    if 'attributes' not in current_concept:
                        current_concept['attributes'] = {}

                    # Добавляем описание с ограничением длины
                    max_length = 1000
                    description = data['extract'][:max_length] + ('...' if len(data['extract']) > max_length else '')
                    current_concept['attributes']['wikipedia_description'] = description
                    result['attributes'].append('wikipedia_description')

                    # Добавляем ссылку на страницу
                    if 'content_urls' in data and 'desktop' in data['content_urls']:
                        current_concept['attributes']['wikipedia_url'] = data['content_urls']['desktop']['page']
                        result['attributes'].append('wikipedia_url')

                    # Добавляем дату последнего обновления
                    if 'timestamp' in data:
                        current_concept['attributes']['wikipedia_last_updated'] = data['timestamp']
                        result['attributes'].append('wikipedia_last_updated')

                    self.logger.info(f"✅ Added Wikipedia data to concept: {concept_name}")

            # Извлекаем связанные концепты (улучшенная версия)
            related_concepts = self._extract_improved_related_concepts(data.get('extract', ''), concept_name)
            for related_concept in related_concepts:
                # Проверяем существует ли концепт (без учета регистра и подчеркиваний)
                existing_concept = self._find_concept_flexible(related_concept)
                if not existing_concept:
                    # Создаем новый концепт
                    self.kg.add_concept(related_concept, 'related_concept')
                    self.logger.debug(f"➕ Created new concept from Wikipedia: {related_concept}")

                # Создаем отношение (избегаем дубликатов)
                if self.kg.add_relationship(concept_name, related_concept, 'related_to', 0.7):
                    result['relationships'].append({
                        'source': concept_name,
                        'target': related_concept,
                        'type': 'related_to'
                    })
                    self.logger.debug(f"🔗 Added relationship: {concept_name} -> {related_concept}")

            # Извлекаем категории из описания
            categories = self._extract_categories(data.get('description', data.get('title', '')))
            for category in categories:
                if self.kg.add_relationship(concept_name, category, 'is_a', 0.8):
                    result['relationships'].append({
                        'source': concept_name,
                        'target': category,
                        'type': 'is_a'
                    })

        except Exception as e:
            self.logger.error(f"❌ Error processing Wikipedia data for {concept_name}: {e}")

        return result

    def _find_concept_flexible(self, concept_name: str):
        """Гибкий поиск концепта (игнорирует регистр и подчеркивания)"""
        all_concepts = self.kg.get_all_concepts()
        clean_target = concept_name.lower().replace('_', ' ').strip()

        for concept in all_concepts:
            clean_concept = concept['name'].lower().replace('_', ' ').strip()
            if clean_concept == clean_target:
                return concept
        return None

    def _extract_improved_related_concepts(self, text: str, source_concept: str) -> List[str]:
        """Улучшенное извлечение связанных концептов"""
        related = []

        if not text:
            return related

        # Расширенный словарь терминов AI
        ai_terms = {
            'machine learning': 'Machine_Learning',
            'artificial intelligence': 'Artificial_Intelligence',
            'neural network': 'Neural_Networks',
            'deep learning': 'Deep_Learning',
            'computer vision': 'Computer_Vision',
            'natural language': 'Natural_Language_Processing',
            'reinforcement learning': 'Reinforcement_Learning',
            'algorithm': 'Algorithms',
            'data science': 'Data_Science',
            'big data': 'Big_Data',
            'programming': 'Programming',
            'software': 'Software',
            'computer science': 'Computer_Science',
            'mathematics': 'Mathematics',
            'statistics': 'Statistics',
            'python': 'Python',
            'javascript': 'JavaScript',
            'java': 'Java',
            'database': 'Database',
            'api': 'API'
        }

        text_lower = text.lower()

        # Ищем термины в тексте
        for term, concept in ai_terms.items():
            # Избегаем добавления того же концепта
            if concept.lower() != source_concept.lower().replace(' ', '_').replace('-', '_'):
                if term in text_lower and concept not in related:
                    # Проверяем контекст
                    term_words = term.split()
                    if len(term_words) > 1 or len(term) > 4:
                        related.append(concept)

        return related[:6]  # Ограничиваем 6 концептами

    def _process_news_data(self, concept_name: str, data: Dict) -> Dict[str, Any]:
        """Обработка новостных данных"""
        result = {
            'relationships': [],
            'attributes': []
        }

        try:
            articles = data.get('articles', [])
            if articles:
                # Добавляем новостной контекст к концепту
                current_concept = self.kg.get_concept(concept_name)
                if current_concept:
                    if 'attributes' not in current_concept:
                        current_concept['attributes'] = {}

                    # Сохраняем последние 2 новости (уменьшено для скорости)
                    for i, article in enumerate(articles[:2]):
                        news_key = f'recent_news_{i + 1}'
                        current_concept['attributes'][news_key] = {
                            'title': article.get('title', ''),
                            'description': article.get('description', ''),
                            'published_at': article.get('publishedAt', ''),
                            'source': article.get('source', {}).get('name', ''),
                            'url': article.get('url', '')
                        }
                        result['attributes'].append(news_key)

        except Exception as e:
            self.logger.error(f"❌ Error processing news data for {concept_name}: {e}")

        return result

    def _extract_categories(self, description: str) -> List[str]:
        """Извлечение категорий из описания"""
        categories = []

        if not description:
            return categories

        description_lower = description.lower()

        # Определяем категории по ключевым словам
        category_keywords = {
            'field': 'Scientific_Field',
            'technology': 'Technology',
            'method': 'Method',
            'algorithm': 'Algorithm',
            'system': 'System',
            'approach': 'Approach',
            'technique': 'Technique',
            'framework': 'Framework'
        }

        for keyword, category in category_keywords.items():
            if keyword in description_lower and category not in categories:
                categories.append(category)

        return categories[:3]  # Ограничиваем 3 категориями

    def auto_enrich_knowledge_graph(self) -> Dict[str, Any]:
        """
        Автоматическое обогащение графа знаний всеми существующими концептами
        - ДОБАВЛЕНА защита от превышения квот
        - УЛУЧШЕНА обработка ошибок
        """
        enrichment_report = {
            'total_concepts': 0,
            'processed_concepts': 0,
            'new_relationships': 0,
            'new_attributes': 0,
            'success_rate': 0.0,
            'errors': [],
            'sources_summary': {}
        }

        try:
            # Получаем все концепты
            concepts = self.kg.get_all_concepts()
            enrichment_report['total_concepts'] = len(concepts)

            if enrichment_report['total_concepts'] == 0:
                self.logger.info("ℹ️ No concepts to enrich")
                return enrichment_report

            successful_processes = 0
            failed_processes = 0

            # Обрабатываем каждый концепт с ограничением по времени
            start_time = time.time()
            max_duration = 300  # Максимум 5 минут на обогащение

            for i, concept in enumerate(concepts):
                # Проверяем не превысили ли лимит времени
                if time.time() - start_time > max_duration:
                    self.logger.warning(f"⏰ Auto enrichment time limit exceeded ({max_duration}s)")
                    enrichment_report['errors'].append('Time limit exceeded')
                    break

                concept_name = concept['name']
                try:
                    self.logger.debug(f"🔄 Enriching concept {i + 1}/{len(concepts)}: {concept_name}")

                    # Обрабатываем внешние данные для каждого концепта
                    result = self.process_external_concept(concept_name)

                    if result['success']:
                        successful_processes += 1
                        enrichment_report['new_relationships'] += len(result['new_relationships'])
                        enrichment_report['new_attributes'] += len(result['updated_attributes'])

                        # Собираем статистику по источникам
                        for source in result['sources_processed']:
                            if source not in enrichment_report['sources_summary']:
                                enrichment_report['sources_summary'][source] = 0
                            enrichment_report['sources_summary'][source] += 1
                    else:
                        failed_processes += 1
                        if 'error' in result:
                            error_msg = f"{concept_name}: {result['error']}"
                            enrichment_report['errors'].append(error_msg)

                    # Небольшая задержка между концептами для уменьшения нагрузки
                    if i < len(concepts) - 1:
                        time.sleep(0.5)

                except Exception as e:
                    failed_processes += 1
                    error_msg = f"{concept_name}: {str(e)}"
                    enrichment_report['errors'].append(error_msg)
                    self.logger.error(f"❌ Error enriching {concept_name}: {e}")

            enrichment_report['processed_concepts'] = successful_processes
            if enrichment_report['total_concepts'] > 0:
                enrichment_report['success_rate'] = successful_processes / enrichment_report['total_concepts']

            self.logger.info(
                f"✅ Auto enrichment completed: {successful_processes}/{enrichment_report['total_concepts']} concepts processed "
                f"({failed_processes} failed)")

        except Exception as e:
            self.logger.error(f"❌ Auto enrichment error: {e}")
            enrichment_report['error'] = str(e)

        return enrichment_report


# Создаем функцию для инициализации процессора
def create_external_data_processor(knowledge_graph, reasoning_engine):
    """Создание процессора внешних данных"""
    try:
        processor = ExternalDataProcessor(knowledge_graph, reasoning_engine)
        return processor
    except Exception as e:
        logging.error(f"❌ Failed to create external data processor: {e}")
        return None
