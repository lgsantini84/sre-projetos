/**
 * Project Manager TI - Professional JavaScript
 * Recursos avançados e interações modernas
 */

(function() {
    'use strict';

    // ========== INICIALIZAÇÃO ==========
    document.addEventListener('DOMContentLoaded', function() {
        initializeAnimations();
        initializeBackToTop();
        initializeToasts();
        initializeImagePreviews();
        initializeSmoothScroll();
        initializeTableFeatures();
        initializeSearchHighlight();
        initializeProgressBars();
    });

    // ========== ANIMAÇÕES DE ENTRADA ==========
    function initializeAnimations() {
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('fade-in');
                    observer.unobserve(entry.target);
                }
            });
        }, {
            threshold: 0.1
        });

        // Animar cards
        document.querySelectorAll('.card').forEach(card => {
            observer.observe(card);
        });
    }

    // ========== BOTÃO VOLTAR AO TOPO ==========
    function initializeBackToTop() {
        const backToTopBtn = document.createElement('button');
        backToTopBtn.id = 'btn-back-to-top';
        backToTopBtn.className = 'btn btn-primary rounded-circle';
        backToTopBtn.innerHTML = '<i class="bi bi-arrow-up"></i>';
        backToTopBtn.title = 'Voltar ao topo';
        document.body.appendChild(backToTopBtn);

        // Mostrar/ocultar botão
        window.addEventListener('scroll', () => {
            if (window.pageYOffset > 300) {
                backToTopBtn.style.display = 'block';
            } else {
                backToTopBtn.style.display = 'none';
            }
        });

        // Scroll suave ao topo
        backToTopBtn.addEventListener('click', () => {
            window.scrollTo({
                top: 0,
                behavior: 'smooth'
            });
        });
    }

    // ========== TOAST NOTIFICATIONS ==========
    function initializeToasts() {
        window.showToast = function(message, type = 'info', duration = 3000) {
            const toastContainer = document.querySelector('.toast-container') || createToastContainer();

            const toast = document.createElement('div');
            toast.className = `toast align-items-center text-bg-${type} border-0`;
            toast.setAttribute('role', 'alert');
            toast.setAttribute('aria-live', 'assertive');
            toast.setAttribute('aria-atomic', 'true');

            toast.innerHTML = `
                <div class="d-flex">
                    <div class="toast-body">${message}</div>
                    <button type="button" class="btn-close btn-close-white me-2 m-auto"
                            data-bs-dismiss="toast"></button>
                </div>
            `;

            toastContainer.appendChild(toast);

            const bsToast = new bootstrap.Toast(toast, { delay: duration });
            bsToast.show();

            toast.addEventListener('hidden.bs.toast', () => {
                toast.remove();
            });
        };

        function createToastContainer() {
            const container = document.createElement('div');
            container.className = 'toast-container position-fixed top-0 end-0 p-3';
            container.style.zIndex = '9999';
            document.body.appendChild(container);
            return container;
        }
    }

    // ========== PREVIEW DE IMAGENS ==========
    function initializeImagePreviews() {
        document.querySelectorAll('input[type="file"][accept*="image"]').forEach(input => {
            input.addEventListener('change', function(e) {
                const file = e.target.files[0];
                if (file && file.type.startsWith('image/')) {
                    const reader = new FileReader();
                    reader.onload = function(event) {
                        let preview = input.nextElementSibling;
                        if (!preview || !preview.classList.contains('image-preview')) {
                            preview = document.createElement('img');
                            preview.className = 'image-preview mt-2 rounded';
                            preview.style.maxWidth = '200px';
                            preview.style.maxHeight = '200px';
                            input.parentNode.insertBefore(preview, input.nextSibling);
                        }
                        preview.src = event.target.result;
                    };
                    reader.readAsDataURL(file);
                }
            });
        });
    }

    // ========== SMOOTH SCROLL ==========
    function initializeSmoothScroll() {
        document.querySelectorAll('a[href^="#"]').forEach(anchor => {
            anchor.addEventListener('click', function(e) {
                const targetId = this.getAttribute('href');
                if (targetId === '#') return;

                const target = document.querySelector(targetId);
                if (target) {
                    e.preventDefault();
                    target.scrollIntoView({
                        behavior: 'smooth',
                        block: 'start'
                    });
                }
            });
        });
    }

    // ========== TABELAS APRIMORADAS ==========
    function initializeTableFeatures() {
        // Ordenação de tabelas
        document.querySelectorAll('table.sortable th').forEach(header => {
            if (!header.classList.contains('no-sort')) {
                header.style.cursor = 'pointer';
                header.innerHTML += ' <i class="bi bi-arrow-down-up ms-1"></i>';

                header.addEventListener('click', function() {
                    sortTable(header);
                });
            }
        });

        // Filtro de tabelas
        document.querySelectorAll('input[data-table-filter]').forEach(input => {
            const table = document.querySelector(input.dataset.tableFilter);
            if (table) {
                input.addEventListener('keyup', function() {
                    filterTable(table, this.value.toLowerCase());
                });
            }
        });
    }

    function sortTable(header) {
        const table = header.closest('table');
        const tbody = table.querySelector('tbody');
        const index = Array.from(header.parentNode.children).indexOf(header);
        const rows = Array.from(tbody.querySelectorAll('tr'));

        // Toggle sort direction
        const isAscending = header.classList.toggle('sort-asc');
        header.parentNode.querySelectorAll('th').forEach(th => {
            if (th !== header) th.classList.remove('sort-asc', 'sort-desc');
        });

        if (isAscending) {
            header.classList.remove('sort-desc');
        } else {
            header.classList.add('sort-desc');
        }

        // Sort rows
        rows.sort((a, b) => {
            const aText = a.children[index].textContent.trim();
            const bText = b.children[index].textContent.trim();

            // Try numeric comparison
            const aNum = parseFloat(aText.replace(/[^\d.-]/g, ''));
            const bNum = parseFloat(bText.replace(/[^\d.-]/g, ''));

            if (!isNaN(aNum) && !isNaN(bNum)) {
                return isAscending ? aNum - bNum : bNum - aNum;
            }

            // String comparison
            return isAscending
                ? aText.localeCompare(bText)
                : bText.localeCompare(aText);
        });

        // Reorder rows
        rows.forEach(row => tbody.appendChild(row));
    }

    function filterTable(table, query) {
        const rows = table.querySelectorAll('tbody tr');
        rows.forEach(row => {
            const text = row.textContent.toLowerCase();
            row.style.display = text.includes(query) ? '' : 'none';
        });
    }

    // ========== HIGHLIGHT DE BUSCA ==========
    function initializeSearchHighlight() {
        window.highlightText = function(query) {
            const content = document.querySelector('.content-area') || document.body;
            const regex = new RegExp(query, 'gi');

            // Remove highlights anteriores
            content.querySelectorAll('.highlight').forEach(el => {
                el.outerHTML = el.textContent;
            });

            if (!query) return;

            // Adiciona novos highlights
            walkTextNodes(content, (node) => {
                if (regex.test(node.textContent)) {
                    const span = document.createElement('span');
                    span.innerHTML = node.textContent.replace(regex,
                        match => `<mark class="highlight">${match}</mark>`
                    );
                    node.parentNode.replaceChild(span, node);
                }
            });
        };

        function walkTextNodes(node, callback) {
            if (node.nodeType === 3) {
                callback(node);
            } else {
                node.childNodes.forEach(child => walkTextNodes(child, callback));
            }
        }
    }

    // ========== PROGRESS BARS ANIMADAS ==========
    function initializeProgressBars() {
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    const progressBar = entry.target;
                    const targetWidth = progressBar.getAttribute('aria-valuenow');
                    animateProgressBar(progressBar, targetWidth);
                    observer.unobserve(progressBar);
                }
            });
        });

        document.querySelectorAll('.progress-bar').forEach(bar => {
            bar.style.width = '0%';
            observer.observe(bar);
        });
    }

    function animateProgressBar(bar, targetWidth) {
        let currentWidth = 0;
        const increment = targetWidth / 50;

        const animation = setInterval(() => {
            currentWidth += increment;
            if (currentWidth >= targetWidth) {
                currentWidth = targetWidth;
                clearInterval(animation);
            }
            bar.style.width = currentWidth + '%';
            bar.textContent = Math.round(currentWidth) + '%';
        }, 20);
    }

    // ========== UTILITÁRIOS GLOBAIS ==========

    // Copiar para clipboard
    window.copyToClipboard = function(text) {
        if (navigator.clipboard) {
            navigator.clipboard.writeText(text).then(() => {
                showToast('Copiado para área de transferência!', 'success', 2000);
            });
        } else {
            // Fallback
            const textarea = document.createElement('textarea');
            textarea.value = text;
            document.body.appendChild(textarea);
            textarea.select();
            document.execCommand('copy');
            document.body.removeChild(textarea);
            showToast('Copiado!', 'success', 2000);
        }
    };

    // Confirmar ação
    window.confirmAction = function(message, callback) {
        if (confirm(message || 'Tem certeza?')) {
            callback();
        }
    };

    // Loading overlay
    window.showLoading = function(message = 'Carregando...') {
        let overlay = document.querySelector('.spinner-overlay');
        if (!overlay) {
            overlay = document.createElement('div');
            overlay.className = 'spinner-overlay';
            overlay.innerHTML = `
                <div class="text-center">
                    <div class="spinner-border text-light spinner-border-custom" role="status">
                        <span class="visually-hidden">Carregando...</span>
                    </div>
                    <p class="text-white mt-3">${message}</p>
                </div>
            `;
            document.body.appendChild(overlay);
        }
    };

    window.hideLoading = function() {
        const overlay = document.querySelector('.spinner-overlay');
        if (overlay) {
            overlay.remove();
        }
    };

    // ========== AJAX HELPERS ==========
    window.ajaxRequest = function(url, options = {}) {
        showLoading(options.loadingMessage || 'Processando...');

        const defaultOptions = {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
                'X-Requested-With': 'XMLHttpRequest'
            }
        };

        // Get CSRF token
        const csrfToken = document.querySelector('meta[name="csrf-token"]');
        if (csrfToken) {
            defaultOptions.headers['X-CSRFToken'] = csrfToken.content;
        }

        return fetch(url, { ...defaultOptions, ...options })
            .then(response => {
                if (!response.ok) {
                    throw new Error(`HTTP error! status: ${response.status}`);
                }
                return response.json();
            })
            .then(data => {
                hideLoading();
                return data;
            })
            .catch(error => {
                hideLoading();
                showToast('Erro: ' + error.message, 'danger', 5000);
                throw error;
            });
    };

})();
