class KnowledgeGraphVisualizer {
    constructor() {
        console.log("🔧 KnowledgeGraphVisualizer constructor started");

        // Проверяем, что элементы DOM существуют
        if (!document.getElementById('knowledge-graph')) {
            console.error('❌ Element #knowledge-graph not found!');
            return;
        }
        this.svg = d3.select("#knowledge-graph");
        this.width = 800;
        this.height = 600;
        this.concepts = [];
        this.relationships = [];

        // ВАЖНО: Используем ваш реальный API ключ
        this.apiKey = "agi_C_mF9MEluIabYnGlH9bl9cgL7_iXfYD7u4Rfsx30GfE";

        this.relationshipColors = {
            'uses': '#6366f1',
            'includes': '#10b981',
            'part_of': '#f59e0b',
            'capability_of': '#8b5cf6',
            'has_capability': '#ef4444',
            'related_to': '#06b6d4',
            'inferred_': '#ff6b6b',
            'transitive_': '#00b894'
        };

        this.init();
        this.loadGraphData();
        this.setupEventListeners();

        // Инициализируем reasoning controls после загрузки DOM
        setTimeout(() => {
            this.initReasoningControls();
        }, 100);
        console.log("🔧 KnowledgeGraphVisualizer constructor completed");
    }

    init() {
        // Set up SVG dimensions
        this.svg.attr("width", "100%")
                .attr("height", "100%")
                .attr("viewBox", `0 0 ${this.width} ${this.height}`);

        // Create zoom behavior
        this.zoom = d3.zoom()
            .scaleExtent([0.1, 4])
            .on("zoom", (event) => {
                this.g.attr("transform", event.transform);
            });

        this.svg.call(this.zoom);

        // Create main group for graph elements
        this.g = this.svg.append("g");

        // Create simulation for force-directed graph
        this.simulation = d3.forceSimulation()
            .force("link", d3.forceLink().id(d => d.id).distance(150))
            .force("charge", d3.forceManyBody().strength(-400))
            .force("center", d3.forceCenter(this.width / 2, this.height / 2))
            .force("collision", d3.forceCollide().radius(40));
    }

    initReasoningControls() {
        // Создаем новую панель управления reasoning
        console.log("🧠 Initializing Reasoning Controls...");
        const reasoningDiv = document.createElement('div');
        reasoningDiv.className = 'reasoning-controls';
        reasoningDiv.innerHTML = `
            <h3>🧠 AI Reasoning</h3>
            <button class="reasoning-btn" id="reasoning-activate">🔍 Activate Reasoning</button>
            <button class="reasoning-btn" id="reasoning-show">💡 Show Inferred</button>
            <button class="reasoning-btn" id="reasoning-reset">🔄 Reset</button>
            <div class="reasoning-stats">
                <h4>📊 Stats</h4>
                <div id="reasoning-stats">Ready</div>
            </div>
        `;

        document.body.appendChild(reasoningDiv);

        // Назначаем обработчики с привязкой к контексту
        document.getElementById('reasoning-activate').onclick = () => this.activateReasoning();
        document.getElementById('reasoning-show').onclick = () => this.showInferredRelations();
        document.getElementById('reasoning-reset').onclick = () => this.resetReasoningHighlights();

        console.log("✅ Reasoning Controls Initialized");
    }

    async loadGraphData() {
        try {
            const response = await fetch('/api/graph/data');
            const graphData = await response.json();

            this.concepts = graphData.nodes;
            this.relationships = graphData.links;
            this.updateConceptList();
            this.renderGraph(graphData);

        } catch (error) {
            console.error('Error loading graph data:', error);
        }
    }

    renderGraph(graphData) {
        // Clear existing graph
        this.g.selectAll("*").remove();

        // Create links (edges) with relationship types
        const link = this.g.append("g")
            .selectAll("line")
            .data(graphData.links)
            .enter().append("line")
            .attr("class", "link")
            .attr("stroke", d => this.relationshipColors[d.type] || '#6b7280')
            .attr("stroke-width", d => 2 + (d.weight || 1) * 2)
            .attr("stroke-dasharray", d => this.getLinkStyle(d.type));

        // Add relationship type labels
        const linkLabels = this.g.append("g")
            .selectAll("text")
            .data(graphData.links)
            .enter().append("text")
            .attr("class", "link-label")
            .attr("font-size", "10px")
            .attr("fill", "#d1d5db")
            .text(d => d.type)
            .attr("text-anchor", "middle");

        // Create nodes
        const node = this.g.append("g")
            .selectAll("g")
            .data(graphData.nodes)
            .enter().append("g")
            .attr("class", "node")
            .call(d3.drag()
                .on("start", (event, d) => this.dragStarted(event, d))
                .on("drag", (event, d) => this.dragged(event, d))
                .on("end", (event, d) => this.dragEnded(event, d)));

        // Add circles for nodes
        node.append("circle")
            .attr("r", 12)
            .attr("fill", d => this.getNodeColor(d.type))
            .attr("stroke", "#ffffff")
            .attr("stroke-width", 2);

        // Add labels for nodes
        node.append("text")
            .attr("class", "node-text")
            .attr("dy", -20)
            .attr("text-anchor", "middle")
            .text(d => d.id)
            .attr("fill", "#ffffff")
            .attr("font-weight", "600");

        // Add node type labels
        node.append("text")
            .attr("class", "node-type")
            .attr("dy", 25)
            .attr("text-anchor", "middle")
            .text(d => d.type)
            .attr("fill", "#d1d5db")
            .attr("font-size", "10px");

        // Update simulation
        this.simulation.nodes(graphData.nodes);
        this.simulation.force("link").links(graphData.links);
        this.simulation.alpha(1).restart();

        // Update positions on tick
        this.simulation.on("tick", () => {
            link.attr("x1", d => d.source.x)
                .attr("y1", d => d.source.y)
                .attr("x2", d => d.target.x)
                .attr("y2", d => d.target.y);

            linkLabels.attr("x", d => (d.source.x + d.target.x) / 2)
                     .attr("y", d => (d.source.y + d.target.y) / 2);

            node.attr("transform", d => `translate(${d.x},${d.y})`);
        });

        // Add interaction events
        this.setupNodeInteractions(node);
        this.setupLinkInteractions(link, linkLabels);
        this.setupReasoningInteractions(node);
    }

    getLinkStyle(relationshipType) {
        const styles = {
            'includes': "5,5",
            'part_of': "10,5",
            'capability_of': "15,5,5,5",
            'inferred_': "5,5",
            'transitive_': "10,5",
            'default': "none"
        };

        for (const [key, style] of Object.entries(styles)) {
            if (relationshipType.includes(key)) {
                return style;
            }
        }
        return styles.default;
    }

    getNodeColor(type) {
        const colors = {
            'technology': '#6366f1',
            'concept': '#10b981',
            'method': '#f59e0b',
            'principle': '#8b5cf6',
            'system': '#ef4444',
            'capability': '#06b6d4'
        };
        return colors[type] || '#6b7280';
    }

    setupNodeInteractions(node) {
        // Click event to show concept details
        node.on("click", (event, d) => {
            this.showConceptDetails(d);
        });

        // Hover effects
        node.on("mouseover", (event, d) => {
            this.highlightRelatedNodes(d.id);
        });

        node.on("mouseout", (event, d) => {
            this.resetNodeHighlights();
        });
    }

    setupLinkInteractions(link, linkLabels) {
        // Hover effects for links
        link.on("mouseover", (event, d) => {
            this.highlightRelationship(d);
        });

        link.on("mouseout", (event, d) => {
            this.resetLinkHighlights();
        });

        linkLabels.on("mouseover", (event, d) => {
            this.highlightRelationship(d);
        });

        linkLabels.on("mouseout", (event, d) => {
            this.resetLinkHighlights();
        });
    }

    setupReasoningInteractions(node) {
        // Двойной клик по узлу активирует локальный reasoning
        node.on("dblclick", (event, d) => {
            this.runLocalReasoning(d.id);
        });
    }

    highlightRelatedNodes(conceptId) {
        // Highlight connected nodes and links
        this.g.selectAll(".node")
            .classed("node-highlight", d => d.id === conceptId)
            .classed("node-related", d => this.isRelatedTo(d.id, conceptId));

        this.g.selectAll(".link")
            .classed("link-highlight", d => d.source.id === conceptId || d.target.id === conceptId);
    }

    isRelatedTo(nodeId, targetId) {
        return this.relationships.some(rel =>
            (rel.source === nodeId && rel.target === targetId) ||
            (rel.source === targetId && rel.target === nodeId)
        );
    }

    highlightRelationship(relationship) {
        this.g.selectAll(".link")
            .classed("link-highlight", d => d === relationship);

        this.g.selectAll(".node")
            .classed("node-highlight", d => d.id === relationship.source.id || d.id === relationship.target.id);
    }

    resetNodeHighlights() {
        this.g.selectAll(".node")
            .classed("node-highlight", false)
            .classed("node-related", false);

        this.g.selectAll(".link")
            .classed("link-highlight", false);
    }

    resetLinkHighlights() {
        this.g.selectAll(".link")
            .classed("link-highlight", false);

        this.g.selectAll(".node")
            .classed("node-highlight", false);
    }

    dragStarted(event, d) {
        if (!event.active) this.simulation.alphaTarget(0.3).restart();
        d.fx = d.x;
        d.fy = d.y;
    }

    dragged(event, d) {
        d.fx = event.x;
        d.fy = event.y;
    }

    dragEnded(event, d) {
        if (!event.active) this.simulation.alphaTarget(0);
        d.fx = null;
        d.fy = null;
    }

    updateConceptList() {
        const conceptsList = document.getElementById('concepts-list');
        const conceptCount = document.getElementById('concept-count');

        conceptCount.textContent = this.concepts.length;
        conceptsList.innerHTML = '';

        this.concepts.forEach(concept => {
            const conceptElement = document.createElement('div');
            conceptElement.className = 'concept-item';

            // Count relationships for this concept
            const relationshipCount = this.relationships.filter(rel =>
                rel.source === concept.id || rel.target === concept.id
            ).length;

            conceptElement.innerHTML = `
                <h4>${concept.id}</h4>
                <span class="concept-type">${concept.type}</span>
                <div class="relationship-count">Связей: ${relationshipCount}</div>
                ${concept.description ? `<p class="concept-desc">${concept.description}</p>` : ''}
            `;

            conceptElement.addEventListener('click', () => {
                this.focusOnConcept(concept.id);
            });

            conceptsList.appendChild(conceptElement);
        });
    }

    focusOnConcept(conceptId) {
        // Find node and center view on it
        const node = this.simulation.nodes().find(n => n.id === conceptId);
        if (node) {
            this.svg.transition()
                .duration(750)
                .call(this.zoom.transform, d3.zoomIdentity
                    .translate(this.width / 2 - node.x, this.height / 2 - node.y)
                    .scale(2));

            this.highlightRelatedNodes(conceptId);
        }
    }

    async showConceptDetails(concept) {
    try {
        // 🚨 ИСПРАВЛЕНИЕ: Делаем API запрос за актуальными данными
        const response = await fetch(`/api/concept/${concept.id}`);

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        const result = await response.json();

        if (!result.success) {
            this.showNotification(`Ошибка загрузки данных: ${result.error}`, 'error');
            return;
        }

        const conceptData = result.concept;
        const relationships = result.relations; // ↑↑↑ АКТУАЛЬНЫЕ ДАННЫЕ!

        // Create or update details panel
        let detailsPanel = document.getElementById('concept-details');
        if (!detailsPanel) {
            detailsPanel = document.createElement('div');
            detailsPanel.id = 'concept-details';
            detailsPanel.className = 'concept-details-panel';
            document.body.appendChild(detailsPanel);
        }

        detailsPanel.innerHTML = `
            <div class="details-content">
                <h3>${conceptData.name}</h3>
                <p><strong>Тип:</strong> ${conceptData.type}</p>
                ${conceptData.description ? `<p><strong>Описание:</strong> ${conceptData.description}</p>` : ''}
                <h4>Связи (${relationships.length}):</h4>
                <ul>
                    ${relationships.map(rel => `
                        <li>
                            ${rel.source === conceptData.name ? '→ ' + rel.target : rel.source + ' →'}
                            <span class="rel-type">${rel.type}</span>
                        </li>
                    `).join('')}
                </ul>
                <button onclick="this.parentElement.parentElement.remove()">Закрыть</button>
            </div>
        `;

    } catch (error) {
        console.error("❌ Ошибка загрузки деталей концепта:", error);
        this.showNotification(`Ошибка: ${error.message}`, 'error');
    }
}

    // REASONING METHODS
    async activateReasoning() {
        console.log("🎯 Activating Reasoning...");

        try {
            const response = await fetch('/api/reasoning/analyze', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-API-Key': this.apiKey
                }
            });

            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }

            const result = await response.json();
            console.log("📊 Reasoning Result:", result);

            if (result.success) {
                // Обновляем граф
                await this.loadGraphData();

                // Показываем уведомление
                this.showNotification(
                    `AI Reasoning found ${result.application_stats.total_considered} relations, added ${result.application_stats.added}`,
                    'success'
                );

                // Обновляем статистику
                this.updateReasoningStats(result);

            } else {
                this.showNotification(`Reasoning failed: ${result.error}`, 'error');
            }

        } catch (error) {
            console.error("❌ Reasoning Error:", error);
            this.showNotification(`Error: ${error.message}`, 'error');
        }
    }

    highlightNewlyInferredRelations(analysisResults) {
        // Сбрасываем предыдущие подсветки
        this.resetReasoningHighlights();

        // Собираем все выведенные отношения
        const allInferred = [];
        Object.values(analysisResults).forEach(relations => {
            if (Array.isArray(relations)) {
                allInferred.push(...relations);
            }
        });

        // Подсвечиваем их на графе
        this.g.selectAll(".link")
            .filter(d => allInferred.some(inf =>
                inf.source === d.source.id && inf.target === d.target.id
            ))
            .classed("inferred-relation", true)
            .classed("reasoning-highlight", true);
    }

    showInferredRelations() {
        console.log("💡 Showing Inferred Relations...");

        // Сбрасываем предыдущие подсветки
        this.resetReasoningHighlights();

        // Подсвечиваем inferred и transitive связи
        this.g.selectAll(".link")
            .filter(d => d.type.includes('inferred_') || d.type.includes('transitive_'))
            .classed("inferred-relation", true)
            .classed("reasoning-highlight", true)
            .style("stroke", "#00b894")
            .style("stroke-width", "4px");

        // Подсвечиваем узлы
        this.g.selectAll(".node")
            .filter(d => {
                return this.relationships.some(rel =>
                    (rel.source === d.id || rel.target === d.id) &&
                    (rel.type.includes('inferred_') || rel.type.includes('transitive_'))
                );
            })
            .classed("reasoning-node", true);

        this.showNotification("Inferred relations highlighted in green", 'info');
    }

    resetReasoningHighlights() {
        this.g.selectAll(".link")
            .classed("inferred-relation", false)
            .classed("reasoning-highlight", false)
            .style("stroke", d => this.relationshipColors[d.type] || '#6b7280')
            .style("stroke-width", "2px");

        this.g.selectAll(".node")
            .classed("reasoning-node", false);

        this.showNotification("Reasoning highlights reset", 'info');
    }

    updateReasoningStats(result) {
        const statsEl = document.getElementById('reasoning-stats');
        if (statsEl && result) {
            statsEl.innerHTML = `
                Total: ${result.application_stats.total_considered}<br>
                Added: ${result.application_stats.added}<br>
                High Confidence: ${result.application_stats.high_confidence}
            `;
        }
    }

    showNotification(message, type = 'info') {
        // Создаем уведомление
        const notification = document.createElement('div');
        notification.className = `notification ${type}`;
        notification.textContent = message;
        notification.style.cssText = `
            position: fixed; top: 20px; right: 20px;
            padding: 15px; border-radius: 5px; color: white;
            z-index: 10000; font-weight: bold;
            background: ${type === 'success' ? '#10b981' :
                        type === 'error' ? '#ef4444' :
                        type === 'warning' ? '#f59e0b' : '#6366f1'};
        `;

        document.body.appendChild(notification);

        // Автоудаление через 3 секунды
        setTimeout(() => {
            notification.remove();
        }, 3000);
    }

    setupEventListeners() {
        // Add Concept Button
        document.getElementById('add-concept-btn').addEventListener('click', () => {
            this.showAddConceptModal();
        });

        // Add Relationship Button
        document.getElementById('add-relationship-btn').addEventListener('click', () => {
            this.showAddRelationshipModal();
        });

        // Reset View Button
        document.getElementById('reset-view-btn').addEventListener('click', () => {
            this.resetView();
        });

        // Modal handlers
        document.getElementById('cancel-btn').addEventListener('click', () => {
            this.hideModal();
        });

        document.getElementById('cancel-rel-btn').addEventListener('click', () => {
            this.hideRelationshipModal();
        });

        document.getElementById('concept-form').addEventListener('submit', (e) => {
            e.preventDefault();
            this.addNewConcept();
        });

        document.getElementById('relationship-form').addEventListener('submit', (e) => {
            e.preventDefault();
            this.addNewRelationship();
        });

        // Close modals on background click
        document.getElementById('modal').addEventListener('click', (e) => {
            if (e.target.id === 'modal') {
                this.hideModal();
            }
        });

        document.getElementById('relationship-modal').addEventListener('click', (e) => {
            if (e.target.id === 'relationship-modal') {
                this.hideRelationshipModal();
            }
        });
    }

    showAddConceptModal() {
        document.getElementById('modal').classList.remove('hidden');
    }

    hideModal() {
        document.getElementById('modal').classList.add('hidden');
        document.getElementById('concept-form').reset();
    }

    showAddRelationshipModal() {
        // Populate concept select options
        const sourceSelect = document.getElementById('relationship-source');
        const targetSelect = document.getElementById('relationship-target');

        sourceSelect.innerHTML = '';
        targetSelect.innerHTML = '';

        this.concepts.forEach(concept => {
            const option = document.createElement('option');
            option.value = concept.id;
            option.textContent = concept.id;
            sourceSelect.appendChild(option.cloneNode(true));
            targetSelect.appendChild(option);
        });

        document.getElementById('relationship-modal').classList.remove('hidden');
    }

    hideRelationshipModal() {
        document.getElementById('relationship-modal').classList.add('hidden');
        document.getElementById('relationship-form').reset();
    }

    async addNewConcept() {
        const name = document.getElementById('concept-name').value;
        const type = document.getElementById('concept-type').value;

        if (!name) return;

        try {
            const response = await fetch('/api/concepts', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name, type })
            });

            const result = await response.json();

            if (result.success) {
                this.hideModal();
                this.loadGraphData();
            } else {
                alert('Ошибка: ' + (result.error || 'Не удалось добавить концепт'));
            }

        } catch (error) {
            console.error('Error adding concept:', error);
            alert('Ошибка при добавлении концепта');
        }
    }

    async addNewRelationship() {
        const source = document.getElementById('relationship-source').value;
        const target = document.getElementById('relationship-target').value;
        const type = document.getElementById('relationship-type').value;

        if (!source || !target || source === target) {
            alert('Выберите разные концепты для связи');
            return;
        }

        try {
            const response = await fetch('/api/relationships', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ source, target, type })
            });

            const result = await response.json();

            if (result.success) {
                this.hideRelationshipModal();
                this.loadGraphData();
            } else {
                alert('Ошибка: ' + (result.error || 'Не удалось добавить связь'));
            }

        } catch (error) {
            console.error('Error adding relationship:', error);
            alert('Ошибка при добавлении связи');
        }
    }

    resetView() {
        this.svg.transition()
            .duration(750)
            .call(this.zoom.transform, d3.zoomIdentity);
        this.resetNodeHighlights();
        this.resetReasoningHighlights();
    }
}

// Глобальная переменная
let graphVisualizer;

// Инициализация при загрузке страницы
document.addEventListener('DOMContentLoaded', function() {
    console.log("🚀 Initializing Knowledge Graph Visualizer...");
    graphVisualizer = new KnowledgeGraphVisualizer();
});
