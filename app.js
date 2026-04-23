/**
 * app.js - Main logic for the Business Management AI Front-end.
 */

const API_BASE_URL = 'http://localhost:8000';
let currentSessionId = 'session-' + Math.random().toString(36).substr(2, 9);
let categoryChart = null;
let financialChart = null;

// --- UI Utilities ---

function appendMessage(text, sender) {
    const history = document.getElementById('chat-history');
    const msgDiv = document.createElement('div');
    msgDiv.className = `message ${sender}`;
    msgDiv.innerHTML = `<div class="bubble">${text}</div>`;
    history.appendChild(msgDiv);
    history.scrollTop = history.scrollHeight;
}

function setTyping(show) {
    const indicator = document.getElementById('typing-indicator');
    if (show) indicator.classList.remove('hidden');
    else indicator.classList.add('hidden');
}

/**
 * Loads and displays the message history for a specific session.
 */
async function loadMessages(sessionId) {
    try {
        const response = await fetch(`${API_BASE_URL}/api/chat/${sessionId}/messages`);
        const messages = await response.json();
        const history = document.getElementById('chat-history');
        history.innerHTML = ''; // Clear current view.

        if (messages.length === 0) {
            history.innerHTML = `<div class="message assistant"><div class="bubble">Hello! I'm your Business Management Assistant. How can I help you today?</div></div>`;
        } else {
            messages.forEach(msg => appendMessage(msg.content, msg.role));
        }
    } catch (err) {
        console.error("Failed to load messages:", err);
    }
}

function startNewChat() {
    currentSessionId = 'session-' + Math.random().toString(36).substr(2, 9);
    const history = document.getElementById('chat-history');
    history.innerHTML = `<div class="message assistant"><div class="bubble">Hello! I'm your Business Management Assistant. How can I help you today?</div></div>`;
    loadSessions();
}

/**
 * Deletes a session and refreshes the list.
 */
async function deleteSession(e, sessionId) {
    e.stopPropagation(); // Prevent triggering the session load.
    if (!confirm("Are you sure you want to delete this conversation?")) return;
    
    try {
        await fetch(`${API_BASE_URL}/api/chat/${sessionId}`, { method: 'DELETE' });
        if (currentSessionId === sessionId) startNewChat();
        else loadSessions();
    } catch (err) {
        console.error("Delete failed:", err);
    }
}

/**
 * Renames a session.
 */
async function renameSession(e, sessionId, oldTitle) {
    e.stopPropagation();
    const newTitle = prompt("Enter new title for this conversation:", oldTitle);
    if (!newTitle || newTitle === oldTitle) return;

    try {
        await fetch(`${API_BASE_URL}/api/chat/${sessionId}/rename`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title: newTitle })
        });
        loadSessions();
    } catch (err) {
        console.error("Rename failed:", err);
    }
}

async function loadSessions() {
    try {
        const response = await fetch(`${API_BASE_URL}/api/sessions`);
        const sessions = await response.json();
        const list = document.getElementById('history-list');
        list.innerHTML = '';

        const newChatBtn = document.getElementById('btn-new-chat');
        const isCurrentSaved = sessions.some(s => s.sessionId === currentSessionId);
        if (!isCurrentSaved) newChatBtn.classList.add('active');
        else newChatBtn.classList.remove('active');

        sessions.forEach(session => {
            const li = document.createElement('li');
            if (session.sessionId === currentSessionId) li.className = 'active';
            
            li.innerHTML = `
                <span class="session-title">${session.title}</span>
                <div class="session-actions">
                    <button class="action-btn edit" title="Rename"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path></svg></button>
                    <button class="action-btn delete" title="Delete"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"></polyline><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path></svg></button>
                </div>
            `;

            li.onclick = () => {
                currentSessionId = session.sessionId;
                loadMessages(session.sessionId);
                loadSessions();
            };

            li.querySelector('.edit').onclick = (e) => renameSession(e, session.sessionId, session.title);
            li.querySelector('.delete').onclick = (e) => deleteSession(e, session.sessionId);

            list.appendChild(li);
        });
    } catch (err) {
        console.error("Failed to load sessions:", err);
    }
}

// --- API Interactions ---

async function sendMessage() {
    const input = document.getElementById('user-input');
    const message = input.value.trim();
    if (!message) return;

    appendMessage(message, 'user');
    input.value = '';
    setTyping(true);

    try {
        const response = await fetch(`${API_BASE_URL}/api/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: message, sessionId: currentSessionId })
        });
        const data = await response.json();
        appendMessage(data.response || "No response received", 'assistant');
        loadSessions();
    } catch (err) {
        appendMessage("Error: Could not connect to backend server.", 'assistant');
    } finally {
        setTyping(false);
    }
}

async function loadInventory() {
    try {
        const response = await fetch(`${API_BASE_URL}/api/inventory`);
        const data = await response.json();
        const tbody = document.querySelector('#inventory-table tbody');
        tbody.innerHTML = '';
        data.forEach(item => {
            tbody.innerHTML += `<tr><td>${item.name}</td><td>${item.sku}</td><td>${item.category}</td><td>$${item.price.toFixed(2)}</td><td>${item.quantity}</td></tr>`;
        });
    } catch (err) {}
}

async function loadAnalytics() {
    try {
        const response = await fetch(`${API_BASE_URL}/api/analytics`);
        const data = await response.json();
        document.getElementById('stat-items').innerText = data.summary.itemsSold.toLocaleString();
        document.getElementById('stat-profit').innerText = `$${data.summary.totalProfit.toLocaleString()}`;
        document.getElementById('stat-loss').innerText = `$${data.summary.totalLoss.toLocaleString()}`;

        const catLabels = data.charts.salesDistribution.map(d => d.category);
        const catValues = data.charts.salesDistribution.map(d => d.count);

        if (categoryChart) categoryChart.destroy();
        categoryChart = new Chart(document.getElementById('categoryChart'), {
            type: 'pie',
            data: { labels: catLabels, datasets: [{ data: catValues, backgroundColor: ['#6366f1', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6'] }] },
            options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'bottom', labels: { color: '#94a3b8' } } } }
        });

        if (financialChart) financialChart.destroy();
        financialChart = new Chart(document.getElementById('financialChart'), {
            type: 'doughnut',
            data: { labels: ['Profit', 'Loss'], datasets: [{ data: [data.charts.financials.profit, data.charts.financials.loss], backgroundColor: ['#22c55e', '#ef4444'] }] },
            options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'bottom', labels: { color: '#94a3b8' } } } }
        });
    } catch (err) {}
}

function showView(viewId) {
    document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
    document.getElementById(viewId).classList.add('active');
    if (viewId === 'analytics-view') { loadInventory(); loadAnalytics(); }
}

document.getElementById('send-btn').addEventListener('click', sendMessage);
document.getElementById('user-input').addEventListener('keypress', (e) => { if (e.key === 'Enter') sendMessage(); });
document.getElementById('nav-analytics').addEventListener('click', () => showView('analytics-view'));
document.getElementById('nav-chat').addEventListener('click', () => showView('chat-view'));
document.getElementById('btn-new-chat').addEventListener('click', startNewChat);

document.addEventListener('DOMContentLoaded', () => {
    loadSessions();
});
