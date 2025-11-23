import requests
import json
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import time
import os


class APIHandler:
    """
    Универсальный обработчик внешних API для AGI системы
    - ИСПРАВЛЕНА обработка API ключей
    - УЛУЧШЕНА интеграция данных
    - ДОБАВЛЕНА защита от ошибок
    """

    def __init__(self, knowledge_graph=None):
        self.kg = knowledge_graph
        self.logger = logging.getLogger(__name__)

        # Конфигурация API endpoints (реальные API ключи нужны для production)
        self.api_endpoints = {
            'wikipedia': {
                'url': 'https://en.wikipedia.org/api/rest_v1/page/summary/',
                'method': 'GET',
                'requires_key': False,
                'rate_limit': 1  # секунды
            },
            'newsapi': {
                'url': 'https://newsapi.org/v2/everything',
                'method': 'GET',
                'requires_key': True,
                'rate_limit': 2  # секунды
            },
            'openweathermap': {
                'url': 'https://api.openweathermap.org/data/2.5/weather',
                'method': 'GET',
                'requires_key': True,
                'rate_limit': 1  # секунды
            }
        }

        # Загружаем API ключи
        self.api_keys = self._load_api_keys()

        # Настройки безопасности и лимитов
        self.rate_limits = {
            'max_requests_per_minute': 60,
            'request_timeout': 30,
            'retry_attempts': 3
        }

        self.request_history = []
        self.last_request_time = {}

        self.logger.info("✅ APIHandler initialized")

    def _load_api_keys(self) -> Dict[str, str]:
        """Загрузка API ключей из файла"""
        try:
            keys_file = 'data/api_keys.json'
            if os.path.exists(keys_file):
                with open(keys_file, 'r', encoding='utf-8') as f:
                    keys = json.load(f)
                    self.logger.info(f"✅ Loaded {len(keys)} API keys")
                    return keys
            else:
                # Создаем файл с примерами
                default_keys = {
                    'newsapi': 'YOUR_NEWSAPI_KEY_HERE',
                    'openweathermap': 'YOUR_OPENWEATHERMAP_KEY_HERE'
                }
                os.makedirs(os.path.dirname(keys_file) if os.path.dirname(keys_file) else '.', exist_ok=True)
                with open(keys_file, 'w', encoding='utf-8') as f:
                    json.dump(default_keys, f, indent=2, ensure_ascii=False)
                self.logger.info("✅ Created default API keys file")
                return default_keys
        except Exception as e:
            self.logger.error(f"Error loading API keys: {e}")
            return {}

    def get_api_key(self, service: str) -> Optional[str]:
        """Получение API ключа для сервиса"""
        return self.api_keys.get(service)

    def _rate_limit_check(self, service: str) -> bool:
        """Проверка rate limit для сервиса"""
        current_time = time.time()

        if service in self.last_request_time:
            elapsed = current_time - self.last_request_time[service]
            rate_limit = self.api_endpoints.get(service, {}).get('rate_limit', 1)

            if elapsed < rate_limit:
                sleep_time = rate_limit - elapsed
                self.logger.debug(f"⏳ Rate limit sleep for {service}: {sleep_time:.2f}s")
                time.sleep(sleep_time)

        self.last_request_time[service] = current_time
        return True

    def _check_global_rate_limit(self) -> bool:
        """Проверка глобального rate limit"""
        current_time = time.time()
        recent_requests = [req for req in self.request_history
                           if current_time - req['timestamp'] < 60]

        return len(recent_requests) < self.rate_limits['max_requests_per_minute']

    def call_external_api(self, endpoint_name: str, params: Dict, api_key: str = None) -> Dict[str, Any]:
        """
        Универсальный вызов внешнего API
        """
        try:
            # Проверка rate limiting
            if not self._check_global_rate_limit():
                return {'error': 'Global rate limit exceeded'}

            # Проверка сервисного rate limit
            self._rate_limit_check(endpoint_name)

            # Подготовка запроса
            endpoint_config = self.api_endpoints.get(endpoint_name)
            if not endpoint_config:
                return {'error': f'Unknown endpoint: {endpoint_name}'}

            url = endpoint_config['url']
            method = endpoint_config['method']

            # Проверка необходимости API ключа
            if endpoint_config.get('requires_key', False):
                if not api_key:
                    api_key = self.get_api_key(endpoint_name)
                if not api_key:
                    return {'error': f'API key required for {endpoint_name}'}

            headers = self._prepare_headers(api_key, endpoint_name)

            # Логируем запрос
            self.request_history.append({
                'endpoint': endpoint_name,
                'params': params,
                'timestamp': time.time()
            })

            # Выполнение запроса с повторными попытками
            for attempt in range(self.rate_limits['retry_attempts']):
                try:
                    if method == 'GET':
                        response = requests.get(
                            url,
                            params=params,
                            headers=headers,
                            timeout=self.rate_limits['request_timeout']
                        )
                    else:
                        response = requests.post(
                            url,
                            json=params,
                            headers=headers,
                            timeout=self.rate_limits['request_timeout']
                        )

                    if response.status_code == 200:
                        data = response.json()
                        return self._process_successful_response(data, endpoint_name)
                    elif response.status_code == 429:  # Rate limited
                        self.logger.warning(f"⚠️ Rate limited by {endpoint_name}, attempt {attempt + 1}")
                        time.sleep(2 ** attempt)  # Экспоненциальная задержка
                        continue
                    else:
                        return self._handle_api_error(response, endpoint_name)

                except requests.exceptions.Timeout:
                    self.logger.error(f"⏰ Timeout calling {endpoint_name} (attempt {attempt + 1})")
                    if attempt == self.rate_limits['retry_attempts'] - 1:
                        return {'error': f'Timeout after {self.rate_limits["retry_attempts"]} attempts'}
                    time.sleep(2 ** attempt)
                except requests.exceptions.RequestException as e:
                    self.logger.error(f"API request failed (attempt {attempt + 1}): {e}")
                    if attempt == self.rate_limits['retry_attempts'] - 1:
                        return {
                            'error': f'Request failed after {self.rate_limits["retry_attempts"]} attempts: {str(e)}'}
                    time.sleep(2 ** attempt)

        except Exception as e:
            self.logger.error(f"API call failed: {e}")
            return {'error': str(e)}

    def enrich_knowledge_graph(self, concept: str, sources: List[str] = None) -> Dict[str, Any]:
        """
        Обогащение графа знаний внешними данными
        """
        if sources is None:
            sources = ['wikipedia']

        enrichment_results = {}

        for source in sources:
            try:
                if source == 'wikipedia':
                    result = self._enrich_from_wikipedia(concept)
                elif source == 'newsapi':
                    result = self._enrich_from_news(concept)
                elif source == 'weather':
                    result = self._enrich_from_weather(concept)
                else:
                    result = {'error': f'Unsupported source: {source}'}

                enrichment_results[source] = result

            except Exception as e:
                enrichment_results[source] = {'error': str(e)}
                self.logger.error(f"Error enriching from {source}: {e}")

        return enrichment_results

    def real_time_data_monitoring(self, concepts: List[str]) -> Dict[str, Any]:
        """
        Мониторинг внешних данных в реальном времени
        """
        monitoring_report = {
            'timestamp': datetime.now().isoformat(),
            'monitored_concepts': concepts,
            'updates_found': [],
            'knowledge_graph_updates': []
        }

        try:
            for concept in concepts:
                # Проверяем новости по ключевым концептам
                if concept in ['Machine_Learning', 'Computer_Vision', 'AGI', 'AI', 'Deep_Learning']:
                    news_updates = self._check_news_updates(concept)
                    if news_updates:
                        monitoring_report['updates_found'].append({
                            'concept': concept,
                            'updates': news_updates,
                            'source': 'newsapi'
                        })

                        # Обновляем граф знаний если найдены релевантные обновления
                        kg_update = self._update_knowledge_with_news(concept, news_updates)
                        if kg_update:
                            monitoring_report['knowledge_graph_updates'].append(kg_update)

        except Exception as e:
            self.logger.error(f"Monitoring error: {e}")
            monitoring_report['error'] = str(e)

        return monitoring_report

    # ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ

    def _prepare_headers(self, api_key: str, service: str) -> Dict[str, str]:
        """Подготовка заголовков для API запроса"""
        headers = {
            'User-Agent': 'AGI-System/1.0 (Educational Research)',
            'Accept': 'application/json'
        }

        if api_key:
            if service == 'newsapi':
                headers['Authorization'] = api_key
            elif service == 'openweathermap':
                # Для OpenWeatherMap ключ передается в параметрах
                pass
            else:
                headers['Authorization'] = f'Bearer {api_key}'

        return headers

    def _process_successful_response(self, data: Dict, endpoint: str) -> Dict[str, Any]:
        """Обработка успешного API ответа"""
        processed_data = {
            'source': endpoint,
            'timestamp': datetime.now().isoformat(),
            'data': data,
            'status': 'success'
        }

        # Специфичная обработка для разных endpoints
        if endpoint == 'wikipedia':
            processed_data['extracted_knowledge'] = self._extract_wikipedia_knowledge(data)
        elif endpoint == 'newsapi':
            processed_data['extracted_news'] = self._extract_news_information(data)
        elif endpoint == 'openweathermap':
            processed_data['extracted_weather'] = self._extract_weather_information(data)

        return processed_data

    def _handle_api_error(self, response, endpoint: str) -> Dict[str, Any]:
        """Обработка ошибок API"""
        error_msg = response.text
        try:
            error_data = response.json()
            error_msg = error_data.get('message', error_data.get('error', error_msg))
        except:
            pass

        return {
            'source': endpoint,
            'status': 'error',
            'error_code': response.status_code,
            'error_message': error_msg,
            'timestamp': datetime.now().isoformat()
        }

    def _enrich_from_wikipedia(self, concept: str) -> Dict[str, Any]:
        """Обогащение данными из Wikipedia"""
        try:
            # Преобразуем концепт для URL
            clean_concept = concept.replace('_', ' ').replace(' ', '_')

            params = {
                'redirect': 'true'
            }

            result = self.call_external_api(
                'wikipedia',
                params,
                None  # Wikipedia не требует ключа
            )

            if 'error' not in result and result.get('status') == 'success':
                # Интегрируем данные в граф знаний
                integration_result = self._integrate_wikipedia_data(concept, result)
                result['integration_result'] = integration_result

            return result

        except Exception as e:
            return {'error': f'Wikipedia enrichment failed: {str(e)}'}

    def _enrich_from_news(self, concept: str) -> Dict[str, Any]:
        """Обогащение новостными данными"""
        try:
            api_key = self.get_api_key('newsapi')
            if not api_key:
                return {'error': 'NewsAPI key not configured'}

            params = {
                'q': concept,
                'language': 'en',
                'sortBy': 'publishedAt',
                'pageSize': 3
            }

            result = self.call_external_api('newsapi', params, api_key)

            if 'error' not in result and result.get('status') == 'success':
                # Интегрируем данные в граф знаний
                integration_result = self._integrate_news_data(concept, result)
                result['integration_result'] = integration_result

            return result

        except Exception as e:
            return {'error': f'News enrichment failed: {str(e)}'}

    def _enrich_from_weather(self, location: str) -> Dict[str, Any]:
        """Обогащение погодными данными"""
        try:
            api_key = self.get_api_key('openweathermap')
            if not api_key:
                return {'error': 'OpenWeatherMap key not configured'}

            params = {
                'q': location,
                'appid': api_key,
                'units': 'metric'
            }

            return self.call_external_api('openweathermap', params, api_key)

        except Exception as e:
            return {'error': f'Weather enrichment failed: {str(e)}'}

    def _extract_wikipedia_knowledge(self, data: Dict) -> Dict[str, Any]:
        """Извлечение знаний из Wikipedia ответа"""
        extracted = {}

        if isinstance(data, dict):
            if 'extract' in data:
                extracted['summary'] = data['extract'][:1000]  # Ограничиваем длину
            if 'description' in data:
                extracted['description'] = data['description']
            if 'title' in data:
                extracted['title'] = data['title']

        return extracted

    def _extract_news_information(self, data: Dict) -> List[Dict]:
        """Извлечение информации из новостей"""
        if not isinstance(data, dict) or 'articles' not in data:
            return []

        articles = data.get('articles', [])
        extracted_news = []

        for article in articles[:3]:  # Берем первые 3 статьи
            if isinstance(article, dict):
                news_item = {
                    'title': article.get('title', ''),
                    'description': article.get('description', '')[:500],  # Ограничиваем длину
                    'published_at': article.get('publishedAt', ''),
                    'source': article.get('source', {}).get('name', ''),
                    'url': article.get('url', ''),
                    'relevance_score': 0.8  # Базовая релевантность
                }
                extracted_news.append(news_item)

        return extracted_news

    def _extract_weather_information(self, data: Dict) -> Dict[str, Any]:
        """Извлечение информации о погоде"""
        if not isinstance(data, dict):
            return {}

        return {
            'location': data.get('name', ''),
            'temperature': data.get('main', {}).get('temp', 0),
            'humidity': data.get('main', {}).get('humidity', 0),
            'pressure': data.get('main', {}).get('pressure', 0),
            'weather': data.get('weather', [{}])[0].get('description', ''),
            'weather_main': data.get('weather', [{}])[0].get('main', '')
        }

    def _integrate_wikipedia_data(self, concept: str, data: Dict) -> Dict[str, Any]:
        """Интеграция Wikipedia данных в граф знаний"""
        if not self.kg:
            return {'error': 'Knowledge graph not available'}

        integration_result = {
            'concept': concept,
            'integrated_relationships': [],
            'updated_attributes': []
        }

        try:
            extracted = data.get('extracted_knowledge', {})

            # Обновляем атрибуты концепта
            current_concept = self.kg.get_concept(concept)
            if current_concept:
                if 'attributes' not in current_concept:
                    current_concept['attributes'] = {}

                # Добавляем описание
                if 'summary' in extracted:
                    current_concept['attributes']['wikipedia_summary'] = extracted['summary']
                    integration_result['updated_attributes'].append('wikipedia_summary')

                # Добавляем заголовок
                if 'title' in extracted:
                    current_concept['attributes']['wikipedia_title'] = extracted['title']
                    integration_result['updated_attributes'].append('wikipedia_title')

                self.logger.info(f"✅ Wikipedia data integrated for concept: {concept}")

            # Извлекаем и создаем отношения
            related_concepts = self._extract_related_concepts_from_text(
                extracted.get('summary', ''), concept
            )

            for related_concept in related_concepts:
                # Проверяем существует ли концепт
                existing_concept = self.kg.get_concept(related_concept)
                if not existing_concept:
                    # Создаем новый концепт
                    self.kg.add_concept(related_concept, 'related_concept')
                    self.logger.debug(f"➕ Created new concept: {related_concept}")

                # Создаем отношение
                if self.kg.add_relationship(concept, related_concept, 'related_to', 0.7):
                    integration_result['integrated_relationships'].append(related_concept)
                    self.logger.debug(f"🔗 Added relationship: {concept} -> {related_concept}")

        except Exception as e:
            self.logger.error(f"Integration error for {concept}: {e}")
            integration_result['error'] = str(e)

        return integration_result

    def _integrate_news_data(self, concept: str, data: Dict) -> Dict[str, Any]:
        """Интеграция новостных данных в граф знаний"""
        if not self.kg:
            return {'error': 'Knowledge graph not available'}

        integration_result = {
            'concept': concept,
            'updated_attributes': []
        }

        try:
            news_items = data.get('extracted_news', [])

            if news_items:
                current_concept = self.kg.get_concept(concept)
                if current_concept:
                    if 'attributes' not in current_concept:
                        current_concept['attributes'] = {}

                    # Добавляем последние новости
                    for i, news_item in enumerate(news_items[:2]):  # Только 2 последние новости
                        news_key = f'recent_news_{i + 1}'
                        current_concept['attributes'][news_key] = news_item
                        integration_result['updated_attributes'].append(news_key)

                    self.logger.info(f"✅ News data integrated for concept: {concept}")

        except Exception as e:
            self.logger.error(f"News integration error for {concept}: {e}")
            integration_result['error'] = str(e)

        return integration_result

    def _extract_related_concepts_from_text(self, text: str, source_concept: str) -> List[str]:
        """Извлечение связанных концептов из текста"""
        related = []

        if not text or not isinstance(text, str):
            return related

        # Словарь AI терминов
        ai_terms = {
            'machine learning': 'Machine_Learning',
            'artificial intelligence': 'Artificial_Intelligence',
            'neural network': 'Neural_Networks',
            'deep learning': 'Deep_Learning',
            'computer vision': 'Computer_Vision',
            'natural language': 'Natural_Language_Processing',
            'reinforcement learning': 'Reinforcement_Learning',
            'algorithm': 'Algorithms',
            'data science': 'Data_Science'
        }

        text_lower = text.lower()

        for term, concept in ai_terms.items():
            # Избегаем добавления того же концепта
            if concept.lower() != source_concept.lower().replace(' ', '_').replace('-', '_'):
                if term in text_lower and concept not in related:
                    term_words = term.split()
                    if len(term_words) > 1 or len(term) > 4:
                        related.append(concept)

        return related[:5]  # Ограничиваем 5 концептами

    def _check_news_updates(self, concept: str) -> List[Dict]:
        """Проверка новостных обновлений (симуляция)"""
        # Симулируем обновления для некоторых концептов
        updates_map = {
            'Machine_Learning': [
                {
                    'title': 'Breakthrough in Machine Learning Algorithms',
                    'description': 'New research improves ML model efficiency by 40%',
                    'relevance_score': 0.9
                }
            ],
            'Artificial_Intelligence': [
                {
                    'title': 'AI Systems Show Remarkable Progress',
                    'description': 'Latest AI models demonstrate human-level reasoning',
                    'relevance_score': 0.8
                }
            ]
        }

        return updates_map.get(concept, [])

    def _update_knowledge_with_news(self, concept: str, news_updates: List[Dict]) -> Optional[Dict]:
        """Обновление графа знаний новостными данными"""
        if not self.kg:
            return None

        update_result = {
            'concept': concept,
            'updates_applied': [],
            'new_relationships': []
        }

        try:
            for update in news_updates:
                # Добавляем новостной контекст к концепту
                context_key = f"news_context_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                context_value = {
                    'title': update['title'],
                    'description': update['description'],
                    'relevance': update.get('relevance_score', 0.5)
                }

                # Обновляем концепт в графе
                current_concept = self.kg.get_concept(concept)
                if current_concept:
                    if 'attributes' not in current_concept:
                        current_concept['attributes'] = {}
                    current_concept['attributes'][context_key] = context_value
                    update_result['updates_applied'].append(context_key)

        except Exception as e:
            self.logger.error(f"Failed to update concept {concept}: {e}")
            update_result['error'] = str(e)

        return update_result if update_result['updates_applied'] else None


# Создаем улучшенный API handler
def create_api_handler(knowledge_graph):
    """Создание API handler с правильной инициализацией"""
    try:
        return APIHandler(knowledge_graph)
    except Exception as e:
        logging.error(f"Failed to create API handler: {e}")
        return None
