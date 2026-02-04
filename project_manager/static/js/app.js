// static/js/app.js

// Project Manager TI - Custom JavaScript

$(document).ready(function() {
    // Initialize tooltips
    $('[data-bs-toggle="tooltip"]').tooltip();
    
    // Initialize popovers
    $('[data-bs-toggle="popover"]').popover();
    
    // Auto-dismiss alerts after 5 seconds
    setTimeout(function() {
        $('.alert:not(.alert-permanent)').alert('close');
    }, 5000);
    
    // Confirm delete actions
    $('.confirm-delete').on('click', function(e) {
        if (!confirm('Tem certeza que deseja excluir este item?\nEsta ação não pode ser desfeita.')) {
            e.preventDefault();
            e.stopPropagation();
            return false;
        }
    });
    
    // Form validation enhancement
    $('form.needs-validation').on('submit', function(e) {
        if (!this.checkValidity()) {
            e.preventDefault();
            e.stopPropagation();
        }
        $(this).addClass('was-validated');
    });
    
    // Real-time character counter for textareas
    $('textarea[maxlength]').each(function() {
        const maxLength = $(this).attr('maxlength');
        const counterId = $(this).attr('id') + '-counter';
        const counter = $(`<small class="form-text text-muted float-end"><span id="${counterId}">${maxLength}</span> caracteres restantes</small>`);
        $(this).after(counter);
        
        $(this).on('input', function() {
            const remaining = maxLength - $(this).val().length;
            const counterElement = $('#' + counterId);
            counterElement.text(remaining);
            
            if (remaining < 0) {
                counterElement.addClass('text-danger');
            } else if (remaining < 20) {
                counterElement.addClass('text-warning');
            } else {
                counterElement.removeClass('text-danger text-warning');
            }
        }).trigger('input');
    });
    
    // Copy to clipboard functionality
    $('.copy-to-clipboard').on('click', function(e) {
        e.preventDefault();
        const text = $(this).attr('data-copy') || $(this).text();
        const tempInput = $('<textarea>');
        $('body').append(tempInput);
        tempInput.val(text).select();
        document.execCommand('copy');
        tempInput.remove();
        
        // Show feedback
        const originalText = $(this).html();
        $(this).html('<i class="fas fa-check me-1"></i>Copiado!');
        setTimeout(() => {
            $(this).html(originalText);
        }, 2000);
    });
    
    // Toggle password visibility
    $('.toggle-password').on('click', function(e) {
        e.preventDefault();
        const input = $(this).closest('.input-group').find('input');
        const type = input.attr('type') === 'password' ? 'text' : 'password';
        input.attr('type', type);
        $(this).find('i').toggleClass('fa-eye fa-eye-slash');
    });
    
    // Auto-hide success messages on form submission
    $('form').on('submit', function() {
        setTimeout(() => {
            $('.alert-success').alert('close');
        }, 3000);
    });
    
    // Sidebar toggle for mobile
    $('#sidebarToggle').on('click', function() {
        $('.sidebar').toggleClass('collapsed');
    });
    
    // Initialize charts if Chart.js is available
    if (typeof Chart !== 'undefined') {
        initializeCharts();
    }
    
    // Initialize datepickers if available
    if ($.fn.datepicker) {
        $('.datepicker').datepicker({
            format: 'dd/mm/yyyy',
            language: 'pt-BR',
            autoclose: true,
            todayHighlight: true
        });
    }
});

// Chart initialization
function initializeCharts() {
    // Find all canvas elements with data-chart attribute
    $('canvas[data-chart]').each(function() {
        const canvas = $(this)[0];
        const chartType = $(this).data('chart-type') || 'bar';
        const chartData = $(this).data('chart-data');
        const chartOptions = $(this).data('chart-options') || {};
        
        if (chartData) {
            new Chart(canvas, {
                type: chartType,
                data: chartData,
                options: chartOptions
            });
        }
    });
}

// Utility function for AJAX loading
function loadContent(url, container, callback) {
    $(container).addClass('loading');
    $.ajax({
        url: url,
        method: 'GET',
        success: function(data) {
            $(container).html(data).removeClass('loading');
            if (callback) callback();
        },
        error: function(xhr, status, error) {
            $(container).html(
                '<div class="alert alert-danger">Erro ao carregar conteúdo: ' + error + '</div>'
            ).removeClass('loading');
        }
    });
}

// Debounce function for performance
function debounce(func, wait, immediate) {
    let timeout;
    return function() {
        const context = this, args = arguments;
        const later = function() {
            timeout = null;
            if (!immediate) func.apply(context, args);
        };
        const callNow = immediate && !timeout;
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
        if (callNow) func.apply(context, args);
    };
}

// Format date function
function formatDate(date, format = 'pt-BR') {
    if (!date) return '';
    const d = new Date(date);
    if (format === 'pt-BR') {
        return d.toLocaleDateString('pt-BR');
    }
    return d.toLocaleDateString();
}

// Format currency
function formatCurrency(value, currency = 'BRL') {
    return new Intl.NumberFormat('pt-BR', {
        style: 'currency',
        currency: currency
    }).format(value);
}

// Export to CSV
function exportToCSV(filename, rows) {
    let csvContent = "data:text/csv;charset=utf-8,";
    
    rows.forEach(function(rowArray) {
        let row = rowArray.map(function(cell) {
            return '"' + (cell || '').toString().replace(/"/g, '""') + '"';
        }).join(",");
        csvContent += row + "\r\n";
    });
    
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement("a");
    link.setAttribute("href", encodedUri);
    link.setAttribute("download", filename);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}

// Get CSRF token for AJAX requests
function getCSRFToken() {
    return $('meta[name="csrf-token"]').attr('content') || '';
}

// Global error handler
window.addEventListener('error', function(e) {
    console.error('Global error:', e.error);
    
    // Don't show errors in production
    if (window.location.hostname !== 'localhost' && !window.location.hostname.includes('127.0.0.1')) {
        return;
    }
    
    // Show error in development
    if (!$('#global-error-alert').length) {
        const alert = $(
            '<div id="global-error-alert" class="alert alert-danger alert-dismissible fade show fixed-top m-3" role="alert">' +
            '<strong>Erro JavaScript:</strong> ' + e.message + '<br>' +
            'Arquivo: ' + e.filename + ' (linha: ' + e.lineno + ')' +
            '<button type="button" class="btn-close" data-bs-dismiss="alert"></button>' +
            '</div>'
        );
        $('body').append(alert);
        
        setTimeout(() => {
            $('#global-error-alert').alert('close');
        }, 10000);
    }
});

// Theme management
const ThemeManager = {
    current: 'light',
    
    init: function() {
        this.current = localStorage.getItem('theme') || 'light';
        this.applyTheme();
    },
    
    toggle: function() {
        this.current = this.current === 'light' ? 'dark' : 'light';
        localStorage.setItem('theme', this.current);
        this.applyTheme();
        
        // Send to server
        $.ajax({
            url: '/set-theme',
            method: 'POST',
            data: { theme: this.current },
            headers: { 'X-CSRFToken': getCSRFToken() }
        });
    },
    
    applyTheme: function() {
        $('html').attr('data-bs-theme', this.current);
        $('.theme-icon').toggleClass('fa-sun fa-moon');
    }
};

// Initialize theme manager
ThemeManager.init();