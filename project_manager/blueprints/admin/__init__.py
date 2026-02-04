from flask import Blueprint

# Nome do blueprint está como 'admin' (o mesmo do erro)
admin_bp = Blueprint('admin', __name__, template_folder='templates', url_prefix='/admin')

# Importe as rotas
from . import routes