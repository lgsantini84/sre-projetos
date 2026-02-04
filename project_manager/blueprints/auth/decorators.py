"""
Decoradores para autenticação e autorização
"""
from functools import wraps
from flask import flash, redirect, url_for, abort
from flask_login import current_user
from project_manager.models.core import User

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


def staff_required(f):
    """Requer que o usuário seja staff (admin ou gerente)"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Por favor, faça login para acessar esta página.', 'warning')
            return redirect(url_for('auth.login'))
        
        if not current_user.is_staff:
            flash('Acesso restrito a membros da equipe.', 'danger')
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
            
            # Verificar se tem tarefas no projeto
            from project_manager.models.task import Task
            has_tasks = Task.query.filter_by(
                project_id=project.id,
                assigned_to_id=current_user.id
            ).first()
            
            if has_tasks:
                return f(*args, **kwargs)
            
            flash('Acesso negado a este projeto.', 'danger')
            return redirect(url_for('main.dashboard'))
        
        return decorated_function
    return decorator


def can_edit_project(project_id):
    """Verifica se o usuário pode editar o projeto"""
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
            
            flash('Você não tem permissão para editar este projeto.', 'danger')
            return redirect(url_for('projects.project_detail', project_id=project.id))
        
        return decorated_function
    return decorator


def can_delete_project(project_id):
    """Verifica se o usuário pode deletar o projeto"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            from project_manager.models.project import Project
            
            if not current_user.is_authenticated:
                flash('Por favor, faça login para acessar esta página.', 'warning')
                return redirect(url_for('auth.login'))
            
            project = Project.query.get_or_404(project_id)
            
            if not current_user.is_admin:
                flash('Apenas administradores podem deletar projetos.', 'danger')
                return redirect(url_for('projects.project_detail', project_id=project.id))
            
            return f(*args, **kwargs)
        
        return decorated_function
    return decorator


def can_view_task(task_id):
    """Verifica se o usuário pode visualizar a tarefa"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            from project_manager.models.task import Task
            
            if not current_user.is_authenticated:
                flash('Por favor, faça login para acessar esta página.', 'warning')
                return redirect(url_for('auth.login'))
            
            task = Task.query.get_or_404(task_id)
            project = task.project
            
            if current_user.is_admin:
                return f(*args, **kwargs)
            
            if project.manager_id == current_user.id:
                return f(*args, **kwargs)
            
            if task.assigned_to_id == current_user.id:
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
            
            flash('Acesso negado a esta tarefa.', 'danger')
            return redirect(url_for('main.dashboard'))
        
        return decorated_function
    return decorator


def can_edit_task(task_id):
    """Verifica se o usuário pode editar a tarefa"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            from project_manager.models.task import Task
            
            if not current_user.is_authenticated:
                flash('Por favor, faça login para acessar esta página.', 'warning')
                return redirect(url_for('auth.login'))
            
            task = Task.query.get_or_404(task_id)
            project = task.project
            
            if current_user.is_admin:
                return f(*args, **kwargs)
            
            if project.manager_id == current_user.id:
                return f(*args, **kwargs)
            
            if task.assigned_to_id == current_user.id:
                return f(*args, **kwargs)
            
            flash('Você não tem permissão para editar esta tarefa.', 'danger')
            return redirect(url_for('tasks.task_detail', task_id=task.id))
        
        return decorated_function
    return decorator


def can_delete_task(task_id):
    """Verifica se o usuário pode deletar a tarefa"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            from project_manager.models.task import Task
            
            if not current_user.is_authenticated:
                flash('Por favor, faça login para acessar esta página.', 'warning')
                return redirect(url_for('auth.login'))
            
            task = Task.query.get_or_404(task_id)
            project = task.project
            
            if not current_user.is_admin and project.manager_id != current_user.id:
                flash('Apenas administradores ou gerentes do projeto podem deletar tarefas.', 'danger')
                return redirect(url_for('tasks.task_detail', task_id=task.id))
            
            return f(*args, **kwargs)
        
        return decorated_function
    return decorator