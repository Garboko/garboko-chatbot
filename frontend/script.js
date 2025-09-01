const API_URL = '/api/v1';
const HISTORY_LIMIT = 20;

const elements = {
    sidebar: document.getElementById('sidebar'),
    toggleSidebar: document.getElementById('toggleSidebar'),
    newChatBtn: document.getElementById('newChatBtn'),
    conversationsList: document.getElementById('conversationsList'),
    themeToggle: document.getElementById('themeToggle'),
    schemaBtn: document.getElementById('schemaBtn'),
    settingsBtn: document.getElementById('settingsBtn'),
    clearChatBtn: document.getElementById('clearChatBtn'),
    exportBtn: document.getElementById('exportBtn'),
    chatContainer: document.getElementById('chatContainer'),
    messages: document.getElementById('messages'),
    userInput: document.getElementById('userInput'),
    sendBtn: document.getElementById('sendBtn'),
    schemaModal: document.getElementById('schemaModal'),
    schemaContent: document.getElementById('schemaContent'),
    closeSchemaModal: document.getElementById('closeSchemaModal'),
    loadingOverlay: document.getElementById('loadingOverlay')
};

let state = {
    currentSessionId: null,
    conversations: [],
    currentTheme: localStorage.getItem('theme') || 'light',
    isLoading: false,
    sidebarCollapsed: localStorage.getItem('sidebarCollapsed') === 'true'
};

document.addEventListener('DOMContentLoaded', init);

async function init() {
    initializeSession();
    
    setTheme(state.currentTheme);
    
    if (state.sidebarCollapsed) {
        elements.sidebar.classList.add('collapsed');
    }
    
    setupEventListeners();
    
    await loadConversations();
    
    setupInputAutoResize();
    
    elements.userInput.focus();
}

function initializeSession() {
    state.currentSessionId = localStorage.getItem('chat_session_id');
    if (!state.currentSessionId) {
        state.currentSessionId = generateSessionId();
        localStorage.setItem('chat_session_id', state.currentSessionId);
    }
}

function generateSessionId() {
    return 'session_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
}

function setupEventListeners() {
    elements.toggleSidebar.addEventListener('click', toggleSidebar);
    elements.newChatBtn.addEventListener('click', startNewChat);
    
    elements.themeToggle.addEventListener('click', toggleTheme);
    
    elements.schemaBtn.addEventListener('click', showSchema);
    elements.closeSchemaModal.addEventListener('click', closeSchema);
    
    elements.clearChatBtn.addEventListener('click', clearCurrentChat);
    elements.exportBtn.addEventListener('click', exportChat);
    elements.sendBtn.addEventListener('click', sendMessage);
    
    elements.userInput.addEventListener('keydown', handleInputKeydown);
    elements.userInput.addEventListener('input', handleInputChange);
    
    elements.schemaModal.addEventListener('click', (e) => {
        if (e.target === elements.schemaModal) closeSchema();
    });
    
    document.addEventListener('click', (e) => {
        if (e.target.classList.contains('question-chip')) {
            const question = e.target.dataset.question;
            elements.userInput.value = question;
            sendMessage();
        }
    });
    
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            closeSchema();
        }
    });
}

function setupInputAutoResize() {
    elements.userInput.addEventListener('input', function() {
        this.style.height = 'auto';
        this.style.height = Math.min(this.scrollHeight, 200) + 'px';
    });
}

function toggleTheme() {
    const newTheme = state.currentTheme === 'light' ? 'dark' : 'light';
    setTheme(newTheme);
}

function setTheme(theme) {
    state.currentTheme = theme;
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('theme', theme);
    
    const icon = elements.themeToggle.querySelector('i');
    const text = elements.themeToggle.querySelector('.control-text');
    
    if (theme === 'dark') {
        icon.className = 'fas fa-sun';
        text.textContent = 'Mode clair';
    } else {
        icon.className = 'fas fa-moon';
        text.textContent = 'Mode sombre';
    }
}

function toggleSidebar() {
    state.sidebarCollapsed = !state.sidebarCollapsed;
    elements.sidebar.classList.toggle('collapsed', state.sidebarCollapsed);
    localStorage.setItem('sidebarCollapsed', state.sidebarCollapsed);
}

async function loadConversations() {
    try {
        const response = await fetch(`${API_URL}/chat/history?limit=${HISTORY_LIMIT}`);
        const data = await response.json();
        
        if (data.history) {
            state.conversations = data.history;
            renderConversations();
        }
    } catch (error) {
        console.error('Error loading conversations:', error);
    }
}

function renderConversations() {
    elements.conversationsList.innerHTML = '';
    
    if (state.conversations.length === 0) {
        elements.conversationsList.innerHTML = `
            <div style="padding: 20px; text-align: center; color: var(--text-muted); font-size: 14px;">
                Aucune conversation récente
            </div>
        `;
        return;
    }
    
    state.conversations.forEach(conversation => {
        const item = createConversationItem(conversation);
        elements.conversationsList.appendChild(item);
    });
}

function createConversationItem(conversation) {
    const item = document.createElement('div');
    item.className = 'conversation-item';
    item.dataset.conversationId = conversation.id;
    
    const date = new Date(conversation.created_at);
    const formattedDate = formatDate(date);
    const title = truncateText(conversation.question, 40);
    
    item.innerHTML = `
        <div class="conversation-icon">
            <i class="fas fa-message"></i>
        </div>
        <div class="conversation-details">
            <div class="conversation-title">${escapeHtml(title)}</div>
            <div class="conversation-date">${formattedDate}</div>
        </div>
    `;
    
    item.addEventListener('click', () => loadConversation(conversation));
    
    return item;
}

function formatDate(date) {
    const now = new Date();
    const diffMs = now - date;
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMs / 3600000);
    const diffDays = Math.floor(diffMs / 86400000);
    
    if (diffMins < 60) {
        return `Il y a ${diffMins}min`;
    } else if (diffHours < 24) {
        return `Il y a ${diffHours}h`;
    } else if (diffDays < 7) {
        return `Il y a ${diffDays}j`;
    } else {
        return date.toLocaleDateString('fr-FR', { 
            month: 'short', 
            day: 'numeric' 
        });
    }
}

function truncateText(text, maxLength) {
    return text.length > maxLength ? text.slice(0, maxLength) + '...' : text;
}

async function loadConversation(conversation) {
    document.querySelectorAll('.conversation-item').forEach(item => {
        item.classList.remove('active');
    });
    
    const selectedItem = document.querySelector(`[data-conversation-id="${conversation.id}"]`);
    if (selectedItem) {
        selectedItem.classList.add('active');
    }
    
    const welcomeMessage = elements.messages.querySelector('.message.assistant');
    elements.messages.innerHTML = '';
    if (welcomeMessage) {
        elements.messages.appendChild(welcomeMessage);
    }
    
    addMessage(conversation.question, 'user');
    
    showLoading(true);
    
    try {
        const response = await fetch(`${API_URL}/chat/conversation/${conversation.id}`);
        
        if (response.ok) {
            const data = await response.json();
            displayBotResponse(data);
        } else {
            const reExecuteResponse = await fetch(`${API_URL}/chat/query`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    question: conversation.question,
                    context: null,
                    session_id: state.currentSessionId
                })
            });
            
            if (reExecuteResponse.ok) {
                const reExecuteData = await reExecuteResponse.json();
                displayBotResponse(reExecuteData);
            } else {
                displayHistoryFallback(conversation);
            }
        }
    } catch (error) {
        console.error('Error loading conversation details:', error);
        displayHistoryFallback(conversation);
    } finally {
        showLoading(false);
    }
}

function displayHistoryFallback(conversation) {
    const botResponse = {
        sql_response: {
            explanation: "Conversation récupérée depuis l'historique :",
            sql_query: conversation.sql,
            confidence: conversation.confidence
        },
        success: conversation.success,
        execution_time_ms: conversation.response_time_ms,
        data: null, 
        row_count: 0
    };
    
    displayBotResponse(botResponse);
    
    const infoHtml = `
        <div style="background: var(--bg-tertiary); border: 1px solid var(--border-color); border-radius: 8px; padding: 16px; margin-top: 12px; color: var(--text-secondary);">
            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 8px;">
                <i class="fas fa-info-circle" style="color: var(--primary-color);"></i>
                <strong>Conversation depuis l'historique</strong>
            </div>
            <p style="margin-bottom: 12px; font-size: 14px;">
                Les données détaillées ne sont plus disponibles. Voulez-vous ré-exécuter cette requête pour obtenir les résultats actuels ?
            </p>
            <button class="re-execute-btn" data-question="${escapeHtml(conversation.question)}" style="
                background: var(--primary-color);
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 6px;
                font-size: 13px;
                cursor: pointer;
                transition: all 0.3s ease;
            ">
                <i class="fas fa-redo"></i> Ré-exécuter la requête
            </button>
        </div>
    `;
    
    const lastMessage = elements.messages.lastElementChild;
    const messageBody = lastMessage.querySelector('.message-body');
    messageBody.innerHTML += infoHtml;
    
    const reExecuteBtn = messageBody.querySelector('.re-execute-btn');
    reExecuteBtn.addEventListener('click', function() {
        const question = this.dataset.question;
        elements.userInput.value = question;
        sendMessage();
    });
    
    reExecuteBtn.addEventListener('mouseenter', function() {
        this.style.background = 'var(--primary-dark)';
        this.style.transform = 'translateY(-1px)';
    });
    
    reExecuteBtn.addEventListener('mouseleave', function() {
        this.style.background = 'var(--primary-color)';
        this.style.transform = 'translateY(0)';
    });
}

function startNewChat() {
    state.currentSessionId = generateSessionId();
    localStorage.setItem('chat_session_id', state.currentSessionId);
    
    document.querySelectorAll('.conversation-item').forEach(item => {
        item.classList.remove('active');
    });
    
    const welcomeMessage = elements.messages.querySelector('.message.assistant');
    elements.messages.innerHTML = '';
    if (welcomeMessage) {
        elements.messages.appendChild(welcomeMessage);
    }
    
    elements.userInput.focus();
}

async function clearCurrentChat() {
    if (confirm('Êtes-vous sûr de vouloir effacer cette conversation ?')) {
        try {
            await fetch(`${API_URL}/chat/clear-context`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ session_id: state.currentSessionId })
            });
            
            startNewChat();
            showSuccessMessage('Conversation effacée');
        } catch (error) {
            showErrorMessage('Erreur lors de l\'effacement de la conversation');
        }
    }
}

function exportChat() {
    const messages = Array.from(elements.messages.children);
    const chatContent = messages.map(msg => {
        const author = msg.querySelector('.message-author')?.textContent || '';
        const body = msg.querySelector('.message-body')?.textContent || '';
        return `${author}: ${body}`;
    }).join('\n\n');
    
    const blob = new Blob([chatContent], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `chat-${new Date().toISOString().slice(0, 10)}.txt`;
    a.click();
    URL.revokeObjectURL(url);
}

function handleInputKeydown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
}

function handleInputChange() {
    const hasContent = elements.userInput.value.trim().length > 0;
    elements.sendBtn.disabled = !hasContent || state.isLoading;
}

async function sendMessage() {
    const question = elements.userInput.value.trim();
    if (!question || state.isLoading) return;
    
    addMessage(question, 'user');
    
    elements.userInput.value = '';
    elements.userInput.style.height = 'auto';
    elements.sendBtn.disabled = true;
    
    showLoading(true);
    
    try {
        const response = await fetch(`${API_URL}/chat/query`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                question: question,
                context: null,
                session_id: state.currentSessionId
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            displayBotResponse(data);
            await loadConversations();
        } else {
            displayError(data.error || 'Une erreur est survenue');
        }
        
    } catch (error) {
        displayError('Erreur de connexion au serveur. Vérifiez que le backend est démarré.');
        console.error('Error:', error);
    } finally {
        showLoading(false);
    }
}

function addMessage(content, type) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${type}`;
    
    const time = new Date().toLocaleTimeString('fr-FR', { 
        hour: '2-digit', 
        minute: '2-digit' 
    });
    
    messageDiv.innerHTML = `
        <div class="message-avatar">
            <i class="fas ${type === 'user' ? 'fa-user' : 'fa-robot'}"></i>
        </div>
        <div class="message-content">
            <div class="message-header">
                <span class="message-author">${type === 'user' ? 'Vous' : 'Assistant SQL'}</span>
                <span class="message-time">${time}</span>
            </div>
            <div class="message-body">
                ${type === 'user' ? `<p>${escapeHtml(content)}</p>` : content}
            </div>
        </div>
    `;
    
    elements.messages.appendChild(messageDiv);
    scrollToBottom();
}

function displayBotResponse(data) {
    let html = '';
    
    if (data.sql_response.explanation) {
        html += `<p>${escapeHtml(data.sql_response.explanation)}</p>`;
    }
    
    const confidence = data.sql_response.confidence;
    let confidenceClass = 'confidence-low';
    let confidenceIcon = 'fa-exclamation-triangle';
    
    if (confidence >= 0.9) {
        confidenceClass = 'confidence-high';
        confidenceIcon = 'fa-check-circle';
    } else if (confidence >= 0.7) {
        confidenceClass = 'confidence-medium';
        confidenceIcon = 'fa-exclamation-circle';
    }
    
    html += `
        <div style="margin: 12px 0;">
            <span class="confidence-badge ${confidenceClass}">
                <i class="fas ${confidenceIcon}"></i>
                Confiance: ${(confidence * 100).toFixed(0)}%
            </span>
        </div>
    `;
    
    if (data.sql_response.sql_query) {
        html += `<div class="sql-display">${escapeHtml(data.sql_response.sql_query)}</div>`;
    }
    
    if (data.data && data.data.length > 0) {
        html += `<p><strong>Résultats (${data.row_count} ligne${data.row_count > 1 ? 's' : ''}):</strong></p>`;
        html += createDataTable(data.data, data.columns);
    } else if (data.success) {
        if (data.row_count !== undefined && data.row_count === 0) {
            html += '<p><em>Aucun résultat trouvé.</em></p>';
        } else if (data.data === null) {
            html += `
                <div style="background: var(--bg-tertiary); border: 1px solid var(--border-color); border-radius: 8px; padding: 12px; margin-top: 12px; color: var(--text-secondary);">
                    <i class="fas fa-database"></i>
                    <strong>Requête exécutée avec succès</strong><br>
                    <small>Les données détaillées ne sont pas disponibles dans l'historique.</small>
                </div>
            `;
        } else {
            html += '<p><em>Requête exécutée avec succès.</em></p>';
        }
    }
    
    if (data.execution_time_ms) {
        html += `<p style="font-size: 12px; color: var(--text-muted); margin-top: 12px;">
            <i class="fas fa-clock"></i> Temps d'exécution: ${data.execution_time_ms}ms
        </p>`;
    }
    
    addMessage(html, 'assistant');
}

function displayError(errorMessage) {
    const html = `
        <div class="error-message">
            <i class="fas fa-exclamation-triangle"></i>
            Erreur: ${escapeHtml(errorMessage)}
        </div>
    `;
    addMessage(html, 'assistant');
}

function createDataTable(data, columns) {
    if (!data || data.length === 0) return '';
    
    const displayData = data.slice(0, 10);
    const hasMore = data.length > 10;
    
    let html = '<div class="data-table-container"><table class="data-table"><thead><tr>';
    
    columns.forEach(col => {
        html += `<th>${escapeHtml(col)}</th>`;
    });
    html += '</tr></thead><tbody>';
    
    displayData.forEach(row => {
        html += '<tr>';
        columns.forEach(col => {
            let value = row[col];
            if (value === null) {
                value = '<em style="color: var(--text-muted);">NULL</em>';
            } else if (typeof value === 'number') {
                if (Number.isInteger(value)) {
                    value = value.toLocaleString('fr-FR');
                } else {
                    value = value.toLocaleString('fr-FR', { maximumFractionDigits: 2 });
                }
            } else if (typeof value === 'boolean') {
                value = value ? '✓ Oui' : '✗ Non';
            } else if (value instanceof Date || !isNaN(Date.parse(value))) {
                const date = new Date(value);
                if (!isNaN(date)) {
                    value = date.toLocaleDateString('fr-FR');
                }
            }
            html += `<td>${value}</td>`;
        });
        html += '</tr>';
    });
    
    html += '</tbody></table></div>';
    
    if (hasMore) {
        html += `<p style="font-style: italic; color: var(--text-muted); margin-top: 8px; text-align: center;">
            <i class="fas fa-ellipsis-h"></i> ${data.length - 10} autres lignes masquées
        </p>`;
    }
    
    return html;
}

async function showSchema() {
    elements.schemaModal.style.display = 'block';
    elements.schemaContent.innerHTML = `
        <div class="loading-spinner">
            <i class="fas fa-spinner fa-spin"></i>
            <span>Chargement du schéma...</span>
        </div>
    `;
    
    try {
        const response = await fetch(`${API_URL}/chat/schema`);
        const data = await response.json();
        
        if (data.schema) {
            let html = '';
            for (const [table, columns] of Object.entries(data.schema)) {
                html += `
                    <div class="schema-table">
                        <h3><i class="fas fa-table"></i> ${table}</h3>
                        <div class="schema-columns">
                `;
                
                columns.forEach(col => {
                    html += `<span class="column-badge">${col}</span>`;
                });
                
                html += '</div></div>';
            }
            elements.schemaContent.innerHTML = html;
        }
    } catch (error) {
        elements.schemaContent.innerHTML = `
            <div class="error-message">
                <i class="fas fa-exclamation-triangle"></i>
                Erreur lors du chargement du schéma
            </div>
        `;
        console.error('Error loading schema:', error);
    }
}

function closeSchema() {
    elements.schemaModal.style.display = 'none';
}

function showLoading(show) {
    state.isLoading = show;
    elements.loadingOverlay.style.display = show ? 'flex' : 'none';
    elements.sendBtn.disabled = show || !elements.userInput.value.trim();
}

function showSuccessMessage(message) {
    const toast = document.createElement('div');
    toast.className = 'success-message';
    toast.innerHTML = `<i class="fas fa-check"></i> ${message}`;
    toast.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        z-index: 10000;
        animation: slideIn 0.3s ease;
    `;
    
    document.body.appendChild(toast);
    setTimeout(() => {
        toast.remove();
    }, 3000);
}

function showErrorMessage(message) {
    const toast = document.createElement('div');
    toast.className = 'error-message';
    toast.innerHTML = `<i class="fas fa-exclamation-triangle"></i> ${message}`;
    toast.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        z-index: 10000;
        animation: slideIn 0.3s ease;
    `;
    
    document.body.appendChild(toast);
    setTimeout(() => {
        toast.remove();
    }, 5000);
}

function scrollToBottom() {
    elements.chatContainer.scrollTop = elements.chatContainer.scrollHeight;
}

function escapeHtml(text) {
    const map = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    };
    return text.replace(/[&<>"']/g, m => map[m]);
}