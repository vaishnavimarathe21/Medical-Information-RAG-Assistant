/**
 * MedAssist AI — Frontend Application Logic
 * Handles chat, sources browsing, and data ingestion
 */

const API_BASE = '';

// ===== STATE =====
let chatHistory = [];
let isLoading = false;
let currentSourcesPage = 1;

// ===== INITIALIZATION =====
document.addEventListener('DOMContentLoaded', () => {
    initDisclaimer();
    initTextarea();
    initNavigation();
    checkSystemHealth();
});

// ===== DISCLAIMER =====
function initDisclaimer() {
    const closeBtn = document.getElementById('disclaimerClose');
    const banner = document.getElementById('disclaimerBanner');
    if (closeBtn) {
        closeBtn.addEventListener('click', () => {
            banner.classList.add('hidden');
            // Recalculate app height
            document.querySelector('.app-container').style.height = '100vh';
        });
    }
}

// ===== TEXTAREA AUTO-RESIZE =====
function initTextarea() {
    const textarea = document.getElementById('questionInput');
    if (!textarea) return;

    textarea.addEventListener('input', () => {
        textarea.style.height = 'auto';
        textarea.style.height = Math.min(textarea.scrollHeight, 120) + 'px';
    });

    textarea.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            submitQuestion();
        }
    });
}

// ===== NAVIGATION =====
function initNavigation() {
    document.querySelectorAll('.nav-item').forEach(btn => {
        btn.addEventListener('click', () => {
            const tab = btn.dataset.tab;
            switchTab(tab);
        });
    });
}

function switchTab(tabName) {
    // Update nav items
    document.querySelectorAll('.nav-item').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.tab === tabName);
    });

    // Update tab content
    document.querySelectorAll('.tab-content').forEach(tab => {
        tab.classList.remove('active');
    });

    const targetTab = document.getElementById(tabName + 'Tab');
    if (targetTab) {
        targetTab.classList.add('active');
    }

    // Load data for sources tab
    if (tabName === 'sources') {
        loadSources(1);
    }
}

// ===== HEALTH CHECK =====
async function checkSystemHealth() {
    const statusDot = document.querySelector('.status-dot');
    const statusText = document.querySelector('.status-text');

    try {
        const response = await fetch(`${API_BASE}/api/health`);
        const data = await response.json();

        if (data.ollama_available) {
            statusDot.className = 'status-dot online';
            statusText.textContent = `${data.ollama_model || 'LLM'} • ${data.articles_count} articles`;
        } else {
            statusDot.className = 'status-dot offline';
            statusText.textContent = 'Ollama offline';
        }
    } catch (e) {
        statusDot.className = 'status-dot offline';
        statusText.textContent = 'API unavailable';
    }
}

// ===== CHAT =====
function askExample(btn) {
    const question = btn.textContent;
    document.getElementById('questionInput').value = question;
    submitQuestion();
}

async function submitQuestion() {
    const input = document.getElementById('questionInput');
    const question = input.value.trim();

    if (!question || isLoading) return;

    isLoading = true;
    const sendBtn = document.getElementById('sendButton');
    sendBtn.disabled = true;

    // Hide welcome screen
    const welcome = document.getElementById('welcomeScreen');
    if (welcome) welcome.style.display = 'none';

    // Add user message
    addMessage('user', question);
    input.value = '';
    input.style.height = 'auto';

    // Show loading
    const loadingId = addLoadingMessage();

    try {
        const response = await fetch(`${API_BASE}/api/query`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question })
        });

        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            throw new Error(errorData.detail || `HTTP ${response.status}`);
        }

        const data = await response.json();

        // Remove loading
        removeLoadingMessage(loadingId);

        // Add assistant response
        addAssistantMessage(data);

        // Update chat history
        chatHistory.push({ role: 'user', content: question });
        chatHistory.push({ role: 'assistant', content: data.answer, sources: data.sources });

    } catch (error) {
        removeLoadingMessage(loadingId);
        addMessage('assistant', `⚠️ Error: ${error.message}. Please make sure the backend server and Ollama are running.`);
    } finally {
        isLoading = false;
        sendBtn.disabled = false;
        input.focus();
    }
}

function addMessage(role, content) {
    const messages = document.getElementById('chatMessages');
    const avatar = role === 'user' ? '👤' : '🏥';

    const msgEl = document.createElement('div');
    msgEl.className = `message ${role}`;
    msgEl.innerHTML = `
        <div class="message-avatar">${avatar}</div>
        <div class="message-body">
            <div class="message-content">
                <p>${escapeHtml(content)}</p>
            </div>
        </div>
    `;

    messages.appendChild(msgEl);
    scrollToBottom();
}

function addAssistantMessage(data) {
    const messages = document.getElementById('chatMessages');

    const msgEl = document.createElement('div');
    msgEl.className = 'message assistant';

    // Format the answer text with paragraphs
    const formattedAnswer = formatAnswer(data.answer);

    // Build sources HTML
    let sourcesHtml = '';
    if (data.sources && data.sources.length > 0) {
        sourcesHtml = `
            <div class="message-sources">
                <span class="sources-label">Sources:</span>
                ${data.sources.map((s, i) => `<a href="${escapeHtml(s.url)}" target="_blank" rel="noopener noreferrer" class="source-chip" title="${escapeHtml(s.title)} — ${escapeHtml(s.journal)}">${i + 1}</a>`).join('')}
            </div>
        `;
    }

    // Disclaimer
    const disclaimerHtml = data.disclaimer ? `
        <div class="message-disclaimer">
            ${escapeHtml(data.disclaimer)}
        </div>
    ` : '';

    msgEl.innerHTML = `
        <div class="message-avatar">🏥</div>
        <div class="message-body">
            <div class="message-content">
                ${formattedAnswer}
                ${sourcesHtml}
                ${disclaimerHtml}
            </div>
        </div>
    `;

    messages.appendChild(msgEl);
    scrollToBottom();
}

function addLoadingMessage() {
    const messages = document.getElementById('chatMessages');
    const id = 'loading-' + Date.now();

    const msgEl = document.createElement('div');
    msgEl.className = 'message assistant';
    msgEl.id = id;
    msgEl.innerHTML = `
        <div class="message-avatar">🏥</div>
        <div class="message-body">
            <div class="message-content">
                <div class="loading-dots">
                    <span></span><span></span><span></span>
                </div>
            </div>
        </div>
    `;

    messages.appendChild(msgEl);
    scrollToBottom();
    return id;
}

function removeLoadingMessage(id) {
    const el = document.getElementById(id);
    if (el) el.remove();
}

function formatAnswer(text) {
    if (!text) return '<p>No answer available.</p>';

    // Convert markdown-like formatting to HTML
    let html = text
        // Bold
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        // Italic
        .replace(/\*(.*?)\*/g, '<em>$1</em>')
        // Source references like [Source 1]
        .replace(/\[Source (\d+)\]/g, '<strong style="color: var(--accent)">[Source $1]</strong>');

    // Split into paragraphs
    const paragraphs = html.split(/\n\n+/);
    html = paragraphs.map(p => {
        p = p.trim();
        if (!p) return '';
        // Check if it's a list item
        if (p.startsWith('- ') || p.startsWith('• ') || p.match(/^\d+\./)) {
            const items = p.split('\n').map(item => {
                item = item.replace(/^[-•]\s*/, '').replace(/^\d+\.\s*/, '');
                return `<li>${item}</li>`;
            }).join('');
            return `<ul>${items}</ul>`;
        }
        // Regular paragraph
        return `<p>${p.replace(/\n/g, '<br>')}</p>`;
    }).join('');

    return html;
}

function scrollToBottom() {
    const messages = document.getElementById('chatMessages');
    requestAnimationFrame(() => {
        messages.scrollTop = messages.scrollHeight;
    });
}

function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ===== SOURCES =====
async function loadSources(page = 1) {
    const grid = document.getElementById('sourcesGrid');
    const pagination = document.getElementById('sourcesPagination');
    currentSourcesPage = page;

    try {
        const response = await fetch(`${API_BASE}/api/sources?page=${page}&per_page=12`);
        const data = await response.json();

        if (data.sources.length === 0) {
            grid.innerHTML = `
                <div class="empty-state">
                    <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" opacity="0.4">
                        <path d="M4 19.5A2.5 2.5 0 016.5 17H20"/>
                        <path d="M6.5 2H20v20H6.5A2.5 2.5 0 014 19.5v-15A2.5 2.5 0 016.5 2z"/>
                    </svg>
                    <p>No sources ingested yet</p>
                    <button class="btn-secondary" onclick="switchTab('ingest')">Ingest Data</button>
                </div>
            `;
            pagination.innerHTML = '';
            return;
        }

        grid.innerHTML = data.sources.map(s => `
            <div class="source-list-card">
                <h3>${escapeHtml(s.title)}</h3>
                <div class="source-journal">${escapeHtml(s.journal || 'Unknown Journal')}</div>
                <div class="source-authors">${escapeHtml(s.authors || 'Unknown Authors')}</div>
                <div class="source-date">📅 ${escapeHtml(s.pub_date || 'Unknown Date')}</div>
                <a href="${escapeHtml(s.url)}" target="_blank" rel="noopener noreferrer" class="source-link" title="View on PubMed">↗</a>
            </div>
        `).join('');

        // Pagination
        const totalPages = Math.ceil(data.total / 12);
        if (totalPages > 1) {
            let paginationHtml = '';
            for (let i = 1; i <= totalPages; i++) {
                paginationHtml += `
                    <button class="page-btn ${i === page ? 'active' : ''}" onclick="loadSources(${i})">
                        ${i}
                    </button>
                `;
            }
            pagination.innerHTML = paginationHtml;
        } else {
            pagination.innerHTML = '';
        }

    } catch (error) {
        grid.innerHTML = `
            <div class="empty-state">
                <p>⚠️ Could not load sources. Is the server running?</p>
            </div>
        `;
    }
}

// ===== INGEST =====
async function startIngestion() {
    const btn = document.getElementById('ingestButton');
    const progress = document.getElementById('ingestProgress');
    const results = document.getElementById('ingestResults');
    const topicsInput = document.getElementById('topicsInput');
    const maxPerTopic = document.getElementById('maxPerTopic');

    // Parse topics
    const topicsText = topicsInput.value.trim() ||
        'diabetes, hypertension, asthma, heart disease, mental health, nutrition, cancer prevention, vaccines, allergies, sleep disorders';
    const topics = topicsText.split(',').map(t => t.trim()).filter(t => t);

    if (topics.length === 0) {
        alert('Please enter at least one topic.');
        return;
    }

    // UI updates
    btn.disabled = true;
    btn.innerHTML = `
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="animation: spin 1s linear infinite">
            <path d="M21 12a9 9 0 11-6.219-8.56"/>
        </svg>
        Ingesting...
    `;
    progress.style.display = 'block';
    results.style.display = 'none';

    // Animate progress bar
    const progressFill = document.getElementById('progressFill');
    const progressText = document.getElementById('progressText');
    progressFill.style.width = '20%';
    progressText.textContent = `Processing ${topics.length} topics... This may take a few minutes.`;

    // Simulate progress
    let progressInterval = setInterval(() => {
        const current = parseFloat(progressFill.style.width);
        if (current < 85) {
            progressFill.style.width = (current + Math.random() * 5) + '%';
        }
    }, 2000);

    try {
        const response = await fetch(`${API_BASE}/api/ingest`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                topics: topics,
                max_per_topic: parseInt(maxPerTopic.value) || 20
            })
        });

        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            throw new Error(errorData.detail || `HTTP ${response.status}`);
        }

        const data = await response.json();

        clearInterval(progressInterval);
        progressFill.style.width = '100%';
        progressText.textContent = 'Completed!';

        // Show results
        results.style.display = 'block';
        results.innerHTML = `
            <h4>✅ Ingestion Complete</h4>
            <p>Articles fetched: <span class="stat">${data.articles_fetched}</span></p>
            <p>Chunks created: <span class="stat">${data.chunks_created}</span></p>
            <p>Topics processed: <span class="stat">${data.topics_processed.join(', ')}</span></p>
            <p>Status: <span class="stat">${data.status}</span></p>
        `;

        // Refresh health status
        checkSystemHealth();

    } catch (error) {
        clearInterval(progressInterval);
        progressFill.style.width = '0%';
        progressText.textContent = 'Ingestion failed!';

        results.style.display = 'block';
        results.innerHTML = `
            <h4 style="color: var(--danger)">❌ Ingestion Failed</h4>
            <p>${escapeHtml(error.message)}</p>
            <p>Make sure the backend server is running and you have internet access for PubMed.</p>
        `;
    } finally {
        btn.disabled = false;
        btn.innerHTML = `
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4"/>
                <polyline points="17,8 12,3 7,8"/>
                <line x1="12" y1="3" x2="12" y2="15"/>
            </svg>
            Start Ingestion
        `;
    }
}
