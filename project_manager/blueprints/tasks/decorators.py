"""Decoradores para o blueprint de tarefas"""
from functools import wraps
from flask import flash, redirect, url_for
from flask_login import current_user

def task_access_required(f):
    """Decorador para verificar acesso à tarefa"""
    @wraps(f)
    def decorated_function(task_id, *args, **kwargs):
        from project_manager.models.task import Task
        from project_manager.models.project import Project
        
        task = Task.query.get_or_404(task_id)
        
        # Admin pode ver tudo
        if current_user.role == 'admin':
            return f(task_id, *args, **kwargs)
        
        # Gerente do projeto pode ver
        project = Project.query.get(task.project_id)
        if project and project.manager_id == current_user.id:
            return f(task_id, *args, **kwargs)
        
        # Usuário atribuído à tarefa pode ver
        if task.assigned_to_id == current_user.id:
            return f(task_id, *args, **kwargs)
        
        # Usuário que criou a tarefa pode ver
        if task.created_by_id == current_user.id:
            return f(task_id, *args, **kwargs)
        
        flash('Você não tem permissão para acessar esta tarefa.', 'danger')
        return redirect(url_for('tasks.list_tasks'))
    
    return decorated_function