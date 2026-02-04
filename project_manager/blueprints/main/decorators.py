"""
Decoradores para rotas principais
"""
from functools import wraps
from flask import flash, redirect, url_for, abort
from flask_login import current_user


def admin_required(f):
    """Requer que o usuário seja administrador"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Por favor, faça login para acessar esta página.', 'warning')
            return redirect(url_for('auth.login'))
        
        if not current_user.is_admin:
            flash('Acesso restrito a administradores.', 'danger')
            return redirect(url_for('main.dashboard'))
        
        return f(*args, **kwargs)
    return decorated_function


def project_manager_required(f):
    """Requer que o usuário seja gerente de projetos"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Por favor, faça login para acessar esta página.', 'warning')
            return redirect(url_for('auth.login'))
        
        if not current_user.is_project_manager:
            flash('Acesso restrito a gerentes de projetos.', 'danger')
            return redirect(url_for('main.dashboard'))
        
        return f(*args, **kwargs)
    return decorated_function


def can_view_project(project_id):
    """Verifica se o usuário pode visualizar o projeto"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            from project_manager.models.project import Project
            
            if not current_user.is_authenticated:
                flash('Por favor, faça login para acessar esta página.', 'warning')
                return redirect(url_for('auth.login'))
            
            project = Project.query.get_or_404(project_id)
            
            if current_user.is_admin:
                return f(*args, **kwargs)
            
            if project.manager_id == current_user.id:
                return f(*args, **kwargs)
            
            # Verificar se é membro da equipe do projeto
            from project_manager.models.project import ProjectMember
            is_member = ProjectMember.query.filter_by(
                project_id=project.id,
                user_id=current_user.id,
                is_active=True
            ).first()
            
            if is_member:
                return f(*args, **kwargs)
            
            flash('Acesso negado a este projeto.', 'danger')
            return redirect(url_for('main.dashboard'))
        
        return decorated_function
    return decorator