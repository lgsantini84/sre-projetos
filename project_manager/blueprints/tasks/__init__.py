from flask import Blueprint

tasks_bp = Blueprint('tasks', __name__, template_folder='templates')

# Importar rotas DEPOIS de criar o blueprint para evitar importações circulares
from . import routes, forms, decorators