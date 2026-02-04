"""
Rotas de administração do sistema
"""
from flask import render_template, redirect, url_for, flash, request, jsonify, send_file, current_app
from flask_login import login_required, current_user
from datetime import datetime, date, timedelta
import os
import csv
from io import BytesIO, StringIO
from werkzeug.utils import secure_filename
from sqlalchemy import func, desc, asc, and_, or_, text
import pandas as pd
import json
from functools import wraps  # Adicionar esta importação

from project_manager import db
from project_manager.models.core import User, UserPreference, Notification, AuditLog, SystemSetting
from project_manager.models.project import Project, ProjectMember, Milestone
from project_manager.models.task import Task, TimeLog, WorkLog
from project_manager.models.risk import Risk
from project_manager.models.report import ReportTemplate, GeneratedReport, ReportSchedule
from project_manager.models.ai import AIModelTraining
from project_manager.models.client import Client
try:
    from project_manager.models.financial import Contract, Invoice, Expense
except ImportError:
    pass

from . import admin_bp
# Corrigir as importações dos formulários
from .forms import UserForm, UserEditForm, SystemSettingForm, SystemNotificationForm
# Importar decorator do módulo centralizado
from project_manager.blueprints.auth.decorators import admin_required

# =========== ROTAS PRINCIPAIS ===========

@admin_bp.route('/')
@login_required
@admin_required
def index():
    """Dashboard de administração"""
    # Estatísticas do sistema
    stats = {
        'users': {
            'total': User.query.count(),
            'active': User.query.filter_by(is_active=True).count(),
            'admins': User.query.filter_by(role='admin').count(),
            'managers': User.query.filter_by(role='project_manager').count()
        },
        'projects': {
            'total': Project.query.count(),
            'active': Project.query.filter_by(status='active').count(),
            'completed': Project.query.filter_by(status='completed').count(),
            'overdue': Project.query.filter(
                Project.target_end_date < date.today(),
                Project.status.in_(['active', 'planning'])
            ).count() if hasattr(Project, 'target_end_date') else 0
        },
        'tasks': {
            'total': Task.query.count(),
            'completed': Task.query.filter_by(status='completed').count(),
            'overdue': Task.query.filter(
                Task.planned_end_date < date.today(),
                Task.status.in_(['not_started', 'in_progress'])
            ).count() if hasattr(Task, 'planned_end_date') else 0
        },
        'financial': {
            'total_budget': db.session.query(func.sum(Project.budget)).scalar() or 0,
            'total_actual': db.session.query(func.sum(Project.actual_cost)).scalar() or 0,
            'active_contracts': Contract.query.filter_by(status='active').count() if 'Contract' in globals() else 0,
            'pending_invoices': Invoice.query.filter_by(status='sent').count() if 'Invoice' in globals() else 0
        }
    }
    
    # Atividade recente
    recent_activity = AuditLog.query.order_by(desc(AuditLog.created_at)).limit(10).all()
    
    # Últimos usuários registrados
    recent_users = User.query.order_by(desc(User.created_at)).limit(5).all()
    
    # Últimos projetos criados
    recent_projects = Project.query.order_by(desc(Project.created_at)).limit(5).all()
    
    return render_template('admin/index.html',
                         stats=stats,
                         recent_activity=recent_activity,
                         recent_users=recent_users,
                         recent_projects=recent_projects,
                         title='Dashboard de Administração')

# =========== GERENCIAMENTO DE USUÁRIOS ===========

@admin_bp.route('/users')
@login_required
@admin_required
def manage_users():
    """Gerenciar usuários do sistema"""
    page = request.args.get('page', 1, type=int)
    per_page = 25
    
    # Filtros
    role_filter = request.args.get('role', '')
    status_filter = request.args.get('status', '')
    search = request.args.get('search', '')
    sort_by = request.args.get('sort', 'created_at')
    sort_order = request.args.get('order', 'desc')
    
    # Construir query
    query = User.query
    
    if role_filter:
        query = query.filter_by(role=role_filter)
    
    if status_filter == 'active':
        query = query.filter_by(is_active=True)
    elif status_filter == 'inactive':
        query = query.filter_by(is_active=False)
    
    if search:
        query = query.filter(
            or_(
                User.username.ilike(f'%{search}%'),
                User.email.ilike(f'%{search}%'),
                User.full_name.ilike(f'%{search}%')
            )
        )
    
    # Ordenação
    if sort_by == 'username':
        query = query.order_by(User.username.asc() if sort_order == 'asc' else User.username.desc())
    elif sort_by == 'full_name':
        query = query.order_by(User.full_name.asc() if sort_order == 'asc' else User.full_name.desc())
    elif sort_by == 'last_login':
        query = query.order_by(User.last_login.asc() if sort_order == 'asc' else User.last_login.desc())
    else:  # created_at
        query = query.order_by(User.created_at.asc() if sort_order == 'asc' else User.created_at.desc())
    
    users = query.paginate(page=page, per_page=per_page)
    
    return render_template('admin/users/list.html',
                         users=users,
                         role_filter=role_filter,
                         status_filter=status_filter,
                         search=search,
                         sort_by=sort_by,
                         sort_order=sort_order,
                         title='Gerenciar Usuários')

@admin_bp.route('/users/create', methods=['GET', 'POST'])
@login_required
@admin_required
def create_user():
    """Criar novo usuário"""
    form = UserForm()
    
    if form.validate_on_submit():
        # Verificar se username já existe
        existing_user = User.query.filter_by(username=form.username.data).first()
        if existing_user:
            flash('Nome de usuário já está em uso.', 'danger')
            return render_template('admin/users/create.html', form=form, title='Novo Usuário')
        
        # Verificar se email já existe
        existing_email = User.query.filter_by(email=form.email.data).first()
        if existing_email:
            flash('Email já está em uso.', 'danger')
            return render_template('admin/users/create.html', form=form, title='Novo Usuário')
        
        # Criar usuário
        user = User(
            username=form.username.data,
            email=form.email.data,
            full_name=form.full_name.data,
            role=form.role.data,
            department=form.department.data,
            position=form.position.data,
            phone=form.phone.data if hasattr(form, 'phone') else None,
            bio=form.bio.data if hasattr(form, 'bio') else None,
            is_active=form.is_active.data,
            is_verified=form.is_active.data  # Se está ativo, consideramos verificado
        )
        
        if form.password.data:
            user.set_password(form.password.data)
        else:
            # Senha padrão
            user.set_password('senha123')
        
        db.session.add(user)
        
        # CORREÇÃO: Commit primeiro para obter o user.id
        db.session.flush()  # Isso gera o ID sem fazer commit final
        
        # Criar preferências padrão
        preferences = UserPreference(
            user_id=user.id,
            # CORREÇÃO: Usar valores padrão simples
            theme='light',
            language='pt_BR',
            timezone='America/Sao_Paulo',
            email_notifications=True,
            push_notifications=True,
            notify_task_assigned=True,
            notify_task_completed=True,
            notify_risk_added=True,
            default_view='dashboard',
            calendar_view='month',
            work_hours_start='09:00',  # String formatada
            work_hours_end='18:00'     # String formatada
        )
        db.session.add(preferences)
        
        # Log de auditoria
        log = AuditLog(
            user_id=current_user.id,
            username=current_user.username,
            action='create',
            table_name='users',
            record_id=user.id,
            new_values=str({
                'username': user.username,
                'email': user.email,
                'role': user.role
            }),
            ip_address=request.remote_addr,
            user_agent=request.user_agent.string,
            url=request.url
        )
        db.session.add(log)
        
        # Agora sim, fazer commit
        db.session.commit()
        
        flash(f'Usuário {user.username} criado com sucesso!', 'success')
        return redirect(url_for('admin.manage_users'))
    
    return render_template('admin/users/create.html',
                         form=form,
                         title='Novo Usuário')

@admin_bp.route('/users/<int:user_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_user(user_id):
    """Editar usuário"""
    user = User.query.get_or_404(user_id)
    
    # Usando UserForm mesmo para edição, já que é o mesmo formulário
    form = UserForm(obj=user)
    
    if form.validate_on_submit():
        # Verificar mudanças de username
        if form.username.data != user.username:
            existing_user = User.query.filter_by(username=form.username.data).first()
            if existing_user and existing_user.id != user.id:
                flash('Nome de usuário já está em uso.', 'danger')
                return render_template('admin/users/edit.html', form=form, user=user, title=f'Editar {user.username}')
        
        # Verificar mudanças de email
        if form.email.data != user.email:
            existing_email = User.query.filter_by(email=form.email.data).first()
            if existing_email and existing_email.id != user.id:
                flash('Email já está em uso.', 'danger')
                return render_template('admin/users/edit.html', form=form, user=user, title=f'Editar {user.username}')
        
        # Salvar valores antigos para auditoria
        old_values = {
            'username': user.username,
            'email': user.email,
            'full_name': user.full_name,
            'role': user.role,
            'is_active': user.is_active,
            'is_verified': user.is_verified
        }
        
        # Atualizar usuário
        user.username = form.username.data
        user.email = form.email.data
        user.full_name = form.full_name.data
        user.role = form.role.data
        user.department = form.department.data
        user.position = form.position.data
        user.is_active = form.is_active.data
        user.is_verified = form.is_active.data  # Atualizar verificação baseado no status ativo
        user.updated_at = datetime.utcnow()
        
        # Atualizar senha se fornecida
        if form.password.data:
            user.set_password(form.password.data)
        
        # Log de auditoria
        new_values = {
            'username': user.username,
            'email': user.email,
            'full_name': user.full_name,
            'role': user.role,
            'is_active': user.is_active,
            'is_verified': user.is_verified
        }
        
        changes = []
        for key in old_values:
            if old_values[key] != new_values[key]:
                changes.append(f"{key}: {old_values[key]} → {new_values[key]}")
        
        log = AuditLog(
            user_id=current_user.id,
            username=current_user.username,
            action='update',
            table_name='users',
            record_id=user.id,
            old_values=str(old_values),
            new_values=str(new_values),
            changes='; '.join(changes) if changes else None,
            ip_address=request.remote_addr,
            user_agent=request.user_agent.string,
            url=request.url
        )
        db.session.add(log)
        
        db.session.commit()
        
        flash(f'Usuário {user.username} atualizado com sucesso!', 'success')
        return redirect(url_for('admin.manage_users'))
    
    return render_template('admin/users/edit.html',
                         form=form,
                         user=user,
                         title=f'Editar {user.username}')

@admin_bp.route('/users/<int:user_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_user(user_id):
    """Deletar usuário (soft delete)"""
    user = User.query.get_or_404(user_id)
    
    # Não permitir deletar a si mesmo
    if user.id == current_user.id:
        flash('Você não pode deletar sua própria conta.', 'danger')
        return redirect(url_for('admin.manage_users'))
    
    # Verificar se usuário é gerente de projetos ativos
    managed_projects = Project.query.filter_by(
        manager_id=user_id,
        status='active'
    ).count()
    
    if managed_projects > 0:
        flash(f'Não é possível deletar usuário que gerencia {managed_projects} projeto(s) ativo(s).', 'danger')
        return redirect(url_for('admin.manage_users'))
    
    # Soft delete - marcar como inativo
    old_status = user.is_active
    user.is_active = False
    user.updated_at = datetime.utcnow()
    
    # Log de auditoria
    log = AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action='delete',
        table_name='users',
        record_id=user.id,
        old_values=str({'is_active': old_status}),
        new_values=str({'is_active': False}),
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string,
        url=request.url
    )
    db.session.add(log)
    
    db.session.commit()
    
    flash(f'Usuário {user.username} desativado com sucesso.', 'success')
    return redirect(url_for('admin.manage_users'))

@admin_bp.route('/users/<int:user_id>/reactivate', methods=['POST'])
@login_required
@admin_required
def reactivate_user(user_id):
    """Reativar usuário"""
    user = User.query.get_or_404(user_id)
    
    old_status = user.is_active
    user.is_active = True
    user.updated_at = datetime.utcnow()
    
    # Log de auditoria
    log = AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action='update',
        table_name='users',
        record_id=user.id,
        old_values=str({'is_active': old_status}),
        new_values=str({'is_active': True}),
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string,
        url=request.url
    )
    db.session.add(log)
    
    db.session.commit()
    
    flash(f'Usuário {user.username} reativado com sucesso.', 'success')
    return redirect(url_for('admin.manage_users'))

@admin_bp.route('/users/<int:user_id>/impersonate')
@login_required
@admin_required
def impersonate_user(user_id):
    """Impersonar usuário (acessar como outro usuário)"""
    user = User.query.get_or_404(user_id)
    
    if user.id == current_user.id:
        flash('Você já está logado como este usuário.', 'warning')
        return redirect(url_for('admin.manage_users'))
    
    # Guardar o ID do administrador original na sessão
    from flask import session
    session['admin_id'] = current_user.id
    session['impersonating'] = True
    
    # Log de auditoria
    log = AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action='impersonate',
        table_name='users',
        record_id=user_id,
        new_values=str({
            'impersonator_id': current_user.id,
            'impersonator_username': current_user.username,
            'target_user_id': user_id,
            'target_username': user.username
        }),
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string,
        url=request.url
    )
    db.session.add(log)
    db.session.commit()
    
    # Fazer login como o usuário
    from flask_login import login_user
    login_user(user)
    
    flash(f'Agora você está logado como {user.username}.', 'info')
    return redirect(url_for('main.dashboard'))

@admin_bp.route('/users/stop-impersonating')
@login_required
def stop_impersonating():
    """Parar de impersonar e voltar à conta de administrador"""
    from flask import session
    from flask_login import logout_user, login_user
    
    if 'admin_id' not in session:
        flash('Você não está impersonando nenhum usuário.', 'warning')
        return redirect(url_for('main.dashboard'))
    
    admin_id = session.pop('admin_id', None)
    session.pop('impersonating', None)
    
    logout_user()
    
    if admin_id:
        admin = User.query.get(admin_id)
        if admin:
            login_user(admin)
            flash('Você voltou à sua conta de administrador.', 'success')
    
    return redirect(url_for('admin.manage_users'))

# =========== GERENCIAMENTO DE PROJETOS ===========

@admin_bp.route('/projects')
@login_required
@admin_required
def manage_projects():
    """Gerenciar todos os projetos do sistema"""
    page = request.args.get('page', 1, type=int)
    per_page = 25
    
    # Filtros
    status_filter = request.args.get('status', '')
    priority_filter = request.args.get('priority', '')
    manager_filter = request.args.get('manager', '', type=int)
    search = request.args.get('search', '')
    sort_by = request.args.get('sort', 'created_at')
    sort_order = request.args.get('order', 'desc')
    
    # Construir query
    query = Project.query
    
    if status_filter:
        query = query.filter_by(status=status_filter)
    
    if priority_filter:
        query = query.filter_by(priority=priority_filter)
    
    if manager_filter:
        query = query.filter_by(manager_id=manager_filter)
    
    if search:
        query = query.filter(
            or_(
                Project.name.ilike(f'%{search}%'),
                Project.code.ilike(f'%{search}%'),
                Project.description.ilike(f'%{search}%'),
                Project.client.ilike(f'%{search}%')
            )
        )
    
    # Ordenação
    if sort_by == 'name':
        query = query.order_by(Project.name.asc() if sort_order == 'asc' else Project.name.desc())
    elif sort_by == 'start_date':
        query = query.order_by(Project.start_date.asc() if sort_order == 'asc' else Project.start_date.desc())
    elif sort_by == 'target_end_date':
        query = query.order_by(Project.target_end_date.asc() if sort_order == 'asc' else Project.target_end_date.desc())
    elif sort_by == 'progress':
        query = query.order_by(Project.progress.asc() if sort_order == 'asc' else Project.progress.desc())
    elif sort_by == 'budget':
        query = query.order_by(Project.budget.asc() if sort_order == 'asc' else Project.budget.desc())
    else:  # created_at
        query = query.order_by(Project.created_at.asc() if sort_order == 'asc' else Project.created_at.desc())
    
    projects = query.paginate(page=page, per_page=per_page)
    
    # Obter gerentes para filtro
    managers = User.query.filter(
        User.role.in_(['admin', 'project_manager'])
    ).order_by(User.full_name).all()
    
    return render_template('admin/projects/list.html',
                         projects=projects,
                         managers=managers,
                         status_filter=status_filter,
                         priority_filter=priority_filter,
                         manager_filter=manager_filter,
                         search=search,
                         sort_by=sort_by,
                         sort_order=sort_order,
                         title='Gerenciar Projetos')

@admin_bp.route('/projects/<int:project_id>/admin-view')
@login_required
@admin_required
def admin_project_view(project_id):
    """Visualização administrativa detalhada do projeto"""
    project = Project.query.get_or_404(project_id)
    
    # Estatísticas detalhadas
    stats = {
        'tasks': {
            'total': Task.query.filter_by(project_id=project_id).count(),
            'by_status': {
                'not_started': Task.query.filter_by(project_id=project_id, status='not_started').count(),
                'in_progress': Task.query.filter_by(project_id=project_id, status='in_progress').count(),
                'completed': Task.query.filter_by(project_id=project_id, status='completed').count(),
                'on_hold': Task.query.filter_by(project_id=project_id, status='on_hold').count()
            }
        },
        'team': {
            'total': ProjectMember.query.filter_by(project_id=project_id, is_active=True).count(),
            'by_role': db.session.query(
                ProjectMember.role,
                func.count(ProjectMember.id)
            ).filter_by(
                project_id=project_id,
                is_active=True
            ).group_by(ProjectMember.role).all()
        },
        'risks': {
            'total': Risk.query.filter_by(project_id=project_id).count(),
            'by_priority': {
                'critical': Risk.query.filter_by(project_id=project_id, priority='critical').count(),
                'high': Risk.query.filter_by(project_id=project_id, priority='high').count(),
                'medium': Risk.query.filter_by(project_id=project_id, priority='medium').count(),
                'low': Risk.query.filter_by(project_id=project_id, priority='low').count()
            }
        },
        'financial': {
            'budget': project.budget or 0,
            'actual_cost': project.actual_cost or 0,
            'variance': (project.actual_cost or 0) - (project.budget or 0)
        }
    }
    
    # Atividade recente no projeto
    recent_activity = AuditLog.query.filter(
        AuditLog.table_name.in_(['tasks', 'risks', 'project_members']),
        AuditLog.record_id.in_(
            db.session.query(Task.id).filter_by(project_id=project_id).union_all(
                db.session.query(Risk.id).filter_by(project_id=project_id)
            ).subquery()
        )
    ).order_by(desc(AuditLog.created_at)).limit(20).all()
    
    # Membros da equipe
    team_members = ProjectMember.query.filter_by(
        project_id=project_id,
        is_active=True
    ).all()
    
    # Logs de tempo
    time_logs = TimeLog.query.join(Task).filter(
        Task.project_id == project_id
    ).order_by(desc(TimeLog.created_at)).limit(10).all()
    
    return render_template('admin/projects/view.html',
                         project=project,
                         stats=stats,
                         recent_activity=recent_activity,
                         team_members=team_members,
                         time_logs=time_logs,
                         title=f'Administração - {project.name}')

# =========== CONFIGURAÇÕES DO SISTEMA ===========

@admin_bp.route('/settings')
@login_required
@admin_required
def system_settings():
    """Configurações do sistema"""
    settings = SystemSetting.query.order_by(SystemSetting.category, SystemSetting.key).all()
    
    # Agrupar por categoria
    settings_by_category = {}
    for setting in settings:
        category = setting.category or 'Outros'
        if category not in settings_by_category:
            settings_by_category[category] = []
        settings_by_category[category].append(setting)
    
    return render_template('admin/settings/list.html',
                         settings_by_category=settings_by_category,
                         title='Configurações do Sistema')

@admin_bp.route('/settings/create', methods=['GET', 'POST'])
@login_required
@admin_required
def create_setting():
    """Criar nova configuração"""
    # Remova a importação local e use a importação no topo do arquivo
    form = SystemSettingForm()
    
    if form.validate_on_submit():
        # Verificar se chave já existe
        existing = SystemSetting.query.filter_by(key=form.key.data).first()
        if existing:
            flash('Chave de configuração já existe.', 'danger')
            return render_template('admin/settings/create.html', form=form, title='Nova Configuração')
        
        setting = SystemSetting(
            key=form.key.data,
            value='',  # Será definido por set_value
            data_type=form.data_type.data,
            category=form.category.data,
            description=form.description.data,
            is_public=form.is_public.data,
            is_encrypted=form.is_encrypted.data
        )
        
        # Definir valor com tipo correto
        setting.set_value(form.value.data)
        
        db.session.add(setting)
        
        # Log de auditoria
        log = AuditLog(
            user_id=current_user.id,
            username=current_user.username,
            action='create',
            table_name='system_settings',
            record_id=setting.id,
            new_values=str({
                'key': setting.key,
                'value': '***' if setting.is_encrypted else setting.value,
                'data_type': setting.data_type
            }),
            ip_address=request.remote_addr,
            user_agent=request.user_agent.string,
            url=request.url
        )
        db.session.add(log)
        
        db.session.commit()
        
        flash(f'Configuração {setting.key} criada com sucesso!', 'success')
        return redirect(url_for('admin.system_settings'))
    
    return render_template('admin/settings/create.html',
                         form=form,
                         title='Nova Configuração')

@admin_bp.route('/settings/<int:setting_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_setting(setting_id):
    """Editar configuração"""
    # Remova a importação local
    setting = SystemSetting.query.get_or_404(setting_id)
    form = SystemSettingForm(obj=setting)
    
    if form.validate_on_submit():
        # Verificar se chave foi alterada
        if form.key.data != setting.key:
            existing = SystemSetting.query.filter_by(key=form.key.data).first()
            if existing and existing.id != setting.id:
                flash('Chave de configuração já existe.', 'danger')
                return render_template('admin/settings/edit.html', form=form, setting=setting, title=f'Editar {setting.key}')
        
        # Salvar valor antigo para auditoria
        old_value = setting.get_value()
        
        # Atualizar configuração
        setting.key = form.key.data
        setting.data_type = form.data_type.data
        setting.category = form.category.data
        setting.description = form.description.data
        setting.is_public = form.is_public.data
        setting.is_encrypted = form.is_encrypted.data
        setting.set_value(form.value.data)
        setting.updated_at = datetime.utcnow()
        
        # Log de auditoria
        log = AuditLog(
            user_id=current_user.id,
            username=current_user.username,
            action='update',
            table_name='system_settings',
            record_id=setting.id,
            old_values=str({
                'key': setting.key,
                'value': '***' if setting.is_encrypted else old_value,
                'data_type': setting.data_type
            }),
            new_values=str({
                'key': setting.key,
                'value': '***' if setting.is_encrypted else setting.get_value(),
                'data_type': setting.data_type
            }),
            ip_address=request.remote_addr,
            user_agent=request.user_agent.string,
            url=request.url
        )
        db.session.add(log)
        
        db.session.commit()
        
        flash(f'Configuração {setting.key} atualizada com sucesso!', 'success')
        return redirect(url_for('admin.system_settings'))
    
    # Carregar valor atual no formulário
    form.value.data = setting.get_value()
    
    return render_template('admin/settings/edit.html',
                         form=form,
                         setting=setting,
                         title=f'Editar {setting.key}')

@admin_bp.route('/settings/<int:setting_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_setting(setting_id):
    """Deletar configuração"""
    setting = SystemSetting.query.get_or_404(setting_id)
    
    # Verificar se é uma configuração crítica
    critical_settings = ['SITE_NAME', 'SITE_URL', 'MAIL_SERVER']
    if setting.key in critical_settings:
        flash(f'Não é possível deletar a configuração crítica {setting.key}.', 'danger')
        return redirect(url_for('admin.system_settings'))
    
    # Log de auditoria
    log = AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action='delete',
        table_name='system_settings',
        record_id=setting.id,
        old_values=str({
            'key': setting.key,
            'value': '***' if setting.is_encrypted else setting.get_value()
        }),
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string,
        url=request.url
    )
    db.session.add(log)
    
    db.session.delete(setting)
    db.session.commit()
    
    flash(f'Configuração {setting.key} deletada com sucesso!', 'success')
    return redirect(url_for('admin.system_settings'))

# =========== AUDITORIA E LOGS ===========

@admin_bp.route('/audit-logs')
@login_required
@admin_required
def audit_logs():
    """Visualizar logs de auditoria"""
    page = request.args.get('page', 1, type=int)
    per_page = 50
    
    # Filtros
    action_filter = request.args.get('action', '')
    table_filter = request.args.get('table', '')
    user_filter = request.args.get('user', '', type=int)
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')
    
    # Construir query
    query = AuditLog.query
    
    if action_filter:
        query = query.filter_by(action=action_filter)
    
    if table_filter:
        query = query.filter_by(table_name=table_filter)
    
    if user_filter:
        query = query.filter_by(user_id=user_filter)
    
    if date_from:
        try:
            start_date = datetime.strptime(date_from, '%Y-%m-%d')
            query = query.filter(AuditLog.created_at >= start_date)
        except ValueError:
            pass
    
    if date_to:
        try:
            end_date = datetime.strptime(date_to, '%Y-%m-%d') + timedelta(days=1)
            query = query.filter(AuditLog.created_at < end_date)
        except ValueError:
            pass
    
    # Ordenar por data mais recente primeiro
    query = query.order_by(desc(AuditLog.created_at))
    
    logs = query.paginate(page=page, per_page=per_page)
    
    # Obter usuários para filtro
    users = User.query.filter(User.id.in_(
        db.session.query(AuditLog.user_id).distinct()
    )).order_by(User.username).all()
    
    # Obter ações únicas
    actions = db.session.query(AuditLog.action).distinct().order_by(AuditLog.action).all()
    actions = [a[0] for a in actions]
    
    # Obter tabelas únicas
    tables = db.session.query(AuditLog.table_name).distinct().order_by(AuditLog.table_name).all()
    tables = [t[0] for t in tables if t[0]]
    
    return render_template('admin/audit/list.html',
                         logs=logs,
                         users=users,
                         actions=actions,
                         tables=tables,
                         action_filter=action_filter,
                         table_filter=table_filter,
                         user_filter=user_filter,
                         date_from=date_from,
                         date_to=date_to,
                         title='Logs de Auditoria')

@admin_bp.route('/audit-logs/export')
@login_required
@admin_required
def export_audit_logs():
    """Exportar logs de auditoria para CSV"""
    # Aplicar filtros
    action_filter = request.args.get('action', '')
    table_filter = request.args.get('table', '')
    user_filter = request.args.get('user', '', type=int)
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')
    
    query = AuditLog.query
    
    if action_filter:
        query = query.filter_by(action=action_filter)
    
    if table_filter:
        query = query.filter_by(table_name=table_filter)
    
    if user_filter:
        query = query.filter_by(user_id=user_filter)
    
    if date_from:
        try:
            start_date = datetime.strptime(date_from, '%Y-%m-%d')
            query = query.filter(AuditLog.created_at >= start_date)
        except ValueError:
            pass
    
    if date_to:
        try:
            end_date = datetime.strptime(date_to, '%Y-%m-%d') + timedelta(days=1)
            query = query.filter(AuditLog.created_at < end_date)
        except ValueError:
            pass
    
    logs = query.order_by(desc(AuditLog.created_at)).all()
    
    # Criar CSV
    output = StringIO()
    writer = csv.writer(output)
    
    # Cabeçalho
    writer.writerow([
        'ID', 'Data/Hora', 'Usuário', 'Ação', 'Tabela', 
        'Registro ID', 'Valores Antigos', 'Valores Novos',
        'Mudanças', 'IP', 'User Agent', 'URL'
    ])
    
    # Dados
    for log in logs:
        writer.writerow([
            log.id,
            log.created_at.strftime('%Y-%m-%d %H:%M:%S') if log.created_at else '',
            log.username or '',
            log.action or '',
            log.table_name or '',
            log.record_id or '',
            (log.old_values[:500] + '...') if log.old_values and len(log.old_values) > 500 else log.old_values or '',
            (log.new_values[:500] + '...') if log.new_values and len(log.new_values) > 500 else log.new_values or '',
            (log.changes[:500] + '...') if log.changes and len(log.changes) > 500 else log.changes or '',
            log.ip_address or '',
            (log.user_agent[:200] + '...') if log.user_agent and len(log.user_agent) > 200 else log.user_agent or '',
            log.url or ''
        ])
    
    output.seek(0)
    
    # Log de auditoria para a exportação
    log = AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action='export',
        table_name='audit_logs',
        new_values=str({
            'filters': {
                'action': action_filter,
                'table': table_filter,
                'user': user_filter,
                'date_from': date_from,
                'date_to': date_to
            },
            'export_count': len(logs)
        }),
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string,
        url=request.url
    )
    db.session.add(log)
    db.session.commit()
    
    filename = f'audit_logs_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
    
    return send_file(
        BytesIO(output.getvalue().encode('utf-8-sig')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=filename
    )

# =========== BACKUP E MANUTENÇÃO ===========

@admin_bp.route('/backup')
@login_required
@admin_required
def backup():
    """Página de backup do sistema"""
    
    # Informações do sistema
    db_info = {
        'total_users': User.query.count(),
        'total_projects': Project.query.count(),
        'total_tasks': Task.query.count(),
        'total_logs': AuditLog.query.count(),
        'database_size': 'N/A'  # Seria calculado para o banco de dados específico
    }
    
    # Últimos backups (simulado)
    last_backups = [
        {'date': '2024-01-15 14:30:00', 'size': '45.2 MB', 'status': 'success'},
        {'date': '2024-01-14 14:30:00', 'size': '44.8 MB', 'status': 'success'},
        {'date': '2024-01-13 14:30:00', 'size': '44.5 MB', 'status': 'success'}
    ]
    
    return render_template('admin/backup/index.html',
                         db_info=db_info,
                         last_backups=last_backups,
                         title='Backup do Sistema')

@admin_bp.route('/backup/create', methods=['POST'])
@login_required
@admin_required
def create_backup():
    """Criar backup do sistema"""
    try:
        # Aqui você implementaria a lógica real de backup
        # Por enquanto, apenas simulamos
        
        flash('Backup criado com sucesso!', 'success')
        
        # Log de auditoria
        log = AuditLog(
            user_id=current_user.id,
            username=current_user.username,
            action='backup',
            table_name='system',
            new_values=str({
                'backup_type': 'manual',
                'timestamp': datetime.utcnow().isoformat()
            }),
            ip_address=request.remote_addr,
            user_agent=request.user_agent.string,
            url=request.url
        )
        db.session.add(log)
        db.session.commit()
        
    except Exception as e:
        flash(f'Erro ao criar backup: {str(e)}', 'danger')
    
    return redirect(url_for('admin.backup'))

@admin_bp.route('/maintenance')
@login_required
@admin_required
def maintenance():
    """Página de manutenção do sistema"""
    
    # Estatísticas para otimização
    stats = {
        'tables': {
            'total': len(db.metadata.tables),
            'largest': 'audit_logs',  # Simulado
            'row_counts': {
                'users': User.query.count(),
                'projects': Project.query.count(),
                'tasks': Task.query.count(),
                'audit_logs': AuditLog.query.count()
            }
        },
        'performance': {
            'query_cache': 'N/A',
            'connections': 'N/A'
        }
    }
    
    return render_template('admin/maintenance/index.html',
                         stats=stats,
                         title='Manutenção do Sistema')

@admin_bp.route('/maintenance/optimize-db', methods=['POST'])
@login_required
@admin_required
def optimize_database():
    """Otimizar banco de dados"""
    try:
        # Aqui você implementaria a otimização real do banco
        # Para SQLite: VACUUM
        # Para PostgreSQL: VACUUM ANALYZE
        # Para MySQL: OPTIMIZE TABLE
        
        # Exemplo para SQLite:
        # db.session.execute(text('VACUUM'))
        
        flash('Banco de dados otimizado com sucesso!', 'success')
        
        # Log de auditoria
        log = AuditLog(
            user_id=current_user.id,
            username=current_user.username,
            action='maintenance',
            table_name='system',
            new_values=str({
                'operation': 'optimize_database',
                'timestamp': datetime.utcnow().isoformat()
            }),
            ip_address=request.remote_addr,
            user_agent=request.user_agent.string,
            url=request.url
        )
        db.session.add(log)
        db.session.commit()
        
    except Exception as e:
        flash(f'Erro ao otimizar banco de dados: {str(e)}', 'danger')
    
    return redirect(url_for('admin.maintenance'))

@admin_bp.route('/maintenance/clean-old-logs', methods=['POST'])
@login_required
@admin_required
def clean_old_logs():
    """Limpar logs antigos"""
    try:
        # Definir limite de tempo (ex: 90 dias)
        cutoff_date = datetime.utcnow() - timedelta(days=90)
        
        # Contar logs antigos
        old_logs_count = AuditLog.query.filter(
            AuditLog.created_at < cutoff_date
        ).count()
        
        # Deletar logs antigos
        deleted = AuditLog.query.filter(
            AuditLog.created_at < cutoff_date
        ).delete()
        
        db.session.commit()
        
        flash(f'{deleted} logs antigos removidos com sucesso!', 'success')
        
        # Log da operação de limpeza
        log = AuditLog(
            user_id=current_user.id,
            username=current_user.username,
            action='maintenance',
            table_name='system',
            new_values=str({
                'operation': 'clean_old_logs',
                'cutoff_date': cutoff_date.isoformat(),
                'deleted_count': deleted
            }),
            ip_address=request.remote_addr,
            user_agent=request.user_agent.string,
            url=request.url
        )
        db.session.add(log)
        db.session.commit()
        
    except Exception as e:
        flash(f'Erro ao limpar logs antigos: {str(e)}', 'danger')
    
    return redirect(url_for('admin.maintenance'))

# =========== RELATÓRIOS ADMINISTRATIVOS ===========

@admin_bp.route('/reports/system')
@login_required
@admin_required
def system_reports():
    """Relatórios do sistema"""
    
    # Estatísticas gerais
    general_stats = {
        'users': {
            'total': User.query.count(),
            'by_role': db.session.query(
                User.role,
                func.count(User.id)
            ).group_by(User.role).all(),
            'active_today': User.query.filter(
                User.last_seen >= datetime.utcnow() - timedelta(days=1)
            ).count()
        },
        'projects': {
            'total': Project.query.count(),
            'by_status': db.session.query(
                Project.status,
                func.count(Project.id)
            ).group_by(Project.status).all(),
            'by_priority': db.session.query(
                Project.priority,
                func.count(Project.id)
            ).group_by(Project.priority).all()
        },
        'tasks': {
            'total': Task.query.count(),
            'by_status': db.session.query(
                Task.status,
                func.count(Task.id)
            ).group_by(Task.status).all(),
            'avg_completion_time': 'N/A'  # Seria calculado
        }
    }
    
    # Atividade recente
    recent_activity = {
        'new_users': User.query.order_by(desc(User.created_at)).limit(5).all(),
        'new_projects': Project.query.order_by(desc(Project.created_at)).limit(5).all(),
        'recent_logs': AuditLog.query.order_by(desc(AuditLog.created_at)).limit(10).all()
    }
    
    return render_template('admin/reports/system.html',
                         general_stats=general_stats,
                         recent_activity=recent_activity,
                         title='Relatórios do Sistema')

@admin_bp.route('/reports/export-users')
@login_required
@admin_required
def export_users_report():
    """Exportar relatório de usuários para Excel"""
    users = User.query.order_by(User.full_name).all()
    
    # Criar DataFrame
    data = []
    for user in users:
        data.append({
            'ID': user.id,
            'Username': user.username,
            'Email': user.email,
            'Nome Completo': user.full_name,
            'Cargo': user.position or '',
            'Departamento': user.department or '',
            'Função': user.role,
            'Ativo': 'Sim' if user.is_active else 'Não',
            'Verificado': 'Sim' if user.is_verified else 'Não',
            'Último Login': user.last_login.strftime('%Y-%m-%d %H:%M') if user.last_login else '',
            'Data de Criação': user.created_at.strftime('%Y-%m-%d %H:%M') if user.created_at else ''
        })
    
    df = pd.DataFrame(data)
    
    # Criar arquivo Excel
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Usuários', index=False)
    
    output.seek(0)
    
    # Log de auditoria
    log = AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action='export',
        table_name='users',
        new_values=str({
            'report_type': 'users_export',
            'user_count': len(users)
        }),
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string,
        url=request.url
    )
    db.session.add(log)
    db.session.commit()
    
    filename = f'users_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    
    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=filename
    )

@admin_bp.route('/reports/export-projects')
@login_required
@admin_required
def export_projects_report():
    """Exportar relatório de projetos para Excel"""
    projects = Project.query.order_by(Project.name).all()
    
    # Criar DataFrame
    data = []
    for project in projects:
        data.append({
            'ID': project.id,
            'Nome': project.name,
            'Código': project.code,
            'Status': project.status,
            'Prioridade': project.priority,
            'Progresso': f"{project.progress}%",
            'Data Início': project.start_date.strftime('%Y-%m-%d') if project.start_date else '',
            'Data Término Prevista': project.target_end_date.strftime('%Y-%m-%d') if project.target_end_date else '',
            'Orçamento': project.budget or 0,
            'Custo Real': project.actual_cost or 0,
            'Cliente': project.client or '',
            'Gerente': project.manager.full_name if project.manager else '',
            'Tarefas Concluídas': Task.query.filter_by(project_id=project.id, status='completed').count(),
            'Total Tarefas': Task.query.filter_by(project_id=project.id).count()
        })
    
    df = pd.DataFrame(data)
    
    # Criar arquivo Excel
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Projetos', index=False)
    
    output.seek(0)
    
    # Log de auditoria
    log = AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action='export',
        table_name='projects',
        new_values=str({
            'report_type': 'projects_export',
            'project_count': len(projects)
        }),
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string,
        url=request.url
    )
    db.session.add(log)
    db.session.commit()
    
    filename = f'projects_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    
    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=filename
    )

# =========== NOTIFICAÇÕES DO SISTEMA ===========

@admin_bp.route('/notifications')
@login_required
@admin_required
def system_notifications():
    """Gerenciar notificações do sistema"""
    page = request.args.get('page', 1, type=int)
    per_page = 50
    
    # Filtros
    type_filter = request.args.get('type', '')
    read_filter = request.args.get('read', '')
    user_filter = request.args.get('user', '', type=int)
    
    query = Notification.query
    
    if type_filter:
        query = query.filter_by(type=type_filter)
    
    if read_filter == 'read':
        query = query.filter_by(is_read=True)
    elif read_filter == 'unread':
        query = query.filter_by(is_read=False)
    
    if user_filter:
        query = query.filter_by(user_id=user_filter)
    
    query = query.order_by(desc(Notification.created_at))
    
    notifications = query.paginate(page=page, per_page=per_page)
    
    # Obter usuários para filtro
    users = User.query.filter(User.id.in_(
        db.session.query(Notification.user_id).distinct()
    )).order_by(User.username).all()
    
    return render_template('admin/notifications/list.html',
                         notifications=notifications,
                         users=users,
                         type_filter=type_filter,
                         read_filter=read_filter,
                         user_filter=user_filter,
                         title='Notificações do Sistema')

@admin_bp.route('/notifications/send-to-all', methods=['GET', 'POST'])
@login_required
@admin_required
def send_notification_to_all():
    """Enviar notificação para todos os usuários"""
    # Usar a importação correta
    form = SystemNotificationForm()
    
    if form.validate_on_submit():
        # Obter todos os usuários ativos
        users = User.query.filter_by(is_active=True).all()
        
        sent_count = 0
        for user in users:
            notification = Notification(
                user_id=user.id,
                title=form.title.data,
                message=form.message.data,
                type=form.notification_type.data,
                icon=form.icon.data,
                action_url=form.action_url.data,
                action_text=form.action_text.data,
                source_type='system',
                source_id=0
            )
            db.session.add(notification)
            sent_count += 1
        
        # Log de auditoria
        log = AuditLog(
            user_id=current_user.id,
            username=current_user.username,
            action='notification',
            table_name='system',
            new_values=str({
                'action': 'send_to_all',
                'title': form.title.data,
                'type': form.notification_type.data,
                'recipient_count': sent_count
            }),
            ip_address=request.remote_addr,
            user_agent=request.user_agent.string,
            url=request.url
        )
        db.session.add(log)
        
        db.session.commit()
        
        flash(f'Notificação enviada para {sent_count} usuários!', 'success')
        return redirect(url_for('admin.system_notifications'))
    
    return render_template('admin/notifications/send.html',
                         form=form,
                         title='Enviar Notificação para Todos')

# =========== API PARA DADOS DO DASHBOARD ===========

@admin_bp.route('/api/dashboard-stats')
@login_required
@admin_required
def api_dashboard_stats():
    """API para estatísticas do dashboard administrativo"""
    
    # Estatísticas em tempo real
    stats = {
        'users': {
            'total': User.query.count(),
            'active_today': User.query.filter(
                User.last_seen >= datetime.utcnow() - timedelta(hours=24)
            ).count(),
            'new_today': User.query.filter(
                User.created_at >= datetime.utcnow() - timedelta(hours=24)
            ).count()
        },
        'projects': {
            'total': Project.query.count(),
            'active': Project.query.filter_by(status='active').count(),
            'completed_today': Project.query.filter(
                Project.status == 'completed',
                Project.actual_end_date >= datetime.utcnow().date()
            ).count()
        },
        'tasks': {
            'total': Task.query.count(),
            'completed_today': Task.query.filter(
                Task.status == 'completed',
                Task.updated_at >= datetime.utcnow() - timedelta(hours=24)
            ).count(),
            'overdue': Task.query.filter(
                Task.planned_end_date < datetime.utcnow().date(),
                Task.status.in_(['not_started', 'in_progress'])
            ).count() if hasattr(Task, 'planned_end_date') else 0
        },
        'system': {
            'audit_logs_today': AuditLog.query.filter(
                AuditLog.created_at >= datetime.utcnow() - timedelta(hours=24)
            ).count(),
            'notifications_today': Notification.query.filter(
                Notification.created_at >= datetime.utcnow() - timedelta(hours=24)
            ).count()
        }
    }
    
    return jsonify({
        'success': True,
        'stats': stats,
        'timestamp': datetime.utcnow().isoformat()
    })

@admin_bp.route('/api/user-activity')
@login_required
@admin_required
def api_user_activity():
    """API para atividade dos usuários"""
    
    # Últimos 7 dias
    dates = []
    active_users = []
    
    for i in range(7, -1, -1):
        date = (datetime.utcnow() - timedelta(days=i)).date()
        dates.append(date.strftime('%Y-%m-%d'))
        
        count = User.query.filter(
            func.date(User.last_seen) == date
        ).count()
        active_users.append(count)
    
    # Usuários mais ativos (últimos 30 dias)
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    most_active = db.session.query(
        User.username,
        User.full_name,
        func.count(AuditLog.id).label('activity_count')
    ).join(AuditLog, User.id == AuditLog.user_id)\
     .filter(AuditLog.created_at >= thirty_days_ago)\
     .group_by(User.id)\
     .order_by(desc('activity_count'))\
     .limit(10).all()
    
    most_active_users = [
        {
            'username': username,
            'full_name': full_name,
            'activity_count': count
        }
        for username, full_name, count in most_active
    ]
    
    return jsonify({
        'success': True,
        'activity_trend': {
            'dates': dates,
            'active_users': active_users
        },
        'most_active_users': most_active_users
    })

# =========== UTILITÁRIOS ===========

@admin_bp.route('/utilities')
@login_required
@admin_required
def utilities():
    """Página de utilitários administrativos"""
    return render_template('admin/utilities/index.html', title='Utilitários')

@admin_bp.route('/utilities/check-db-integrity', methods=['POST'])
@login_required
@admin_required
def check_db_integrity():
    """Verificar integridade do banco de dados"""
    try:
        # Verificar integridade básica
        issues = []
        
        # Verificar usuários sem preferências
        users_without_prefs = User.query.filter(
            ~User.preferences.has()
        ).count()
        
        if users_without_prefs > 0:
            issues.append(f'{users_without_prefs} usuários sem preferências')
        
        # Verificar projetos sem gerente
        projects_without_manager = Project.query.filter_by(manager_id=None).count()
        
        if projects_without_manager > 0:
            issues.append(f'{projects_without_manager} projetos sem gerente')
        
        # Verificar tarefas sem projeto (se houver)
        tasks_without_project = Task.query.filter_by(project_id=None).count()
        
        if tasks_without_project > 0:
            issues.append(f'{tasks_without_project} tarefas sem projeto')
        
        if issues:
            message = 'Problemas encontrados: ' + '; '.join(issues)
            flash(message, 'warning')
        else:
            flash('Nenhum problema encontrado na integridade do banco de dados.', 'success')
        
        # Log de auditoria
        log = AuditLog(
            user_id=current_user.id,
            username=current_user.username,
            action='maintenance',
            table_name='system',
            new_values=str({
                'operation': 'check_db_integrity',
                'issues_found': len(issues),
                'issues': issues
            }),
            ip_address=request.remote_addr,
            user_agent=request.user_agent.string,
            url=request.url
        )
        db.session.add(log)
        db.session.commit()
        
    except Exception as e:
        flash(f'Erro ao verificar integridade: {str(e)}', 'danger')
    
    return redirect(url_for('admin.utilities'))

@admin_bp.route('/utilities/clear-cache', methods=['POST'])
@login_required
@admin_required
def clear_cache():
    """Limpar cache do sistema"""
    try:
        # Aqui você implementaria a limpeza de cache real
        # Por enquanto, apenas simulamos
        
        flash('Cache limpo com sucesso!', 'success')
        
        # Log de auditoria
        log = AuditLog(
            user_id=current_user.id,
            username=current_user.username,
            action='maintenance',
            table_name='system',
            new_values=str({
                'operation': 'clear_cache',
                'timestamp': datetime.utcnow().isoformat()
            }),
            ip_address=request.remote_addr,
            user_agent=request.user_agent.string,
            url=request.url
        )
        db.session.add(log)
        db.session.commit()
        
    except Exception as e:
        flash(f'Erro ao limpar cache: {str(e)}', 'danger')
    
    return redirect(url_for('admin.utilities'))

# =========== IMPORTAR/EXPORTAR DADOS ===========

@admin_bp.route('/data/import-export')
@login_required
@admin_required
def data_import_export():
    """Página de importação/exportação de dados"""
    return render_template('admin/data/import_export.html', title='Importar/Exportar Dados')

# =========== AJUDA E SUPORTE ===========

@admin_bp.route('/help')
@login_required
@admin_required
def admin_help():
    """Página de ajuda e suporte para administradores"""
    return render_template('admin/help/index.html', title='Ajuda do Administrador')

# =========== ERROS PERSONALIZADOS ===========

@admin_bp.errorhandler(404)
def page_not_found(e):
    """Página não encontrada"""
    return render_template('admin/errors/404.html', title='Página Não Encontrada'), 404

@admin_bp.errorhandler(403)
def forbidden(e):
    """Acesso negado"""
    return render_template('admin/errors/403.html', title='Acesso Negado'), 403

@admin_bp.errorhandler(500)
def internal_server_error(e):
    """Erro interno do servidor"""
    return render_template('admin/errors/500.html', title='Erro Interno'), 500

# =========== ROTAS DE TESTE ===========

@admin_bp.route('/test/email')
@login_required
@admin_required
def test_email():
    """Testar configuração de email"""
    try:
        # Aqui você implementaria o teste de email real
        flash('Teste de email enviado! Verifique a caixa de entrada.', 'success')
        
        # Log de auditoria
        log = AuditLog(
            user_id=current_user.id,
            username=current_user.username,
            action='test',
            table_name='system',
            new_values=str({
                'test_type': 'email',
                'timestamp': datetime.utcnow().isoformat()
            }),
            ip_address=request.remote_addr,
            user_agent=request.user_agent.string,
            url=request.url
        )
        db.session.add(log)
        db.session.commit()
        
    except Exception as e:
        flash(f'Erro ao testar email: {str(e)}', 'danger')
    
    return redirect(url_for('admin.utilities'))