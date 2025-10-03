// Main JavaScript for Windows Event Log Monitor

// Global variables
let currentPage = 1;
let isLoading = false;
let autoRefreshInterval = null;

// Initialize application
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

function initializeApp() {
    // Initialize tooltips
    initializeTooltips();
    
    // Initialize auto-refresh if on appropriate pages
    if (window.location.pathname === '/' || window.location.pathname === '/logs') {
        setupAutoRefresh();
    }
    
    // Initialize search functionality
    setupSearch();
    
    // Initialize filter form handling
    setupFilters();
    
    // Initialize keyboard shortcuts
    setupKeyboardShortcuts();
    
    // Initialize notification system
    setupNotifications();
}

// Tooltip initialization
function initializeTooltips() {
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

// Auto-refresh functionality
function setupAutoRefresh() {
    const refreshButton = document.getElementById('autoRefresh');
    if (refreshButton) {
        refreshButton.addEventListener('click', toggleAutoRefresh);
    }
    
    // Check if auto-refresh is enabled (could be stored in localStorage)
    const autoRefreshEnabled = localStorage.getItem('autoRefresh') === 'true';
    if (autoRefreshEnabled) {
        startAutoRefresh();
    }
}

function startAutoRefresh() {
    if (autoRefreshInterval) return;
    
    autoRefreshInterval = setInterval(() => {
        refreshCurrentView();
    }, 60000); // Refresh every minute
    
    updateAutoRefreshButton(true);
    localStorage.setItem('autoRefresh', 'true');
}

function stopAutoRefresh() {
    if (autoRefreshInterval) {
        clearInterval(autoRefreshInterval);
        autoRefreshInterval = null;
    }
    
    updateAutoRefreshButton(false);
    localStorage.setItem('autoRefresh', 'false');
}

function toggleAutoRefresh() {
    if (autoRefreshInterval) {
        stopAutoRefresh();
    } else {
        startAutoRefresh();
    }
}

function updateAutoRefreshButton(enabled) {
    const button = document.getElementById('autoRefresh');
    if (button) {
        button.innerHTML = `
            <i class="bi bi-arrow-clockwise"></i>
            Auto-refresh: ${enabled ? 'ON' : 'OFF'}
        `;
        button.className = `btn btn-sm btn-outline-${enabled ? 'success' : 'secondary'}`;
    }
}

function refreshCurrentView() {
    if (isLoading) return;
    
    // Show subtle loading indicator
    showLoadingIndicator();
    
    // Refresh based on current page
    const currentPath = window.location.pathname;
    
    if (currentPath === '/') {
        refreshDashboard();
    } else if (currentPath === '/logs') {
        refreshLogs();
    } else if (currentPath === '/realtime') {
        // Real-time page handles its own refresh
        return;
    }
}

async function refreshDashboard() {
    try {
        const response = await fetch('/api/stats');
        const data = await response.json();
        
        if (data.status === 'success') {
            updateDashboardStats(data.data);
        }
    } catch (error) {
        console.error('Error refreshing dashboard:', error);
        showNotification('Error refreshing dashboard data', 'error');
    } finally {
        hideLoadingIndicator();
    }
}

async function refreshLogs() {
    try {
        // Get current URL parameters
        const urlParams = new URLSearchParams(window.location.search);
        const response = await fetch(`/api/logs?${urlParams.toString()}`);
        const data = await response.json();
        
        if (data.status === 'success') {
            updateLogsTable(data.data);
        }
    } catch (error) {
        console.error('Error refreshing logs:', error);
        showNotification('Error refreshing logs', 'error');
    } finally {
        hideLoadingIndicator();
    }
}

// Search functionality
function setupSearch() {
    const searchInput = document.getElementById('globalSearch');
    if (searchInput) {
        let searchTimeout;
        
        searchInput.addEventListener('input', function() {
            clearTimeout(searchTimeout);
            searchTimeout = setTimeout(() => {
                performSearch(this.value);
            }, 300);
        });
    }
}

async function performSearch(query) {
    if (!query || query.length < 3) return;
    
    try {
        const response = await fetch('/api/logs/search', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                search_text: query,
                page: 1,
                per_page: 20
            })
        });
        
        const data = await response.json();
        
        if (data.status === 'success') {
            displaySearchResults(data.data);
        }
    } catch (error) {
        console.error('Search error:', error);
    }
}

function displaySearchResults(results) {
    // This would show search results in a dropdown or modal
    console.log('Search results:', results);
}

// Filter functionality
function setupFilters() {
    const filterForm = document.getElementById('filterForm');
    if (filterForm) {
        // Add loading state to form submission
        filterForm.addEventListener('submit', function() {
            showLoadingIndicator();
        });
    }
    
    // Quick filter buttons
    setupQuickFilters();
}

function setupQuickFilters() {
    // Add quick filter buttons for common scenarios
    const quickFilters = document.querySelectorAll('.quick-filter');
    quickFilters.forEach(button => {
        button.addEventListener('click', function() {
            const filterType = this.dataset.filter;
            const filterValue = this.dataset.value;
            applyQuickFilter(filterType, filterValue);
        });
    });
}

function applyQuickFilter(type, value) {
    const url = new URL(window.location);
    url.searchParams.set(type, value);
    url.searchParams.set('page', '1'); // Reset to first page
    window.location.href = url.toString();
}

// Keyboard shortcuts
function setupKeyboardShortcuts() {
    document.addEventListener('keydown', function(e) {
        // Ctrl/Cmd + R: Refresh
        if ((e.ctrlKey || e.metaKey) && e.key === 'r') {
            e.preventDefault();
            refreshCurrentView();
        }
        
        // Ctrl/Cmd + F: Focus search
        if ((e.ctrlKey || e.metaKey) && e.key === 'f') {
            const searchInput = document.getElementById('search') || document.getElementById('globalSearch');
            if (searchInput) {
                e.preventDefault();
                searchInput.focus();
            }
        }
        
        // Escape: Clear search/filters
        if (e.key === 'Escape') {
            clearFiltersAndSearch();
        }
    });
}

function clearFiltersAndSearch() {
    // Clear search inputs
    const searchInputs = document.querySelectorAll('input[type="search"], input[name="search"]');
    searchInputs.forEach(input => {
        input.value = '';
    });
    
    // Reset filter selects
    const filterSelects = document.querySelectorAll('select[name^="filter"], select[name="log_type"], select[name="level"]');
    filterSelects.forEach(select => {
        select.selectedIndex = 0;
    });
}

// Notification system
function setupNotifications() {
    // Check if browser supports notifications
    if ('Notification' in window) {
        // Request permission for notifications
        if (Notification.permission === 'default') {
            Notification.requestPermission();
        }
    }
}

function showNotification(message, type = 'info', duration = 5000) {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `alert alert-${getBootstrapAlertClass(type)} alert-dismissible fade show notification-toast`;
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        z-index: 9999;
        min-width: 300px;
        max-width: 500px;
        animation: slideInRight 0.3s ease;
    `;
    
    notification.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    document.body.appendChild(notification);
    
    // Auto-remove after duration
    setTimeout(() => {
        if (notification.parentNode) {
            notification.remove();
        }
    }, duration);
}

function getBootstrapAlertClass(type) {
    const typeMap = {
        'error': 'danger',
        'success': 'success',
        'warning': 'warning',
        'info': 'info'
    };
    return typeMap[type] || 'info';
}

// Loading indicators
function showLoadingIndicator() {
    isLoading = true;
    
    // Show spinner in navigation or create overlay
    const spinner = document.getElementById('loadingSpinner');
    if (spinner) {
        spinner.classList.remove('d-none');
    } else {
        // Create temporary loading indicator
        const indicator = document.createElement('div');
        indicator.id = 'loadingSpinner';
        indicator.className = 'position-fixed top-0 end-0 p-3';
        indicator.style.zIndex = '9999';
        indicator.innerHTML = `
            <div class="spinner-border text-primary" role="status">
                <span class="visually-hidden">Loading...</span>
            </div>
        `;
        document.body.appendChild(indicator);
    }
}

function hideLoadingIndicator() {
    isLoading = false;
    
    const spinner = document.getElementById('loadingSpinner');
    if (spinner) {
        spinner.remove();
    }
}

// Log details modal functionality
async function showLogDetails(logId) {
    const modal = new bootstrap.Modal(document.getElementById('logDetailsModal'));
    const content = document.getElementById('logDetailsContent');
    
    // Show loading spinner
    content.innerHTML = `
        <div class="text-center">
            <div class="spinner-border" role="status">
                <span class="visually-hidden">Loading...</span>
            </div>
        </div>
    `;
    
    modal.show();
    
    try {
        const response = await fetch(`/api/logs/${logId}`);
        const data = await response.json();
        
        if (data.status === 'success') {
            const log = data.data;
            content.innerHTML = createLogDetailsHTML(log);
        } else {
            throw new Error(data.message);
        }
    } catch (error) {
        content.innerHTML = `
            <div class="alert alert-danger">
                <i class="bi bi-exclamation-triangle"></i>
                Error loading log details: ${error.message}
            </div>
        `;
    }
}

function createLogDetailsHTML(log) {
    return `
        <div class="row g-3">
            <div class="col-md-6">
                <label class="form-label fw-bold">Log Type</label>
                <div><span class="badge bg-secondary">${log.log_type}</span></div>
            </div>
            <div class="col-md-6">
                <label class="form-label fw-bold">Level</label>
                <div><span class="badge bg-${getLevelClass(log.level)}">${log.level}</span></div>
            </div>
            <div class="col-md-6">
                <label class="form-label fw-bold">Event ID</label>
                <div><code>${log.event_id}</code></div>
            </div>
            <div class="col-md-6">
                <label class="form-label fw-bold">Record ID</label>
                <div>${log.record_id || 'N/A'}</div>
            </div>
            <div class="col-md-6">
                <label class="form-label fw-bold">Source</label>
                <div class="text-truncate" title="${log.source}">${log.source}</div>
            </div>
            <div class="col-md-6">
                <label class="form-label fw-bold">Computer</label>
                <div>${log.computer_name}</div>
            </div>
            <div class="col-md-6">
                <label class="form-label fw-bold">Event Time</label>
                <div>${formatDateTime(log.timestamp)}</div>
            </div>
            <div class="col-md-6">
                <label class="form-label fw-bold">Stored At</label>
                <div>${formatDateTime(log.created_at)}</div>
            </div>
            <div class="col-12">
                <label class="form-label fw-bold">Message</label>
                <div class="border rounded p-3 bg-light" style="max-height: 300px; overflow-y: auto;">
                    <pre class="mb-0 text-wrap">${log.message}</pre>
                </div>
            </div>
        </div>
    `;
}

// Utility functions
function getLevelClass(level) {
    const levelClasses = {
        'Critical': 'danger',
        'Error': 'danger',
        'Warning': 'warning',
        'Information': 'info',
        'Verbose': 'secondary'
    };
    return levelClasses[level] || 'secondary';
}

function formatDateTime(dateString) {
    if (!dateString) return 'N/A';
    
    try {
        const date = new Date(dateString);
        return date.toLocaleString();
    } catch (error) {
        return dateString;
    }
}

function formatNumber(num) {
    return new Intl.NumberFormat().format(num);
}

function truncateText(text, maxLength) {
    if (!text) return '';
    return text.length > maxLength ? text.substring(0, maxLength) + '...' : text;
}

// Export/Import functionality
function exportLogs(format = 'csv') {
    const currentUrl = new URL(window.location);
    currentUrl.searchParams.set('export', format);
    
    // Create temporary link and click it
    const link = document.createElement('a');
    link.href = `/api/logs/export?${currentUrl.searchParams.toString()}`;
    link.download = `event_logs_${new Date().toISOString().split('T')[0]}.${format}`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}

// System status functions
async function checkSystemStatus() {
    try {
        const response = await fetch('/api/system/test');
        const data = await response.json();
        
        if (data.status === 'success') {
            updateSystemStatusDisplay(data.data);
        }
    } catch (error) {
        console.error('Error checking system status:', error);
    }
}

function updateSystemStatusDisplay(statusData) {
    // Update status indicators on the page
    const indicators = {
        database: statusData.database_connection,
        scheduler: statusData.scheduler_status?.running,
        eventLogs: Object.values(statusData.event_log_access).every(Boolean)
    };
    
    Object.entries(indicators).forEach(([key, status]) => {
        const element = document.getElementById(`${key}Status`);
        if (element) {
            element.className = `badge bg-${status ? 'success' : 'danger'}`;
            element.textContent = status ? 'OK' : 'Error';
        }
    });
}

// Dashboard-specific functions
function updateDashboardStats(stats) {
    // Update stat cards
    const statElements = {
        'totalLogs': stats.total_logs,
        'recentLogs24h': stats.recent_logs_24h,
        'errorWarnings24h': stats.error_warnings_24h
    };
    
    Object.entries(statElements).forEach(([id, value]) => {
        const element = document.getElementById(id);
        if (element) {
            element.textContent = formatNumber(value);
        }
    });
}

// Logs page-specific functions
function updateLogsTable(logsData) {
    // This would update the logs table without full page reload
    console.log('Updating logs table:', logsData);
}

// Real-time monitoring functions
function connectToRealTimeStream() {
    if (window.EventSource) {
        const eventSource = new EventSource('/api/logs/realtime');
        
        eventSource.onmessage = function(event) {
            const data = JSON.parse(event.data);
            handleRealTimeUpdate(data);
        };
        
        eventSource.onerror = function(event) {
            console.error('Real-time connection error:', event);
            showNotification('Real-time connection lost', 'warning');
        };
        
        return eventSource;
    } else {
        showNotification('Real-time updates not supported in this browser', 'warning');
        return null;
    }
}

function handleRealTimeUpdate(data) {
    if (data.logs && data.logs.length > 0) {
        // Handle new logs
        showNotification(`${data.logs.length} new log entries received`, 'info', 3000);
        
        // Check for critical events
        const criticalLogs = data.logs.filter(log => 
            log.level === 'Critical' || log.level === 'Error'
        );
        
        if (criticalLogs.length > 0) {
            showNotification(`${criticalLogs.length} critical events detected!`, 'error');
            
            // Send browser notification if permitted
            if (Notification.permission === 'granted') {
                new Notification('Critical Event Detected', {
                    body: `${criticalLogs.length} critical events in Windows Event Logs`,
                    icon: '/static/images/alert-icon.png'
                });
            }
        }
    }
}

// Error handling
window.addEventListener('error', function(event) {
    console.error('Global error:', event.error);
    showNotification('An unexpected error occurred', 'error');
});

// Unhandled promise rejections
window.addEventListener('unhandledrejection', function(event) {
    console.error('Unhandled promise rejection:', event.reason);
    showNotification('A network error occurred', 'error');
});

// Page visibility API for pausing/resuming updates
document.addEventListener('visibilitychange', function() {
    if (document.hidden) {
        // Page is hidden, pause auto-refresh
        if (autoRefreshInterval) {
            clearInterval(autoRefreshInterval);
        }
    } else {
        // Page is visible, resume auto-refresh
        const autoRefreshEnabled = localStorage.getItem('autoRefresh') === 'true';
        if (autoRefreshEnabled && !autoRefreshInterval) {
            startAutoRefresh();
        }
    }
});

// Add CSS for animations
const style = document.createElement('style');
style.textContent = `
    @keyframes slideInRight {
        from {
            transform: translateX(100%);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
    
    .notification-toast {
        animation: slideInRight 0.3s ease;
    }
`;
document.head.appendChild(style);