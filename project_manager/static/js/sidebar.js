/**
 * Sidebar JavaScript
 */

class SidebarManager {
    constructor() {
        this.sidebar = document.getElementById('sidebar');
        this.sidebarToggle = document.getElementById('sidebarToggle');
        this.mainContent = document.querySelector('.main-content');
        this.initialized = false;
    }

    init() {
        if (this.initialized) return;
        
        // Load saved sidebar state
        this.loadState();
        
        // Setup event listeners
        this.setupEventListeners();
        
        // Setup responsive behavior
        this.setupResponsive();
        
        this.initialized = true;
    }

    loadState() {
        const savedState = localStorage.getItem('sidebar-state');
        const isMobile = window.innerWidth < 992;
        
        if (savedState === 'collapsed' && !isMobile) {
            this.collapse();
        } else if (savedState === 'expanded' && !isMobile) {
            this.expand();
        } else {
            // Default to expanded on desktop, collapsed on mobile
            if (isMobile) {
                this.collapse();
            } else {
                this.expand();
            }
        }
    }

    setupEventListeners() {
        // Toggle sidebar
        if (this.sidebarToggle) {
            this.sidebarToggle.addEventListener('click', () => this.toggle());
        }

        // Close sidebar when clicking outside on mobile
        document.addEventListener('click', (e) => {
            if (window.innerWidth < 992 && 
                !this.sidebar.contains(e.target) && 
                !e.target.closest('.navbar-toggler')) {
                this.collapse();
            }
        });

        // Handle window resize
        window.addEventListener('resize', () => this.handleResize());
    }

    setupResponsive() {
        this.handleResize();
    }

    handleResize() {
        const isMobile = window.innerWidth < 992;
        
        if (isMobile) {
            this.sidebar.classList.add('mobile');
            this.collapse();
        } else {
            this.sidebar.classList.remove('mobile');
            // Restore saved state on desktop
            const savedState = localStorage.getItem('sidebar-state');
            if (savedState === 'collapsed') {
                this.collapse();
            } else {
                this.expand();
            }
        }
    }

    toggle() {
        if (this.sidebar.classList.contains('collapsed')) {
            this.expand();
        } else {
            this.collapse();
        }
    }

    expand() {
        this.sidebar.classList.remove('collapsed');
        document.documentElement.setAttribute('data-sidebar', 'expanded');
        
        // Update localStorage
        if (window.innerWidth >= 992) {
            localStorage.setItem('sidebar-state', 'expanded');
        }
        
        // Dispatch custom event
        this.dispatchEvent('sidebar:expanded');
    }

    collapse() {
        this.sidebar.classList.add('collapsed');
        document.documentElement.setAttribute('data-sidebar', 'collapsed');
        
        // Update localStorage
        if (window.innerWidth >= 992) {
            localStorage.setItem('sidebar-state', 'collapsed');
        }
        
        // Dispatch custom event
        this.dispatchEvent('sidebar:collapsed');
    }

    show() {
        this.sidebar.classList.add('show');
        document.body.style.overflow = 'hidden';
    }

    hide() {
        this.sidebar.classList.remove('show');
        document.body.style.overflow = '';
    }

    dispatchEvent(eventName) {
        const event = new CustomEvent(eventName, {
            detail: { collapsed: this.sidebar.classList.contains('collapsed') }
        });
        document.dispatchEvent(event);
    }

    // Public methods
    isCollapsed() {
        return this.sidebar.classList.contains('collapsed');
    }

    isExpanded() {
        return !this.sidebar.classList.contains('collapsed');
    }

    getState() {
        return this.isCollapsed() ? 'collapsed' : 'expanded';
    }
}

// Initialize sidebar when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.Sidebar = new SidebarManager();
    window.Sidebar.init();
});

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = SidebarManager;
}