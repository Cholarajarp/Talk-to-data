/**
 * Talk to Data - Main Application JavaScript
 * Handles UI interactions and API calls
 */

// API Configuration
// Use relative path for API calls to support any port/host
const API_BASE_URL = '';

// Global State
let currentSQL = '';
let currentQuestion = '';
let currentResults = null;
let chartInstance = null;

// DOM Elements
const questionInput = document.getElementById('questionInput');
const generateBtn = document.getElementById('generateBtn');
const executeBtn = document.getElementById('executeBtn');
const copyBtn = document.getElementById('copyBtn');
const generateInsightsBtn = document.getElementById('generateInsightsBtn');
const schemaToggle = document.getElementById('schemaToggle');
const closeSchema = document.getElementById('closeSchema');

const sqlSection = document.getElementById('sqlSection');
const sqlDisplay = document.getElementById('sqlDisplay');
const sqlExplanation = document.getElementById('sqlExplanation');
const resultsSection = document.getElementById('resultsSection');
const insightsSection = document.getElementById('insightsSection');
const schemaPanel = document.getElementById('schemaPanel');

const loadingOverlay = document.getElementById('loadingOverlay');
const loadingMessage = document.getElementById('loadingMessage');

// Event Listeners
document.addEventListener('DOMContentLoaded', () => {
    // Load schema
    loadSchema();

    // Generate SQL button
    generateBtn.addEventListener('click', generateSQL);

    // Execute SQL button
    executeBtn.addEventListener('click', executeSQL);

    // Copy SQL button
    copyBtn.addEventListener('click', copySQLToClipboard);

    // Generate insights button
    generateInsightsBtn.addEventListener('click', generateInsights);

    // Schema toggle
    schemaToggle.addEventListener('click', toggleSchema);
    closeSchema.addEventListener('click', toggleSchema);

    // Example chips
    document.querySelectorAll('.chip').forEach(chip => {
        chip.addEventListener('click', () => {
            questionInput.value = chip.dataset.question;
            generateSQL();
        });
    });

    // Enter key in textarea (Ctrl+Enter to generate)
    questionInput.addEventListener('keydown', (e) => {
        if (e.ctrlKey && e.key === 'Enter') {
            generateSQL();
        }
    });
});

/**
 * Load database schema
 */
async function loadSchema() {
    try {
        const response = await fetch(`${API_BASE_URL}/api/schema`);
        const data = await response.json();

        if (data.success) {
            displaySchema(data.tables);
        } else {
            showToast('Failed to load schema', 'error');
        }
    } catch (error) {
        console.error('Schema load error:', error);
        showToast('Failed to load schema', 'error');
    }
}

/**
 * Display schema in panel
 */
function displaySchema(tables) {
    const schemaContent = document.getElementById('schemaContent');

    let html = '';
    for (const [tableName, tableInfo] of Object.entries(tables)) {
        html += `
            <div class="schema-table">
                <h4>📋 ${tableName}</h4>
                ${tableInfo.columns.map(col => `
                    <div class="schema-column">
                        ${col.primary_key ? '🔑 ' : ''}${col.name}: ${col.type}
                    </div>
                `).join('')}
            </div>
        `;
    }

    schemaContent.innerHTML = html;
}

/**
 * Toggle schema panel
 */
function toggleSchema() {
    schemaPanel.classList.toggle('hidden');
}

/**
 * Generate SQL from natural language
 */
async function generateSQL() {
    const question = questionInput.value.trim();

    if (!question) {
        showToast('Please enter a question', 'warning');
        return;
    }

    currentQuestion = question;

    showLoading('Generating SQL query...');

    try {
        const response = await fetch(`${API_BASE_URL}/api/query`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question })
        });

        const data = await response.json();
        hideLoading();

        if (data.success) {
            currentSQL = data.sql;
            displaySQL(data.sql, data.explanation);
            showToast('SQL generated successfully!', 'success');
        } else {
            showToast(data.error || 'Failed to generate SQL', 'error');
        }
    } catch (error) {
        hideLoading();
        console.error('SQL generation error:', error);
        showToast('Failed to generate SQL', 'error');
    }
}

/**
 * Display generated SQL
 */
function displaySQL(sql, explanation) {
    sqlDisplay.textContent = sql;
    sqlExplanation.textContent = explanation;
    sqlSection.classList.remove('hidden');

    // Hide previous results
    resultsSection.classList.add('hidden');
    insightsSection.classList.add('hidden');
}

/**
 * Execute SQL query
 */
async function executeSQL() {
    if (!currentSQL) {
        showToast('No SQL query to execute', 'warning');
        return;
    }

    showLoading('Executing query...');

    try {
        const response = await fetch(`${API_BASE_URL}/api/execute`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                sql: currentSQL,
                question: currentQuestion
            })
        });

        const data = await response.json();
        hideLoading();

        if (data.success) {
            currentResults = data;
            displayResults(data);
            showToast(`Query executed! ${data.row_count} rows returned`, 'success');
        } else {
            showToast(data.error || 'Query execution failed', 'error');
        }
    } catch (error) {
        hideLoading();
        console.error('Query execution error:', error);
        showToast('Query execution failed', 'error');
    }
}

/**
 * Display query results
 */
function displayResults(data) {
    // Update metadata
    document.getElementById('rowCount').textContent = `${data.row_count} rows`;
    document.getElementById('execTime').textContent = `${data.execution_time}s`;

    // Display chart if available
    if (data.chart_type !== 'table' && data.chart_config) {
        displayChart(data.chart_config);
    } else {
        document.getElementById('chartContainer').classList.add('hidden');
    }

    // Display table
    displayTable(data.columns, data.data);

    // Show results section
    resultsSection.classList.remove('hidden');
    insightsSection.classList.remove('hidden');
}

/**
 * Display chart visualization
 */
function displayChart(config) {
    const chartContainer = document.getElementById('chartContainer');
    const canvas = document.getElementById('resultChart');

    // Destroy previous chart
    if (chartInstance) {
        chartInstance.destroy();
    }

    // Show container
    chartContainer.classList.remove('hidden');

    // Create new chart
    const ctx = canvas.getContext('2d');
    chartInstance = new Chart(ctx, {
        type: config.type,
        data: {
            labels: config.labels,
            datasets: config.datasets
        },
        options: config.options || {
            responsive: true,
            maintainAspectRatio: true
        }
    });
}

/**
 * Display data table
 */
function displayTable(columns, data) {
    const tableHead = document.getElementById('tableHead');
    const tableBody = document.getElementById('tableBody');

    // Create header
    tableHead.innerHTML = '<tr>' +
        columns.map(col => `<th>${col}</th>`).join('') +
        '</tr>';

    // Create rows
    tableBody.innerHTML = data.map(row =>
        '<tr>' +
        columns.map(col => `<td>${formatValue(row[col])}</td>`).join('') +
        '</tr>'
    ).join('');
}

/**
 * Format cell value
 */
function formatValue(value) {
    if (value === null || value === undefined) {
        return '<span style="color: #94a3b8;">null</span>';
    }
    if (typeof value === 'number') {
        return value.toLocaleString();
    }
    return value;
}

/**
 * Generate insights
 */
async function generateInsights() {
    if (!currentSQL || !currentResults) {
        showToast('No query results to analyze', 'warning');
        return;
    }

    showLoading('Generating insights...');

    try {
        const response = await fetch(`${API_BASE_URL}/api/insights`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                sql: currentSQL,
                question: currentQuestion
            })
        });

        const data = await response.json();
        hideLoading();

        if (data.success) {
            displayInsights(data);
            showToast('Insights generated!', 'success');
        } else {
            showToast(data.error || 'Failed to generate insights', 'error');
        }
    } catch (error) {
        hideLoading();
        console.error('Insight generation error:', error);
        showToast('Failed to generate insights', 'error');
    }
}

/**
 * Display insights
 */
function displayInsights(data) {
    const insightsContent = document.getElementById('insightsContent');

    let html = '';

    // Summary
    if (data.summary) {
        html += `
            <div class="insight-summary">
                <strong>📊 Executive Summary:</strong>
                <p style="margin-top: 0.5rem;">${data.summary}</p>
            </div>
        `;
    }

    // Key insights
    if (data.insights && data.insights.length > 0) {
        html += '<ul class="insight-list">';
        data.insights.forEach(insight => {
            html += `<li class="insight-item">💡 ${insight}</li>`;
        });
        html += '</ul>';
    }

    if (!html) {
        html = '<p>No insights available.</p>';
    }

    insightsContent.innerHTML = html;
}

/**
 * Copy SQL to clipboard
 */
function copySQLToClipboard() {
    if (!currentSQL) return;

    navigator.clipboard.writeText(currentSQL).then(() => {
        showToast('SQL copied to clipboard!', 'success');
    }).catch(() => {
        showToast('Failed to copy SQL', 'error');
    });
}

/**
 * Show loading overlay
 */
function showLoading(message = 'Processing...') {
    loadingMessage.textContent = message;
    loadingOverlay.classList.remove('hidden');
}

/**
 * Hide loading overlay
 */
function hideLoading() {
    loadingOverlay.classList.add('hidden');
}

/**
 * Show toast notification
 */
function showToast(message, type = 'info') {
    const toastContainer = document.getElementById('toastContainer');

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;

    toastContainer.appendChild(toast);

    // Auto remove after 3 seconds
    setTimeout(() => {
        toast.style.opacity = '0';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

