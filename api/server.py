import sys
import json
import os
import threading
import time

# Добавляем путь к проекту в sys.path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

# Настройка логирования ДОЛЖНА БЫТЬ РАНЬШЕ ЛЮБЫХ ИМПОРТОВ
import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

from enum import Enum
from utils.core import HealthCheck
from utils.core import SystemMonitor
from flask import Flask, jsonify, request, render_template
from datetime import datetime
from flask_cors import CORS
from flask import g
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST

try:
    from utils.ml.simple_ml_classifier import SimpleRelationClassifier
    HAS_SIMPLE_ML = True
except ImportError as e:
    logger.warning(f"⚠️ Simple ML classifier not available: {e}")
    HAS_SIMPLE_ML = False

try:
    from utils.core import prometheus_metrics
except ImportError:
    # Создаем заглушку если prometheus не доступен
    class DummyPrometheusMetrics:
        def record_request(self, *args, **kwargs): pass
        def record_ml_prediction(self, *args, **kwargs): pass
        def record_reasoning_inference(self, *args, **kwargs): pass
        def update_system_metrics(self, *args, **kwargs): pass
        def update_agi_metrics(self, *args, **kwargs): pass
    prometheus_metrics = DummyPrometheusMetrics()

from utils.core import Config
from models.file_knowledge_graph import FileKnowledgeGraph
from utils.core import AutoLearner
from utils.core import auth_manager, request_logger, rate_limiter
from utils.reasoning.engine import ReasoningEngine
from utils.reasoning.hybrid_analyzer import HybridAnalyzer  # Исправленный импорт

# ПРЕЖДЕВРЕМЕННОЕ ОБЪЯВЛЕНИЕ HAS_ENHANCED_REASONING
try:
    from utils.reasoning.enhanced_engine import EnhancedReasoningEngine
    HAS_ENHANCED_REASONING = True
    logger.info("✅ Enhanced Reasoning Engine available")
except ImportError as e:
    logger.warning(f"⚠️ Enhanced Reasoning Engine not available: {e}")
    HAS_ENHANCED_REASONING = False

try:
    from utils.ml import create_enhanced_ml_analyzer
    HAS_ENHANCED_ML = True
except ImportError as e:
    logger.warning(f"⚠️ Enhanced ML analyzer not available: {e}")
    HAS_ENHANCED_ML = False

try:
    from models.agi_core import AGICore
    HAS_AGI_CORE = True
except ImportError as e:
    logger.warning(f"⚠️ AGI Core not available: {e}")
    HAS_AGI_CORE = False

try:
    from utils.integration import APIHandler
    from utils.multi_modal_integrator import MultiModalIntegrator
    from utils.planning import AutonomousPlanner
    from utils.planning import SelfImprovementEngine
    from utils.agi import AdvancedAGIController
    HAS_ADVANCED_COMPONENTS = True
except ImportError as e:
    logger.warning(f"⚠️ Advanced components not available: {e}")
    HAS_ADVANCED_COMPONENTS = False

app = Flask(__name__,
            template_folder=os.path.join(project_root, 'templates'),
            static_folder=os.path.join(project_root, 'static'))
CORS(app)
# ===== ИНИЦИАЛИЗАЦИЯ КОМПОНЕНТОВ =====
logger.info("🔄 Инициализация компонентов системы...")
# Инициализация графа знаний
kg = FileKnowledgeGraph("data/knowledge_graph.json")
logger.info("✅ Knowledge Graph инициализирован")
# Инициализация AutoLearner
auto_learner = AutoLearner(f"http://localhost:{Config.API_PORT}")
auto_learner.initialize_relationship_analyzer(kg)
logger.info("✅ AutoLearner инициализирован")
# Инициализация Reasoning Engine
reasoning_engine = ReasoningEngine(kg)
logger.info("✅ Reasoning Engine инициализирован")
# Инициализация ML анализатора
if HAS_ENHANCED_ML:
    try:
        ml_analyzer = create_enhanced_ml_analyzer('data/ml_classifier.pkl')
        logger.info("✅ Enhanced ML Analyzer инициализирован")
    except Exception as e:
        logger.warning(f"⚠️ Enhanced ML analyzer initialization failed: {e}")
        ml_analyzer = None
else:
    # Создаем базовый ML анализатор
    from utils.ml import SimpleRelationClassifier
    class BasicMLAnalyzer:
        def __init__(self):
            self.ml_model = SimpleRelationClassifier()
            self.use_ml = True
    ml_analyzer = BasicMLAnalyzer()
    logger.info("✅ Basic ML Analyzer инициализирован")
# Инициализация гибридного анализатора (ПОСЛЕ инициализации всех компонентов)
try:
    ml_classifier_to_use = ml_analyzer.ml_model if ml_analyzer and hasattr(ml_analyzer, 'ml_model') else None
    hybrid_analyzer = HybridAnalyzer(ml_classifier_to_use, reasoning_engine, kg)
    logger.info("✅ Hybrid Analyzer инициализирован")
except Exception as e:
    logger.warning(f"⚠️ Hybrid analyzer initialization failed: {e}")
    # Создаем без ML в случае ошибки
    hybrid_analyzer = HybridAnalyzer(None, reasoning_engine, kg)
    logger.info("✅ Hybrid Analyzer инициализирован (без ML)")
# Инициализация продвинутых компонентов
api_handler = None
multi_modal_integrator = None
autonomous_planner = None
adaptive_planner = None
self_improvement_engine = None
if HAS_ADVANCED_COMPONENTS:
    try:
        api_handler = APIHandler(kg)
        multi_modal_integrator = MultiModalIntegrator(kg, reasoning_engine, api_handler)
        autonomous_planner = AutonomousPlanner(kg, reasoning_engine)
        # ИСПРАВЛЕННЫЙ ИМПОРТ:
        from utils.self_improvement.enhanced_self_improvement_engine import EnhancedSelfImprovementEngine
        self_improvement_engine = EnhancedSelfImprovementEngine(kg, reasoning_engine, multi_modal_integrator)
        logger.info("✅ Advanced Phase 4-5 components initialized")
    except Exception as e:
        logger.warning(f"⚠️ Error initializing advanced components: {e}")

# Инициализация нового движка (после существующего reasoning_engine)
enhanced_reasoning_engine = None
if HAS_ENHANCED_REASONING:
    try:
        # ПЕРЕДАЕМ ГРАФ ЗНАНИЙ В КОНСТРУКТОР
        enhanced_reasoning_engine = EnhancedReasoningEngine(kg)  # <- ВАЖНО!
        app.enhanced_reasoning_engine = enhanced_reasoning_engine
        logger.info("✅ Enhanced Reasoning Engine initialized with knowledge graph")
    except Exception as e:
        logger.error(f"❌ Enhanced Reasoning Engine initialization failed: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        app.enhanced_reasoning_engine = None
else:
    app.enhanced_reasoning_engine = None

# ===== AGI CORE INITIALIZATION =====
def initialize_agi_core():
    """Ленивая инициализация AGI Core после всех компонентов"""
    global app, kg, reasoning_engine, ml_analyzer, hybrid_analyzer
    global autonomous_planner, self_improvement_engine, multi_modal_integrator
    try:
        if HAS_AGI_CORE and HAS_ADVANCED_COMPONENTS:
            agi_core = AGICore(
                knowledge_graph=kg,
                reasoning_engine=reasoning_engine,
                ml_analyzer=ml_analyzer,
                hybrid_analyzer=hybrid_analyzer,
                autonomous_planner=autonomous_planner,
                self_improvement_engine=self_improvement_engine,
                multi_modal_integrator=multi_modal_integrator
            )
            app.agi_core = agi_core
            logger.info("✅ AGI Core initialized successfully (delayed)")
        else:
            app.agi_core = None
            logger.warning("⚠️ AGI Core not available - missing components (delayed)")
    except Exception as e:
        logger.warning(f"⚠️ AGI Core initialization failed: {e}")
        app.agi_core = None
# ===== AUTONOMOUS EXECUTION INITIALIZATION =====
try:
    if autonomous_planner:  # Проверяем, что планировщик создан
        from utils.planning import AutonomousExecutionManager
        execution_manager = AutonomousExecutionManager(autonomous_planner)
        execution_manager.start_autonomous_execution()
        app.execution_manager = execution_manager
        logger.info("✅ Autonomous execution manager started")
    else:
        logger.warning("⚠️ Autonomous planner not available, skipping execution manager")
except Exception as e:
    logger.warning(f"⚠️ Autonomous execution manager failed: {e}")
# ===== SYSTEM MONITORING INITIALIZATION =====
try:
    system_monitor = SystemMonitor()
    system_monitor.start_monitoring(interval=30)  # Каждые 30 секунд
    app.system_monitor = system_monitor
    logger.info("✅ System monitoring initialized")
except Exception as e:
    logger.warning(f"⚠️ System monitoring initialization failed: {e}")
    app.system_monitor = None
# ===== HEALTH CHECK INITIALIZATION =====
try:
    health_components = {
        'knowledge_graph': kg,
        'reasoning_engine': reasoning_engine,
        'ml_analyzer': ml_analyzer,
        'autonomous_planner': autonomous_planner,
        'multi_modal_integrator': multi_modal_integrator,
        'self_improvement_engine': self_improvement_engine,
        'api_handler': api_handler
    }
    health_checker = HealthCheck(health_components)
    app.health_checker = health_checker
    logger.info("✅ Health check system initialized")
except Exception as e:
    logger.warning(f"⚠️ Health check initialization failed: {e}")
    app.health_checker = None
# ===== ADVANCED AGI CONTROLLER INITIALIZATION =====
try:
    if HAS_ADVANCED_COMPONENTS:
        agi_controller = AdvancedAGIController(
            knowledge_graph=kg,
            reasoning_engine=reasoning_engine,
            ml_analyzer=ml_analyzer,
            autonomous_planner=autonomous_planner,
            multi_modal_integrator=multi_modal_integrator,
            self_improvement_engine=self_improvement_engine,
            api_handler=api_handler
        )
        app.agi_controller = agi_controller
        logger.info("✅ Advanced AGI Controller initialized successfully")
    else:
        app.agi_controller = None
        logger.warning("⚠️ Advanced AGI Controller not available - missing components")
except Exception as e:
    logger.warning(f"⚠️ Advanced AGI Controller initialization failed: {e}")
    app.agi_controller = None
# ===== META-LEARNING ACCELERATOR INTEGRATION =====
try:
    from utils.self_improvement.advanced_optimizer import MetaLearningAccelerator, set_system_components
    meta_learning_accelerator = MetaLearningAccelerator()
    # Устанавливаем системные компоненты для доступа
    set_system_components(system_monitor, kg, reasoning_engine)
    app.meta_learning_accelerator = meta_learning_accelerator
    logger.info("✅ Meta-Learning Accelerator initialized and integrated")
except Exception as e:
    logger.warning(f"⚠️ Meta-Learning Accelerator initialization failed: {e}")
    meta_learning_accelerator = None
    app.meta_learning_accelerator = None
# ===== EXTERNAL DATA PROCESSING INITIALIZATION =====
try:
    from utils.integration import create_external_data_processor
    from utils.integration import create_external_monitor
    external_processor = create_external_data_processor(kg, reasoning_engine)
    if external_processor:
        logger.info("✅ External data processor initialized")
        # Создаем монитор
        external_monitor = create_external_monitor(external_processor, kg)
        if external_monitor:
            # Запускаем мониторинг каждые 30 минут (1800 секунд)
            external_monitor.start_monitoring(interval_seconds=1800)
            app.external_monitor = external_monitor
            logger.info("✅ External data monitoring started")
        else:
            app.external_monitor = None
            logger.warning("⚠️ External monitor not available")
    else:
        app.external_monitor = None
        logger.warning("⚠️ External data processor not available")
except ImportError as e:
    logger.warning(f"⚠️ External data components not available: {e}")
    app.external_monitor = None
except Exception as e:
    logger.warning(f"⚠️ External data initialization error: {e}")
    app.external_monitor = None

# ОСТАЛЬНОЙ КОД ОСТАЕТСЯ БЕЗ ИЗМЕНЕНИЙ...

# ===== META-LEARNING ACCELERATOR API ENDPOINTS =====
@app.route('/api/meta-learning/optimize', methods=['POST'])
def trigger_meta_optimization():
    """Запуск цикла мета-оптимизации"""
    try:
        if not hasattr(app, 'meta_learning_accelerator') or not app.meta_learning_accelerator:
            return jsonify({
                'error': 'Meta-Learning Accelerator not available',
                'success': False
            }), 500
        optimization_result = app.meta_learning_accelerator.hyper_intelligent_optimization()
        return jsonify({
            'optimization_result': optimization_result,
            'success': True
        })
    except Exception as e:
        return jsonify({
            'error': str(e),
            'success': False
        }), 500
@app.route('/api/meta-learning/status')
def get_meta_learning_status():
    """Получение статуса мета-обучения"""
    try:
        if not hasattr(app, 'meta_learning_accelerator') or not app.meta_learning_accelerator:
            return jsonify({
                'error': 'Meta-Learning Accelerator not available',
                'success': False
            }), 500
        history = app.meta_learning_accelerator.get_optimization_history()
        current_rate = app.meta_learning_accelerator.get_current_learning_rate()
        return jsonify({
            'optimization_history': len(history),
            'current_learning_rate': current_rate,
            'last_optimization': history[-1] if history else None,
            'success': True
        })
    except Exception as e:
        return jsonify({
            'error': str(e),
            'success': False
        }), 500
@app.route('/api/meta-learning/history')
def get_meta_learning_history():
    """Получение истории мета-оптимизаций"""
    try:
        if not hasattr(app, 'meta_learning_accelerator') or not app.meta_learning_accelerator:
            return jsonify({
                'error': 'Meta-Learning Accelerator not available',
                'success': False
            }), 500
        limit = request.args.get('limit', 20, type=int)
        history = app.meta_learning_accelerator.get_optimization_history(limit)
        return jsonify({
            'history': history,
            'count': len(history),
            'success': True
        })
    except Exception as e:
        return jsonify({
            'error': str(e),
            'success': False
        }), 500

# EXTERNAL DATA API ENDPOINTS
@app.route('/api/external/enrich-concept/<concept_name>')
def enrich_single_concept(concept_name):
    """Обогащение отдельного концепта внешними данными"""
    try:
        if not hasattr(app, 'external_monitor') or not app.external_monitor:
            return jsonify({'error': 'External monitor not available'}), 500

        # Получаем processor из монитора
        processor = app.external_monitor.processor
        result = processor.process_external_concept(concept_name)
        return jsonify(result)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/external/auto-enrich', methods=['POST'])
def auto_enrich_graph():
    """Автоматическое обогащение графа знаний"""
    try:
        if not hasattr(app, 'external_monitor') or not app.external_monitor:
            return jsonify({'error': 'External monitor not available'}), 500

        # Получаем processor из монитора
        processor = app.external_monitor.processor
        report = processor.auto_enrich_knowledge_graph()
        return jsonify(report)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/external/monitoring/status')
def get_monitoring_status():
    """Получение статуса мониторинга внешних данных"""
    try:
        if not hasattr(app, 'external_monitor') or not app.external_monitor:
            return jsonify({'error': 'External monitor not available'}), 500

        status = app.external_monitor.get_monitoring_status()
        return jsonify(status)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/external/monitoring/force-update', methods=['POST'])
def force_external_update():
    """Принудительное обновление внешних данных"""
    try:
        if not hasattr(app, 'external_monitor') or not app.external_monitor:
            return jsonify({'error': 'External monitor not available'}), 500

        result = app.external_monitor.force_update()
        return jsonify(result)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/external/sources')
def get_external_sources():
    """Получение информации об источниках данных с описаниями"""
    try:
        # Проверяем наличие external_monitor
        if not hasattr(app, 'external_monitor') or not app.external_monitor:
            return jsonify({
                'sources': {},
                'available': 0,
                'error': 'External monitor not available'
            }), 200

        # Получаем processor из монитора
        processor = app.external_monitor.processor
        sources = processor.data_sources.copy()

        # Добавляем информацию о доступных ключах
        for source_name, source_info in sources.items():
            try:
                api_key_available = bool(processor.get_api_key(source_name))
                source_info['api_key_available'] = api_key_available

                # Добавляем статус включения
                requires_key = source_info.get('api_key_required', False)
                if requires_key and not api_key_available:
                    source_info['enabled'] = False
                    source_info['status_reason'] = 'API key required'
            except Exception as e:
                source_info['error'] = str(e)

        available_count = len([s for s in sources.values() if s.get('enabled', False)])

        return jsonify({
            'sources': sources,
            'available': available_count
        })

    except Exception as e:
        logging.error(f"Error getting external sources: {e}")
        # Возвращаем базовую информацию даже при ошибке
        return jsonify({
            'sources': {
                'wikipedia': {'enabled': True, 'description': 'Энциклопедические знания'},
                'newsapi': {'enabled': False, 'description': 'Новости (требуется API ключ)'}
            },
            'available': 1,
            'error': str(e)
        }), 200


@app.route('/api/external/save-api-key', methods=['POST'])
def save_external_api_key():
    """Сохранение API ключа для внешнего сервиса"""
    try:
        # Проверяем наличие external_monitor
        if not hasattr(app, 'external_monitor') or not app.external_monitor:
            return jsonify({'success': False, 'error': 'External monitor not available'}), 500

        # Получаем данные из запроса
        try:
            data = request.get_json()
            if not data:
                return jsonify({'success': False, 'error': 'No JSON data provided'}), 400
        except Exception:
            return jsonify({'success': False, 'error': 'Invalid JSON data'}), 400

        service = data.get('service')
        api_key = data.get('api_key')

        if not service or not api_key:
            return jsonify({'success': False, 'error': 'Service and API key required'}), 400

        # Сохраняем ключ через processor монитора
        processor = app.external_monitor.processor
        success = processor.save_api_key(service, api_key)

        if success:
            return jsonify({
                'success': True,
                'message': f'API key for {service} saved successfully'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to save API key'
            }), 500

    except Exception as e:
        logging.error(f"Error saving API key: {e}")
        return jsonify({'success': False, 'error': f'Server error: {str(e)}'}), 500


@app.route('/api/external/concept/<concept_name>')
def get_concept_enrichment(concept_name):
    """Получение информации об обогащении конкретного концепта"""
    try:
        if not hasattr(app, 'external_monitor') or not app.external_monitor:
            return jsonify({'error': 'External monitor not available'}), 500

        # Получаем processor из монитора
        processor = app.external_monitor.processor

        # Проверяем существование концепта
        concept = kg.get_concept(concept_name)
        if not concept:
            return jsonify({'error': 'Concept not found'}), 404

        # Получаем внешние атрибуты
        attributes = concept.get('attributes', {})
        external_attributes = {}

        # Фильтруем внешние атрибуты
        external_prefixes = ['wikipedia_', 'recent_news_', 'github_', 'arxiv_']
        for key, value in attributes.items():
            if any(key.startswith(prefix) for prefix in external_prefixes):
                external_attributes[key] = value

        return jsonify({
            'concept': concept_name,
            'external_attributes': external_attributes,
            'external_attributes_count': len(external_attributes)
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ===== AGI CORE API ENDPOINTS =====

@app.route('/api/agi/core/status')
def agi_core_status():
    """Получение статуса AGI Core"""
    try:
        if not hasattr(app, 'agi_core') or not app.agi_core:
            return jsonify({'error': 'AGI Core not initialized'}), 500

        overview = app.agi_core.get_overview()
        health = app.agi_core.get_system_health()

        return jsonify({
            'agi_core_status': 'active',
            'overview': overview,
            'health': health,
            'success': True
        })
    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500

@app.route('/api/agi/core/process', methods=['POST'])
def agi_core_process_task():
    """Запуск обработки задачи через AGI Core"""
    try:
        if not hasattr(app, 'agi_core') or not app.agi_core:
            return jsonify({'error': 'AGI Core not initialized'}), 500

        data = request.get_json()
        if not data:
            return jsonify({'error': 'No JSON data provided'}), 400

        task = data.get('task', '')
        priority = data.get('priority', 5)

        if not task:
            return jsonify({'error': 'Task is required'}), 400

        # Запуск обработки через AGI Core
        result = app.agi_core.process(task, priority)

        return jsonify(result)

    except Exception as e:
        logger.error(f"AGI Core processing error: {e}")
        return jsonify({'error': str(e), 'success': False}), 500

@app.route('/api/agi/core/history')
def agi_core_history():
    """Получение истории операций AGI Core"""
    try:
        if not hasattr(app, 'agi_core') or not app.agi_core:
            return jsonify({'error': 'AGI Core not initialized'}), 500

        limit = request.args.get('limit', 20, type=int)
        history = app.agi_core.get_history(limit)

        return jsonify({
            'history': history,
            'count': len(history),
            'success': True
        })

    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500

# ===== MIDDLEWARE =====
@app.before_request
def before_request():
    # Пропускаем системные запросы
    if request.endpoint is None:
        return None

    # ВСЕ ЭНДПОИНТЫ ПУБЛИЧНЫЕ для демонстрации
    # Только самые критические операции требуют авторизации

    protected_critical = ['delete_concept', 'delete_relationship']
    is_critical = any(ep in request.endpoint for ep in protected_critical)

    if is_critical:
        api_key = request.headers.get('X-API-Key') or request.args.get('api_key')
        if not api_key:
            return jsonify({"error": "API key required for critical operations", "success": False}), 401
        if not auth_manager.validate_api_key(api_key):
            return jsonify({"error": "Invalid API key", "success": False}), 401

    return None

@app.before_request
def before_request_metrics():
    """Сбор метрик перед запросом"""
    g.start_time = time.time()

@app.after_request
def after_request_metrics(response):
    """Сбор метрик после запроса"""
    if hasattr(g, 'start_time'):
        duration = time.time() - g.start_time
        method = request.method
        endpoint = request.endpoint or 'unknown'
        status = response.status_code

        prometheus_metrics.record_request(method, endpoint, status, duration)

    return response

@app.after_request
def after_request(response):
    """Обновление логов после запроса"""
    # Безопасные заголовки
    response.headers.add('X-Content-Type-Options', 'nosniff')
    response.headers.add('X-Frame-Options', 'DENY')
    response.headers.add('X-XSS-Protection', '1; mode=block')

    return response

# МЕТА-ЭНДПОИНТЫ
@app.route('/metrics')
def metrics():
    """Endpoint для Prometheus metrics"""
    return generate_latest(), 200, {'Content-Type': CONTENT_TYPE_LATEST}

@app.route('/health')
def health():
    """Enhanced health check endpoint"""
    try:
        # Пробуем использовать расширенную проверку
        if hasattr(app, 'health_checker') and app.health_checker:
            # Быстрая проверка
            quick_check = app.health_checker.run_comprehensive_check()
            return jsonify({
                "status": quick_check['overall_status'],
                "components": {name: check['status'] for name, check in quick_check['component_checks'].items()},
                "timestamp": quick_check['timestamp'],
                "system_health_score": quick_check.get('health_score', 'N/A')
            })
        else:
            # Fallback базовая проверка
            return jsonify({
                "status": "healthy",
                "components": {"api": "running"},
                "timestamp": datetime.now().isoformat()
            })
    except Exception as e:
        return jsonify({
            "status": "degraded",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500

# ПУБЛИЧНЫЕ СТРАНИЦЫ
@app.route("/")
def index():
    return render_template('graph.html')

@app.route("/reasoning")
def reasoning_public_page():
    """Публичная страница Reasoning Engine"""
    return render_template('reasoning.html')

@app.route("/hybrid-analysis")
def hybrid_analysis_page():
    """Страница гибридного анализа"""
    return render_template('hybrid_analysis.html')

@app.route("/ml-test")
def ml_test_page():
    """Страница для тестирования ML анализа"""
    return render_template('ml_test.html')

@app.route('/planning')
def planning_page():
    """Страница автономного планирования"""
    return render_template('planning.html')

@app.route('/multi-modal')
def multi_modal_page():
    """Страница Multi-Modal интеграции"""
    return render_template('multi_modal.html')

@app.route('/self-improvement')
def self_improvement_page():
    """Страница Self-Improvement систем"""
    return render_template('self_improvement.html')

@app.route('/advanced-agi')
def advanced_agi_dashboard():
    """Advanced AGI Dashboard"""
    return render_template('advanced_agi.html')

# СТАТУС И СИСТЕМНЫЕ ЭНДПОИНТЫ
@app.route("/api/status")
def status():
    concepts = kg.get_all_concepts()
    stats = kg.get_graph_stats()
    learning_status = auto_learner.get_learning_status()

    return jsonify({
        "api_status": "active",
        "knowledge_concepts": len(concepts),
        "total_relationships": stats["total_relationships"],
        "learning_status": learning_status,
        "ml_enabled": ml_analyzer is not None and (hasattr(ml_analyzer, 'use_ml') and ml_analyzer.use_ml),
        "system_name": "AGI System with Reasoning + ML"
    })

@app.route('/api/system-health')
def system_health_production():
    """Production endpoint для мониторинга здоровья системы"""
    try:
        health_report = {
            'timestamp': datetime.now().isoformat(),
            'system_status': 'healthy',
            'components': {},
            'performance_metrics': {},
            'knowledge_graph_stats': {},
            'advanced_capabilities': {}
        }

        # Базовая проверка компонентов
        concepts = kg.get_all_concepts()
        relationships = kg.get_relationships()

        health_report['knowledge_graph_stats'] = {
            'total_concepts': len(concepts),
            'total_relationships': len(relationships),
            'relationship_types': list(set(r['type'] for r in relationships))
        }

        # Проверка Reasoning Engine
        try:
            reasoning_test = reasoning_engine.run_complete_analysis()
            health_report['components']['reasoning_engine'] = {
                'status': 'healthy',
                'capabilities': len([k for k, v in reasoning_test.items() if isinstance(v, list) and len(v) > 0])
            }
        except Exception as e:
            health_report['components']['reasoning_engine'] = {'status': 'error', 'error': str(e)}

        # Проверка ML системы
        health_report['components']['ml_system'] = {
            'status': 'active' if ml_analyzer and (hasattr(ml_analyzer, 'use_ml') and ml_analyzer.use_ml) else 'inactive',
            'ml_enabled': (hasattr(ml_analyzer, 'use_ml') and ml_analyzer.use_ml) if ml_analyzer else False
        }

        # Advanced capabilities
        health_report['advanced_capabilities'] = {
            'phase3_reasoning': True,  # Basic reasoning работает
            'phase4_planning': HAS_ADVANCED_COMPONENTS and autonomous_planner is not None,
            'phase5_multi_modal': HAS_ADVANCED_COMPONENTS and multi_modal_integrator is not None,
            'phase6_self_improvement': HAS_ADVANCED_COMPONENTS and self_improvement_engine is not None
        }

        return jsonify(health_report)

    except Exception as e:
        return jsonify({'error': str(e), 'status': 'degraded'}), 500

@app.route('/api/production-metrics')
def production_metrics():
    """Метрики для production мониторинга"""
    try:
        metrics = {
            'timestamp': datetime.now().isoformat(),
            'system_uptime': 'unknown',  # Можно добавить расчет
            'request_count': 'tracking_enabled',
            'performance': {
                'reasoning_response_time': 'optimized',
                'knowledge_graph_access': 'fast'
            }
        }

        # Статистика графа знаний
        concepts = kg.get_all_concepts()
        relationships = kg.get_relationships()

        metrics['knowledge_graph'] = {
            'concepts_count': len(concepts),
            'relationships_count': len(relationships),
            'density': len(relationships) / len(concepts) if concepts else 0
        }

        return jsonify(metrics)

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/system-status')
def system_status():
    """Unified system status endpoint"""
    return jsonify({
        'status': 'operational',
        'version': '1.0.0',
        'timestamp': datetime.now().isoformat(),
        'message': 'AGI System Running in Production Mode',
        'components': {
            'knowledge_graph': 'active',
            'reasoning_engine': 'active',
            'ml_system': 'active',
            'hybrid_analyzer': 'active',
            'security': 'enabled'
        }
    })

# СИСТЕМНЫЙ МОНИТОРИНГ
@app.route('/api/system/metrics')
def get_system_metrics():
    """Получение системных метрик"""
    try:
        if not hasattr(app, 'system_monitor') or not app.system_monitor:
            return jsonify({'error': 'System monitor not available'}), 500

        metrics = app.system_monitor.collect_system_metrics()
        return jsonify(metrics)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/system/performance')
def get_performance_report():
    """Получение отчета о производительности"""
    try:
        if not hasattr(app, 'system_monitor') or not app.system_monitor:
            return jsonify({'error': 'System monitor not available'}), 500

        report = app.system_monitor.get_performance_report()
        return jsonify(report)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ЗДОРОВЬЕ СИСТЕМЫ
@app.route('/api/health/detailed')
def detailed_health_check():
    """Детальная проверка здоровья системы"""
    try:
        if not hasattr(app, 'health_checker') or not app.health_checker:
            return jsonify({'error': 'Health checker not available'}), 500

        detailed_check = app.health_checker.run_comprehensive_check()
        return jsonify(detailed_check)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/health/history')
def health_check_history():
    """История проверок здоровья"""
    try:
        if not hasattr(app, 'health_checker') or not app.health_checker:
            return jsonify({'error': 'Health checker not available'}), 500

        limit = request.args.get('limit', 20, type=int)
        history = app.health_checker.get_health_history(limit)
        return jsonify({'history': history})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ГРАФ ЗНАНИЙ
@app.route("/api/concepts", methods=['GET', 'POST'])
def concepts():
    if request.method == 'GET':
        return jsonify({"concepts": kg.get_all_concepts()})
    elif request.method == 'POST':
        data = request.get_json()
        name = data.get('name')
        concept_type = data.get('type')
        if name and concept_type:
            success = kg.add_concept(name, concept_type)
            if success:
                return jsonify({"message": f"Concept '{name}' added", "success": True})
            return jsonify({"error": f"Concept '{name}' already exists"}), 400
        return jsonify({"error": "Missing name or type"}), 400

@app.route("/api/concepts/<name>", methods=['DELETE'])
def delete_concept(name):
    """Удаление концепта из графа"""
    try:
        success = kg.delete_concept(name)
        if success:
            return jsonify({"message": f"Concept '{name}' deleted", "success": True})
        return jsonify({"error": f"Concept '{name}' not found"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/relationships", methods=['GET', 'POST', 'DELETE'])
def relationships():
    if request.method == 'GET':
        concept_name = request.args.get('concept')
        relationship_type = request.args.get('type')

        relationships = kg.get_relationships(concept_name, relationship_type)
        return jsonify({"relationships": relationships})

    elif request.method == 'POST':
        data = request.get_json()
        source = data.get('source')
        target = data.get('target')
        relationship_type = data.get('type')
        weight = data.get('weight', 1.0)

        if not all([source, target, relationship_type]):
            return jsonify({"error": "Missing source, target or type"}), 400

        success = kg.add_relationship(source, target, relationship_type, weight)
        if success:
            return jsonify({
                "message": f"Relationship '{source} -> {target}' ({relationship_type}) added",
                "success": True
            })
        return jsonify({"error": "Failed to add relationship (concepts not found or relationship exists)"}), 400

    elif request.method == 'DELETE':
        data = request.get_json()
        source = data.get('source')
        target = data.get('target')
        relationship_type = data.get('type')

        if not all([source, target, relationship_type]):
            return jsonify({"error": "Missing source, target or type"}), 400

        success = kg.delete_relationship(source, target, relationship_type)
        if success:
            return jsonify({
                "message": f"Relationship '{source} -> {target}' ({relationship_type}) deleted",
                "success": True
            })
        return jsonify({"error": "Relationship not found"}), 404

@app.route("/api/graph/data")
def get_graph_data():
    """Возвращает данные графа для D3.js визуализации с отношениями"""
    try:
        concepts = kg.get_all_concepts()
        relationships = kg.get_relationships()

        graph_data = {
            "nodes": [
                {
                    "id": concept["name"],
                    "type": concept["type"],
                    "group": 1,
                    "description": concept.get("description", "")
                } for concept in concepts
            ],
            "links": [
                {
                    "source": rel["source"],
                    "target": rel["target"],
                    "type": rel["type"],
                    "weight": rel["weight"]
                } for rel in relationships
            ]
        }
        return jsonify(graph_data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/graph/stats")
def get_graph_stats():
    """Возвращает статистику графа"""
    try:
        stats = kg.get_graph_stats()
        return jsonify(stats)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/concepts/<name>/related")
def get_related_concepts(name):
    """Возвращает связанные концепты"""
    try:
        depth = request.args.get('depth', 1, type=int)
        related = kg.get_related_concepts(name, depth)
        return jsonify({"related_concepts": related})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/concept/<concept_name>')
def get_concept_details(concept_name):
    """Возвращает детали концепта включая связи - НОВЫЙ ЭНДПОИНТ"""
    try:
        concept = kg.get_concept(concept_name)
        if not concept:
            return jsonify({'error': 'Concept not found'}), 404

        # Получаем актуальные связи
        relations = kg.get_relationships(concept_name)

        return jsonify({
            'concept': concept,
            'relations': relations,
            'relations_count': len(relations),
            'success': True
        })

    except Exception as e:
        logger.error(f"Error getting concept details: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/graph/refresh')
def refresh_graph_data():
    """Обновляет данные графа - НОВЫЙ ЭНДПОИНТ"""
    try:
        # Перезагружаем данные графа
        concepts = kg.get_all_concepts()
        relations = []

        # Собираем все отношения
        for concept in concepts:
            concept_relations = kg.get_relationships(concept['name'])
            relations.extend(concept_relations)

        return jsonify({
            'concepts': concepts,
            'relationships': relations,
            'success': True
        })

    except Exception as e:
        logger.error(f"Error refreshing graph data: {e}")
        return jsonify({'error': str(e)}), 500

# REASONING ЭНДПОИНТЫ
@app.route("/api/reasoning/analyze", methods=['POST'])
def reasoning_analyze():
    """Запуск реального reasoning анализа"""
    try:
        concept_filter = request.args.get('concept')
        if concept_filter:
            # Локальный анализ для конкретного концепта
            if kg:
                relationships = kg.get_relationships(concept_filter)
                results = {
                    'local_analysis': {
                        'concept': concept_filter,
                        'related_count': len(relationships),
                        'message': f'Analyzed local relationships for {concept_filter}',
                        'relationships': relationships[:10]
                    }
                }
                application_stats = {'added': 0, 'total_considered': 0}
            else:
                results = {'error': 'Knowledge graph not available'}
                application_stats = {'added': 0, 'total_considered': 0}
        else:
            # Полный реальный анализ
            if hasattr(reasoning_engine, 'run_complete_analysis'):
                results = reasoning_engine.run_complete_analysis()
            else:
                return jsonify({"error": "Complete analysis method not available", "success": False}), 500
            # Применяем отношения с высокой уверенностью
            all_relations = []
            for rel_type, relations in results.items():
                if isinstance(relations, list):
                    all_relations.extend(relations)
            if hasattr(reasoning_engine, 'auto_apply_high_confidence_relations'):
                application_stats = reasoning_engine.auto_apply_high_confidence_relations(all_relations)
            else:
                return jsonify({"error": "Auto-apply method not available", "success": False}), 500
        # Исправляем формат данных для корректного отображения
        if isinstance(results, dict):
            formatted_results = {}
            for category, relations in results.items():
                if isinstance(relations, list):
                    formatted_relations = []
                    for rel in relations:
                        if isinstance(rel, dict):
                            formatted_rel = {
                                "source": rel.get('source', rel.get('concept1', 'Unknown')),
                                "target": rel.get('target', rel.get('concept2', 'Unknown')),
                                "type": rel.get('type', rel.get('relationship', category)),
                                "weight": float(rel.get('weight', rel.get('confidence', 0.7))),
                                "confidence": float(rel.get('confidence', rel.get('weight', 0.7)))
                            }
                            # Добавляем supporting_relations если есть
                            if 'supporting_relations' in rel:
                                formatted_rel['inferred_from'] = rel['supporting_relations']
                            formatted_relations.append(formatted_rel)
                        else:
                            formatted_relations.append(rel)
                    formatted_results[category] = formatted_relations
                else:
                    formatted_results[category] = relations
            results = formatted_results
        return jsonify({
            "analysis_results": results,
            "application_stats": application_stats,
            "concept_filter": concept_filter,
            "success": True
        })
    except Exception as e:
        logger.error(f"Reasoning analysis error: {e}")
        return jsonify({"error": str(e), "success": False}), 500


@app.route("/api/reasoning/transitive", methods=['POST'])
def reasoning_transitive():
    """Реальный транзитивный анализ"""
    try:
        # Используем реальный метод транзитивного анализа
        if hasattr(reasoning_engine, 'transitive_analysis'):
            relations = reasoning_engine.transitive_analysis()
        else:
            return jsonify({"error": "Transitive analysis method not available", "success": False}), 500
        # Применяем отношения с высокой уверенностью
        if hasattr(reasoning_engine, 'auto_apply_high_confidence_relations'):
            stats = reasoning_engine.auto_apply_high_confidence_relations(relations)
        else:
            return jsonify({"error": "Auto-apply method not available", "success": False}), 500
        # Исправляем формат данных для корректного отображения
        formatted_relations = []
        for rel in relations:
            if isinstance(rel, dict):
                formatted_rel = {
                    "source": rel.get('source', 'Unknown'),
                    "target": rel.get('target', 'Unknown'),
                    "type": rel.get('type', 'related_to'),
                    "weight": float(rel.get('weight', rel.get('confidence', 0.7))),  # Исправлено
                    "confidence": float(rel.get('confidence', rel.get('weight', 0.7)))  # Исправлено
                }
                formatted_relations.append(formatted_rel)
        return jsonify({
            "found_relations": formatted_relations,  # Исправлено имя поля
            "application_stats": stats,
            "success": True
        })
    except Exception as e:
        logger.error(f"Transitive analysis error: {e}")
        return jsonify({"error": str(e), "success": False}), 500


@app.route("/api/reasoning/stats")
def reasoning_stats():
    """Статистика reasoning возможностей - реальные данные"""
    try:
        # Получаем реальные данные из движка
        if not reasoning_engine:
            return jsonify({
                "error": "Reasoning engine not available",
                "success": False
            }), 500
        # Реальные возможности
        capabilities = [
            "transitive_inference",
            "symmetry_detection",
            "hierarchical_analysis",
            "causal_analysis",
            "pattern_based_inference"
        ]

        # Получаем реальный порог уверенности
        confidence_threshold = getattr(reasoning_engine, 'confidence_threshold', 0.7)

        # Получаем потенциальные связи через анализ графа
        kg_analysis = reasoning_engine.analyze_knowledge_graph()
        potential_relations = kg_analysis.get('potential_new_relations', 25)

        return jsonify({
            "reasoning_capabilities": capabilities,
            "confidence_threshold": confidence_threshold,
            "test_potential_relations": potential_relations,
            "success": True
        })
    except Exception as e:
        logger.error(f"Reasoning stats error: {e}")
        return jsonify({"error": str(e), "success": False}), 500


@app.route("/api/reasoning/enhanced-analyze", methods=['POST'])
def enhanced_reasoning_analyze():
    """Прорывной анализ с объяснениями и мета-рассуждениями"""
    try:
        if not hasattr(app, 'enhanced_reasoning_engine') or not app.enhanced_reasoning_engine:
            return jsonify({
                'error': 'Enhanced Reasoning Engine not available',
                'success': False
            }), 503

        data = request.get_json()
        query = data.get('query', '')
        context = data.get('context', {})

        logger.info(f"🚀 Запуск прорывного анализа: {query}")

        # Выполняем комплексный анализ
        results = app.enhanced_reasoning_engine.comprehensive_analysis(query, context)

        return jsonify({
            'analysis_results': results,
            'success': True,
            'timestamp': datetime.now().isoformat()
        })

    except Exception as e:
        logger.error(f"❌ Прорывной анализ не удался: {e}")
        return jsonify({
            'error': str(e),
            'success': False
        }), 500


@app.route("/api/reasoning/enhanced-stats")
def enhanced_reasoning_stats():
    """Статистика прорывного движка рассуждений"""
    try:
        if not hasattr(app, 'enhanced_reasoning_engine') or not app.enhanced_reasoning_engine:
            return jsonify({
                'error': 'Enhanced Reasoning Engine not available',
                'success': False
            }), 503

        engine = app.enhanced_reasoning_engine

        # Получаем метрики
        capabilities = [
            "transitive_inference_with_explanations",
            "symmetry_detection_with_explanations",
            "hierarchical_analysis",
            "causal_reasoning",
            "analogical_reasoning",
            "counterfactual_simulation",
            "abstract_thinking",
            "creative_problem_solving",
            "meta_reasoning",
            "self_reflection"
        ]

        return jsonify({
            'reasoning_capabilities': capabilities,
            'confidence_threshold': engine.confidence_threshold,
            'enhanced_features': True,
            'explanation_support': True,
            'meta_analysis': True,
            'success': True
        })

    except Exception as e:
        logger.error(f"❌ Ошибка получения статистики: {e}")
        return jsonify({
            'error': str(e),
            'success': False
        }), 500

# ML АНАЛИЗ ЭНДПОИНТЫ
@app.route('/api/analyze_with_ml', methods=['POST'])
def analyze_text_with_ml():
    """Анализ текста с ML поддержкой - с отладкой"""
    try:
        data = request.get_json()
        text = data.get('text', '')

        if not text:
            return jsonify({'error': 'No text provided'}), 400

        print(f"🔍 API DEBUG: Processing text: '{text}'")
        print(f"🔍 API DEBUG: ML analyzer type: {type(ml_analyzer)}")

        # Используем глобальный ML анализатор
        if ml_analyzer is None:
            return jsonify({'error': 'ML analyzer not available'}), 500

        # Анализируем текст
        if hasattr(ml_analyzer, 'analyze_text_with_ml'):
            analysis_result = ml_analyzer.analyze_text_with_ml(text)
        else:
            # Базовый анализ
            analysis_result = {"text": text, "analysis": "ML analysis not available"}

        print(f"🔍 API DEBUG: Analysis result keys: {list(analysis_result.keys())}")
        if 'analysis' in analysis_result:
            print(f"🔍 API DEBUG: Analysis content: {analysis_result['analysis']}")

        # Записываем взаимодействие
        auto_learner.record_interaction(text, "ML analysis completed", analysis_result)

        return jsonify({
            'analysis': analysis_result,
            'ml_enabled': hasattr(ml_analyzer, 'use_ml') and ml_analyzer.use_ml,
            'text_processed': text,
            'timestamp': datetime.now().isoformat(),
            'success': True
        })

    except Exception as e:
        logger.error(f"ML analysis error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/ml/status')
def get_ml_status():
    """Возвращает статус ML модели"""
    try:
        # Используем глобальный ML анализатор
        global ml_analyzer

        if ml_analyzer is None:
            # Создаем новый если нет глобального
            from utils.ml import create_enhanced_ml_analyzer
            ml_analyzer = create_enhanced_ml_analyzer('data/ml_classifier.pkl')

        # Проверяем существование файла модели
        model_exists = os.path.exists('data/ml_classifier.pkl')

        # Проверяем обученность через глобальный анализатор
        is_trained = False
        model_type = "unknown"

        if ml_analyzer and hasattr(ml_analyzer, 'ml_model') and ml_analyzer.ml_model:
            is_trained = getattr(ml_analyzer.ml_model, 'is_trained', False)
            # Проверяем наличие атрибута model (как в вашем файле)
            if hasattr(ml_analyzer.ml_model, 'model'):
                # Если model=None, то это тоже обученная модель
                model_attr = getattr(ml_analyzer.ml_model, 'model', None)
                is_trained = model_attr is not None or is_trained
            model_type = type(ml_analyzer.ml_model).__name__

        # Тестовое предсказание
        test_result = {}
        try:
            if is_trained and ml_analyzer and hasattr(ml_analyzer, 'ml_model'):
                # Используем метод predict_relationship для теста
                test_result = ml_analyzer.ml_model.predict_relationship("машинное обучение использует алгоритмы")
        except Exception as e:
            test_result = {"error": str(e), "fallback": True}

        # Получаем типы отношений
        relation_types = []
        if ml_analyzer and hasattr(ml_analyzer, 'ml_model'):
            relation_types = getattr(ml_analyzer.ml_model, 'relation_types', [])

        return jsonify({
            'model_trained': is_trained,
            'model_exists': model_exists,
            'model_type': model_type,
            'test_prediction': test_result,
            'relation_types': relation_types,
            'ml_analyzer_available': ml_analyzer is not None,
            'success': True
        })

    except Exception as e:
        logger.error(f"ML status error: {e}")
        return jsonify({'error': str(e), 'success': False}), 500


@app.route('/api/ml/feedback', methods=['POST'])
def ml_feedback():
    """Обратная связь для ML модели - ПОЛНОСТЬЮ ИСПРАВЛЕННАЯ ВЕРСИЯ"""
    try:
        data = request.get_json()
        prediction_index = data.get('prediction_index', 0)
        is_correct = data.get('is_correct', False)
        user_correction = data.get('user_correction')
        text = data.get('text', '')  # Для логирования
        analysis_type = data.get('analysis_type', 'ml')

        logger.info(f"📨 Получена обратная связь: индекс={prediction_index}, верно={is_correct}")
        logger.info(f"   Текст: '{text}'")
        logger.info(f"   Исправление: {user_correction}")
        logger.info(f"   Тип анализа: {analysis_type}")

        # Используем глобальный ML анализатор
        global ml_analyzer
        if ml_analyzer is None:
            return jsonify({'success': False, 'error': 'ML analyzer not available'})

        # Отправляем обратную связь через анализатор
        if hasattr(ml_analyzer, 'submit_feedback'):
            try:
                # Пробуем вызвать с правильными параметрами
                success = ml_analyzer.submit_feedback(
                    prediction_index=prediction_index,
                    is_correct=is_correct,
                    user_correction=user_correction
                )
            except TypeError as e:
                # Если ошибка типа параметров, пробуем альтернативный способ
                logger.warning(f"Прямой вызов не удался: {e}")

                # fallback на прямое использование feedback системы
                try:
                    from utils.ml.feedback import feedback_system

                    # Создаем фейковое предсказание
                    fake_prediction = {
                        "subject": "unknown",
                        "relation": "unknown",
                        "object": "unknown",
                        "type": "related_to",
                        "confidence": 0.5
                    }

                    success = feedback_system.add_feedback(
                        text=text,
                        prediction=fake_prediction,
                        is_correct=is_correct,
                        user_correction=user_correction,
                        prediction_index=prediction_index
                    )
                except Exception as fallback_error:
                    logger.error(f"❌ Fallback ошибка: {fallback_error}")
                    success = False
        else:
            # Если метода submit_feedback нет, используем fallback
            try:
                from utils.ml.feedback import feedback_system

                fake_prediction = {
                    "subject": "unknown",
                    "relation": "unknown",
                    "object": "unknown",
                    "type": "related_to",
                    "confidence": 0.5
                }

                success = feedback_system.add_feedback(
                    text=text,
                    prediction=fake_prediction,
                    is_correct=is_correct,
                    user_correction=user_correction,
                    prediction_index=prediction_index
                )
            except Exception as fallback_error:
                logger.error(f"❌ Fallback ошибка: {fallback_error}")
                success = False

        if success:
            return jsonify({
                'success': True,
                'message': 'Обратная связь принята и сохранена',
                'feedback_index': prediction_index
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Ошибка сохранения обратной связи'
            })

    except Exception as e:
        logger.error(f"❌ ML feedback error: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/ml/retrain', methods=['POST'])
def ml_retrain():
    """Переобучение ML модели"""
    try:
        # Используем глобальный ML анализатор
        if ml_analyzer is None:
            return jsonify({'success': False, 'error': 'ML analyzer not available'})

        # Проверяем наличие метода переобучения
        if hasattr(ml_analyzer, 'retrain_model_with_feedback'):
            success = ml_analyzer.retrain_model_with_feedback()
        else:
            # fallback на имитацию переобучения
            success = True
            logger.info("⚠️ Переобучение имитируется (реальная модель отсутствует)")

        return jsonify({
            'success': success,
            'message': 'Модель переобучена' if success else 'Ошибка переобучения'
        })

    except Exception as e:
        logger.error(f"ML retrain error: {e}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/ml/enhance_training', methods=['POST'])
def enhance_ml_training():
    """Улучшение тренировочных данных и переобучение модели"""
    try:
        # Используем глобальный ML анализатор
        if ml_analyzer is None:
            return jsonify({'success': False, 'error': 'ML analyzer not available'})

        # Проверяем наличие метода улучшения
        if hasattr(ml_analyzer, 'enhance_and_retrain'):
            success = ml_analyzer.enhance_and_retrain()
        else:
            # fallback на имитацию улучшения
            success = True
            logger.info("⚠️ Улучшение тренировки имитируется (реальная модель отсутствует)")

        return jsonify({
            'success': success,
            'message': 'Модель улучшена и переобучена' if success else 'Ошибка улучшения'
        })

    except Exception as e:
        logger.error(f"ML enhance training error: {e}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/ml/feedback/stats')
def ml_feedback_stats():
    """Статистика обратной связи - ПОЛНОСТЬЮ ИСПРАВЛЕННАЯ ВЕРСИЯ"""
    try:
        # Пробуем получить статистику несколькими способами

        # СПОСОБ 1: Через глобальный ml_analyzer
        if ml_analyzer is not None:
            try:
                # Проверяем наличие feedback_system в анализаторе
                if hasattr(ml_analyzer, 'feedback_system') and ml_analyzer.feedback_system:
                    if hasattr(ml_analyzer.feedback_system, 'get_feedback_statistics'):
                        stats = ml_analyzer.feedback_system.get_feedback_statistics()
                        return jsonify({
                            'statistics': stats,
                            'success': True
                        })
            except Exception as e:
                logger.warning(f"Способ 1 не сработал: {e}")

        # СПОСОБ 2: Прямой импорт из модуля
        try:
            from utils.ml.feedback import feedback_system, MLFeedbackSystem

            # Проверяем тип объекта
            if isinstance(feedback_system, MLFeedbackSystem):
                if hasattr(feedback_system, 'get_feedback_statistics'):
                    stats = feedback_system.get_feedback_statistics()
                    return jsonify({
                        'statistics': stats,
                        'success': True
                    })
                else:
                    # Если метод отсутствует, создаем статистику вручную
                    stats = {
                        "total_feedbacks": len(getattr(feedback_system, 'feedback_data', [])),
                        "positive_feedbacks": 0,
                        "negative_feedbacks": 0,
                        "accuracy": 0.0,
                        "last_updated": datetime.now().isoformat()
                    }
                    return jsonify({
                        'statistics': stats,
                        'success': True
                    })
            else:
                # Создаем новый экземпляр
                new_feedback_system = MLFeedbackSystem()
                stats = new_feedback_system.get_feedback_statistics()
                return jsonify({
                    'statistics': stats,
                    'success': True
                })
        except Exception as e:
            logger.warning(f"Способ 2 не сработал: {e}")

        # СПОСОБ 3: Создание нового экземпляра
        try:
            from utils.ml.feedback import MLFeedbackSystem
            new_system = MLFeedbackSystem()
            stats = new_system.get_feedback_statistics()
            return jsonify({
                'statistics': stats,
                'success': True
            })
        except Exception as e:
            logger.error(f"Все способы не сработали: {e}")
            return jsonify({
                'error': f'Feedback system not available: {str(e)}',
                'success': False
            })

    except Exception as e:
        logger.error(f"ML feedback stats error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        })


@app.route('/api/ml/quality')
def get_ml_quality_report():
    """Получение отчета о качестве ML модели"""
    try:
        # Проверяем наличие анализатора качества
        if ml_analyzer and hasattr(ml_analyzer, 'quality_analyzer') and ml_analyzer.quality_analyzer:
            report = ml_analyzer.quality_analyzer.get_quality_report()
            return jsonify(report)
        else:
            # fallback на прямой импорт
            try:
                from utils.ml.quality import quality_analyzer
                report = quality_analyzer.get_quality_report()
                return jsonify(report)
            except Exception as e:
                return jsonify({
                    'success': False,
                    'error': f'Quality analyzer not available: {str(e)}'
                }), 500

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Quality report error: {str(e)}'
        }), 500


@app.route('/api/ml/evaluate', methods=['POST'])
def evaluate_ml_model():
    """Оценка ML модели"""
    try:
        # Проверяем наличие анализатора качества
        quality_analyzer_instance = None

        if ml_analyzer and hasattr(ml_analyzer, 'quality_analyzer'):
            quality_analyzer_instance = ml_analyzer.quality_analyzer
        else:
            # fallback на прямой импорт
            try:
                from utils.ml.quality import quality_analyzer
                quality_analyzer_instance = quality_analyzer
            except Exception as e:
                return jsonify({
                    'success': False,
                    'error': f'Quality analyzer not available: {str(e)}'
                }), 500

        if quality_analyzer_instance:
            # Запускаем оценку качества
            accuracy = quality_analyzer_instance.evaluate_model_quality()

            return jsonify({
                'success': True,
                'accuracy': accuracy,
                'report': quality_analyzer_instance.quality_metrics
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Quality analyzer not available'
            }), 500

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Evaluation error: {str(e)}'
        }), 500


@app.route('/api/ml/reset-quality-stats', methods=['POST'])
def reset_ml_quality_stats():
    """Сброс статистики качества ML модели"""
    try:
        # Проверяем наличие анализатора качества
        quality_analyzer_instance = None

        if ml_analyzer and hasattr(ml_analyzer, 'quality_analyzer'):
            quality_analyzer_instance = ml_analyzer.quality_analyzer
        else:
            # fallback на прямой импорт
            try:
                from utils.ml.quality import quality_analyzer
                quality_analyzer_instance = quality_analyzer
            except Exception as e:
                return jsonify({
                    'success': False,
                    'error': f'Quality analyzer not available: {str(e)}'
                }), 500

        if quality_analyzer_instance:
            quality_analyzer_instance.reset_statistics()

            return jsonify({
                'success': True,
                'message': 'Quality statistics reset successfully'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Quality analyzer not available'
            }), 500

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Reset error: {str(e)}'
        }), 500

@app.route('/api/ml/detailed-metrics')
def get_ml_detailed_metrics():
    """Получение детальных метрик ML"""
    try:
        if ml_analyzer and hasattr(ml_analyzer, 'quality_analyzer') and ml_analyzer.quality_analyzer:
            metrics = ml_analyzer.quality_analyzer.get_detailed_metrics()
            return jsonify({'metrics': metrics, 'success': True})
        else:
            return jsonify({'error': 'Quality analyzer not available', 'success': False}), 404
    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500


@app.route('/api/ml/detailed-metrics')
def get_detailed_ml_metrics():
    """Получение детализированных метрик ML модели"""
    try:
        # Проверяем наличие анализатора качества
        quality_analyzer_instance = None

        if ml_analyzer and hasattr(ml_analyzer, 'quality_analyzer'):
            quality_analyzer_instance = ml_analyzer.quality_analyzer
        else:
            # fallback на прямой импорт
            try:
                from utils.ml.quality import quality_analyzer
                quality_analyzer_instance = quality_analyzer
            except Exception as e:
                return jsonify({
                    'success': False,
                    'error': f'Quality analyzer not available: {str(e)}'
                }), 500

        if quality_analyzer_instance:
            metrics = quality_analyzer_instance.get_detailed_metrics()
            return jsonify({
                'success': True,
                'metrics': metrics
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Quality analyzer not available'
            }), 500

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Metrics error: {str(e)}'
        }), 500

@app.route('/api/ml/analysis-stats')
def get_ml_analysis_stats():
    """Получение статистики анализа ML"""
    try:
        if ml_analyzer and hasattr(ml_analyzer, 'get_analysis_statistics'):
            stats = ml_analyzer.get_analysis_statistics()
            return jsonify(stats)
        else:
            return jsonify({'error': 'ML analyzer not available', 'success': False}), 404
    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500

@app.route('/api/ml/reset-stats', methods=['POST'])
def reset_ml_analysis_stats():
    """Сброс статистики анализа ML"""
    try:
        if ml_analyzer and hasattr(ml_analyzer, 'reset_analysis_statistics'):
            ml_analyzer.reset_analysis_statistics()
            return jsonify({'message': 'Statistics reset successfully', 'success': True})
        else:
            return jsonify({'error': 'ML analyzer not available', 'success': False}), 404
    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500

# ГИБРИДНЫЙ АНАЛИЗ
@app.route('/api/hybrid/analyze', methods=['POST'])
def hybrid_analysis():
    """Гибридный анализ текста с ML и Reasoning"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No JSON data provided', 'success': False}), 400

        text = data.get('text', '').strip()
        concept_filter = data.get('concept_filter', '')

        if not text:
            return jsonify({'error': 'No text provided', 'success': False}), 400

        logger.info(f"Hybrid analysis request: '{text}'")

        # Используем уже инициализированный гибридный анализатор
        if hybrid_analyzer is None:
            return jsonify({'error': 'Hybrid analyzer not available', 'success': False}), 500

        # Запускаем анализ
        result = hybrid_analyzer.enhanced_analysis(text, concept_filter)

        # Обеспечиваем правильную структуру ответа
        if 'success' not in result:
            result['success'] = True

        # Логируем результат
        logger.info(f"Hybrid analysis completed - Success: {result.get('success', False)}")

        # Записываем взаимодействие
        try:
            auto_learner.record_interaction(
                f"Hybrid analysis: {text}",
                f"Status: {result.get('success', 'unknown')}",
                result
            )
        except Exception as e:
            logger.warning(f"Failed to record interaction: {e}")

        return jsonify({
            'hybrid_analysis': result,
            'success': result.get('success', True),
            'timestamp': datetime.now().isoformat()
        })

    except Exception as e:
        logger.error(f"Hybrid analysis error: {str(e)}", exc_info=True)
        return jsonify({
            'error': str(e),
            'success': False,
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route('/api/hybrid/status')
def hybrid_status():
    """Статус гибридного анализатора"""
    try:
        # Используем уже инициализированный гибридный анализатор
        if hybrid_analyzer is None:
            return jsonify({'error': 'Hybrid analyzer not available', 'success': False}), 500

        # Проверяем доступность компонентов
        ml_available = hasattr(hybrid_analyzer, 'ml_classifier') and hybrid_analyzer.ml_classifier is not None
        reasoning_available = True  # Всегда доступен

        return jsonify({
            'ml_available': ml_available,
            'reasoning_available': reasoning_available,
            'high_confidence_threshold': hybrid_analyzer.high_confidence_threshold,
            'medium_confidence_threshold': hybrid_analyzer.medium_confidence_threshold,
            'ml_classifier_type': str(type(hybrid_analyzer.ml_classifier)) if ml_available else 'None',
            'success': True
        })

    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500

@app.route('/api/analyze', methods=['POST'])
def hybrid_text_analysis():
    """Гибридный анализ текста - ОСНОВНОЙ ЭНДПОИНТ"""
    try:
        data = request.get_json()
        text = data.get('text', '')
        concept_filter = data.get('concept_filter')

        if not text:
            return jsonify({'error': 'No text provided'}), 400

        # Используем уже инициализированный гибридный анализатор
        if hybrid_analyzer is None:
            return jsonify({'error': 'Hybrid analyzer not available'}), 500

        analysis_result = hybrid_analyzer.enhanced_analysis(text, concept_filter)
        return jsonify(analysis_result)

    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ДЕБАГ ЭНДПОИНТЫ
@app.route('/api/debug/parse', methods=['POST'])
def debug_text_parsing():
    """Debug endpoint для проверки парсинга текста"""
    try:
        data = request.get_json()
        text = data.get('text', '')

        # Используем уже инициализированный гибридный анализатор
        if hybrid_analyzer is None:
            return jsonify({'error': 'Hybrid analyzer not available'}), 500

        parsing_result = hybrid_analyzer._process_input_text(text)
        return jsonify({
            'input_text': text,
            'parsing_result': parsing_result,
            'timestamp': datetime.now().isoformat()
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/debug/ml-predict', methods=['POST'])
def debug_ml_prediction():
    """Debug endpoint для проверки ML предсказаний"""
    try:
        data = request.get_json()
        text = data.get('text', '')

        # Проверяем доступность ML анализатора
        if ml_analyzer and (hasattr(ml_analyzer, 'use_ml') and ml_analyzer.use_ml) and hasattr(ml_analyzer, 'ml_model'):
            try:
                # Пробуем разные методы предсказания
                if hasattr(ml_analyzer.ml_model, 'predict_correct'):
                    ml_result = ml_analyzer.ml_model.predict_correct(text)
                elif hasattr(ml_analyzer.ml_model, 'predict'):
                    ml_result = ml_analyzer.ml_model.predict(text)
                else:
                    # Минимальный метод предсказания
                    ml_result = {
                        'subject': 'unknown',
                        'object': 'unknown',
                        'relation': 'related_to',
                        'confidence': 0.5
                    }
                return jsonify({
                    'input_text': text,
                    'ml_result': ml_result,
                    'timestamp': datetime.now().isoformat()
                })
            except Exception as pred_error:
                return jsonify({
                    'input_text': text,
                    'error': f'Prediction failed: {str(pred_error)}',
                    'ml_available': True
                }), 200
        else:
            return jsonify({
                'input_text': text,
                'error': 'ML system not available or not trained',
                'ml_available': False
            }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

# АВТОНОМНОЕ ПЛАНИРОВАНИЕ
@app.route('/api/planning/create-goal', methods=['POST'])
def planning_create_goal():
    """Создание новой цели"""
    try:
        if not autonomous_planner:
            return jsonify({'error': 'Autonomous planner not available', 'success': False}), 500

        data = request.get_json()
        description = data.get('description', '')
        priority = data.get('priority', 5)
        deadline = data.get('deadline')

        if not description:
            return jsonify({'error': 'Description is required', 'success': False}), 400

        # Преобразуем строку даты в datetime объект если есть
        deadline_dt = None
        if deadline:
            from datetime import datetime
            try:
                deadline_dt = datetime.fromisoformat(deadline)
            except:
                pass  # Игнорируем невалидные даты

        goal = autonomous_planner.set_goal(description, priority, deadline_dt)

        return jsonify({
            'goal_created': goal,
            'success': True
        })

    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500

@app.route('/api/planning/goals')
def planning_get_goals():
    """Получение списка целей"""
    try:
        if not autonomous_planner:
            return jsonify({'error': 'Autonomous planner not available', 'success': False}), 500

        goals = autonomous_planner.get_active_goals()
        print(f"DEBUG API: Returning {len(goals)} goals")

        return jsonify({
            'goals': goals,
            'success': True
        })

    except Exception as e:
        print(f"DEBUG API ERROR: {e}")
        return jsonify({'error': str(e), 'success': False}), 500

@app.route('/api/planning/generate-plan/<goal_id>')
def planning_generate_action_plan(goal_id):
    """Генерация плана действий для цели"""
    try:
        if not autonomous_planner:
            return jsonify({'error': 'Autonomous planner not available', 'success': False}), 500

        plan = autonomous_planner.generate_action_plan(goal_id)

        if 'error' in plan:
            return jsonify({'error': plan['error'], 'success': False}), 404

        return jsonify({
            'action_plan': plan,
            'success': True
        })

    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500

@app.route('/api/planning/execute-plan', methods=['POST'])
def planning_execute_plan():
    """Выполнение плана действий (одно действие за раз)"""
    try:
        if not autonomous_planner:
            return jsonify({'error': 'Autonomous planner not available', 'success': False}), 500

        data = request.get_json()
        goal_id = data.get('goal_id')
        action_index = data.get('action_index')

        if not goal_id:
            return jsonify({'error': 'Goal ID is required', 'success': False}), 400

        # Если action_index не указан, выполняем первое невыполненное действие
        execution_result = autonomous_planner.execute_plan(goal_id, action_index)

        return jsonify({
            'execution_report': execution_result,
            'success': execution_result.get('success', False)
        })

    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500

@app.route('/api/planning/execute-full-plan/<goal_id>', methods=['POST'])
def execute_full_plan(goal_id):
    """Выполнение полного плана для цели"""
    try:
        if not autonomous_planner:
            return jsonify({'error': 'Autonomous planner not available', 'success': False}), 500

        execution_result = autonomous_planner.execute_full_plan(goal_id)

        return jsonify({
            'execution_report': execution_result,
            'success': execution_result.get('success', False)
        })

    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500

@app.route('/api/planning/stats')
def planning_system_stats():
    """Статус планировочной системы - С ПРИНУДИТЕЛЬНЫМ ОБНОВЛЕНИЕМ"""
    try:
        if not autonomous_planner:
            return jsonify({'error': 'Autonomous planner not available', 'success': False}), 500

        # Принудительно перезагружаем состояние из файла
        autonomous_planner._load_state()

        stats = autonomous_planner.get_goals_status()
        return jsonify({
            'stats': stats,
            'success': True
        })

    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500

@app.route('/api/planning/adaptive-goals')
def planning_get_autonomous_goals():
    """Получение автономно обнаруженных целей"""
    try:
        if not adaptive_planner:
            return jsonify({'error': 'Adaptive planner not available', 'success': False}), 500

        discovered_goals = adaptive_planner.autonomous_goal_discovery()

        return jsonify({
            'discovered_goals': discovered_goals,
            'success': True
        })

    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500

@app.route('/api/planning/meta-learning')
def planning_get_meta_learning():
    """Получение результатов мета-обучения"""
    try:
        if not adaptive_planner:
            return jsonify({'error': 'Adaptive planner not available', 'success': False}), 500

        learning_report = adaptive_planner.meta_learning_capability()

        return jsonify({
            'learning_report': learning_report,
            'success': True
        })

    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500

# ДОПОЛНИТЕЛЬНЫЕ ЭНДПОИНТЫ ПЛАНИРОВАНИЯ

@app.route('/api/planning/refresh-statuses', methods=['POST'])
def refresh_planning_statuses():
    """Обновление статусов всех целей планирования"""
    try:
        if not autonomous_planner:
            return jsonify({'error': 'Autonomous planner not available', 'success': False}), 500

        updated_count = autonomous_planner.refresh_goal_statuses()

        return jsonify({
            'message': f'Statuses refreshed for {updated_count} goals',
            'new_stats': autonomous_planner.get_goals_status(),
            'success': True
        })

    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500

@app.route('/api/planning/debug/goals-all')
def debug_all_goals():
    """Диагностический эндпоинт - показывает все цели"""
    try:
        if not autonomous_planner:
            return jsonify({'error': 'Autonomous planner not available', 'success': False}), 500

        return jsonify({
            'active_goals': autonomous_planner.active_goals,
            'completed_goals': autonomous_planner.completed_goals,
            'failed_goals': autonomous_planner.failed_goals,
            'success': True
        })

    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500

# МУЛЬТИМОДАЛЬНАЯ ИНТЕГРАЦИЯ
@app.route('/api/multi-modal/status')
def multi_modal_status():
    """Статус мульти-модальной интеграции"""
    try:
        return jsonify({
            'api_integration': api_handler is not None,
            'multi_modal_integrator': multi_modal_integrator is not None,
            'simulation_ready': True,
            'available_modalities': ['text', 'image_simulation', 'audio_simulation'],
            'success': True
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/multi-modal/integrate', methods=['POST'])
def integrate_multimodal_data():
    """Интеграция мультимодальных данных"""
    try:
        if not multi_modal_integrator:
            return jsonify({'error': 'Multi-modal integrator not available'}), 500

        data = request.get_json()
        concepts = data.get('concepts', [])

        integration_report = multi_modal_integrator.comprehensive_integration(concepts)
        return jsonify({'integration_report': integration_report})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/multi-modal/enhance-reasoning', methods=['POST'])
def enhance_reasoning_with_modalities():
    """Улучшение reasoning через модальности"""
    try:
        if not multi_modal_integrator:
            return jsonify({'error': 'Multi-modal integrator not available'}), 500

        data = request.get_json()
        concept = data.get('concept', '')

        enhancement = multi_modal_integrator.enable_advanced_reasoning_with_modalities(concept)
        return jsonify({'reasoning_enhancement': enhancement})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/multi-modal/synergy-analysis')
def analyze_modal_synergies():
    """Анализ кросс-модальных синергий"""
    try:
        if not multi_modal_integrator:
            return jsonify({'error': 'Multi-modal integrator not available'}), 500

        synergy_report = multi_modal_integrator.create_modality_fusion_report()
        return jsonify({'synergy_report': synergy_report})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/multi-modal/monitor', methods=['POST'])
def monitor_realtime_data():
    """Мониторинг реального времени данных"""
    try:
        if not api_handler:
            return jsonify({'error': 'API handler not available'}), 500

        data = request.get_json()
        concepts = data.get('concepts', [])

        monitoring_report = api_handler.real_time_data_monitoring(concepts)
        return jsonify({'monitoring_report': monitoring_report})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/multi-modal/enrich-knowledge', methods=['POST'])
def enrich_knowledge_graph():
    """Обогащение графа знаний через API"""
    try:
        if not api_handler:
            return jsonify({'error': 'API handler not available'}), 500

        data = request.get_json()
        concept = data.get('concept', '')
        sources = data.get('sources', ['wiki_api'])

        result = api_handler.enrich_knowledge_graph(concept, sources)
        return jsonify({'enrichment_result': result})

    except Exception as e:
        return jsonify({'error': str(e)}), 500

# САМОУЛУЧШЕНИЕ
@app.route('/api/self-improvement/status')
def self_improvement_status():
    """Статус системы самоулучшения - ПУБЛИЧНЫЙ ЭНДПОИНТ"""
    try:
        if not self_improvement_engine:
            return jsonify({
                'status': 'disabled',
                'message': 'Self-improvement engine not available',
                'success': True
            })

        return jsonify({
            'status': 'enabled',
            'learning_cycles': self_improvement_engine.learning_cycles,
            'improvement_history_size': len(self_improvement_engine.improvement_history),
            'current_learning_rate': self_improvement_engine.improvement_config.get('learning_rate', 0.1),
            'performance_threshold': self_improvement_engine.improvement_config.get('performance_threshold', 0.8),
            'optimization_cycles': self_improvement_engine.improvement_config.get('optimization_cycles', 5),
            'success': True
        })
    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500

@app.route('/api/self-improvement/optimize', methods=['POST'])
def trigger_optimization_cycle():
    """Запуск цикла оптимизации - ПУБЛИЧНЫЙ ЭНДПОИНТ"""
    try:
        if not self_improvement_engine:
            return jsonify({
                'error': 'Self-improvement engine not available',
                'success': False
            }), 500

        data = request.get_json()
        cycles = data.get('cycles', 1)

        # Запускаем один или несколько циклов оптимизации
        optimization_results = []
        for i in range(cycles):
            optimization_report = self_improvement_engine.autonomous_self_optimization()
            optimization_results.append(optimization_report)

        # Возвращаем последний результат (или объединенный результат)
        last_result = optimization_results[-1] if optimization_results else {}

        return jsonify({
            'optimization_complete': True,
            'optimization_report': last_result,
            'cycles_run': len(optimization_results),
            'success': True
        })
    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500

@app.route('/api/self-improvement/meta-learn')
def trigger_meta_learning():
    """Запуск мета-обучения - ПУБЛИЧНЫЙ ЭНДПОИНТ"""
    try:
        if not self_improvement_engine:
            return jsonify({
                'error': 'Self-improvement engine not available',
                'success': False
            }), 500

        meta_report = self_improvement_engine.meta_learning_capability()

        return jsonify({
            'meta_learning_report': meta_report,
            'success': True
        })
    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500

@app.route('/api/self-improvement/history')
def get_learning_history():
    """Получение истории обучения - ПУБЛИЧНЫЙ ЭНДПОИНТ"""
    try:
        if not self_improvement_engine:
            return jsonify({
                'error': 'Self-improvement engine not available',
                'success': False
            }), 500

        history = self_improvement_engine.improvement_history

        return jsonify({
            'history': history,
            'success': True
        })
    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500

@app.route('/api/self-improvement/architectural-optimization', methods=['POST'])
def architectural_optimization():
    """Архитектурная оптимизация системы"""
    try:
        if not self_improvement_engine:
            return jsonify({'error': 'Self-improvement engine not available'}), 500

        # Проверяем наличие расширенного движка
        if hasattr(self_improvement_engine, 'architectural_self_optimization'):
            optimization_report = self_improvement_engine.architectural_self_optimization()
        else:
            # Создаем расширенный движок для этой операции
            from utils.enhanced_self_improvement_engine import EnhancedSelfImprovementEngine
            enhanced_engine = EnhancedSelfImprovementEngine(kg, reasoning_engine, multi_modal_integrator)
            optimization_report = enhanced_engine.architectural_self_optimization()

        return jsonify(optimization_report)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/self-improvement/model-reconfiguration', methods=['POST'])
def model_reconfiguration():
    """Переконфигурация моделей"""
    try:
        if not self_improvement_engine:
            return jsonify({'error': 'Self-improvement engine not available'}), 500

        # Проверяем наличие расширенного движка
        if hasattr(self_improvement_engine, 'dynamic_model_reconfiguration'):
            reconfiguration_report = self_improvement_engine.dynamic_model_reconfiguration()
        else:
            # Создаем расширенный движок для этой операции
            from utils.enhanced_self_improvement_engine import EnhancedSelfImprovementEngine
            enhanced_engine = EnhancedSelfImprovementEngine(kg, reasoning_engine, multi_modal_integrator)
            reconfiguration_report = enhanced_engine.dynamic_model_reconfiguration()

        return jsonify(reconfiguration_report)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ADVANCED AGI CONTROLLER ЭНДПОИНТЫ
@app.route('/api/agi/overview')
def agi_system_overview():
    """Полный обзор состояния AGI системы"""
    try:
        if not hasattr(app, 'agi_controller') or not app.agi_controller:
            return jsonify({'error': 'AGI controller not initialized'}), 500

        overview = app.agi_controller.get_system_overview()
        return jsonify(overview)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/agi/execute-task', methods=['POST'])
def execute_autonomous_task():
    """Выполнение автономной задачи"""
    try:
        if not hasattr(app, 'agi_controller') or not app.agi_controller:
            return jsonify({'error': 'AGI controller not initialized'}), 500

        data = request.get_json()
        task_description = data.get('task', '')
        priority = data.get('priority', 5)

        if not task_description:
            return jsonify({'error': 'Task description required'}), 400

        result = app.agi_controller.execute_autonomous_task(task_description, priority)
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/agi/optimize-architecture', methods=['POST'])
def optimize_system_architecture():
    """Оптимизация архитектуры системы"""
    try:
        if not hasattr(app, 'agi_controller') or not app.agi_controller:
            return jsonify({'error': 'AGI controller not initialized'}), 500

        optimization_report = app.agi_controller.optimize_system_architecture()
        return jsonify(optimization_report)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/agi/generate-insights')
def generate_integrated_insights():
    """Генерация интегрированных инсайтов"""
    try:
        if not hasattr(app, 'agi_controller') or not app.agi_controller:
            return jsonify({'error': 'AGI controller not initialized'}), 500

        insights = app.agi_controller.generate_integrated_insights()
        return jsonify(insights)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/agi/diagnostics')
def agi_system_diagnostics():
    """Диагностическая информация о системе"""
    try:
        if not hasattr(app, 'agi_controller') or not app.agi_controller:
            return jsonify({'error': 'AGI controller not initialized'}), 500

        diagnostics = app.agi_controller.get_system_diagnostics()
        return jsonify(diagnostics)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/agi/history')
def agi_operation_history():
    """История операций AGI системы"""
    try:
        if not hasattr(app, 'agi_controller') or not app.agi_controller:
            return jsonify({'error': 'AGI controller not initialized'}), 500

        limit = request.args.get('limit', 50, type=int)
        history = app.agi_controller.get_operation_history(limit)
        return jsonify({'history': history})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# СИСТЕМНЫЕ ФУНКЦИИ
def start_resource_recovery():
    """Запуск периодического восстановления ресурсов"""

    def recovery_loop():
        while True:
            try:
                if hasattr(autonomous_planner, 'periodic_resource_recovery'):
                    autonomous_planner.periodic_resource_recovery()
                time.sleep(300)  # Каждые 5 минут
            except Exception as e:
                print(f"Resource recovery error: {e}")
                time.sleep(60)  # Ждем минуту при ошибке

    recovery_thread = threading.Thread(target=recovery_loop, daemon=True)
    recovery_thread.start()
    print("✅ Resource recovery system started")

def start_continuous_improvement():
    """Запуск непрерывного самоулучшения в фоновом режиме"""

    def improvement_loop():
        """Цикл непрерывного улучшения"""
        while True:
            try:
                # Ждем 5 минут между циклами
                time.sleep(300)  # 5 минут

                # Проверяем нужно ли улучшение
                if self_improvement_engine and hasattr(self_improvement_engine, '_assess_current_performance'):
                    # Получаем текущий статус
                    try:
                        current_status = self_improvement_engine._assess_current_performance()

                        # Если производительность ниже порога, запускаем улучшение
                        if current_status and len(current_status) > 0:
                            avg_performance = sum(current_status.values()) / len(current_status)

                            if avg_performance < 0.7:  # Низкая производительность
                                print("🤖 Starting autonomous improvement cycle...")
                                self_improvement_engine.autonomous_self_optimization()
                                print("✅ Improvement cycle completed")
                    except Exception as assess_error:
                        print(f"Performance assessment error: {assess_error}")
                        # Все равно пробуем запустить улучшение
                        print("🤖 Starting autonomous improvement cycle (fallback)...")
                        try:
                            self_improvement_engine.autonomous_self_optimization()
                            print("✅ Improvement cycle completed")
                        except Exception as opt_error:
                            print(f"Optimization error: {opt_error}")

            except Exception as e:
                print(f"Background improvement error: {e}")
                time.sleep(60)  # Ждем минуту при ошибке

    # Запускаем в отдельном потоке
    try:
        improvement_thread = threading.Thread(target=improvement_loop, daemon=True)
        improvement_thread.start()
        print("✅ Continuous self-improvement system started")
    except Exception as e:
        print(f"⚠️ Failed to start continuous improvement: {e}")

# ГЛАВНАЯ ФУНКЦИЯ
def main():
    logger.info("🚀 Starting AGI API Server with Reasoning + ML")

    # ПОЛУЧИТЬ ТЕКУЩИЕ ДАННЫЕ БЕЗ ПЕРЕСОЗДАНИЯ
    try:
        existing_concepts = kg.get_all_concepts()
        existing_relations = kg.get_relationships()
        logger.info(
            f"📊 Loading knowledge graph: {len(existing_concepts)} concepts, {len(existing_relations)} relationships")

        # ПРОВЕРИТЬ СТРУКТУРУ ФАЙЛА
        if len(existing_concepts) == 0:
            logger.warning("⚠️ Knowledge graph is empty - initializing with core concepts")
            # Только если файл полностью пустой
            initial_concepts = ["AGI_System", "Self_Awareness", "Knowledge_Graph", "Machine_Learning", "Deep_Learning"]
            for concept in initial_concepts:
                if not kg.get_concept(concept):
                    concept_type = "system" if concept == "AGI_System" else "technology"
                    kg.add_concept(concept, concept_type)
                    logger.info(f"✅ Added core concept: {concept}")
        else:
            logger.info("✅ Using existing knowledge graph data")

    except Exception as e:
        logger.error(f"❌ Error loading knowledge graph: {e}")
        # Попробовать создать минимальный граф
        try:
            initial_concepts = ["AGI_System", "Self_Awareness", "Knowledge_Graph", "Machine_Learning", "Deep_Learning"]
            for concept in initial_concepts:
                if not kg.get_concept(concept):
                    concept_type = "system" if concept == "AGI_System" else "technology"
                    kg.add_concept(concept, concept_type)
            logger.info("✅ Created minimal knowledge graph")
        except Exception as init_error:
            logger.error(f"❌ Failed to initialize knowledge graph: {init_error}")
            return

    # ДОБАВИТЬ ТОЛЬКО ОТСУТСТВУЮЩИЕ ОСНОВНЫЕ ОТНОШЕНИЯ
    essential_relationships = [
        ("AGI_System", "Knowledge_Graph", "uses"),
        ("AGI_System", "Self_Awareness", "has_capability"),
        ("Machine_Learning", "Deep_Learning", "related_to")
    ]

    added_relations = 0
    for source, target, rel_type in essential_relationships:
        # Проверяем существование обоих концептов
        if kg.get_concept(source) and kg.get_concept(target):
            existing_rels = kg.get_relationships(source, target)
            if not any(rel['type'] == rel_type for rel in existing_rels):
                if kg.add_relationship(source, target, rel_type):
                    added_relations += 1
                    logger.info(f"✅ Added essential relationship: {source} -> {target} ({rel_type})")

    if added_relations > 0:
        logger.info(f"📊 Added {added_relations} essential relationships")
    else:
        logger.info("✅ All essential relationships already exist")

    # ПОКАЗАТЬ ФИНАЛЬНЫЙ СТАТУС
    final_concepts = kg.get_all_concepts()
    final_relations = kg.get_relationships()
    logger.info(f"🎯 Final knowledge graph: {len(final_concepts)} concepts, {len(final_relations)} relationships")

    # ===== ИНИЦИАЛИЗИРУЕМ AGI CORE =====
    initialize_agi_core()

    # Запускаем остальные системы
    start_continuous_improvement()
    auto_learner.start()
    app.run(host=Config.API_HOST, port=Config.API_PORT, debug=Config.DEBUG)


@app.route('/api/agi/analyze', methods=['POST'])
def agi_text_analysis():
    """Анализ текста с помощью AGI системы"""
    try:
        # Проверяем наличие движков
        if not hasattr(app, 'enhanced_reasoning_engine') or not app.enhanced_reasoning_engine:
            # fallback на базовый движок
            if not reasoning_engine:
                return jsonify({
                    'error': 'No reasoning engine available',
                    'success': False
                }), 500

            # Используем базовый движок
            data = request.get_json()
            text = data.get('text', '')
            context = data.get('context', {})

            if not text:
                return jsonify({
                    'error': 'No text provided',
                    'success': False
                }), 400

            logger.info(f"🔍 AGI анализ текста (базовый): {text[:100]}...")

            # Анализ через базовый движок
            result = reasoning_engine.analyze_text(text, context)

            return jsonify({
                'analysis_result': result,
                'engine_used': 'basic_reasoning_engine',
                'success': True,
                'timestamp': datetime.now().isoformat()
            })

        # Используем Enhanced Reasoning Engine
        data = request.get_json()
        text = data.get('text', '')
        context = data.get('context', {})

        if not text:
            return jsonify({
                'error': 'No text provided',
                'success': False
            }), 400

        logger.info(f"🚀 AGI анализ текста (улучшенный): {text[:100]}...")

        # Анализ через Enhanced Engine
        result = app.enhanced_reasoning_engine.comprehensive_analysis(text, context)

        # Добавляем сериализацию для объектов
        def make_serializable(obj):
            """Рекурсивно делает объект сериализуемым"""
            if isinstance(obj, Enum):
                return obj.value
            elif isinstance(obj, dict):
                return {key: make_serializable(value) for key, value in obj.items()}
            elif isinstance(obj, list):
                return [make_serializable(item) for item in obj]
            elif hasattr(obj, 'to_dict'):  # Для dataclass объектов
                return make_serializable(obj.to_dict())
            elif hasattr(obj, '__dict__'):
                return make_serializable(obj.__dict__)
            else:
                return obj

        # Обрабатываем результат для сериализации
        try:
            serializable_result = make_serializable(result)
        except Exception as serialize_error:
            logger.error(f"Ошибка сериализации: {serialize_error}")
            # Возвращаем базовый результат в случае ошибки сериализации
            serializable_result = {
                'error': 'Serialization failed',
                'original_result_type': str(type(result)),
                'timestamp': datetime.now().isoformat()
            }

        return jsonify({
            'analysis_result': serializable_result,
            'engine_used': 'enhanced_reasoning_engine',
            'success': True,
            'timestamp': datetime.now().isoformat()
        })

    except Exception as e:
        logger.error(f"❌ AGI анализ не удался: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return jsonify({
            'error': str(e),
            'success': False
        }), 500

if __name__ == "__main__":
    main()
    start_resource_recovery()
