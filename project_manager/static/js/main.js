/**
 * Project Manager TI - Main JavaScript File
 * v4.0.0
 */

// Global namespace
const PMTI = {
    // Configuration
    config: {
        csrfToken: document.querySelector('meta[name="csrf-token"]')?.getAttribute('content') || '',
        baseUrl: window.location.origin,
        apiPrefix: '/api/v1',
        itemsPerPage: 25,
        dateFormat: 'DD/MM/YYYY',
        timeFormat: '24h',
        theme: document.documentElement.getAttribute('data-theme') || 'light'
    },
    
    // State management
    state: {
        notifications: [],
        userPreferences: {},
        currentProject: null,
        currentTask: null,
        isOnline: navigator.onLine
    },
    
    // Initialization
    init: function() {
        console.log('🚀 Project Manager TI v4.0.0 - Initializing...');
        
        this.setupEventListeners();
        this.setupAjaxDefaults();
        this.setupTheme();
        this.setupOfflineDetection();
        this.setupTooltips();
        this.setupDataTables();
        this.setupSelect2();
        this.setupDateTimePickers();
        this.setupFileUploads();
        this.setupNotifications();
        this.setupKeyboardShortcuts();
        this.setupAutoSave();
        
        // Check for updates
        this.checkForUpdates();
        
        console.log('✅ PMTI initialized successfully');
    },
    
    // Setup event listeners
    setupEventListeners: function() {
        // Global click handler for confirmation links
        document.addEventListener('click', function(e) {
            const confirmLink = e.target.closest('[data-confirm]');
            if (confirmLink) {
                e.preventDefault();
                const message = confirmLink.getAttribute('data-confirm') || 'Tem certeza que deseja realizar esta ação?';
                PMTI.showConfirmModal(message, () => {
                    window.location.href = confirmLink.href;
                });
            }
            
            // Modal links
            const modalLink = e.target.closest('[data-modal]');
            if (modalLink) {
                e.preventDefault();
                PMTI.loadModal(modalLink.getAttribute('data-modal'));
            }
        });
        
        // Form submission handling
        document.addEventListener('submit', function(e) {
            const form = e.target;
            
            // Auto-save forms
            if (form.classList.contains('auto-save')) {
                e.preventDefault();
                PMTI.autoSaveForm(form);
            }
            
            // Confirmation on destructive actions
            if (form.classList.contains('confirm-submit')) {
                const confirmMsg = form.getAttribute('data-confirm');
                if (confirmMsg && !confirm(confirmMsg)) {
                    e.preventDefault();
                }
            }
        });
        
        // Window resize
        let resizeTimer;
        window.addEventListener('resize', function() {
            clearTimeout(resizeTimer);
            resizeTimer = setTimeout(() => {
                PMTI.handleResize();
            }, 250);
        });
        
        // Online/offline detection
        window.addEventListener('online', () => {
            PMTI.state.isOnline = true;
            PMTI.showToast('Conexão restaurada. Sincronizando dados...', 'success');
            PMTI.syncOfflineData();
        });
        
        window.addEventListener('offline', () => {
            PMTI.state.isOnline = false;
            PMTI.showToast('Você está offline. As alterações serão salvas localmente.', 'warning');
        });
    },
    
    // Setup AJAX defaults
    setupAjaxDefaults: function() {
        $.ajaxSetup({
            headers: {
                'X-CSRFToken': PMTI.config.csrfToken
            },
            contentType: 'application/json',
            dataType: 'json',
            beforeSend: function(xhr, settings) {
                // Show loading overlay for non-trivial requests
                if (settings.type !== 'GET' || settings.url.includes('/api/')) {
                    PMTI.showLoading();
                }
            },
            complete: function() {
                PMTI.hideLoading();
            },
            error: function(xhr, status, error) {
                PMTI.handleAjaxError(xhr, status, error);
            }
        });
    },
    
    // Setup theme
    setupTheme: function() {
        const savedTheme = localStorage.getItem('pmti-theme');
        if (savedTheme && savedTheme !== PMTI.config.theme) {
            PMTI.setTheme(savedTheme);
        }
        
        // Auto-detect system theme preference
        if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {
            if (!localStorage.getItem('pmti-theme')) {
                PMTI.setTheme('dark');
            }
        }
    },
    
    // Setup offline detection
    setupOfflineDetection: function() {
        if (!navigator.onLine) {
            PMTI.state.isOnline = false;
            PMTI.showToast('Você está offline. Algumas funcionalidades podem estar limitadas.', 'warning', 5000);
        }
    },
    
    // Setup tooltips
    setupTooltips: function() {
        // Initialize Bootstrap tooltips
        const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
        tooltipTriggerList.map(function(tooltipTriggerEl) {
            return new bootstrap.Tooltip(tooltipTriggerEl, {
                trigger: 'hover focus',
                placement: 'top'
            });
        });
    },
    
    // Setup DataTables
    setupDataTables: function() {
        if (typeof $.fn.DataTable !== 'undefined') {
            $('.data-table').each(function() {
                const table = $(this);
                const config = {
                    language: {
                        url: 'https://cdn.datatables.net/plug-ins/1.13.6/i18n/pt-BR.json'
                    },
                    responsive: true,
                    pageLength: PMTI.config.itemsPerPage,
                    order: [],
                    dom: '<"row"<"col-md-6"l><"col-md-6"f>>rt<"row"<"col-md-6"i><"col-md-6"p>>',
                    drawCallback: function(settings) {
                        // Reinitialize tooltips
                        PMTI.setupTooltips();
                    }
                };
                
                // Custom configuration based on data attributes
                if (table.data('page-length')) {
                    config.pageLength = table.data('page-length');
                }
                
                if (table.data('ordering') === false) {
                    config.ordering = false;
                }
                
                if (table.data('searching') === false) {
                    config.searching = false;
                }
                
                table.DataTable(config);
            });
        }
    },
    
    // Setup Select2
    setupSelect2: function() {
        if (typeof $.fn.select2 !== 'undefined') {
            $('.select2').select2({
                theme: 'bootstrap-5',
                width: '100%',
                placeholder: 'Selecione uma opção',
                allowClear: true,
                language: {
                    noResults: function() {
                        return "Nenhum resultado encontrado";
                    },
                    searching: function() {
                        return "Buscando...";
                    }
                }
            });
        }
    },
    
    // Setup date/time pickers
    setupDateTimePickers: function() {
        // Flatpickr initialization if available
        if (typeof flatpickr !== 'undefined') {
            $('.datepicker').each(function() {
                flatpickr(this, {
                    dateFormat: 'd/m/Y',
                    locale: 'pt',
                    allowInput: true
                });
            });
            
            $('.datetimepicker').each(function() {
                flatpickr(this, {
                    enableTime: true,
                    dateFormat: 'd/m/Y H:i',
                    time_24hr: true,
                    locale: 'pt',
                    allowInput: true
                });
            });
        }
        
        // Native date input polyfill for Safari
        if (!Modernizr.inputtypes.date) {
            $('input[type="date"]').each(function() {
                $(this).attr('type', 'text');
                if (typeof flatpickr !== 'undefined') {
                    flatpickr(this, {
                        dateFormat: 'Y-m-d',
                        allowInput: true
                    });
                }
            });
        }
    },
    
    // Setup file uploads
    setupFileUploads: function() {
        $('.file-upload').on('change', function(e) {
            const input = $(this);
            const fileName = e.target.files[0]?.name || 'Nenhum arquivo selecionado';
            const preview = input.siblings('.file-preview');
            
            if (preview.length) {
                preview.html(`
                    <div class="d-flex align-items-center mt-2">
                        <i class="fas fa-file me-2 text-primary"></i>
                        <span class="small">${fileName}</span>
                    </div>
                `);
            }
            
            // Preview image if it's an image
            const file = e.target.files[0];
            if (file && file.type.startsWith('image/')) {
                const reader = new FileReader();
                reader.onload = function(e) {
                    const imgPreview = input.siblings('.image-preview');
                    if (imgPreview.length) {
                        imgPreview.html(`
                            <img src="${e.target.result}" class="img-thumbnail mt-2" style="max-height: 200px;">
                        `);
                    }
                };
                reader.readAsDataURL(file);
            }
        });
        
        // Drag and drop
        $('.file-drop-zone').on('dragover', function(e) {
            e.preventDefault();
            e.stopPropagation();
            $(this).addClass('dragover');
        }).on('dragleave', function(e) {
            e.preventDefault();
            e.stopPropagation();
            $(this).removeClass('dragover');
        }).on('drop', function(e) {
            e.preventDefault();
            e.stopPropagation();
            $(this).removeClass('dragover');
            
            const files = e.originalEvent.dataTransfer.files;
            if (files.length) {
                const input = $(this).siblings('input[type="file"]');
                input[0].files = files;
                input.trigger('change');
            }
        });
    },
    
    // Setup notifications
    setupNotifications: function() {
        // Check for new notifications every 30 seconds
        if (PMTI.state.isOnline) {
            setInterval(() => {
                PMTI.checkNewNotifications();
            }, 30000);
        }
        
        // Desktop notifications permission
        if ('Notification' in window && Notification.permission === 'default') {
            Notification.requestPermission();
        }
    },
    
    // Setup keyboard shortcuts
    setupKeyboardShortcuts: function() {
        document.addEventListener('keydown', function(e) {
            // Only register shortcuts when not in input/textarea
            if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') {
                return;
            }
            
            // Ctrl/Cmd + S for save
            if ((e.ctrlKey || e.metaKey) && e.key === 's') {
                e.preventDefault();
                PMTI.saveCurrentForm();
            }
            
            // Ctrl/Cmd + K for search
            if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
                e.preventDefault();
                $('#quickSearchInput').focus();
            }
            
            // Escape to close modals
            if (e.key === 'Escape') {
                $('.modal').modal('hide');
            }
            
            // Alt + N for new item
            if (e.altKey && e.key === 'n') {
                e.preventDefault();
                const newButton = $('.btn-primary').filter(function() {
                    return $(this).text().toLowerCase().includes('novo');
                }).first();
                if (newButton.length) {
                    newButton[0].click();
                }
            }
        });
    },
    
    // Setup auto-save
    setupAutoSave: function() {
        // Auto-save for forms with auto-save class
        $('.auto-save').on('input', function() {
            const form = $(this);
            clearTimeout(form.data('saveTimer'));
            form.data('saveTimer', setTimeout(() => {
                PMTI.autoSaveForm(form);
            }, 2000));
        });
    },
    
    // Utility functions
    formatDate: function(date, format = null) {
        if (!date) return '';
        
        const d = new Date(date);
        const targetFormat = format || PMTI.config.dateFormat;
        
        switch (targetFormat) {
            case 'DD/MM/YYYY':
                return d.toLocaleDateString('pt-BR');
            case 'MM/DD/YYYY':
                return d.toLocaleDateString('en-US');
            case 'YYYY-MM-DD':
                return d.toISOString().split('T')[0];
            default:
                return d.toLocaleDateString('pt-BR');
        }
    },
    
    formatDateTime: function(date) {
        if (!date) return '';
        
        const d = new Date(date);
        return d.toLocaleString('pt-BR', {
            day: '2-digit',
            month: '2-digit',
            year: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });
    },
    
    formatCurrency: function(amount) {
        if (amount === null || amount === undefined) return 'R$ 0,00';
        
        return new Intl.NumberFormat('pt-BR', {
            style: 'currency',
            currency: 'BRL'
        }).format(amount);
    },
    
    formatPercentage: function(value, decimals = 1) {
        if (value === null || value === undefined) return '0%';
        
        return value.toFixed(decimals) + '%';
    },
    
    truncateText: function(text, maxLength = 100) {
        if (!text) return '';
        if (text.length <= maxLength) return text;
        return text.substring(0, maxLength) + '...';
    },
    
    // Modal functions
    showModal: function(title, content, size = 'modal-lg') {
        const modal = $('#mainModal');
        modal.find('.modal-dialog').removeClass('modal-sm modal-lg modal-xl').addClass(size);
        modal.find('.modal-title').text(title);
        modal.find('.modal-body').html(content);
        modal.modal('show');
    },
    
    loadModal: function(url) {
        PMTI.showLoading('Carregando...');
        
        $.ajax({
            url: url,
            method: 'GET',
            success: function(response) {
                $('#mainModal .modal-content').html(response);
                $('#mainModal').modal('show');
            },
            error: PMTI.handleAjaxError
        }).always(() => PMTI.hideLoading());
    },
    
    showConfirmModal: function(message, callback) {
        $('#confirmMessage').text(message);
        $('#confirmModal').modal('show');
        
        $('#confirmButton').off('click').on('click', function() {
            $('#confirmModal').modal('hide');
            if (typeof callback === 'function') {
                callback();
            }
        });
    },
    
    // Toast/notification functions
    showToast: function(message, type = 'info', duration = 3000) {
        const toast = $(`
            <div class="toast align-items-center text-bg-${type} border-0" role="alert">
                <div class="d-flex">
                    <div class="toast-body">
                        ${message}
                    </div>
                    <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
                </div>
            </div>
        `);
        
        $('#toastContainer').append(toast);
        const bsToast = new bootstrap.Toast(toast[0], { delay: duration });
        bsToast.show();
        
        toast.on('hidden.bs.toast', function() {
            $(this).remove();
        });
    },
    
    showLoading: function(message = 'Processando...') {
        const overlay = $('#loadingOverlay');
        if (overlay.length === 0) {
            $('body').append(`
                <div id="loadingOverlay" class="loading-overlay">
                    <div class="spinner-container">
                        <div class="spinner-border text-primary" style="width: 3rem; height: 3rem;" role="status">
                            <span class="visually-hidden">Carregando...</span>
                        </div>
                        <p class="mt-3 text-muted">${message}</p>
                    </div>
                </div>
            `);
        } else {
            overlay.find('p').text(message);
            overlay.show();
        }
    },
    
    hideLoading: function() {
        $('#loadingOverlay').fadeOut();
    },
    
    // Theme functions
    setTheme: function(theme) {
        if (!['light', 'dark', 'blue'].includes(theme)) return;
        
        document.documentElement.setAttribute('data-theme', theme);
        localStorage.setItem('pmti-theme', theme);
        PMTI.config.theme = theme;
        
        // Update theme in backend via AJAX
        if (PMTI.state.isOnline) {
            $.ajax({
                url: '/set-theme',
                method: 'POST',
                data: { theme: theme },
                success: function() {
                    PMTI.showToast('Tema alterado com sucesso', 'success');
                }
            });
        }
    },
    
    toggleTheme: function() {
        const currentTheme = PMTI.config.theme;
        const themes = ['light', 'dark', 'blue'];
        const currentIndex = themes.indexOf(currentTheme);
        const nextTheme = themes[(currentIndex + 1) % themes.length];
        PMTI.setTheme(nextTheme);
    },
    
    // Form handling
    autoSaveForm: function(form) {
        if (!PMTI.state.isOnline) {
            PMTI.saveFormLocally(form);
            return;
        }
        
        const formData = new FormData(form[0]);
        const data = {};
        formData.forEach((value, key) => {
            data[key] = value;
        });
        
        $.ajax({
            url: form.attr('action') + '?autosave=1',
            method: 'POST',
            data: JSON.stringify(data),
            success: function(response) {
                if (response.success) {
                    form.find('.auto-save-status').remove();
                    form.append('<small class="text-success auto-save-status"><i class="fas fa-check me-1"></i>Salvo</small>');
                    setTimeout(() => {
                        form.find('.auto-save-status').fadeOut();
                    }, 2000);
                }
            }
        });
    },
    
    saveFormLocally: function(form) {
        const formData = new FormData(form[0]);
        const data = {};
        formData.forEach((value, key) => {
            data[key] = value;
        });
        
        const formId = form.attr('id') || 'form_' + Date.now();
        localStorage.setItem('pmti_offline_' + formId, JSON.stringify({
            data: data,
            timestamp: new Date().toISOString(),
            url: form.attr('action')
        }));
        
        PMTI.showToast('Formulário salvo localmente (offline)', 'warning');
    },
    
    saveCurrentForm: function() {
        const form = $('form').filter(function() {
            return $(this).is(':visible') && $(this).find('input, textarea, select').length > 0;
        }).first();
        
        if (form.length) {
            form.submit();
        } else {
            PMTI.showToast('Nenhum formulário para salvar', 'info');
        }
    },
    
    // API functions
    apiRequest: function(endpoint, method = 'GET', data = null) {
        return new Promise((resolve, reject) => {
            $.ajax({
                url: PMTI.config.apiPrefix + endpoint,
                method: method,
                data: data ? JSON.stringify(data) : null,
                success: resolve,
                error: reject
            });
        });
    },
    
    // Data synchronization
    syncOfflineData: function() {
        const offlineKeys = Object.keys(localStorage).filter(key => key.startsWith('pmti_offline_'));
        
        if (offlineKeys.length === 0) return;
        
        PMTI.showLoading('Sincronizando dados offline...');
        
        offlineKeys.forEach(key => {
            const item = JSON.parse(localStorage.getItem(key));
            
            $.ajax({
                url: item.url,
                method: 'POST',
                data: JSON.stringify(item.data),
                success: function() {
                    localStorage.removeItem(key);
                }
            });
        });
        
        setTimeout(() => {
            PMTI.hideLoading();
            PMTI.showToast('Dados sincronizados com sucesso', 'success');
        }, 1000);
    },
    
    // Notification functions
    checkNewNotifications: function() {
        if (!PMTI.state.isOnline) return;
        
        $.ajax({
            url: '/api/notifications/unread-count',
            method: 'GET',
            success: function(count) {
                const currentCount = PMTI.state.notifications.length;
                if (count > currentCount) {
                    PMTI.showNotification('Nova notificação', 'Você tem ' + (count - currentCount) + ' novas notificações');
                    PMTI.state.notifications = Array(count).fill(null);
                }
            }
        });
    },
    
    showNotification: function(title, message) {
        // Desktop notification
        if (Notification.permission === 'granted') {
            new Notification(title, {
                body: message,
                icon: '/static/img/logo.png'
            });
        }
        
        // In-app toast
        PMTI.showToast(message, 'info');
    },
    
    // Error handling
    handleAjaxError: function(xhr, status, error) {
        console.error('AJAX Error:', status, error);
        
        let message = 'Erro na requisição';
        
        switch (xhr.status) {
            case 401:
                message = 'Sessão expirada. Redirecionando para login...';
                setTimeout(() => {
                    window.location.href = '/auth/login?next=' + encodeURIComponent(window.location.pathname);
                }, 2000);
                break;
            case 403:
                message = 'Acesso negado. Permissões insuficientes.';
                break;
            case 404:
                message = 'Recurso não encontrado.';
                break;
            case 422:
                message = 'Dados inválidos. Verifique os campos do formulário.';
                // Show validation errors
                if (xhr.responseJSON && xhr.responseJSON.errors) {
                    Object.entries(xhr.responseJSON.errors).forEach(([field, errors]) => {
                        const input = $(`[name="${field}"]`);
                        if (input.length) {
                            input.addClass('is-invalid');
                            input.siblings('.invalid-feedback').remove();
                            input.after(`<div class="invalid-feedback">${errors.join(', ')}</div>`);
                        }
                    });
                }
                break;
            case 429:
                message = 'Muitas requisições. Por favor, aguarde.';
                break;
            case 500:
                message = 'Erro interno do servidor. Tente novamente mais tarde.';
                break;
        }
        
        PMTI.showToast(message, 'error', 5000);
    },
    
    // Update check
    checkForUpdates: function() {
        if (!PMTI.state.isOnline) return;
        
        // Check once per day
        const lastCheck = localStorage.getItem('pmti_last_update_check');
        const now = Date.now();
        
        if (!lastCheck || (now - parseInt(lastCheck)) > 86400000) {
            $.ajax({
                url: '/api/version',
                method: 'GET',
                success: function(response) {
                    localStorage.setItem('pmti_last_update_check', now.toString());
                    
                    const currentVersion = PMTI.config.appVersion || '4.0.0';
                    if (response.version !== currentVersion) {
                        PMTI.showToast('Nova versão disponível: ' + response.version, 'info', 10000);
                    }
                }
            });
        }
    },
    
    // Resize handling
    handleResize: function() {
        // Update DataTables if window width changes significantly
        if (typeof $.fn.DataTable !== 'undefined') {
            $('.data-table').DataTable().columns.adjust().responsive.recalc();
        }
    },
    
    // Export data
    exportData: function(format = 'excel', endpoint, filters = {}) {
        PMTI.showLoading('Exportando dados...');
        
        const params = new URLSearchParams({
            format: format,
            ...filters
        });
        
        window.location.href = endpoint + '?' + params.toString();
        
        setTimeout(() => PMTI.hideLoading(), 1000);
    },
    
    // Import data
    importData: function(file, endpoint) {
        const formData = new FormData();
        formData.append('file', file);
        
        return new Promise((resolve, reject) => {
            $.ajax({
                url: endpoint,
                method: 'POST',
                data: formData,
                processData: false,
                contentType: false,
                success: resolve,
                error: reject
            });
        });
    },
    
    // Chart helpers
    createChart: function(canvasId, type, data, options = {}) {
        const ctx = document.getElementById(canvasId);
        if (!ctx) return null;
        
        const defaultOptions = {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'top',
                },
                tooltip: {
                    mode: 'index',
                    intersect: false
                }
            }
        };
        
        const chartOptions = { ...defaultOptions, ...options };
        
        return new Chart(ctx, {
            type: type,
            data: data,
            options: chartOptions
        });
    },
    
    // URL helpers
    updateUrlParams: function(params) {
        const url = new URL(window.location);
        Object.entries(params).forEach(([key, value]) => {
            if (value === null || value === undefined || value === '') {
                url.searchParams.delete(key);
            } else {
                url.searchParams.set(key, value);
            }
        });
        window.history.replaceState({}, '', url);
    },
    
    getUrlParam: function(param) {
        const urlParams = new URLSearchParams(window.location.search);
        return urlParams.get(param);
    },
    
    // Local storage helpers
    setLocalData: function(key, data, ttl = null) {
        const item = {
            data: data,
            timestamp: new Date().toISOString()
        };
        
        if (ttl) {
            item.expires = Date.now() + ttl;
        }
        
        localStorage.setItem('pmti_' + key, JSON.stringify(item));
    },
    
    getLocalData: function(key) {
        const itemStr = localStorage.getItem('pmti_' + key);
        if (!itemStr) return null;
        
        const item = JSON.parse(itemStr);
        
        if (item.expires && Date.now() > item.expires) {
            localStorage.removeItem('pmti_' + key);
            return null;
        }
        
        return item.data;
    },
    
    // Session helpers
    startSessionTimer: function(timeoutMinutes = 20) {
        let timer;
        
        const resetTimer = function() {
            clearTimeout(timer);
            timer = setTimeout(() => {
                PMTI.showToast('Sua sessão irá expirar em breve', 'warning');
            }, (timeoutMinutes - 1) * 60000);
        };
        
        // Reset timer on user activity
        ['mousedown', 'keydown', 'scroll'].forEach(event => {
            document.addEventListener(event, resetTimer, { passive: true });
        });
        
        resetTimer();
    },
    
    // Print helpers
    printElement: function(elementId) {
        const printContent = document.getElementById(elementId).innerHTML;
        const originalContent = document.body.innerHTML;
        
        document.body.innerHTML = `
            <!DOCTYPE html>
            <html>
            <head>
                <title>Print</title>
                <style>
                    @media print {
                        @page { margin: 0; }
                        body { margin: 1.6cm; }
                    }
                </style>
            </head>
            <body>
                ${printContent}
                <script>
                    window.onload = function() {
                        window.print();
                        window.onafterprint = function() {
                            window.history.back();
                        }
                    }
                <\/script>
            </body>
            </html>
        `;
        
        window.print();
        document.body.innerHTML = originalContent;
        window.location.reload();
    }
};

// Initialize when DOM is ready
$(document).ready(function() {
    PMTI.init();
});

// Make PMTI available globally
window.PMTI = PMTI;

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = PMTI;
}