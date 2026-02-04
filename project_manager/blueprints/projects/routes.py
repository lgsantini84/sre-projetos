"""
Rotas para projetos
"""
from flask import render_template, redirect, url_for, flash, request, jsonify, send_file, current_app
from flask_login import login_required, current_user
from datetime import datetime, date
import os
from werkzeug.utils import secure_filename
from functools import wraps

from project_manager import db
from project_manager.models.core import User, AuditLog, Notification
from project_manager.models.project import (
    Project, ProjectMember, ProjectDocument, Milestone,
    ProjectMeeting, MeetingAttendance
)
from project_manager.models.task import Task
from project_manager.models.risk import Risk
from project_manager.models.gantt import GanttChart
from project_manager.utils.helpers import format_date, format_currency

from . import projects_bp
from .forms import (
    ProjectForm, ProjectTeamForm, MilestoneForm,
    ProjectDocumentForm, ProjectMeetingForm
)

# Decorators de permissão simplificados
def can_view_project_decorator(f):
    """Decorator para verificar permissão de visualização do projeto"""
    @wraps(f)
    def decorated_function(project_id, *args, **kwargs):
        project = Project.query.get_or_404(project_id)
        
        # Admin pode ver tudo
        if current_user.is_admin:
            return f(project_id, *args, **kwargs)
        
        # Gerente do projeto pode ver
        if project.manager_id == current_user.id:
            return f(project_id, *args, **kwargs)
        
        # Verificar se é membro da equipe
        is_member = ProjectMember.query.filter_by(
            project_id=project_id,
            user_id=current_user.id,
            is_active=True
        ).first()
        
        if is_member:
            return f(project_id, *args, **kwargs)
        
        # Verificar se tem tarefas no projeto
        has_tasks = Task.query.filter_by(
            project_id=project_id,
            assigned_to_id=current_user.id
        ).first()
        
        if has_tasks:
            return f(project_id, *args, **kwargs)
        
        flash('Acesso negado a este projeto.', 'danger')
        return redirect(url_for('main.dashboard'))
    
    return decorated_function


def can_edit_project_decorator(f):
    """Decorator para verificar permissão de edição do projeto"""
    @wraps(f)
    def decorated_function(project_id, *args, **kwargs):
        project = Project.query.get_or_404(project_id)
        
        # Admin pode editar tudo
        if current_user.is_admin:
            return f(project_id, *args, **kwargs)
        
        # Gerente do projeto pode editar
        if project.manager_id == current_user.id:
            return f(project_id, *args, **kwargs)
        
        flash('Você não tem permissão para editar este projeto.', 'danger')
        return redirect(url_for('projects.project_detail', project_id=project_id))
    
    return decorated_function


def can_delete_project_decorator(f):
    """Decorator para verificar permissão de exclusão do projeto"""
    @wraps(f)
    def decorated_function(project_id, *args, **kwargs):
        project = Project.query.get_or_404(project_id)
        
        # Apenas administradores podem deletar
        if not current_user.is_admin:
            flash('Apenas administradores podem deletar projetos.', 'danger')
            return redirect(url_for('projects.project_detail', project_id=project_id))
        
        return f(project_id, *args, **kwargs)
    
    return decorated_function


@projects_bp.route('/')
@login_required
def list_projects():
    """Lista todos os projetos"""
    page = request.args.get('page', 1, type=int)
    per_page = 25
    
    # Filtros
    status_filter = request.args.get('status', '')
    priority_filter = request.args.get('priority', '')
    search = request.args.get('search', '')
    sort_by = request.args.get('sort', 'created_at')
    sort_order = request.args.get('order', 'desc')
    
    # Construir query base
    if current_user.is_admin:
        query = Project.query
    elif current_user.is_project_manager:
        query = Project.query.filter(
            (Project.manager_id == current_user.id) |
            (Project.id.in_(
                db.session.query(ProjectMember.project_id)
                .filter(ProjectMember.user_id == current_user.id)
                .subquery()
            ))
        )
    else:
        # Projetos onde o usuário tem tarefas ou é membro da equipe
        query = Project.query.filter(
            Project.id.in_(
                db.session.query(Task.project_id)
                .filter(Task.assigned_to_id == current_user.id)
                .distinct()
                .subquery()
            ) |
            Project.id.in_(
                db.session.query(ProjectMember.project_id)
                .filter(ProjectMember.user_id == current_user.id)
                .subquery()
            )
        )
    
    # Aplicar filtros
    if status_filter:
        query = query.filter(Project.status == status_filter)
    
    if priority_filter:
        query = query.filter(Project.priority == priority_filter)
    
    if search:
        query = query.filter(
            db.or_(
                Project.name.ilike(f'%{search}%'),
                Project.code.ilike(f'%{search}%'),
                Project.description.ilike(f'%{search}%')
            )
        )
    
    # Aplicar ordenação
    if sort_by == 'name':
        query = query.order_by(Project.name.asc() if sort_order == 'asc' else Project.name.desc())
    elif sort_by == 'start_date':
        query = query.order_by(Project.start_date.asc() if sort_order == 'asc' else Project.start_date.desc())
    elif sort_by == 'target_end_date':
        query = query.order_by(Project.target_end_date.asc() if sort_order == 'asc' else Project.target_end_date.desc())
    elif sort_by == 'priority':
        query = query.order_by(Project.priority.asc() if sort_order == 'asc' else Project.priority.desc())
    else:  # created_at
        query = query.order_by(Project.created_at.asc() if sort_order == 'asc' else Project.created_at.desc())
    
    projects = query.paginate(page=page, per_page=per_page)
    
    return render_template('projects/list.html',
                         projects=projects,
                         status_filter=status_filter,
                         priority_filter=priority_filter,
                         search=search,
                         sort_by=sort_by,
                         sort_order=sort_order,
                         title='Projetos')


@projects_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create_project():
    """Criar novo projeto"""
    if not current_user.is_project_manager and not current_user.is_admin:
        flash('Apenas gerentes de projetos podem criar novos projetos.', 'danger')
        return redirect(url_for('projects.list_projects'))
    
    form = ProjectForm()
    
    if form.validate_on_submit():
        project = Project(
            name=form.name.data,
            code=form.code.data,
            description=form.description.data,
            start_date=form.start_date.data,
            target_end_date=form.target_end_date.data,
            budget=form.budget.data,
            manager_id=form.manager_id.data,
            department=form.department.data,
            client=form.client.data,
            client_contact=form.client_contact.data,
            priority=form.priority.data,
            status='planning'
        )
        
        db.session.add(project)
        db.session.commit()
        
        # Adicionar criador como membro da equipe
        member = ProjectMember(
            project_id=project.id,
            user_id=current_user.id,
            role='lead',
            responsibilities='Criador do projeto'
        )
        db.session.add(member)
        
        # Log de auditoria
        log = AuditLog(
            user_id=current_user.id,
            username=current_user.username,
            action='create',
            table_name='projects',
            record_id=project.id,
            new_values=str({
                'name': project.name,
                'code': project.code,
                'manager_id': project.manager_id
            }),
            ip_address=request.remote_addr,
            user_agent=request.user_agent.string,
            url=request.url
        )
        db.session.add(log)
        db.session.commit()
        
        # Notificar gerente do projeto
        if project.manager_id != current_user.id:
            manager = User.query.get(project.manager_id)
            if manager:
                notification = Notification(
                    user_id=project.manager_id,
                    title='Novo Projeto Atribuído',
                    message=f'Você foi designado como gerente do projeto {project.name} ({project.code})',
                    type='info',
                    icon='fas fa-project-diagram',
                    action_url=url_for('projects.project_detail', project_id=project.id),
                    action_text='Ver Projeto',
                    source_type='project',
                    source_id=project.id
                )
                db.session.add(notification)
                db.session.commit()
        
        flash('Projeto criado com sucesso!', 'success')
        return redirect(url_for('projects.project_detail', project_id=project.id))
    
    return render_template('projects/create.html',
                         form=form,
                         title='Novo Projeto')


@projects_bp.route('/<int:project_id>')
@login_required
@can_view_project_decorator
def project_detail(project_id):
    """Detalhes do projeto"""
    project = Project.query.get_or_404(project_id)
    
    # Tarefas do projeto
    tasks = Task.query.filter_by(project_id=project_id)\
        .order_by(Task.priority.desc(), Task.planned_start_date).all()
    
    # Riscos do projeto
    risks = Risk.query.filter_by(project_id=project_id)\
        .order_by(Risk.risk_score.desc()).all()
    
    # Marcos do projeto
    milestones = Milestone.query.filter_by(project_id=project_id)\
        .order_by(Milestone.target_date).all()
    
    # Membros da equipe
    team_members = ProjectMember.query.filter_by(
        project_id=project_id,
        is_active=True
    ).all()
    
    # Documentos do projeto
    documents = ProjectDocument.query.filter_by(project_id=project_id)\
        .order_by(ProjectDocument.uploaded_at.desc()).all()
    
    # Reuniões do projeto
    meetings = ProjectMeeting.query.filter_by(project_id=project_id)\
        .order_by(ProjectMeeting.scheduled_date.desc()).limit(5).all()
    
    # Calcular estatísticas
    task_stats = {
        'total': len(tasks),
        'completed': sum(1 for t in tasks if t.status == 'completed'),
        'in_progress': sum(1 for t in tasks if t.status == 'in_progress'),
        'overdue': sum(1 for t in tasks if t.is_overdue() if hasattr(t, 'is_overdue'))
    }
    
    risk_stats = {
        'total': len(risks),
        'critical': sum(1 for r in risks if r.priority == 'critical'),
        'open': sum(1 for r in risks if r.status == 'open')
    }
    
    # Verificar se tem gráfico de Gantt
    gantt_chart = GanttChart.query.filter_by(project_id=project_id).first()
    
    return render_template('projects/detail.html',
                         project=project,
                         tasks=tasks,
                         risks=risks,
                         milestones=milestones,
                         team_members=team_members,
                         documents=documents,
                         meetings=meetings,
                         task_stats=task_stats,
                         risk_stats=risk_stats,
                         gantt_chart=gantt_chart,
                         title=project.name)


@projects_bp.route('/<int:project_id>/edit', methods=['GET', 'POST'])
@login_required
@can_edit_project_decorator
def edit_project(project_id):
    """Editar projeto"""
    project = Project.query.get_or_404(project_id)
    
    form = ProjectForm(obj=project)
    
    if form.validate_on_submit():
        # Salvar valores antigos para auditoria
        old_values = {
            'name': project.name,
            'code': project.code,
            'description': project.description,
            'status': project.status,
            'priority': project.priority,
            'start_date': str(project.start_date),
            'target_end_date': str(project.target_end_date) if project.target_end_date else None,
            'budget': str(project.budget) if project.budget else None,
            'manager_id': project.manager_id
        }
        
        # Atualizar projeto
        project.name = form.name.data
        project.code = form.code.data
        project.description = form.description.data
        project.start_date = form.start_date.data
        project.target_end_date = form.target_end_date.data
        project.budget = form.budget.data
        project.manager_id = form.manager_id.data
        project.department = form.department.data
        project.client = form.client.data
        project.client_contact = form.client_contact.data
        project.priority = form.priority.data
        project.updated_at = datetime.utcnow()
        
        db.session.commit()
        
        # Log de auditoria
        new_values = {
            'name': project.name,
            'code': project.code,
            'description': project.description,
            'status': project.status,
            'priority': project.priority,
            'start_date': str(project.start_date),
            'target_end_date': str(project.target_end_date) if project.target_end_date else None,
            'budget': str(project.budget) if project.budget else None,
            'manager_id': project.manager_id
        }
        
        changes = []
        for key in old_values:
            if old_values[key] != new_values[key]:
                changes.append(f"{key}: {old_values[key]} → {new_values[key]}")
        
        log = AuditLog(
            user_id=current_user.id,
            username=current_user.username,
            action='update',
            table_name='projects',
            record_id=project.id,
            old_values=str(old_values),
            new_values=str(new_values),
            changes='; '.join(changes),
            ip_address=request.remote_addr,
            user_agent=request.user_agent.string,
            url=request.url
        )
        db.session.add(log)
        db.session.commit()
        
        # Notificar nova mudança de gerente
        if old_values['manager_id'] != new_values['manager_id']:
            new_manager = User.query.get(project.manager_id)
            if new_manager:
                notification = Notification(
                    user_id=new_manager.id,
                    title='Você foi designado como Gerente do Projeto',
                    message=f'Você agora é o gerente do projeto {project.name} ({project.code})',
                    type='info',
                    icon='fas fa-user-tie',
                    action_url=url_for('projects.project_detail', project_id=project.id),
                    action_text='Ver Projeto',
                    source_type='project',
                    source_id=project.id
                )
                db.session.add(notification)
                db.session.commit()
        
        flash('Projeto atualizado com sucesso!', 'success')
        return redirect(url_for('projects.project_detail', project_id=project.id))
    
    return render_template('projects/edit.html',
                         form=form,
                         project=project,
                         title=f'Editar {project.name}')


@projects_bp.route('/<int:project_id>/delete', methods=['POST'])
@login_required
@can_delete_project_decorator
def delete_project(project_id):
    """Deletar projeto"""
    project = Project.query.get_or_404(project_id)
    
    # Verificar se há tarefas ativas
    active_tasks = Task.query.filter_by(
        project_id=project_id,
        status='in_progress'
    ).count()
    
    if active_tasks > 0:
        flash('Não é possível deletar projeto com tarefas em andamento.', 'danger')
        return redirect(url_for('projects.project_detail', project_id=project_id))
    
    # Marcar projeto como cancelado (soft delete)
    project.status = 'cancelled'
    project.archived_at = datetime.utcnow()
    
    # Log de auditoria
    log = AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action='delete',
        table_name='projects',
        record_id=project.id,
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string,
        url=request.url
    )
    db.session.add(log)
    db.session.commit()
    
    flash('Projeto cancelado com sucesso!', 'success')
    return redirect(url_for('projects.list_projects'))


@projects_bp.route('/<int:project_id>/team', methods=['GET', 'POST'])
@login_required
@can_edit_project_decorator
def project_team(project_id):
    """Gerenciar equipe do projeto"""
    project = Project.query.get_or_404(project_id)
    
    form = ProjectTeamForm(project_id)
    
    if form.validate_on_submit():
        # Verificar se usuário já é membro
        existing_member = ProjectMember.query.filter_by(
            project_id=project_id,
            user_id=form.user_id.data
        ).first()
        
        if existing_member:
            existing_member.is_active = True
            existing_member.role = form.role.data
            existing_member.responsibilities = form.responsibilities.data
            existing_member.allocated_hours = form.allocated_hours.data
            existing_member.updated_at = datetime.utcnow()
        else:
            member = ProjectMember(
                project_id=project_id,
                user_id=form.user_id.data,
                role=form.role.data,
                responsibilities=form.responsibilities.data,
                allocated_hours=form.allocated_hours.data
            )
            db.session.add(member)
        
        # Notificar usuário adicionado
        user = User.query.get(form.user_id.data)
        notification = Notification(
            user_id=user.id,
            title='Você foi adicionado a um projeto',
            message=f'Você foi adicionado ao projeto {project.name} como {form.role.data}',
            type='info',
            icon='fas fa-users',
            action_url=url_for('projects.project_detail', project_id=project_id),
            action_text='Ver Projeto',
            source_type='project',
            source_id=project_id
        )
        db.session.add(notification)
        db.session.commit()
        
        flash(f'{user.full_name} adicionado à equipe!', 'success')
        return redirect(url_for('projects.project_team', project_id=project_id))
    
    # Obter membros ativos
    team_members = ProjectMember.query.filter_by(
        project_id=project_id,
        is_active=True
    ).all()
    
    return render_template('projects/team.html',
                         project=project,
                         form=form,
                         team_members=team_members,
                         title=f'Equipe - {project.name}')


@projects_bp.route('/<int:project_id>/team/<int:member_id>/remove', methods=['POST'])
@login_required
@can_edit_project_decorator
def remove_team_member(project_id, member_id):
    """Remover membro da equipe"""
    member = ProjectMember.query.get_or_404(member_id)
    
    if member.project_id != project_id:
        flash('Membro não pertence a este projeto.', 'danger')
        return redirect(url_for('projects.project_team', project_id=project_id))
    
    # Soft delete
    member.is_active = False
    member.left_at = datetime.utcnow()
    
    # Notificar usuário removido
    notification = Notification(
        user_id=member.user_id,
        title='Você foi removido de um projeto',
        message=f'Você foi removido do projeto {member.project.name}',
        type='warning',
        icon='fas fa-users',
        source_type='project',
        source_id=project_id
    )
    db.session.add(notification)
    db.session.commit()
    
    flash('Membro removido da equipe!', 'success')
    return redirect(url_for('projects.project_team', project_id=project_id))


@projects_bp.route('/<int:project_id>/milestones', methods=['GET', 'POST'])
@login_required
@can_view_project_decorator
def project_milestones(project_id):
    """Gerenciar marcos do projeto"""
    project = Project.query.get_or_404(project_id)
    
    form = MilestoneForm(project_id)
    
    if form.validate_on_submit():
        milestone = Milestone(
            project_id=project_id,
            name=form.name.data,
            description=form.description.data,
            target_date=form.target_date.data,
            is_critical=form.is_critical.data,
            acceptance_criteria=form.acceptance_criteria.data,
            verification_method=form.verification_method.data,
            responsible_id=form.responsible_id.data if form.responsible_id.data != 0 else None
        )
        
        db.session.add(milestone)
        db.session.commit()
        
        flash('Marco adicionado com sucesso!', 'success')
        return redirect(url_for('projects.project_milestones', project_id=project_id))
    
    milestones = Milestone.query.filter_by(project_id=project_id)\
        .order_by(Milestone.target_date).all()
    
    return render_template('projects/milestones.html',
                         project=project,
                         form=form,
                         milestones=milestones,
                         title=f'Marcos - {project.name}')


@projects_bp.route('/<int:project_id>/milestones/<int:milestone_id>/complete', methods=['POST'])
@login_required
@can_edit_project_decorator
def complete_milestone(project_id, milestone_id):
    """Marcar marco como completado"""
    milestone = Milestone.query.get_or_404(milestone_id)
    
    if milestone.project_id != project_id:
        flash('Marco não pertence a este projeto.', 'danger')
        return redirect(url_for('projects.project_milestones', project_id=project_id))
    
    milestone.status = 'achieved'
    milestone.actual_date = date.today()
    milestone.updated_at = datetime.utcnow()
    
    db.session.commit()
    
    flash('Marco marcado como alcançado!', 'success')
    return redirect(url_for('projects.project_milestones', project_id=project_id))


@projects_bp.route('/<int:project_id>/documents', methods=['GET', 'POST'])
@login_required
@can_view_project_decorator
def project_documents(project_id):
    """Gerenciar documentos do projeto"""
    project = Project.query.get_or_404(project_id)
    
    form = ProjectDocumentForm()
    
    if form.validate_on_submit():
        # Processar upload de arquivo
        if 'file' not in request.files:
            flash('Nenhum arquivo selecionado.', 'danger')
            return redirect(request.url)
        
        file = request.files['file']
        
        if file.filename == '':
            flash('Nenhum arquivo selecionado.', 'danger')
            return redirect(request.url)
        
        if file:
            filename = secure_filename(file.filename)
            upload_folder = current_app.config['UPLOAD_FOLDER']
            project_folder = os.path.join(upload_folder, 'documents', f'project_{project_id}')
            os.makedirs(project_folder, exist_ok=True)
            
            filepath = os.path.join(project_folder, filename)
            file.save(filepath)
            
            document = ProjectDocument(
                project_id=project_id,
                title=form.title.data,
                description=form.description.data,
                file_path=filepath,
                file_name=filename,
                file_size=os.path.getsize(filepath),
                file_type=filename.rsplit('.', 1)[1].lower() if '.' in filename else '',
                category=form.category.data,
                version=form.version.data,
                is_public=form.is_public.data,
                can_edit=form.can_edit.data,
                uploaded_by_id=current_user.id
            )
            
            db.session.add(document)
            db.session.commit()
            
            flash('Documento enviado com sucesso!', 'success')
            return redirect(url_for('projects.project_documents', project_id=project_id))
    
    documents = ProjectDocument.query.filter_by(project_id=project_id)\
        .order_by(ProjectDocument.uploaded_at.desc()).all()
    
    return render_template('projects/documents.html',
                         project=project,
                         form=form,
                         documents=documents,
                         title=f'Documentos - {project.name}')


@projects_bp.route('/document/<int:document_id>/download')
@login_required
def download_document(document_id):
    """Download de documento"""
    document = ProjectDocument.query.get_or_404(document_id)
    
    # Verificar permissão - função de verificação simplificada
    if not current_user.is_admin:
        if current_user.is_project_manager:
            if document.project.manager_id != current_user.id:
                # Verificar se é membro da equipe
                is_member = ProjectMember.query.filter_by(
                    project_id=document.project_id,
                    user_id=current_user.id,
                    is_active=True
                ).first()
                
                if not is_member and not document.is_public:
                    flash('Acesso negado.', 'danger')
                    return redirect(url_for('main.dashboard'))
        else:
            # Usuário normal precisa ser membro ou documento ser público
            is_member = ProjectMember.query.filter_by(
                project_id=document.project_id,
                user_id=current_user.id,
                is_active=True
            ).first()
            
            if not is_member and not document.is_public:
                flash('Acesso negado.', 'danger')
                return redirect(url_for('main.dashboard'))
    
    if not os.path.exists(document.file_path):
        flash('Arquivo não encontrado.', 'danger')
        return redirect(url_for('projects.project_documents', project_id=document.project_id))
    
    return send_file(document.file_path, as_attachment=True, download_name=document.file_name)


@projects_bp.route('/<int:project_id>/gantt')
@login_required
@can_view_project_decorator
def project_gantt(project_id):
    """Gráfico de Gantt do projeto"""
    project = Project.query.get_or_404(project_id)
    
    # Verificar ou criar gráfico de Gantt
    gantt_chart = GanttChart.query.filter_by(project_id=project_id).first()
    
    if not gantt_chart:
        gantt_chart = GanttChart(
            project_id=project_id,
            name=f'Gantt - {project.name}',
            start_date=project.start_date,
            end_date=project.target_end_date or project.start_date
        )
        db.session.add(gantt_chart)
        db.session.commit()
    
    # Gerar dados do Gantt (simplificado)
    tasks = Task.query.filter_by(project_id=project_id).all()
    gantt_data = {
        'tasks': [],
        'links': []
    }
    
    for task in tasks:
        task_data = {
            'id': task.id,
            'text': task.name,
            'start_date': task.planned_start_date.strftime('%Y-%m-%d') if task.planned_start_date else '',
            'end_date': task.planned_end_date.strftime('%Y-%m-%d') if task.planned_end_date else '',
            'progress': task.progress / 100 if task.progress else 0,
            'color': '#007bff' if task.status == 'in_progress' else 
                    '#28a745' if task.status == 'completed' else 
                    '#6c757d'
        }
        gantt_data['tasks'].append(task_data)
    
    return render_template('projects/gantt.html',
                         project=project,
                         gantt_chart=gantt_chart,
                         gantt_data=gantt_data,
                         title=f'Gráfico de Gantt - {project.name}')


@projects_bp.route('/<int:project_id>/status/update', methods=['POST'])
@login_required
@can_edit_project_decorator
def update_project_status(project_id):
    """Atualizar status do projeto"""
    project = Project.query.get_or_404(project_id)
    
    new_status = request.form.get('status')
    
    if new_status not in ['planning', 'active', 'on_hold', 'completed', 'cancelled']:
        flash('Status inválido.', 'danger')
        return redirect(url_for('projects.project_detail', project_id=project_id))
    
    old_status = project.status
    project.status = new_status
    
    if new_status == 'completed':
        project.actual_end_date = date.today()
    
    project.updated_at = datetime.utcnow()
    db.session.commit()
    
    # Notificar mudança de status
    notification = Notification(
        user_id=project.manager_id,
        title='Status do Projeto Atualizado',
        message=f'O projeto {project.name} foi alterado de {old_status} para {new_status}',
        type='info',
        icon='fas fa-info-circle',
        action_url=url_for('projects.project_detail', project_id=project_id),
        action_text='Ver Projeto',
        source_type='project',
        source_id=project_id
    )
    db.session.add(notification)
    db.session.commit()
    
    flash(f'Status do projeto atualizado para {new_status}.', 'success')
    return redirect(url_for('projects.project_detail', project_id=project_id))


@projects_bp.route('/<int:project_id>/progress/update', methods=['POST'])
@login_required
@can_edit_project_decorator
def update_project_progress(project_id):
    """Atualizar progresso do projeto"""
    project = Project.query.get_or_404(project_id)
    
    try:
        new_progress = int(request.form.get('progress', 0))
        
        if not 0 <= new_progress <= 100:
            flash('Progresso deve estar entre 0 e 100.', 'danger')
            return redirect(url_for('projects.project_detail', project_id=project_id))
        
        old_progress = project.progress
        project.progress = new_progress
        project.updated_at = datetime.utcnow()
        
        db.session.commit()
        
        flash(f'Progresso do projeto atualizado para {new_progress}%.', 'success')
        
    except ValueError:
        flash('Valor de progresso inválido.', 'danger')
    
    return redirect(url_for('projects.project_detail', project_id=project_id))


@projects_bp.route('/<int:project_id>/api/stats')
@login_required
@can_view_project_decorator
def api_project_stats(project_id):
    """API para estatísticas do projeto"""
    project = Project.query.get_or_404(project_id)
    
    stats = {
        'project': {
            'id': project.id,
            'name': project.name,
            'code': project.code,
            'status': project.status,
            'progress': project.progress,
            'health_score': project.health_score if hasattr(project, 'health_score') else 0,
            'remaining_days': project.get_remaining_days() if hasattr(project, 'get_remaining_days') else 0
        },
        'tasks': {
            'total': Task.query.filter_by(project_id=project_id).count(),
            'completed': Task.query.filter_by(project_id=project_id, status='completed').count(),
            'in_progress': Task.query.filter_by(project_id=project_id, status='in_progress').count(),
            'overdue': Task.query.filter(
                Task.project_id == project_id,
                Task.planned_end_date < date.today(),
                Task.status.in_(['not_started', 'in_progress'])
            ).count() if hasattr(Task, 'planned_end_date') else 0
        },
        'risks': {
            'total': Risk.query.filter_by(project_id=project_id).count(),
            'critical': Risk.query.filter_by(project_id=project_id, priority='critical').count(),
            'open': Risk.query.filter_by(project_id=project_id, status='open').count()
        },
        'team': {
            'total': ProjectMember.query.filter_by(project_id=project_id, is_active=True).count()
        }
    }
    
    return jsonify(stats)


@projects_bp.route('/<int:project_id>/kanban')
@login_required
@can_view_project_decorator
def project_kanban(project_id):
    """Quadro Kanban do projeto"""
    project = Project.query.get_or_404(project_id)
    
    # Obter tarefas por status
    tasks_by_status = {
        'not_started': Task.query.filter_by(project_id=project_id, status='not_started').all(),
        'in_progress': Task.query.filter_by(project_id=project_id, status='in_progress').all(),
        'completed': Task.query.filter_by(project_id=project_id, status='completed').all(),
        'on_hold': Task.query.filter_by(project_id=project_id, status='on_hold').all()
    }
    
    return render_template('projects/kanban.html',
                         project=project,
                         tasks_by_status=tasks_by_status,
                         title=f'Kanban - {project.name}')

@projects_bp.route('/gantt')
@login_required
def gantt_chart():
    """Gráfico Gantt dos projetos"""
    from project_manager.models.project import Project
    from project_manager.models.task import Task
    
    # Obter projetos visíveis para o usuário
    if current_user.is_admin:
        projects = Project.query.all()
    elif current_user.is_project_manager:
        projects = Project.query.filter_by(manager_id=current_user.id).all()
    else:
        # Projetos onde o usuário tem tarefas
        projects = Project.query.join(Task, Task.project_id == Project.id)\
            .filter(Task.assigned_to_id == current_user.id).distinct().all()
    
    # Preparar dados para o Gantt
    gantt_data = []
    for project in projects:
        project_tasks = Task.query.filter_by(project_id=project.id).all()
        
        gantt_data.append({
            'id': project.id,
            'name': project.name,
            'start': project.start_date.isoformat() if project.start_date else None,
            'end': project.target_end_date.isoformat() if project.target_end_date else None,
            'progress': project.progress or 0,
            'tasks': [
                {
                    'id': task.id,
                    'name': task.name,
                    'start': task.planned_start_date.isoformat() if task.planned_start_date else None,
                    'end': task.planned_end_date.isoformat() if task.planned_end_date else None,
                    'progress': task.progress or 0,
                    'status': task.status
                }
                for task in project_tasks
            ]
        })
    
    return render_template('projects/gantt.html',
                         title='Gráfico Gantt',
                         projects=projects,
                         gantt_data=gantt_data)

@projects_bp.route('/<int:project_id>/calendar')
@login_required
@can_view_project_decorator
def project_calendar(project_id):
    """Calendário do projeto"""
    project = Project.query.get_or_404(project_id)
    
    # Obter eventos (tarefas, marcos, reuniões)
    tasks = Task.query.filter_by(project_id=project_id).all()
    milestones = Milestone.query.filter_by(project_id=project_id).all()
    meetings = ProjectMeeting.query.filter_by(project_id=project_id).all()
    
    events = []
    
    # Adicionar tarefas
    for task in tasks:
        if task.planned_start_date and task.planned_end_date:
            events.append({
                'title': f'Tarefa: {task.name}',
                'start': task.planned_start_date.isoformat(),
                'end': task.planned_end_date.isoformat(),
                'color': '#007bff',
                'url': url_for('tasks.task_detail', task_id=task.id) if hasattr('tasks', 'task_detail') else '#'
            })
    
    # Adicionar marcos
    for milestone in milestones:
        if milestone.target_date:
            events.append({
                'title': f'Marco: {milestone.name}',
                'start': milestone.target_date.isoformat(),
                'allDay': True,
                'color': '#28a745' if milestone.status == 'achieved' else '#ffc107',
                'url': '#'
            })
    
    # Adicionar reuniões
    for meeting in meetings:
        if meeting.scheduled_date:
            events.append({
                'title': f'Reunião: {meeting.title}',
                'start': meeting.scheduled_date.isoformat(),
                'color': '#17a2b8',
                'url': '#'
            })
    
    return render_template('projects/calendar.html',
                         project=project,
                         events=events,
                         title=f'Calendário - {project.name}')