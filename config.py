import os
import secrets
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()

# CORREÇÃO: basedir agora aponta para o diretório raiz do projeto (onde está app.py)
basedir = os.path.abspath(os.getcwd())

class Config:
    """Configuração base completa"""
    BASEDIR = basedir
    
    # Segurança
    SECRET_KEY = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
    WTF_CSRF_ENABLED = True  # IMPORTANTE: Habilitado para segurança
    WTF_CSRF_SECRET_KEY = os.environ.get('CSRF_SECRET_KEY') or secrets.token_hex(32)
    WTF_CSRF_TIME_LIMIT = 3600
    
    # Database - AGORA SALVO NA PASTA 'database'
    # Cria a pasta database automaticamente se não existir
    SQLALCHEMY_DATABASE_URI = (
        os.environ.get("DATABASE_URL")
        or f"sqlite:///{os.path.join(basedir, 'database', 'project_manager.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_size': 10,
        'max_overflow': 20,
        'pool_recycle': 300,
        'pool_pre_ping': True,
        'pool_timeout': 30,
    }
    
    # Session
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    SESSION_COOKIE_NAME = '__Secure-project_manager'
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = False  # True em produção com HTTPS
    SESSION_COOKIE_SAMESITE = 'Lax'
    
    # Remember Me
    REMEMBER_COOKIE_NAME = '__Secure-remember_token'
    REMEMBER_COOKIE_DURATION = timedelta(days=30)
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SECURE = False
    
    # Uploads
    UPLOAD_FOLDER = os.path.join(basedir, 'static/uploads')
    AVATAR_UPLOAD_FOLDER = os.path.join(UPLOAD_FOLDER, 'avatars')
    DOCUMENT_UPLOAD_FOLDER = os.path.join(UPLOAD_FOLDER, 'documents')
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50MB
    
    ALLOWED_EXTENSIONS = {
        'png', 'jpg', 'jpeg', 'gif', 'svg', 'webp',
        'pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx',
        'zip', 'rar', 'txt', 'csv', 'json'
    }
    
    AVATAR_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
    
    # Redis
    REDIS_URL = os.environ.get('REDIS_URL') or 'redis://localhost:6379/0'
    
    # Rate Limiting
    RATELIMIT_ENABLED = True
    RATELIMIT_STORAGE_URL = REDIS_URL
    RATELIMIT_STRATEGY = 'fixed-window'
    RATELIMIT_DEFAULT = ["200 per day", "50 per hour"]
    RATELIMIT_HEADERS_ENABLED = True
    
    # Cache
    CACHE_TYPE = 'RedisCache'
    CACHE_REDIS_URL = REDIS_URL
    CACHE_DEFAULT_TIMEOUT = 300
    CACHE_KEY_PREFIX = 'project_manager_'
    
    # Email
    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', 587))
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'true').lower() == 'true'
    MAIL_USE_SSL = os.environ.get('MAIL_USE_SSL', 'false').lower() == 'true'
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER', 'noreply@projectmanager.com')
    MAIL_MAX_EMAILS = None
    MAIL_ASCII_ATTACHMENTS = False
    
    # Celery (Async Tasks)
    CELERY_BROKER_URL = REDIS_URL
    CELERY_RESULT_BACKEND = REDIS_URL
    CELERY_ACCEPT_CONTENT = ['json']
    CELERY_TASK_SERIALIZER = 'json'
    CELERY_RESULT_SERIALIZER = 'json'
    CELERY_TIMEZONE = 'America/Sao_Paulo'
    
    # Aplicação
    APP_NAME = "Project Manager TI"
    APP_VERSION = "4.0.0"
    APP_DESCRIPTION = "Sistema profissional de gerenciamento de projetos"
    TIMEZONE = "America/Sao_Paulo"
    DEFAULT_LOCALE = 'pt_BR'
    ITEMS_PER_PAGE = 25
    ITEMS_PER_PAGE_OPTIONS = [10, 25, 50, 100]
    
    # Themes
    AVAILABLE_THEMES = ['light', 'dark', 'blue']
    DEFAULT_THEME = 'light'
    
    # Gantt Chart
    GANTT_DEFAULT_ZOOM = "month"
    GANTT_MAX_TASKS = 1000
    GANTT_COLORS = {
        'completed': '#28a745',
        'in_progress': '#007bff',
        'not_started': '#6c757d',
        'on_hold': '#ffc107',
        'cancelled': '#dc3545'
    }
    
    # Reports
    REPORT_TEMPLATES = {
        'project_status': 'Relatório de Status do Projeto',
        'task_progress': 'Relatório de Progresso de Tarefas',
        'resource_allocation': 'Relatório de Alocação de Recursos',
        'risk_assessment': 'Relatório de Avaliação de Riscos',
        'financial': 'Relatório Financeiro'
    }
    
    # Export
    EXPORT_FORMATS = ['pdf', 'excel', 'csv', 'json']
    
    # AI Features
    AI_ENABLED = os.environ.get('AI_ENABLED', 'false').lower() == 'true'
    OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')
    AI_MODEL = 'gpt-3.5-turbo'
    
    # Security Headers
    SECURITY_HEADERS = {
        'X-Content-Type-Options': 'nosniff',
        'X-Frame-Options': 'SAMEORIGIN',
        'X-XSS-Protection': '1; mode=block',
        'Referrer-Policy': 'strict-origin-when-cross-origin'
    }
    
    # Logging
    LOG_LEVEL = 'INFO'
    LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    LOG_FILE = os.path.join(basedir, 'logs/app.log')
    LOG_MAX_BYTES = 10485760  # 10MB
    LOG_BACKUP_COUNT = 10
    
    # Backup
    BACKUP_ENABLED = True
    BACKUP_SCHEDULE = '0 2 * * *'  # 2AM daily
    BACKUP_RETENTION_DAYS = 30
    BACKUP_DIRECTORY = os.path.join(basedir, 'backups')
    
    # API
    API_VERSION = 'v1'
    API_PREFIX = '/api/v1'
    API_RATE_LIMIT = "100 per hour"
    
    @staticmethod
    def init_app(app):
        """Inicialização da aplicação"""
        # Criar pastas necessárias
        folders = [
            'static/uploads/avatars',
            'static/uploads/documents',
            'logs',
            'backups',
            'temp',
            'exports',
            'migrations',
            'database'  # ADICIONADO: pasta para o banco de dados
        ]
        
        for folder in folders:
            path = os.path.join(basedir, folder)
            os.makedirs(path, exist_ok=True)
            app.logger.debug(f'📁 Diretório verificado/criado: {folder}')
        
        # Garantir que o diretório do banco de dados existe
        db_uri = app.config.get('SQLALCHEMY_DATABASE_URI', '')
        if db_uri.startswith('sqlite:///'):
            db_path = db_uri.replace('sqlite:///', '')
            if db_path and db_path != ':memory:':
                db_dir = os.path.dirname(db_path)
                if db_dir and not os.path.exists(db_dir):
                    os.makedirs(db_dir, exist_ok=True)
                    app.logger.info(f'📁 Criado diretório para banco de dados: {db_dir}')
        
        app.logger.info('✅ Pastas do sistema verificadas/criadas')


class DevelopmentConfig(Config):
    """Configuração para desenvolvimento"""
    DEBUG = True
    TESTING = False
    
    # Database
    SQLALCHEMY_ECHO = False
    
    # Session
    SESSION_COOKIE_SECURE = False
    REMEMBER_COOKIE_SECURE = False
    
    # Cache
    CACHE_TYPE = 'SimpleCache'
    CACHE_DEFAULT_TIMEOUT = 60
    
    # Rate Limiting
    RATELIMIT_ENABLED = False
    
    # Email
    MAIL_SUPPRESS_SEND = True
    
    # Logging
    LOG_LEVEL = 'DEBUG'
    
    # Debug Toolbar
    DEBUG_TB_ENABLED = True
    DEBUG_TB_INTERCEPT_REDIRECTS = False
    
    @classmethod
    def init_app(cls, app):
        Config.init_app(app)
        app.logger.setLevel('DEBUG')
        app.logger.info('🔧 Modo de desenvolvimento ativado')


class TestingConfig(Config):
    """Configuração para testes"""
    TESTING = True
    DEBUG = False
    
    # Database
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    
    # Security
    WTF_CSRF_ENABLED = False
    SECRET_KEY = 'testing-secret-key'
    
    # Cache
    CACHE_TYPE = 'NullCache'
    
    # Rate Limiting
    RATELIMIT_ENABLED = False
    
    # Email
    MAIL_SUPPRESS_SEND = True
    
    # Logging
    LOG_LEVEL = 'CRITICAL'
    
    @classmethod
    def init_app(cls, app):
        Config.init_app(app)


class ProductionConfig(Config):
    """Configuração para produção"""
    DEBUG = False
    TESTING = False
    
    # Security máxima
    SESSION_COOKIE_SECURE = True
    REMEMBER_COOKIE_SECURE = True
    SESSION_COOKIE_SAMESITE = 'Strict'
    
    # Database de produção
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        f'sqlite:///{os.path.join(basedir, "database", "project_manager_prod.db")}'
    
    # Cache Redis
    CACHE_TYPE = 'RedisCache'
    CACHE_REDIS_URL = os.environ.get('REDIS_URL')
    
    # Rate limiting mais restritivo
    RATELIMIT_DEFAULT = ["100 per day", "20 per hour"]
    
    # Logging para produção
    LOG_LEVEL = 'WARNING'
    
    # Security headers completos
    SECURITY_HEADERS = {
        'X-Content-Type-Options': 'nosniff',
        'X-Frame-Options': 'SAMEORIGIN',
        'X-XSS-Protection': '1; mode=block',
        'Strict-Transport-Security': 'max-age=31536000; includeSubDomains',
        'Content-Security-Policy': "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; font-src 'self' data:; connect-src 'self';",
        'Referrer-Policy': 'strict-origin-when-cross-origin',
        'Permissions-Policy': 'camera=(), microphone=(), geolocation=()'
    }
    
    @classmethod
    def init_app(cls, app):
        Config.init_app(app)
        
        # Configurar logging para produção
        import logging
        from logging.handlers import RotatingFileHandler, SMTPHandler
        
        # File handler
        file_handler = RotatingFileHandler(
            cls.LOG_FILE,
            maxBytes=cls.LOG_MAX_BYTES,
            backupCount=cls.LOG_BACKUP_COUNT
        )
        file_handler.setFormatter(logging.Formatter(cls.LOG_FORMAT))
        file_handler.setLevel(getattr(logging, cls.LOG_LEVEL))
        app.logger.addHandler(file_handler)
        
        # Email handler para erros críticos
        if cls.MAIL_SERVER and cls.MAIL_USERNAME and cls.MAIL_PASSWORD:
            credentials = (cls.MAIL_USERNAME, cls.MAIL_PASSWORD)
            secure = () if cls.MAIL_USE_TLS else None
            
            mail_handler = SMTPHandler(
                mailhost=(cls.MAIL_SERVER, cls.MAIL_PORT),
                fromaddr=cls.MAIL_DEFAULT_SENDER,
                toaddrs=os.environ.get('ADMIN_EMAILS', '').split(','),
                subject=f'{cls.APP_NAME} - Application Error',
                credentials=credentials,
                secure=secure
            )
            mail_handler.setLevel(logging.ERROR)
            mail_handler.setFormatter(logging.Formatter('''
Time: %(asctime)s
Level: %(levelname)s
Logger: %(name)s
Location: %(pathname)s:%(lineno)d
Message: %(message)s
'''))
            app.logger.addHandler(mail_handler)
        
        app.logger.setLevel(getattr(logging, cls.LOG_LEVEL))
        
        # Verificar configurações essenciais
        required_env_vars = ['SECRET_KEY']
        missing_vars = []
        for var in required_env_vars:
            if not os.environ.get(var):
                missing_vars.append(var)
        
        if missing_vars:
            app.logger.warning(f'Variáveis de ambiente ausentes: {", ".join(missing_vars)}')


class DockerConfig(ProductionConfig):
    """Configuração para Docker"""
    
    @classmethod
    def init_app(cls, app):
        ProductionConfig.init_app(app)
        
        # Log para stdout no Docker
        import logging
        import sys
        
        stream_handler = logging.StreamHandler(sys.stdout)
        stream_handler.setLevel(logging.INFO)
        stream_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        ))
        app.logger.addHandler(stream_handler)


# Dicionário de configurações
config = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'docker': DockerConfig,
    'default': DevelopmentConfig
}