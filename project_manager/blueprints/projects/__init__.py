from flask import Blueprint

projects_bp = Blueprint('projects', __name__, template_folder='templates')

# Apenas importe routes e forms
from . import routes, forms