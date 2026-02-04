"""
Application Factory para Project Manager TI
"""
import os
import logging
from logging.handlers import RotatingFileHandler
from flask import Flask, request, g, render_template, current_app, session
from datetime import datetime, timedelta
from flask_login import login_required

from project_manager.extensions import (
    db, login_manager, csrf, migrate, 
    limiter, cache, mail
)

def create_app(config_name=None):
    """Factory function para criar a aplicação Flask"""
    
    # Criar instância da aplicação
    app = Flask(__name__,
                template_folder='templates',
                static_folder='static',
                static_url_path='/static')
    
    # Carregar configuração
    if config_name is None:
        config_name = os.environ.get('FLASK_CONFIG', 'development')
    
    from config import config
    
    if config_name not in config:
        config_name = 'development'
    
    app.config.from_object(config[config_name])
    config[config_name].init_app(app)
    
    # Configurações adicionais para sessão
    app.config['SESSION_COOKIE_NAME'] = 'project_manager_session'
    app.config['SESSION_COOKIE_DOMAIN'] = None
    app.config['SESSION_COOKIE_PATH'] = None
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SECURE'] = False  # True apenas em produção com HTTPS
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
    app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=8)
    
    # Configurações do Flask-Login
    app.config['REMEMBER_COOKIE_NAME'] = 'project_manager_remember'
    app.config['REMEMBER_COOKIE_DURATION'] = timedelta(days=30)
    app.config['REMEMBER_COOKIE_HTTPONLY'] = True
    app.config['REMEMBER_COOKIE_SECURE'] = False
    
    # Configurações de segurança
    app.config['SECRET_KEY'] = app.config.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    
    # Inicializar extensões
    initialize_extensions(app)
    
    # Registrar blueprints
    register_blueprints(app)
    
    # Registrar handlers de erro
    register_error_handlers(app)
    
    # Registrar context processors
    register_context_processors(app)
    
    # Registrar template filters
    register_template_filters(app)
    
    # Request hooks
    register_request_hooks(app)
    
    # Configurar logging
    configure_logging(app)
    
    app.logger.info(f'🚀 {app.config["APP_NAME"]} v{app.config["APP_VERSION"]} iniciado')
    
    return app


def initialize_extensions(app):
    """Inicializar todas as extensões Flask"""
    
    # Database
    db.init_app(app)
    
    # Flask-Login - Configurar PRIMEIRO
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Por favor, faça login para acessar esta página.'
    login_manager.login_message_category = 'warning'
    login_manager.session_protection = "basic"  # Use "basic" para desenvolvimento
    
    # User loader com logging
    from project_manager.models.core import User
    
    @login_manager.user_loader
    def load_user(user_id):
        """Carregar usuário do banco de dados"""
        try:
            app.logger.debug(f'🔍 User loader chamado com ID: {user_id}')
            user = User.query.get(int(user_id))
            if user:
                app.logger.debug(f'✅ Usuário carregado: {user.username} (ID: {user.id})')
                app.logger.debug(f'   is_active: {user.is_active}, is_verified: {user.is_verified}')
            else:
                app.logger.warning(f'❌ Usuário não encontrado para ID: {user_id}')
            return user
        except Exception as e:
            app.logger.error(f'💥 Erro no user_loader: {e}')
            import traceback
            traceback.print_exc()
            return None
    
    @login_manager.unauthorized_handler
    def unauthorized():
        """Handler para acesso não autorizado"""
        app.logger.warning('🚫 Acesso não autorizado - redirecionando para login')
        from flask import redirect, url_for
        return redirect(url_for('auth.login', next=request.url))
    
    # Flask-WTF CSRF
    # CSRF sempre habilitado por segurança (desabilitar apenas em config se necessário)
    csrf.init_app(app)
    if app.config.get('WTF_CSRF_ENABLED', True):
        app.logger.info('🔒 CSRF ativado')
    else:
        app.logger.warning('⚠️ CSRF desabilitado (verifique configuração de segurança)')
    
    # Verificar se a chave secreta está configurada
    if not app.config.get('SECRET_KEY') or app.config['SECRET_KEY'] == 'dev-secret-key-change-in-production':
        app.logger.warning('⚠️ SECRET_KEY usando valor padrão de desenvolvimento!')
        app.logger.warning('   Configure SECRET_KEY no arquivo .env para produção')
    
    # Flask-Migrate
    migrate.init_app(app, db, directory='migrations')
    
    # Flask-Limiter (só em produção)
    if not app.debug:
        limiter.init_app(app)
    
    # Flask-Caching
    cache.init_app(app)
    
    # Flask-Mail
    mail.init_app(app)
    
    app.logger.info('✅ Extensões inicializadas')


def register_blueprints(app):
    """Registrar todos os blueprints da aplicação"""
    
    try:
        # Tentar importar blueprints principais
        from project_manager.blueprints.auth.routes import auth_bp
        from project_manager.blueprints.main.routes import main_bp
        
        # Registrar blueprints principais
        app.register_blueprint(auth_bp, url_prefix='/auth')
        app.register_blueprint(main_bp)
        
        app.logger.info('✅ Blueprints auth e main registrados')
        
    except ImportError as e:
        app.logger.error(f'❌ Erro ao importar blueprints auth/main: {e}')
        # Usar fallback
        try:
            from project_manager.blueprints import register_blueprints as register_fallback
            register_fallback(app)
            app.logger.info('✅ Blueprints de fallback registrados')
        except Exception as e2:
            app.logger.error(f'❌ Erro ao registrar blueprints de fallback: {e2}')
            raise
    
    # Tentar registrar blueprints opcionais com tratamento de erro
    optional_blueprints = [
        ('projects', 'projects_bp', '/projects'),
        ('tasks', 'tasks_bp', '/tasks'),
        ('admin', 'admin_bp', '/admin'),
    ]
    
    for module_name, bp_name, url_prefix in optional_blueprints:
        try:
            # Tentar importação dinâmica
            module = __import__(f'project_manager.blueprints.{module_name}', 
                               fromlist=[bp_name])
            blueprint = getattr(module, bp_name)
            app.register_blueprint(blueprint, url_prefix=url_prefix)
            app.logger.info(f'✅ Blueprint {module_name} registrado')
        except (ImportError, AttributeError) as e:
            app.logger.warning(f'⚠️ Blueprint {module_name} não disponível: {str(e)[:100]}')
            # Criar blueprint básico em tempo de execução
            from flask import Blueprint, flash, redirect, url_for
            from flask_login import login_required  # ADICIONAR ESTA IMPORTAÇÃO
            
            temp_bp = Blueprint(module_name, __name__, template_folder='templates')
            
            @temp_bp.route('/')
            @login_required
            def placeholder():
                flash(f'Funcionalidade {module_name} em desenvolvimento.', 'info')
                return redirect(url_for('main.dashboard'))
            
            app.register_blueprint(temp_bp, url_prefix=url_prefix)
    
    # Registrar blueprint de riscos especificamente
    try:
        from project_manager.blueprints.risks.routes import risks_bp
        app.register_blueprint(risks_bp, url_prefix='/risks')
        app.logger.info('✅ Blueprint risks registrado')
    except ImportError as e:
        app.logger.warning(f'⚠️ Blueprint risks não disponível: {e}')
        # Criar blueprint básico para riscos
        from flask import Blueprint, flash, redirect, url_for
        from flask_login import login_required  # ADICIONAR ESTA IMPORTAÇÃO
        
        risks_temp_bp = Blueprint('risks', __name__, template_folder='templates')
        
        @risks_temp_bp.route('/')
        @login_required
        def list_risks():
            flash('Módulo de riscos em desenvolvimento.', 'info')
            return redirect(url_for('main.dashboard'))
        
        app.register_blueprint(risks_temp_bp, url_prefix='/risks')
    
    # Registrar blueprint de relatórios especificamente
    try:
        from project_manager.blueprints.reports.routes import reports_bp
        app.register_blueprint(reports_bp, url_prefix='/reports')
        app.logger.info('✅ Blueprint reports registrado')
    except ImportError as e:
        app.logger.warning(f'⚠️ Blueprint reports não disponível: {e}')
        # Criar blueprint básico para relatórios
        from flask import Blueprint, flash, redirect, url_for, render_template
        from flask_login import login_required, current_user  # ADICIONAR render_template
        
        reports_temp_bp = Blueprint('reports', __name__, template_folder='templates')
        
        @reports_temp_bp.route('/')
        @login_required
        def list_reports():
            # Verificar permissões
            if current_user.role not in ['admin', 'project_manager']:
                flash('Você não tem permissão para acessar relatórios.', 'danger')
                return redirect(url_for('main.dashboard'))
            
            flash('Módulo de relatórios em desenvolvimento.', 'info')
            return redirect(url_for('main.dashboard'))
        
        # Adicionar rota para dashboard de relatórios
        @reports_temp_bp.route('/dashboard')
        @login_required
        def reports_dashboard():
            if current_user.role not in ['admin', 'project_manager']:
                flash('Você não tem permissão para acessar relatórios.', 'danger')
                return redirect(url_for('main.dashboard'))
            
            return render_template('reports/dashboard.html', 
                                 title='Dashboard de Relatórios')
        
        # Adicionar rota para relatório executivo
        @reports_temp_bp.route('/executive')
        @login_required
        def executive_report():
            if current_user.role not in ['admin', 'project_manager']:
                flash('Você não tem permissão para acessar relatórios executivos.', 'danger')
                return redirect(url_for('main.dashboard'))
            
            return render_template('reports/executive.html', 
                                 title='Relatório Executivo')
        
        app.register_blueprint(reports_temp_bp, url_prefix='/reports')
    
    app.logger.info('✅ Todos os blueprints registrados')


def register_error_handlers(app):
    """Registrar handlers de erro personalizados"""
    
    @app.errorhandler(400)
    def bad_request(error):
        return render_template('errors/400.html'), 400
    
    @app.errorhandler(403)
    def forbidden(error):
        return render_template('errors/403.html'), 403
    
    @app.errorhandler(404)
    def page_not_found(error):
        return render_template('errors/404.html'), 404
    
    @app.errorhandler(405)
    def method_not_allowed(error):
        return render_template('errors/405.html'), 405
    
    @app.errorhandler(413)
    def request_entity_too_large(error):
        return render_template('errors/413.html'), 413
    
    @app.errorhandler(429)
    def too_many_requests(error):
        return render_template('errors/429.html'), 429
    
    @app.errorhandler(500)
    def internal_server_error(error):
        app.logger.error(f'Internal Server Error: {error}', exc_info=True)
        return render_template('errors/500.html'), 500


def register_context_processors(app):
    """Registrar context processors para templates"""
    
    @app.context_processor
    def inject_common():
        from flask_login import current_user
        from project_manager.models.core import SystemSetting
        
        try:
            app_name = SystemSetting.get_setting('app_name', 'Project Manager TI')
            app_version = SystemSetting.get_setting('app_version', '4.0.0')
        except:
            app_name = 'Project Manager TI'
            app_version = '4.0.0'
        
        # Crie um objeto datetime atual
        current_datetime = datetime.now()
        
        return {
            'app_name': app_name,
            'app_version': app_version,
            'current_year': current_datetime.year,
            'current_user': current_user,
            'now': current_datetime,  # Objeto datetime, não função
            'current_date': current_datetime.strftime('%A, %d de %B de %Y'),
            'current_time': current_datetime.strftime('%H:%M'),
            'config': app.config
        }
    
    @app.context_processor
    def inject_csrf():
        """Injeta token CSRF para formulários e AJAX"""
        try:
            from flask_wtf.csrf import generate_csrf
            return {
                'csrf_token_value': generate_csrf(),  # Mude o nome para não conflitar
                'csrf_token': lambda: generate_csrf()  # Ou mantenha como função
            }
        except:
            return {'csrf_token': lambda: ''}


def register_template_filters(app):
    """Registrar filtros customizados para templates"""
    
    try:
        from project_manager.utils.filters import (
            format_date, format_datetime, format_currency,
            truncate, pluralize, time_ago, percentage,
            humanize_filesize, get_status_badge, get_priority_badge,
            json_loads, get_project_health_color, get_task_color
        )
        
        # Filtros de formatação
        app.template_filter('format_date')(format_date)
        app.template_filter('format_datetime')(format_datetime)
        app.template_filter('format_currency')(format_currency)
        app.template_filter('truncate')(truncate)
        app.template_filter('pluralize')(pluralize)
        app.template_filter('time_ago')(time_ago)
        app.template_filter('percentage')(percentage)
        app.template_filter('humanize_filesize')(humanize_filesize)
        app.template_filter('json_loads')(json_loads)
        
        # Filtros de estilo
        app.template_filter('get_status_badge')(get_status_badge)
        app.template_filter('get_priority_badge')(get_priority_badge)
        app.template_filter('get_project_health_color')(get_project_health_color)
        app.template_filter('get_task_color')(get_task_color)
        
        app.logger.info('✅ Filtros de template registrados')
    except ImportError as e:
        app.logger.warning(f'⚠️ Filtros de template não disponíveis: {e}')
        
        # Criar filtros básicos
        @app.template_filter('format_date')
        def format_date_filter(value, format='%d/%m/%Y'):
            if not value:
                return ''
            if isinstance(value, str):
                from datetime import datetime
                value = datetime.strptime(value, '%Y-%m-%d')
            return value.strftime(format)
        
        @app.template_filter('time_ago')
        def time_ago_filter(value):
            if not value:
                return 'Nunca'
            from datetime import datetime
            now = datetime.now()
            diff = now - value
            
            if diff.days > 365:
                return f'{diff.days // 365} ano(s) atrás'
            elif diff.days > 30:
                return f'{diff.days // 30} mês(es) atrás'
            elif diff.days > 0:
                return f'{diff.days} dia(s) atrás'
            elif diff.seconds > 3600:
                return f'{diff.seconds // 3600} hora(s) atrás'
            elif diff.seconds > 60:
                return f'{diff.seconds // 60} minuto(s) atrás'
            else:
                return 'Agora'


def register_request_hooks(app):
    """Registrar hooks de requisição"""
    
    @app.before_request
    def before_request():
        g.start_time = datetime.now()
        g.user = None
        
        # Log de requisições (apenas em desenvolvimento)
        if app.debug:
            app.logger.debug(f'📥 Request: {request.method} {request.path}')
    
    @app.after_request
    def after_request(response):
        # Adicionar headers de segurança
        for header, value in app.config.get('SECURITY_HEADERS', {}).items():
            response.headers[header] = value
        
        # Log de performance
        if hasattr(g, 'start_time'):
            duration = (datetime.now() - g.start_time).total_seconds()
            if duration > 1.0:  # Log apenas para requests lentos
                app.logger.warning(f'🐌 Slow request: {request.path} took {duration:.2f}s')
        
        # Atualizar last_seen para usuários autenticados
        from flask_login import current_user
        if current_user.is_authenticated:
            try:
                from datetime import datetime as dt
                current_user.last_seen = dt.utcnow()
                from project_manager import db
                db.session.commit()
            except Exception as e:
                app.logger.error(f'Erro ao atualizar last_seen: {e}')
        
        return response


def configure_logging(app):
    """Configurar sistema de logging"""
    
    if not app.debug:
        # Configurar logging para produção
        if not os.path.exists('logs'):
            os.makedirs('logs', exist_ok=True)
        
        # Handler para arquivo
        file_handler = RotatingFileHandler(
            'logs/project_manager.log',
            maxBytes=10485760,  # 10MB
            backupCount=10
        )
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s %(levelname)s: %(message)s '
            '[in %(pathname)s:%(lineno)d]'
        ))
        file_handler.setLevel(logging.INFO)
        
        # Adicionar handler ao logger da aplicação
        app.logger.addHandler(file_handler)
        app.logger.setLevel(logging.INFO)
        
        # Configurar logger do werkzeug (acesso)
        werkzeug_logger = logging.getLogger('werkzeug')
        werkzeug_logger.addHandler(file_handler)
        werkzeug_logger.setLevel(logging.INFO)
    else:
        # Log para desenvolvimento
        logging.basicConfig(
            level=logging.DEBUG,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        app.logger.setLevel(logging.DEBUG)


# Variáveis do pacote
__version__ = '4.0.0'
__author__ = 'Project Manager TI Team'
__description__ = 'Sistema profissional de gerenciamento de projetos'