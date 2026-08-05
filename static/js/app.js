// Smart Email Management System Frontend JavaScript App

let currentFolder = 'INBOX';
let currentCategory = '';
let currentSearch = '';
let currentEmailId = null;
let emailsList = [];
let undoTimer = null;
let undoCountdown = 10;
let lastSentEmailId = null;

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', () => {
    loadDashboardStats();
    loadEmails('INBOX');
    setupEventListeners();
    initWebSockets();
});

// Setup global event listeners
function setupEventListeners() {
    // Search input
    const searchInput = document.getElementById('searchInput');
    if (searchInput) {
        searchInput.addEventListener('input', (e) => {
            currentSearch = e.target.value;
            loadEmails(currentFolder);
        });
    }

    // Theme Toggle
    const themeBtn = document.getElementById('themeToggleBtn');
    if (themeBtn) {
        themeBtn.addEventListener('click', toggleTheme);
    }
}

// Toggle Dark / Light Theme
function toggleTheme() {
    const currentTheme = document.documentElement.getAttribute('data-theme');
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', newTheme);
    
    const icon = document.getElementById('themeIcon');
    if (icon) {
        icon.className = newTheme === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-stars-fill';
    }
}

// Update Top-Right Header User Profile Dynamically
function updateHeaderProfile(username, email, role) {
    const avatarEl = document.getElementById('headerUserAvatar');
    const nameEl = document.getElementById('headerUserName');
    const roleEl = document.getElementById('headerUserRole');

    if (nameEl && username) {
        nameEl.innerText = username;
    }
    if (avatarEl && (username || email)) {
        avatarEl.innerText = (username || email)[0].toUpperCase();
    }
    if (roleEl && role) {
        roleEl.innerText = role;
        roleEl.className = role === 'ADMIN' ? 'badge bg-danger-subtle text-danger' : (role === 'MODERATOR' ? 'badge bg-warning-subtle text-warning' : 'badge bg-primary-subtle text-primary');
    }
}

// Account Switcher Trigger
function switchAccount(accountName, emailAddr) {
    document.getElementById('currentAccountLabel').innerText = `${accountName} (${emailAddr})`;
    const username = emailAddr.split('@')[0];
    updateHeaderProfile(username, emailAddr, 'USER');
    showToast(`Switched active account to: ${emailAddr}`, 'info');
    loadEmails(currentFolder);
}

// Load High-Level Dashboard Stats & Render Charts
async function loadDashboardStats() {
    try {
        const res = await fetch('/api/dashboard/');
        const data = await res.json();

        // Update Top-Right Header User Profile dynamically
        if (data.user_info) {
            updateHeaderProfile(data.user_info.username, data.user_info.email, data.user_info.role);
        }

        // Update metric counters
        document.getElementById('cntTotal').innerText = data.total_emails || 0;
        document.getElementById('cntUnread').innerText = data.unread_emails || 0;
        document.getElementById('cntSent').innerText = data.sent_emails || 0;
        document.getElementById('cntDrafts').innerText = data.draft_emails || 0;
        document.getElementById('cntSpam').innerText = data.spam_emails || 0;
        document.getElementById('cntStarred').innerText = data.starred_emails || 0;
        
        // Badge in sidebar
        document.getElementById('inboxBadge').innerText = data.unread_emails || 0;

        // Render Chart.js Analytics
        renderDailySentChart(data.daily_sent);
        renderCategoryChart(data.categories);
    } catch (err) {
        console.error("Error loading dashboard stats:", err);
    }
}

// Render Daily Sent Line Chart
let dailyChartInstance = null;
function renderDailySentChart(dailyData) {
    const ctx = document.getElementById('dailySentChart');
    if (!ctx) return;
    
    if (dailyChartInstance) {
        dailyChartInstance.destroy();
    }

    dailyChartInstance = new Chart(ctx, {
        type: 'line',
        data: {
            labels: dailyData.labels,
            datasets: [{
                label: 'Emails Sent',
                data: dailyData.data,
                borderColor: '#4318ff',
                backgroundColor: 'rgba(67, 24, 255, 0.1)',
                fill: true,
                tension: 0.4,
                pointRadius: 5,
                pointBackgroundColor: '#7551ff'
            }]
        },
        options: {
            responsive: true,
            plugins: { legend: { display: false } },
            scales: {
                y: { beginAtZero: true, grid: { color: 'rgba(0,0,0,0.05)' } },
                x: { grid: { display: false } }
            }
        }
    });
}

// Render Email Categories Doughnut Chart
let catChartInstance = null;
function renderCategoryChart(categories) {
    const ctx = document.getElementById('categoryChart');
    if (!ctx) return;

    if (catChartInstance) {
        catChartInstance.destroy();
    }

    catChartInstance = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: Object.keys(categories),
            datasets: [{
                data: Object.values(categories),
                backgroundColor: ['#4318ff', '#00b5d8', '#ffb800', '#e53e3e'],
                borderWidth: 0
            }]
        },
        options: {
            responsive: true,
            plugins: { legend: { position: 'bottom' } },
            cutout: '70%'
        }
    });
}

// Load Email List for Folder
async function loadEmails(folder = 'INBOX', category = '') {
    currentFolder = folder;
    currentCategory = category;

    // Highlight active link in sidebar
    document.querySelectorAll('.nav-link-item').forEach(el => el.classList.remove('active'));
    const activeNav = document.getElementById(`nav-${folder.toLowerCase()}`);
    if (activeNav) activeNav.classList.add('active');

    // Switch view to Inbox list
    document.getElementById('emailDetailView').style.display = 'none';
    document.getElementById('analyticsView').style.display = 'none';
    document.getElementById('emailListView').style.display = 'block';

    let url = `/api/emails/?folder=${folder}`;
    if (category) url += `&category=${category}`;
    if (currentSearch) url += `&search=${encodeURIComponent(currentSearch)}`;

    try {
        const res = await fetch(url);
        emailsList = await res.json();
        renderEmailList(emailsList);
    } catch (err) {
        console.error("Failed to load emails:", err);
    }
}

// Render Email Cards List
function renderEmailList(emails) {
    const container = document.getElementById('emailListContainer');
    if (!container) return;

    if (!emails || emails.length === 0) {
        container.innerHTML = `
            <div class="text-center py-5 text-muted">
                <i class="bi bi-inbox fs-1 d-block mb-2"></i>
                <p class="mb-0 fs-5">No emails found in ${currentFolder}</p>
            </div>
        `;
        return;
    }

    let html = '';
    emails.forEach(email => {
        const isSentFolder = currentFolder === 'SENT';
        const displayUser = isSentFolder ? `To: ${email.recipient}` : email.sender;
        const initialTarget = isSentFolder ? (email.recipient || 'R') : (email.sender || 'S');
        const initial = initialTarget.replace(/^To:\s*/i, '')[0].toUpperCase();

        const unreadClass = !email.is_read ? 'unread' : '';
        const starClass = email.is_starred ? 'starred bi-star-fill' : 'bi-star';
        const dateStr = new Date(email.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

        let categoryBadge = '';
        if (email.category === 'IMPORTANT') categoryBadge = '<span class="email-tag bg-primary-subtle text-primary">Important</span>';
        else if (email.category === 'PROMOTIONS') categoryBadge = '<span class="email-tag bg-warning-subtle text-warning">Promo</span>';
        else if (email.category === 'SOCIAL') categoryBadge = '<span class="email-tag bg-info-subtle text-info">Social</span>';
        else if (email.category === 'SPAM') categoryBadge = '<span class="email-tag bg-danger-subtle text-danger">Spam</span>';

        html += `
            <div class="email-card ${unreadClass}" onclick="openEmailDetail(${email.id})">
                <input type="checkbox" class="form-check-input" onclick="event.stopPropagation()">
                <i class="bi ${starClass} star-icon" onclick="event.stopPropagation(); toggleStar(${email.id})"></i>
                <div class="user-avatar-circle">${initial}</div>
                <div class="email-info">
                    <div class="d-flex align-items-center justify-content-between mb-1">
                        <span class="fw-semibold text-truncate" style="max-width: 200px;">${displayUser}</span>
                        <span class="text-muted small">${dateStr}</span>
                    </div>
                    <div class="email-subject fw-bold">${email.subject}</div>
                    <div class="email-snippet">${(email.body || '').substring(0, 90)}...</div>
                </div>
                <div>${categoryBadge}</div>
            </div>
        `;
    });

    container.innerHTML = html;
}

// Toggle Star Status
async function toggleStar(id) {
    try {
        const res = await fetch(`/api/emails/${id}/toggle_star/`, { method: 'POST' });
        const data = await res.json();
        showToast(data.is_starred ? 'Marked as Starred ⭐' : 'Unstarred email', 'success');
        loadEmails(currentFolder, currentCategory);
        loadDashboardStats();
    } catch (err) {
        console.error("Star toggle failed:", err);
    }
}

// Open Email Detail View
async function openEmailDetail(id) {
    currentEmailId = id;
    try {
        const res = await fetch(`/api/emails/${id}/`);
        const email = await res.json();

        // Mark as read
        if (!email.is_read) {
            fetch(`/api/emails/${id}/mark_read/`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ is_read: true }) });
            loadDashboardStats();
        }

        document.getElementById('emailListView').style.display = 'none';
        document.getElementById('analyticsView').style.display = 'none';
        document.getElementById('emailDetailView').style.display = 'block';

        document.getElementById('detailSubject').innerText = email.subject;
        document.getElementById('detailSender').innerText = email.sender;
        document.getElementById('detailRecipient').innerText = email.recipient;
        document.getElementById('detailDate').innerText = new Date(email.created_at).toLocaleString();
        document.getElementById('detailBody').innerText = email.body;

        // Read Receipts analytics
        document.getElementById('detailOpenCount').innerText = email.open_count || 0;
        document.getElementById('detailLastOpened').innerText = email.last_opened_at ? new Date(email.last_opened_at).toLocaleTimeString() : 'Not opened yet';
        document.getElementById('detailDevice').innerText = email.opened_device || 'Web Browser';

        // Attachments
        const attContainer = document.getElementById('detailAttachments');
        if (email.attachments && email.attachments.length > 0) {
            let attHtml = '<div class="fw-bold mb-2"><i class="bi bi-paperclip"></i> Attachments:</div>';
            email.attachments.forEach(att => {
                attHtml += `<a href="${att.file_url}" target="_blank" class="btn btn-sm btn-outline-primary me-2 mb-2"><i class="bi bi-file-earmark"></i> ${att.filename} (${Math.round(att.file_size/1024)} KB)</a>`;
            });
            attContainer.innerHTML = attHtml;
        } else {
            attContainer.innerHTML = '';
        }

        // Reset AI Output Box
        document.getElementById('aiResultBox').style.display = 'none';
    } catch (err) {
        console.error("Failed to open email detail:", err);
    }
}

// AI Toolbar Actions (Generate Reply, Summarize, Rewrite, Translate)
async function runAIAction(actionType, extraArg = '') {
    const subject = document.getElementById('detailSubject').innerText;
    const body = document.getElementById('detailBody').innerText;
    const resultBox = document.getElementById('aiResultBox');
    const resultContent = document.getElementById('aiResultContent');

    resultBox.style.display = 'block';
    resultContent.innerHTML = `<div class="spinner-border spinner-border-sm text-primary" role="status"></div> AI is thinking...`;

    try {
        const res = await fetch('/api/ai/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                action: actionType,
                subject: subject,
                body: body,
                tone: extraArg || 'formal',
                target_language: extraArg || 'Spanish'
            })
        });
        const data = await res.json();
        resultContent.innerHTML = `<pre style="white-space: pre-wrap; font-family: inherit;">${data.result}</pre>`;
    } catch (err) {
        resultContent.innerText = "Failed to communicate with AI model service.";
    }
}

// Open Compose Email Modal
function openComposeModal(e, to = '', subject = '', body = '') {
    if (e && e.preventDefault) e.preventDefault();
    if (typeof e === 'string') {
        body = subject;
        subject = to;
        to = e;
    }
    const toInput = document.getElementById('composeTo');
    const subjInput = document.getElementById('composeSubject');
    const bodyInput = document.getElementById('composeBody');
    if (toInput) toInput.value = to || '';
    if (subjInput) subjInput.value = subject || '';
    if (bodyInput) bodyInput.value = body || '';

    const modalEl = document.getElementById('composeModal');
    if (!modalEl) return;

    if (typeof bootstrap !== 'undefined' && bootstrap.Modal) {
        const modal = bootstrap.Modal.getOrCreateInstance(modalEl);
        modal.show();
    } else {
        modalEl.classList.add('show');
        modalEl.style.display = 'block';
        document.body.classList.add('modal-open');
    }
}

// Fill AI Generated Reply into Compose Modal
function useAIReplyInCompose() {
    const aiText = document.getElementById('aiResultContent').innerText;
    const sender = document.getElementById('detailSender').innerText;
    const subject = document.getElementById('detailSubject').innerText;

    openComposeModal(sender, `Re: ${subject}`, aiText);
}

// Fill Template in Compose Modal
async function applyTemplate(templateId) {
    if (!templateId) return;
    try {
        const res = await fetch(`/api/templates/${templateId}/`);
        const tpl = await res.json();
        document.getElementById('composeSubject').value = tpl.subject;
        document.getElementById('composeBody').value = tpl.body;
    } catch (err) {
        console.error("Error fetching template:", err);
    }
}

// Submit Compose Form (Send / Draft / Schedule + Undo Send Timer)
async function submitComposeForm(e) {
    e.preventDefault();
    const form = document.getElementById('composeForm');
    const formData = new FormData(form);

    try {
        const res = await fetch('/api/emails/', {
            method: 'POST',
            body: formData
        });
        const data = await res.json();

        if (!res.ok) {
            const errMsg = data.error || data.detail || (typeof data === 'object' ? JSON.stringify(data) : 'Failed to send email');
            showToast(`⚠️ ${errMsg}`, "danger");
            return;
        }

        lastSentEmailId = data.id;

        // Hide compose modal reliably
        const modalEl = document.getElementById('composeModal');
        if (modalEl) {
            if (typeof bootstrap !== 'undefined' && bootstrap.Modal) {
                const modalInstance = bootstrap.Modal.getOrCreateInstance(modalEl);
                modalInstance.hide();
            } else {
                modalEl.classList.remove('show');
                modalEl.style.display = 'none';
                document.body.classList.remove('modal-open');
            }
        }

        form.reset();
        showToast("🚀 Email Sent Successfully!", "success");

        // Show 10-Second Undo Toast
        showUndoToast(data.id);
        loadEmails(currentFolder);
        loadDashboardStats();
    } catch (err) {
        console.error("Compose submit failed:", err);
        showToast("Error sending email: " + err.message, "danger");
    }
}

// Show 10-Second Undo Toast Banner
function showUndoToast(emailId) {
    const toast = document.getElementById('undoToast');
    if (!toast) return;

    toast.style.display = 'flex';
    undoCountdown = 10;
    document.getElementById('undoTimerLabel').innerText = undoCountdown;

    clearInterval(undoTimer);
    undoTimer = setInterval(() => {
        undoCountdown--;
        document.getElementById('undoTimerLabel').innerText = undoCountdown;
        if (undoCountdown <= 0) {
            clearInterval(undoTimer);
            toast.style.display = 'none';
        }
    }, 1000);
}

// Trigger Undo Action
async function triggerUndoSend() {
    if (!lastSentEmailId) return;
    clearInterval(undoTimer);
    document.getElementById('undoToast').style.display = 'none';

    try {
        const res = await fetch(`/api/emails/${lastSentEmailId}/undo_send/`, { method: 'POST' });
        const data = await res.json();
        showToast(data.message || "Email send undone!", "warning");
        loadEmails('DRAFTS');
        loadDashboardStats();
    } catch (err) {
        showToast("Undo window expired!", "danger");
    }
}

// Switch to Analytics Dashboard View
function showAnalyticsView() {
    document.getElementById('emailListView').style.display = 'none';
    document.getElementById('emailDetailView').style.display = 'none';
    document.getElementById('analyticsView').style.display = 'block';
    loadDashboardStats();
}

// WebSockets Notifications Client
function initWebSockets() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws/notifications/`;

    try {
        const socket = new WebSocket(wsUrl);
        socket.onmessage = (event) => {
            const data = JSON.parse(event.data);
            if (data.type === 'new_email') {
                showToast(`📧 New Email from ${data.sender}: ${data.subject}`, 'info');
                loadEmails(currentFolder);
                loadDashboardStats();
            }
        };
    } catch (err) {
        console.log("WebSockets connection optional fallback.");
    }
}

// Toast helper
function showToast(msg, type = 'info') {
    const container = document.getElementById('toastContainer');
    if (!container) return;

    const toastEl = document.createElement('div');
    toastEl.className = `toast align-items-center text-bg-${type} border-0 show mb-2`;
    toastEl.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">${msg}</div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
        </div>
    `;
    container.appendChild(toastEl);
    setTimeout(() => toastEl.remove(), 4000);
}

// Switch to Custom Admin Control Panel View
function showCustomAdminView() {
    document.getElementById('emailListView').style.display = 'none';
    document.getElementById('emailDetailView').style.display = 'none';
    document.getElementById('analyticsView').style.display = 'none';
    document.getElementById('customAdminView').style.display = 'block';
    loadAdminUsers();
}

// Fetch & Render Users in Custom Admin Table
async function loadAdminUsers() {
    const tbody = document.getElementById('adminUsersTableBody');
    if (!tbody) return;

    try {
        const res = await fetch('/api/admin/users/');
        const users = await res.json();
        document.getElementById('adminUserCount').innerText = users.length || 0;

        if (users.length === 0) {
            tbody.innerHTML = `<tr><td colspan="6" class="text-center py-3 text-muted">No registered users found.</td></tr>`;
            return;
        }

        let html = '';
        users.forEach(u => {
            const roleBadge = u.role === 'ADMIN' 
                ? '<span class="badge bg-danger-subtle text-danger fw-bold">Admin</span>' 
                : (u.role === 'MODERATOR' ? '<span class="badge bg-warning-subtle text-warning fw-bold">Moderator</span>' : '<span class="badge bg-primary-subtle text-primary">User</span>');

            html += `
                <tr>
                    <td>
                        <div class="d-flex align-items-center gap-2">
                            <div class="user-avatar-circle" style="width: 32px; height: 32px; font-size: 0.9rem;">${(u.username||'U')[0].toUpperCase()}</div>
                            <span class="fw-bold">${u.username}</span>
                        </div>
                    </td>
                    <td>${u.email || 'N/A'}</td>
                    <td>${roleBadge}</td>
                    <td><span class="badge bg-success-subtle text-success">Active</span></td>
                    <td>${u.date_joined}</td>
                    <td>
                        <select class="form-select form-select-sm" style="width: 140px;" onchange="updateUserRole(${u.id}, this.value)">
                            <option value="USER" ${u.role === 'USER' ? 'selected' : ''}>User</option>
                            <option value="MODERATOR" ${u.role === 'MODERATOR' ? 'selected' : ''}>Moderator</option>
                            <option value="ADMIN" ${u.role === 'ADMIN' ? 'selected' : ''}>Admin</option>
                        </select>
                    </td>
                </tr>
            `;
        });

        tbody.innerHTML = html;
    } catch (err) {
        tbody.innerHTML = `<tr><td colspan="6" class="text-center py-3 text-danger">Failed to load user management data.</td></tr>`;
    }
}

// Update User Role via Admin API
async function updateUserRole(userId, newRole) {
    try {
        const res = await fetch('/api/admin/users/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ user_id: userId, role: newRole })
        });
        const data = await res.json();
        showToast(data.message || 'User role updated successfully!', 'success');
        loadAdminUsers();
    } catch (err) {
        showToast('Failed to update user role.', 'danger');
    }
}

// Direct Gmail Login Authenticator
async function submitGmailLogin(e) {
    e.preventDefault();
    const email = document.getElementById('gmailLoginEmail').value;
    const password = document.getElementById('gmailLoginPassword').value;
    const alertBox = document.getElementById('gmailLoginAlert');
    const submitBtn = document.getElementById('gmailSubmitBtn');

    alertBox.style.display = 'none';
    submitBtn.disabled = true;
    submitBtn.innerHTML = `<span class="spinner-border spinner-border-sm me-1"></span> Authenticating...`;

    try {
        const res = await fetch('/api/auth/gmail-login/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email: email, password: password })
        });
        const data = await res.json();

        submitBtn.disabled = false;
        submitBtn.innerHTML = `<i class="bi bi-shield-check me-1"></i> Authenticate & Connect`;

        if (!res.ok) {
            alertBox.innerText = data.error || 'Authentication failed.';
            alertBox.style.display = 'block';
            return;
        }

        // Hide modal reliably
        const modalEl = document.getElementById('gmailLoginModal');
        if (modalEl) {
            const modalInstance = bootstrap.Modal.getOrCreateInstance(modalEl);
            modalInstance.hide();
        }
        document.getElementById('gmailLoginForm').reset();

        // Update header user profile & account indicator
        updateHeaderProfile(data.username, data.email, data.role);
        switchAccount('Gmail', data.email);
        loadEmails('INBOX');
        loadDashboardStats();

        showToast(data.message || `🎉 Connected to Gmail (${email})!`, 'success');
    } catch (err) {
        submitBtn.disabled = false;
        submitBtn.innerHTML = `<i class="bi bi-shield-check me-1"></i> Authenticate & Connect`;
        alertBox.innerText = 'Server error during Gmail authentication.';
        alertBox.style.display = 'block';
    }
}
// Submit Edit Profile Form
async function submitProfileEdit(e) {
    e.preventDefault();
    const username = document.getElementById('editProfileUsername').value;
    const email = document.getElementById('editProfileEmail').value;
    const role = document.getElementById('editProfileRole').value;

    try {
        const res = await fetch('/api/auth/update-profile/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username: username, email: email, role: role })
        });
        const data = await res.json();

        // Hide modal
        const modalEl = document.getElementById('editProfileModal');
        const modal = bootstrap.Modal.getInstance(modalEl);
        if (modal) modal.hide();

        updateHeaderProfile(data.username, data.email, data.role);
        showToast('Profile updated successfully!', 'success');
        loadDashboardStats();
    } catch (err) {
        showToast('Failed to update profile.', 'danger');
    }
}

// Real-Time WebSockets Chat Engine
let socket = null;

function initWebSocketChat() {
    const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${wsProtocol}//${window.location.host}/ws/notifications/`;

    try {
        socket = new WebSocket(wsUrl);

        socket.onopen = () => {
            console.log("WebSocket connected cleanly.");
            const statusEl = document.getElementById('wsConnectionStatus');
            if (statusEl) statusEl.innerHTML = `<i class="bi bi-circle-fill text-success" style="font-size: 0.5rem;"></i> Live Online`;
        };

        socket.onmessage = (e) => {
            try {
                const data = JSON.parse(e.data);
                appendChatMessage(data);
            } catch (err) {
                console.error("Error parsing WebSocket message:", err);
            }
        };

        socket.onclose = () => {
            const statusEl = document.getElementById('wsConnectionStatus');
            if (statusEl) statusEl.innerHTML = `<i class="bi bi-circle-fill text-danger" style="font-size: 0.5rem;"></i> Disconnected`;
            setTimeout(initWebSocketChat, 5000);
        };

        socket.onerror = (err) => {
            console.error("WebSocket error:", err);
        };
    } catch (err) {
        console.error("Failed to initialize WebSocket:", err);
    }
}

function toggleChatWidget() {
    const win = document.getElementById('chatWidgetWindow');
    if (!win) return;
    if (win.style.display === 'none' || win.style.display === '') {
        win.style.display = 'flex';
        if (!socket || socket.readyState !== WebSocket.OPEN) {
            initWebSocketChat();
        }
    } else {
        win.style.display = 'none';
    }
}

function sendChatMessage(e) {
    e.preventDefault();
    const input = document.getElementById('chatInput');
    const msgText = input.value.trim();
    if (!msgText) return;

    const username = document.getElementById('headerUserName')?.innerText || 'User';

    const payload = {
        type: 'chat_message',
        sender: username,
        message: msgText,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };

    if (socket && socket.readyState === WebSocket.OPEN) {
        socket.send(JSON.stringify(payload));
        input.value = '';
    } else {
        appendChatMessage(payload);
        input.value = '';
    }
}

function appendChatMessage(data) {
    const box = document.getElementById('chatMessagesBox');
    if (!box) return;

    const currentUsername = document.getElementById('headerUserName')?.innerText || 'User';
    const isMe = data.sender === currentUsername;

    const msgDiv = document.createElement('div');
    msgDiv.className = `d-flex flex-column ${isMe ? 'align-items-end' : 'align-items-start'} mb-1`;

    msgDiv.innerHTML = `
        <div class="small fw-semibold text-muted" style="font-size: 0.7rem;">${data.sender || 'User'} • ${data.timestamp || ''}</div>
        <div class="px-3 py-2 rounded-4 ${isMe ? 'bg-primary text-white' : 'bg-light text-dark border'}" style="max-width: 80%; word-break: break-word;">
            ${data.message || ''}
        </div>
    `;

    box.appendChild(msgDiv);
    box.scrollTop = box.scrollHeight;
}

// Auto-initialize WebSockets on page load
document.addEventListener('DOMContentLoaded', () => {
    initWebSocketChat();
});

