from flask import render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from project_manager.models.task import Task, TaskDependency, WorkLog, TaskComment, TimeLog, TaskAttachment
from project_manager.models.project import Project
from project_manager.extensions import db
from datetime import datetime, date
from . import tasks_bp

@tasks_bp.route('/')
@login_required
def list_tasks():
    """Lista todas as tarefas do usuário"""
    if current_user.role == 'admin':
        tasks = Task.query.order_by(Task.created_at.desc()).all()
    elif current_user.role == 'project_manager':
        # Tarefas de projetos do gerente ou tarefas atribuídas a ele
        managed_projects = Project.query.filter_by(manager_id=current_user.id).all()
        project_ids = [p.id for p in managed_projects]
        tasks = Task.query.filter(
            (Task.project_id.in_(project_ids)) | (Task.assigned_to_id == current_user.id)
        ).order_by(Task.created_at.desc()).all()
    else:
        # Apenas tarefas atribuídas ao usuário
        tasks = Task.query.filter_by(assigned_to_id=current_user.id)\
                         .order_by(Task.created_at.desc()).all()
    
    return render_template('tasks/list.html', tasks=tasks)

@tasks_bp.route('/<int:task_id>')
@login_required
def task_detail(task_id):
    """Detalhes de uma tarefa"""
    task = Task.query.get_or_404(task_id)
    
    # Verificar acesso
    if not can_view_task(current_user, task):
        flash('Acesso negado.', 'danger')
        return redirect(url_for('tasks.list_tasks'))
    
    # Obter dependências
    dependencies = TaskDependency.query.filter(
        (TaskDependency.predecessor_id == task_id) | (TaskDependency.successor_id == task_id)
    ).all()
    
    # Obter work logs
    work_logs = WorkLog.query.filter_by(task_id=task_id).order_by(WorkLog.date.desc()).all()
    
    # Obter comentários
    comments = TaskComment.query.filter_by(task_id=task_id).order_by(TaskComment.created_at.desc()).all()
    
    # Obter anexos
    attachments = TaskAttachment.query.filter_by(task_id=task_id).order_by(TaskAttachment.uploaded_at.desc()).all()
    
    # Obter subtasks
    subtasks = Task.query.filter_by(parent_id=task_id).order_by(Task.created_at).all()
    
    return render_template('tasks/detail.html',
                          task=task,
                          dependencies=dependencies,
                          work_logs=work_logs,
                          comments=comments,
                          attachments=attachments,
                          subtasks=subtasks)

@tasks_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create_task():
    """Criar nova tarefa"""
    # Obter projetos disponíveis
    if current_user.role == 'admin':
        projects = Project.query.filter(Project.status.in_(['planning', 'active'])).all()
    elif current_user.role == 'project_manager':
        projects = Project.query.filter(
            Project.manager_id == current_user.id,
            Project.status.in_(['planning', 'active'])
        ).all()
    else:
        # Projetos onde o usuário é membro
        from project_manager.models.project import ProjectMember
        member_projects = ProjectMember.query.filter_by(user_id=current_user.id).all()
        project_ids = [mp.project_id for mp in member_projects]
        projects = Project.query.filter(
            Project.id.in_(project_ids),
            Project.status.in_(['planning', 'active'])
        ).all()
    
    if request.method == 'POST':
        try:
            # Obter dados do formulário
            project_id = int(request.form.get('project_id'))
            name = request.form.get('name')
            description = request.form.get('description', '')
            priority = request.form.get('priority', 'medium')
            
            # Verificar se o usuário tem acesso ao projeto
            project = Project.query.get_or_404(project_id)
            if not (current_user.role == 'admin' or 
                   (current_user.role == 'project_manager' and project.manager_id == current_user.id) or
                   project_id in [p.id for p in projects]):
                flash('Você não tem permissão para criar tarefas neste projeto.', 'danger')
                return redirect(url_for('tasks.create_task'))
            
            task = Task(
                project_id=project_id,
                name=name,
                description=description,
                status='not_started',
                priority=priority,
                progress=0,
                created_by_id=current_user.id
            )
            
            # Datas planejadas (opcionais)
            planned_start_date = request.form.get('planned_start_date')
            planned_end_date = request.form.get('planned_end_date')
            
            if planned_start_date:
                task.planned_start_date = datetime.strptime(planned_start_date, '%Y-%m-%d').date()
            if planned_end_date:
                task.planned_end_date = datetime.strptime(planned_end_date, '%Y-%m-%d').date()
            
            # Horas estimadas (opcional)
            estimated_hours = request.form.get('estimated_hours')
            if estimated_hours:
                task.estimated_hours = float(estimated_hours)
            
            # Atribuição (opcional)
            assigned_to_id = request.form.get('assigned_to_id')
            if assigned_to_id:
                task.assigned_to_id = int(assigned_to_id)
            
            # Tipo e categoria
            task_type = request.form.get('task_type')
            if task_type:
                task.task_type = task_type
            
            category = request.form.get('category')
            if category:
                task.category = category
            
            # Critérios de aceitação
            acceptance_criteria = request.form.get('acceptance_criteria')
            if acceptance_criteria:
                task.acceptance_criteria = acceptance_criteria
            
            # Definir data de início se for auto-atribuída
            if task.assigned_to_id == current_user.id and task.status == 'not_started':
                task.status = 'in_progress'
                task.actual_start_date = date.today()
                task.progress = 10
            
            db.session.add(task)
            db.session.commit()
            
            flash('Tarefa criada com sucesso!', 'success')
            return redirect(url_for('tasks.task_detail', task_id=task.id))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao criar tarefa: {str(e)}', 'danger')
    
    return render_template('tasks/create.html', projects=projects)

@tasks_bp.route('/<int:task_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_task(task_id):
    """Editar tarefa"""
    task = Task.query.get_or_404(task_id)
    
    # Verificar permissão
    if not (current_user.role == 'admin' or 
           task.created_by_id == current_user.id or
           (task.project and task.project.manager_id == current_user.id)):
        flash('Você não tem permissão para editar esta tarefa.', 'danger')
        return redirect(url_for('tasks.task_detail', task_id=task_id))
    
    if request.method == 'POST':
        try:
            task.name = request.form.get('name', task.name)
            task.description = request.form.get('description', task.description)
            task.priority = request.form.get('priority', task.priority)
            
            # Atualizar datas planejadas
            planned_start_date = request.form.get('planned_start_date')
            planned_end_date = request.form.get('planned_end_date')
            
            if planned_start_date:
                task.planned_start_date = datetime.strptime(planned_start_date, '%Y-%m-%d').date()
            else:
                task.planned_start_date = None
            
            if planned_end_date:
                task.planned_end_date = datetime.strptime(planned_end_date, '%Y-%m-%d').date()
            else:
                task.planned_end_date = None
            
            # Horas estimadas
            estimated_hours = request.form.get('estimated_hours')
            if estimated_hours:
                task.estimated_hours = float(estimated_hours)
            else:
                task.estimated_hours = None
            
            # Atribuição
            assigned_to_id = request.form.get('assigned_to_id')
            if assigned_to_id:
                task.assigned_to_id = int(assigned_to_id) if assigned_to_id != '0' else None
            else:
                task.assigned_to_id = None
            
            # Tipo e categoria
            task.task_type = request.form.get('task_type', task.task_type)
            task.category = request.form.get('category', task.category)
            
            # Critérios de aceitação
            task.acceptance_criteria = request.form.get('acceptance_criteria', task.acceptance_criteria)
            task.definition_of_done = request.form.get('definition_of_done', task.definition_of_done)
            
            db.session.commit()
            flash('Tarefa atualizada com sucesso!', 'success')
            return redirect(url_for('tasks.task_detail', task_id=task_id))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao atualizar tarefa: {str(e)}', 'danger')
    
    return render_template('tasks/edit.html', task=task)

@tasks_bp.route('/<int:task_id>/delete', methods=['POST'])
@login_required
def delete_task(task_id):
    """Excluir tarefa"""
    task = Task.query.get_or_404(task_id)
    
    # Verificar permissão
    if not (current_user.role == 'admin' or 
           task.created_by_id == current_user.id or
           (task.project and task.project.manager_id == current_user.id)):
        flash('Você não tem permissão para excluir esta tarefa.', 'danger')
        return redirect(url_for('tasks.task_detail', task_id=task_id))
    
    try:
        project_id = task.project_id
        db.session.delete(task)
        db.session.commit()
        flash('Tarefa excluída com sucesso!', 'success')
        return redirect(url_for('projects.project_detail', project_id=project_id))
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao excluir tarefa: {str(e)}', 'danger')
        return redirect(url_for('tasks.task_detail', task_id=task_id))

@tasks_bp.route('/<int:task_id>/update-status', methods=['POST'])
@login_required
def update_task_status(task_id):
    """Atualizar status da tarefa"""
    task = Task.query.get_or_404(task_id)
    
    # Verificar permissão
    if not can_view_task(current_user, task):
        flash('Você não tem permissão para atualizar esta tarefa.', 'danger')
        return redirect(url_for('tasks.task_detail', task_id=task_id))
    
    try:
        new_status = request.form.get('status')
        progress = request.form.get('progress')
        reason = request.form.get('reason', '')
        
        if new_status:
            old_status = task.status
            task.status = new_status
            
            # Registrar mudança de status
            from project_manager.models.task import TaskStatusChange
            status_change = TaskStatusChange(
                task_id=task_id,
                user_id=current_user.id,
                old_status=old_status,
                new_status=new_status,
                reason=reason
            )
            db.session.add(status_change)
            
            # Atualizar datas baseadas no status
            if new_status == 'in_progress' and not task.actual_start_date:
                task.actual_start_date = date.today()
            elif new_status == 'completed':
                task.actual_end_date = date.today()
                task.progress = 100
            elif new_status == 'cancelled':
                task.actual_end_date = date.today()
        
        if progress:
            task.progress = int(progress)
            if task.progress == 100 and task.status != 'completed':
                task.status = 'completed'
                task.actual_end_date = date.today()
        
        db.session.commit()
        flash('Status da tarefa atualizado com sucesso!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao atualizar status: {str(e)}', 'danger')
    
    return redirect(url_for('tasks.task_detail', task_id=task_id))

@tasks_bp.route('/<int:task_id>/log-work', methods=['POST'])
@login_required
def log_work(task_id):
    """Registrar horas trabalhadas"""
    task = Task.query.get_or_404(task_id)
    
    # Verificar permissão
    if not (can_view_task(current_user, task) and 
           (task.assigned_to_id == current_user.id or current_user.role in ['admin', 'project_manager'])):
        flash('Você não tem permissão para registrar horas nesta tarefa.', 'danger')
        return redirect(url_for('tasks.task_detail', task_id=task_id))
    
    try:
        hours = float(request.form.get('hours', 0))
        date_logged = request.form.get('date_logged', date.today().isoformat())
        description = request.form.get('description', '')
        activity_type = request.form.get('activity_type', 'coding')
        
        if hours <= 0:
            flash('Horas devem ser maiores que zero.', 'warning')
            return redirect(url_for('tasks.task_detail', task_id=task_id))
        
        # Registrar work log
        work_log = WorkLog(
            task_id=task_id,
            user_id=current_user.id,
            hours=hours,
            date=datetime.strptime(date_logged, '%Y-%m-%d').date(),
            description=description
        )
        
        # Atualizar horas reais da tarefa
        if not task.actual_hours:
            task.actual_hours = 0
        task.actual_hours += hours
        
        # Calcular horas restantes
        if task.estimated_hours and task.actual_hours:
            task.remaining_hours = max(0, task.estimated_hours - task.actual_hours)
        
        # Se a tarefa ainda não começou, iniciar
        if task.status == 'not_started':
            task.status = 'in_progress'
            task.actual_start_date = date.today()
            task.progress = 10
        
        db.session.add(work_log)
        db.session.commit()
        
        flash(f'{hours} horas registradas com sucesso!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao registrar horas: {str(e)}', 'danger')
    
    return redirect(url_for('tasks.task_detail', task_id=task_id))

@tasks_bp.route('/<int:task_id>/add-comment', methods=['POST'])
@login_required
def add_comment(task_id):
    """Adicionar comentário à tarefa"""
    task = Task.query.get_or_404(task_id)
    
    # Verificar permissão
    if not can_view_task(current_user, task):
        flash('Você não tem permissão para comentar nesta tarefa.', 'danger')
        return redirect(url_for('tasks.task_detail', task_id=task_id))
    
    try:
        content = request.form.get('content', '').strip()
        is_private = request.form.get('is_private') == 'true'
        
        if not content:
            flash('O comentário não pode estar vazio.', 'warning')
            return redirect(url_for('tasks.task_detail', task_id=task_id))
        
        comment = TaskComment(
            task_id=task_id,
            user_id=current_user.id,
            content=content,
            is_private=is_private
        )
        
        db.session.add(comment)
        db.session.commit()
        
        flash('Comentário adicionado com sucesso!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao adicionar comentário: {str(e)}', 'danger')
    
    return redirect(url_for('tasks.task_detail', task_id=task_id))

@tasks_bp.route('/<int:task_id>/add-subtask', methods=['POST'])
@login_required
def add_subtask(task_id):
    """Adicionar subtarefa"""
    parent_task = Task.query.get_or_404(task_id)
    
    # Verificar permissão
    if not can_view_task(current_user, parent_task):
        flash('Você não tem permissão para adicionar subtarefas.', 'danger')
        return redirect(url_for('tasks.task_detail', task_id=task_id))
    
    try:
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '')
        
        if not name:
            flash('O nome da subtarefa é obrigatório.', 'warning')
            return redirect(url_for('tasks.task_detail', task_id=task_id))
        
        subtask = Task(
            project_id=parent_task.project_id,
            parent_id=parent_task.id,
            name=name,
            description=description,
            status='not_started',
            priority=parent_task.priority,
            progress=0,
            created_by_id=current_user.id,
            level=parent_task.level + 1
        )
        
        # Se o usuário for o responsável pela tarefa pai, auto-atribuir
        if parent_task.assigned_to_id == current_user.id:
            subtask.assigned_to_id = current_user.id
        
        db.session.add(subtask)
        db.session.commit()
        
        flash('Subtarefa adicionada com sucesso!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao adicionar subtarefa: {str(e)}', 'danger')
    
    return redirect(url_for('tasks.task_detail', task_id=task_id))

@tasks_bp.route('/<int:task_id>/add-dependency', methods=['POST'])
@login_required
def add_dependency(task_id):
    """Adicionar dependência entre tarefas"""
    task = Task.query.get_or_404(task_id)
    
    # Verificar permissão
    if not can_view_task(current_user, task):
        flash('Você não tem permissão para modificar dependências.', 'danger')
        return redirect(url_for('tasks.task_detail', task_id=task_id))
    
    try:
        depends_on_id = int(request.form.get('depends_on_id', 0))
        dependency_type = request.form.get('dependency_type', 'finish_start')
        lag_days = int(request.form.get('lag_days', 0))
        
        if depends_on_id == 0:
            flash('Selecione uma tarefa para depender.', 'warning')
            return redirect(url_for('tasks.task_detail', task_id=task_id))
        
        # Verificar se a dependência já existe
        existing = TaskDependency.query.filter_by(
            task_id=task_id,
            depends_on_id=depends_on_id
        ).first()
        
        if existing:
            flash('Esta dependência já existe.', 'warning')
            return redirect(url_for('tasks.task_detail', task_id=task_id))
        
        # Verificar dependências cíclicas
        if check_cyclic_dependency(task_id, depends_on_id):
            flash('Não é possível criar dependência cíclica.', 'danger')
            return redirect(url_for('tasks.task_detail', task_id=task_id))
        
        dependency = TaskDependency(
            task_id=task_id,
            depends_on_id=depends_on_id,
            dependency_type=dependency_type,
            lag_days=lag_days,
            created_by_id=current_user.id
        )
        
        db.session.add(dependency)
        db.session.commit()
        
        flash('Dependência adicionada com sucesso!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao adicionar dependência: {str(e)}', 'danger')
    
    return redirect(url_for('tasks.task_detail', task_id=task_id))

@tasks_bp.route('/dependency/<int:dependency_id>/delete', methods=['POST'])
@login_required
def delete_dependency(dependency_id):
    """Excluir dependência"""
    dependency = TaskDependency.query.get_or_404(dependency_id)
    
    # Verificar permissão
    task = Task.query.get(dependency.task_id)
    if not (current_user.role == 'admin' or 
           (task and task.created_by_id == current_user.id)):
        flash('Você não tem permissão para excluir esta dependência.', 'danger')
        return redirect(url_for('tasks.task_detail', task_id=dependency.task_id))
    
    try:
        task_id = dependency.task_id
        db.session.delete(dependency)
        db.session.commit()
        flash('Dependência excluída com sucesso!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao excluir dependência: {str(e)}', 'danger')
    
    return redirect(url_for('tasks.task_detail', task_id=task_id))

@tasks_bp.route('/kanban')
@login_required
def kanban_board():
    """Quadro Kanban de tarefas"""
    # Obter tarefas do usuário ou de seus projetos
    if current_user.role == 'admin':
        projects = Project.query.filter(Project.status.in_(['planning', 'active'])).all()
        project_ids = [p.id for p in projects]
    elif current_user.role == 'project_manager':
        projects = Project.query.filter_by(manager_id=current_user.id).all()
        project_ids = [p.id for p in projects]
    else:
        # Projetos onde o usuário é membro ou tem tarefas
        from project_manager.models.project import ProjectMember
        member_projects = ProjectMember.query.filter_by(user_id=current_user.id).all()
        project_ids = [mp.project_id for mp in member_projects]
    
    # Obter tarefas
    if project_ids:
        tasks = Task.query.filter(
            Task.project_id.in_(project_ids),
            Task.status.in_(['not_started', 'in_progress', 'in_review', 'completed'])
        ).order_by(Task.priority.desc(), Task.planned_end_date).all()
    else:
        tasks = []
    
    # Agrupar por status
    tasks_by_status = {
        'not_started': [],
        'in_progress': [],
        'in_review': [],
        'completed': []
    }
    
    for task in tasks:
        if task.status in tasks_by_status:
            tasks_by_status[task.status].append(task)
    
    return render_template('tasks/board.html', 
                         tasks_by_status=tasks_by_status,
                         projects=projects if 'projects' in locals() else [])

# ========== FUNÇÕES AUXILIARES ==========

def can_view_task(user, task):
    """Verifica se usuário pode visualizar a tarefa"""
    if user.role == 'admin':
        return True
    
    if task.assigned_to_id == user.id or task.created_by_id == user.id:
        return True
    
    if user.role == 'project_manager':
        # Verificar se o usuário é gerente do projeto da tarefa
        project = Project.query.get(task.project_id)
        if project and project.manager_id == user.id:
            return True
    
    # Verificar se é membro do projeto
    from project_manager.models.project import ProjectMember
    is_member = ProjectMember.query.filter_by(
        project_id=task.project_id,
        user_id=user.id
    ).first()
    
    return is_member is not None

def check_cyclic_dependency(task_id, depends_on_id, visited=None):
    """Verifica se adicionar uma dependência criaria um ciclo"""
    if visited is None:
        visited = set()
    
    # Se já visitamos este nó, há um ciclo
    if task_id in visited:
        return True
    
    visited.add(task_id)
    
    # Obter todas as tarefas que dependem da tarefa atual
    dependencies = TaskDependency.query.filter_by(depends_on_id=task_id).all()
    
    for dep in dependencies:
        if dep.task_id == depends_on_id:
            return True
        if check_cyclic_dependency(dep.task_id, depends_on_id, visited.copy()):
            return True
    
    return False

@tasks_bp.route('/api/tasks/project/<int:project_id>')
@login_required
def api_project_tasks(project_id):
    """API para obter tarefas de um projeto (para select dinâmico)"""
    project = Project.query.get_or_404(project_id)
    
    # Verificar acesso
    if not (current_user.role == 'admin' or 
           project.manager_id == current_user.id or
           current_user.id in [m.user_id for m in project.members]):
        return jsonify({'error': 'Acesso negado'}), 403
    
    tasks = Task.query.filter_by(project_id=project_id).all()
    
    return jsonify({
        'success': True,
        'tasks': [{
            'id': task.id,
            'name': task.name,
            'code': task.code,
            'status': task.status
        } for task in tasks]
    })

@tasks_bp.route('/api/tasks/statistics')
@login_required
def api_task_statistics():
    """API para estatísticas de tarefas"""
    
    if current_user.role == 'admin':
        total_tasks = Task.query.count()
        completed_tasks = Task.query.filter_by(status='completed').count()
        in_progress_tasks = Task.query.filter_by(status='in_progress').count()
        overdue_tasks = Task.query.filter(
            Task.planned_end_date < date.today(),
            Task.status.in_(['not_started', 'in_progress'])
        ).count()
    elif current_user.role == 'project_manager':
        # Projetos gerenciados
        projects = Project.query.filter_by(manager_id=current_user.id).all()
        project_ids = [p.id for p in projects]
        
        total_tasks = Task.query.filter(Task.project_id.in_(project_ids)).count()
        completed_tasks = Task.query.filter(
            Task.project_id.in_(project_ids),
            Task.status == 'completed'
        ).count()
        in_progress_tasks = Task.query.filter(
            Task.project_id.in_(project_ids),
            Task.status == 'in_progress'
        ).count()
        overdue_tasks = Task.query.filter(
            Task.project_id.in_(project_ids),
            Task.planned_end_date < date.today(),
            Task.status.in_(['not_started', 'in_progress'])
        ).count()
    else:
        # Tarefas do usuário
        total_tasks = Task.query.filter_by(assigned_to_id=current_user.id).count()
        completed_tasks = Task.query.filter_by(
            assigned_to_id=current_user.id,
            status='completed'
        ).count()
        in_progress_tasks = Task.query.filter_by(
            assigned_to_id=current_user.id,
            status='in_progress'
        ).count()
        overdue_tasks = Task.query.filter(
            Task.assigned_to_id == current_user.id,
            Task.planned_end_date < date.today(),
            Task.status.in_(['not_started', 'in_progress'])
        ).count()
    
    completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
    
    return jsonify({
        'success': True,
        'statistics': {
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'in_progress_tasks': in_progress_tasks,
            'overdue_tasks': overdue_tasks,
            'completion_rate': round(completion_rate, 1)
        }
    })