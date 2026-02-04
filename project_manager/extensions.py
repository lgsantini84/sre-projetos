"""
Inicialização de todas as extensões Flask
"""
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from flask_migrate import Migrate
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_caching import Cache
from flask_mail import Mail
from flask_babel import Babel
from flask_bootstrap import Bootstrap
from flask_moment import Moment
from flask_assets import Environment
from celery import Celery

# Inicializar todas as extensões
db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()
migrate = Migrate()
limiter = Limiter(key_func=get_remote_address)
cache = Cache()
mail = Mail()
babel = Babel()
bootstrap = Bootstrap()
moment = Moment()
assets = Environment()

# Celery para tarefas assíncronas
celery = Celery()

def make_celery(app):
    """Configurar Celery para tarefas assíncronas"""
    celery.conf.update(app.config)
    
    class ContextTask(celery.Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)
    
    celery.Task = ContextTask
    return celery