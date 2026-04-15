/**
 * Notification System
 * Handles fetching, displaying, and managing user notifications
 */

// Add Styles
const notificationStyles = `
.notification-wrapper {
    position: relative;
    margin-right: 15px;
}

.notification-bell {
    background: none;
    border: none;
    color: #4a90e2;
    font-size: 1.2rem;
    cursor: pointer;
    position: relative;
    padding: 5px;
    transition: transform 0.2s;
}

.notification-bell:hover {
    transform: scale(1.1);
}

.notification-badge {
    position: absolute;
    top: -5px;
    right: -5px;
    background: #e74c3c;
    color: white;
    border-radius: 50%;
    padding: 2px 6px;
    font-size: 0.7rem;
    font-weight: bold;
    min-width: 18px;
    text-align: center;
    border: 2px solid white;
}

.notification-dropdown {
    position: absolute;
    top: 100%;
    right: 0;
    width: 320px;
    background: white;
    border-radius: 10px;
    box-shadow: 0 5px 25px rgba(0,0,0,0.15);
    z-index: 1000;
    display: none;
    overflow: hidden;
    animation: fadeIn 0.2s ease-out;
}

.notification-dropdown.show {
    display: block;
}

.notification-header {
    padding: 10px 15px;
    background: #f8f9fa;
    border-bottom: 1px solid #eee;
    display: flex;
    justify-content: space-between;
    align-items: center;
}

.notification-header h6 {
    margin: 0;
    font-weight: 600;
    color: #2c3e50;
}

.mark-all-btn {
    font-size: 0.8rem;
    color: #4a90e2;
    background: none;
    border: none;
    cursor: pointer;
}

.notification-list {
    max-height: 300px;
    overflow-y: auto;
}

.notification-item {
    padding: 12px 15px;
    border-bottom: 1px solid #f0f0f0;
    transition: background 0.2s;
    cursor: pointer;
    display: flex;
    align-items: flex-start;
    gap: 10px;
}

.notification-item:hover {
    background: #f9f9f9;
}

.notification-item.unread {
    background: #f0f7ff;
}

.notification-item.unread:hover {
    background: #e6f2ff;
}

.notification-icon {
    margin-top: 3px;
}

.notification-content {
    flex: 1;
}

.notification-message {
    font-size: 0.9rem;
    color: #34495e;
    margin-bottom: 4px;
}

.notification-time {
    font-size: 0.75rem;
    color: #95a5a6;
}

.notification-empty {
    padding: 20px;
    text-align: center;
    color: #7f8c8d;
    font-size: 0.9rem;
}

@keyframes fadeIn {
    from { opacity: 0; transform: translateY(-10px); }
    to { opacity: 1; transform: translateY(0); }
}
`;

// Inject Styles
const styleSheet = document.createElement("style");
styleSheet.textContent = notificationStyles;
document.head.appendChild(styleSheet);

class NotificationSystem {
    constructor() {
        this.apiUrl = `${window.location.origin}/api`;
        this.token = localStorage.getItem('token');
        this.container = null;
        this.unreadCount = 0;
        this.isOpen = false;

        if (this.token) {
            this.init();
        }
    }

    init() {
        this.renderBell();
        this.startPolling();

        // Close dropdown when clicking outside
        document.addEventListener('click', (e) => {
            if (this.container && !this.container.contains(e.target)) {
                this.closeDropdown();
            }
        });
    }

    renderBell() {
        // Find injection point (user-info or navbar)
        const userInfo = document.querySelector('.user-info');
        if (!userInfo) return;

        this.container = document.createElement('div');
        this.container.className = 'notification-wrapper';

        this.container.innerHTML = `
            <button class="notification-bell" id="notificationBell">
                <i class="fas fa-bell"></i>
                <span class="notification-badge" id="notificationBadge" style="display: none">0</span>
            </button>
            <div class="notification-dropdown" id="notificationDropdown">
                <div class="notification-header">
                    <h6>Notifications</h6>
                    <button class="mark-all-btn" onclick="notificationSystem.markAllRead()">Mark all read</button>
                </div>
                <div class="notification-list" id="notificationList">
                    <div class="notification-empty">Loading...</div>
                </div>
            </div>
        `;

        // Insert before the avatar or user name
        userInfo.insertBefore(this.container, userInfo.firstChild);

        // Bind events
        document.getElementById('notificationBell').addEventListener('click', () => this.toggleDropdown());
    }

    async fetchUnreadCount() {
        try {
            const response = await fetch(`${this.apiUrl}/notifications/unread-count`, {
                headers: { 'Authorization': `Bearer ${this.token}` }
            });
            const data = await response.json();
            if (data.success) {
                this.updateBadge(data.unread_count);
            }
        } catch (error) {
            console.error('Error fetching notifications:', error);
        }
    }

    updateBadge(count) {
        this.unreadCount = count;
        const badge = document.getElementById('notificationBadge');
        if (badge) {
            badge.textContent = count > 99 ? '99+' : count;
            badge.style.display = count > 0 ? 'block' : 'none';
        }
    }

    async fetchNotifications() {
        try {
            const response = await fetch(`${this.apiUrl}/notifications?limit=10`, {
                headers: { 'Authorization': `Bearer ${this.token}` }
            });
            const data = await response.json();
            if (data.success) {
                this.renderList(data.notifications);
                this.updateBadge(data.unread_count);
            }
        } catch (error) {
            console.error('Error loading notifications:', error);
            document.getElementById('notificationList').innerHTML =
                '<div class="notification-empty">Failed to load notifications</div>';
        }
    }

    renderList(notifications) {
        const listContainer = document.getElementById('notificationList');

        if (notifications.length === 0) {
            listContainer.innerHTML = '<div class="notification-empty">No notifications</div>';
            return;
        }

        listContainer.innerHTML = notifications.map(n => `
            <div class="notification-item ${n.is_read ? '' : 'unread'}" onclick="notificationSystem.markRead(${n.id})">
                <div class="notification-icon">
                    ${this.getIcon(n.type)}
                </div>
                <div class="notification-content">
                    <div class="notification-message">${n.message}</div>
                    <div class="notification-time">${this.formatTime(n.created_at)}</div>
                </div>
                ${!n.is_read ? '<i class="fas fa-circle" style="color: #3498db; font-size: 0.5rem;"></i>' : ''}
            </div>
        `).join('');
    }

    getIcon(type) {
        switch (type) {
            case 'success': return '<i class="fas fa-check-circle text-success"></i>';
            case 'error': return '<i class="fas fa-exclamation-circle text-danger"></i>';
            case 'warning': return '<i class="fas fa-exclamation-triangle text-warning"></i>';
            default: return '<i class="fas fa-info-circle text-info"></i>';
        }
    }

    formatTime(dateStr) {
        const date = new Date(dateStr);
        const now = new Date();
        const diffMs = now - date;
        const diffMins = Math.round(diffMs / 60000);
        const diffHours = Math.round(diffMins / 60);
        const diffDays = Math.round(diffHours / 24);

        if (diffMins < 1) return 'Just now';
        if (diffMins < 60) return `${diffMins} min ago`;
        if (diffHours < 24) return `${diffHours} hr ago`;
        if (diffDays < 7) return `${diffDays} days ago`;
        return date.toLocaleDateString();
    }

    toggleDropdown() {
        const dropdown = document.getElementById('notificationDropdown');
        this.isOpen = !this.isOpen;

        if (this.isOpen) {
            dropdown.classList.add('show');
            this.fetchNotifications();
        } else {
            dropdown.classList.remove('show');
        }
    }

    closeDropdown() {
        if (this.isOpen) {
            document.getElementById('notificationDropdown').classList.remove('show');
            this.isOpen = false;
        }
    }

    async markRead(id) {
        try {
            await fetch(`${this.apiUrl}/notifications/${id}/read`, {
                method: 'POST',
                headers: { 'Authorization': `Bearer ${this.token}` }
            });
            this.fetchNotifications(); // Refresh list
        } catch (error) {
            console.error('Error marking read:', error);
        }
    }

    async markAllRead() {
        try {
            await fetch(`${this.apiUrl}/notifications/read-all`, {
                method: 'POST',
                headers: { 'Authorization': `Bearer ${this.token}` }
            });
            this.fetchNotifications();
        } catch (error) {
            console.error('Error marking all read:', error);
        }
    }

    startPolling() {
        this.fetchUnreadCount();
        setInterval(() => this.fetchUnreadCount(), 30000); // Poll every 30s
    }
}

// Initialize
const notificationSystem = new NotificationSystem();
