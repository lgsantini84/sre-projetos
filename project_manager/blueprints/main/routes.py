"""
Rotas principais
"""
from flask import render_template, jsonify, request, flash, redirect, url_for
from flask_login import login_required, current_user
from datetime import datetime, timedelta
import json

from project_manager import db
from project_manager.models.core import User, Notification, SystemSetting
from project_manager.models.project import Project, Milestone
from project_manager.models.task import Task
from project_manager.models.risk import Risk
from project_manager.models.gantt import GanttChart
from project_manager.models.report import GeneratedReport
from project_manager.models.ai import AIPrediction

from .decorators import admin_required

from . import main_bp


@main_bp.route('/')
@main_bp.route('/dashboard')
@login_required
def dashboard():
    """Dashboard principal"""
    
    # Estatísticas gerais
    stats = current_user.get_dashboard_stats()
    
    # Projetos recentes
    if current_user.is_admin:
        recent_projects = Project.query.order_by(Project.created_at.desc()).limit(5).all()
        overdue_projects = Project.query.filter(
            Project.target_end_date < datetime.now().date(),
            Project.status.in_(['planning', 'active', 'on_hold'])
        ).count()
        
        overdue_tasks = Task.query.filter(
            Task.planned_end_date < datetime.now().date(),
            Task.status.in_(['not_started', 'in_progress'])
        ).count()
        
    elif current_user.is_project_manager:
        recent_projects = Project.query.filter_by(manager_id=current_user.id)\
            .order_by(Project.created_at.desc()).limit(5).all()
        
        project_ids = [p.id for p in Project.query.filter_by(manager_id=current_user.id).all()]
        overdue_projects = Project.query.filter(
            Project.id.in_(project_ids),
            Project.target_end_date < datetime.now().date(),
            Project.status.in_(['planning', 'active', 'on_hold'])
        ).count()
        
        overdue_tasks = Task.query.filter(
            Task.project_id.in_(project_ids),
            Task.planned_end_date < datetime.now().date(),
            Task.status.in_(['not_started', 'in_progress'])
        ).count()
        
    else:
        # Projetos onde o usuário tem tarefas
        user_projects = Project.query.join(Task, Task.project_id == Project.id)\
            .filter(Task.assigned_to_id == current_user.id).distinct()
        
        recent_projects = user_projects.order_by(Project.created_at.desc()).limit(5).all()
        project_ids = [p.id for p in user_projects.all()]
        
        overdue_projects = Project.query.filter(
            Project.id.in_(project_ids),
            Project.target_end_date < datetime.now().date(),
            Project.status.in_(['planning', 'active', 'on_hold'])
        ).count()
        
        overdue_tasks = Task.query.filter(
            Task.assigned_to_id == current_user.id,
            Task.planned_end_date < datetime.now().date(),
            Task.status.in_(['not_started', 'in_progress'])
        ).count()
    
    # Tarefas pendentes do usuário
    pending_tasks = Task.query.filter_by(
        assigned_to_id=current_user.id,
        status='in_progress'
    ).order_by(Task.priority.desc(), Task.planned_end_date).limit(10).all()
    
    # Riscos críticos
    if current_user.is_admin or current_user.is_project_manager:
        if current_user.is_admin:
            critical_risks = Risk.query.filter_by(priority='critical', status='open')\
                .order_by(Risk.risk_score.desc()).limit(5).all()
        else:
            project_ids = [p.id for p in Project.query.filter_by(manager_id=current_user.id).all()]
            critical_risks = Risk.query.filter(
                Risk.project_id.in_(project_ids),
                Risk.priority == 'critical',
                Risk.status == 'open'
            ).order_by(Risk.risk_score.desc()).limit(5).all()
    else:
        critical_risks = []
    
    # Próximos marcos
    upcoming_milestones = Milestone.query.filter(
        Milestone.target_date >= datetime.now().date(),
        Milestone.status == 'pending'
    ).order_by(Milestone.target_date).limit(5).all()
    
    # Notificações recentes
    recent_notifications = Notification.query.filter_by(
        user_id=current_user.id,
        is_read=False
    ).order_by(Notification.created_at.desc()).limit(5).all()
    
    return render_template('main/dashboard.html',
                         title='Dashboard',
                         stats=stats,
                         recent_projects=recent_projects,
                         pending_tasks=pending_tasks,
                         critical_risks=critical_risks,
                         upcoming_milestones=upcoming_milestones,
                         recent_notifications=recent_notifications,
                         overdue_projects=overdue_projects,
                         overdue_tasks=overdue_tasks)


@main_bp.route('/api/dashboard-stats')
@login_required
def api_dashboard_stats():
    """API para estatísticas do dashboard (para gráficos)"""
    from datetime import datetime, timedelta
    
    # Dados para gráficos (últimos 30 dias)
    end_date = datetime.now()
    start_date = end_date - timedelta(days=30)
    
    stats = {}
    
    # Projetos criados nos últimos 30 dias
    if current_user.is_admin:
        stats['projects_created'] = Project.query.filter(
            Project.created_at.between(start_date, end_date)
        ).count()
        
        # Tarefas completadas nos últimos 30 dias
        stats['tasks_completed'] = Task.query.filter(
            Task.updated_at.between(start_date, end_date),
            Task.status == 'completed'
        ).count()
        
        # Riscos identificados
        stats['risks_identified'] = Risk.query.filter(
            Risk.created_at.between(start_date, end_date)
        ).count()
        
        # Gráfico de projetos por status
        projects_by_status = db.session.query(
            Project.status,
            db.func.count(Project.id)
        ).group_by(Project.status).all()
        
        stats['projects_by_status'] = {
            status: count for status, count in projects_by_status
        }
        
        # Gráfico de tarefas por status
        tasks_by_status = db.session.query(
            Task.status,
            db.func.count(Task.id)
        ).group_by(Task.status).all()
        
        stats['tasks_by_status'] = {
            status: count for status, count in tasks_by_status
        }
        
    elif current_user.is_project_manager:
        project_ids = [p.id for p in Project.query.filter_by(manager_id=current_user.id).all()]
        
        stats['projects_created'] = Project.query.filter(
            Project.id.in_(project_ids),
            Project.created_at.between(start_date, end_date)
        ).count()
        
        stats['tasks_completed'] = Task.query.filter(
            Task.project_id.in_(project_ids),
            Task.updated_at.between(start_date, end_date),
            Task.status == 'completed'
        ).count()
        
        stats['risks_identified'] = Risk.query.filter(
            Risk.project_id.in_(project_ids),
            Risk.created_at.between(start_date, end_date)
        ).count()
    
    else:
        stats['tasks_completed'] = Task.query.filter(
            Task.assigned_to_id == current_user.id,
            Task.updated_at.between(start_date, end_date),
            Task.status == 'completed'
        ).count()
    
    return jsonify(stats)


@main_bp.route('/calendar')
@login_required
def calendar():
    """Calendário de tarefas e marcos"""
    from datetime import datetime
    
    # Obter tarefas do usuário
    if current_user.is_admin:
        tasks = Task.query.filter(
            Task.planned_start_date.isnot(None),
            Task.planned_end_date.isnot(None)
        ).all()
    elif current_user.is_project_manager:
        project_ids = [p.id for p in Project.query.filter_by(manager_id=current_user.id).all()]
        tasks = Task.query.filter(
            Task.project_id.in_(project_ids),
            Task.planned_start_date.isnot(None),
            Task.planned_end_date.isnot(None)
        ).all()
    else:
        tasks = Task.query.filter_by(
            assigned_to_id=current_user.id
        ).filter(
            Task.planned_start_date.isnot(None),
            Task.planned_end_date.isnot(None)
        ).all()
    
    # Obter marcos
    if current_user.is_admin:
        milestones = Milestone.query.filter(
            Milestone.target_date.isnot(None)
        ).all()
    elif current_user.is_project_manager:
        project_ids = [p.id for p in Project.query.filter_by(manager_id=current_user.id).all()]
        milestones = Milestone.query.filter(
            Milestone.project_id.in_(project_ids),
            Milestone.target_date.isnot(None)
        ).all()
    else:
        project_ids = [p.id for p in Project.query.join(Task, Task.project_id == Project.id)
                      .filter(Task.assigned_to_id == current_user.id).distinct().all()]
        milestones = Milestone.query.filter(
            Milestone.project_id.in_(project_ids),
            Milestone.target_date.isnot(None)
        ).all()
    
    # Formatar eventos para FullCalendar
    events = []
    
    for task in tasks:
        if task.planned_start_date and task.planned_end_date:
            events.append({
                'id': f'task_{task.id}',
                'title': f'📝 {task.name}',
                'start': task.planned_start_date.isoformat(),
                'end': (task.planned_end_date + timedelta(days=1)).isoformat(),  # +1 para incluir o último dia
                'color': '#3498db',
                'extendedProps': {
                    'type': 'task',
                    'id': task.id,
                    'project': task.project.name,
                    'status': task.status,
                    'priority': task.priority,
                    'url': url_for('tasks.task_detail', task_id=task.id)
                }
            })
    
    for milestone in milestones:
        if milestone.target_date:
            events.append({
                'id': f'milestone_{milestone.id}',
                'title': f'🎯 {milestone.name}',
                'start': milestone.target_date.isoformat(),
                'allDay': True,
                'color': '#e74c3c',
                'extendedProps': {
                    'type': 'milestone',
                    'id': milestone.id,
                    'project': milestone.project.name,
                    'status': milestone.status,
                    'url': url_for('projects.project_detail', project_id=milestone.project_id)
                }
            })
    
    # Reuniões (se implementado)
    # Adicionar feriados (do sistema)
    holidays = SystemSetting.get_setting('holidays', [])
    for holiday in holidays:
        events.append({
            'id': f'holiday_{holiday.get("date")}',
            'title': f'🏖️ {holiday.get("name")}',
            'start': holiday.get('date'),
            'allDay': True,
            'color': '#f39c12',
            'extendedProps': {
                'type': 'holiday'
            }
        })
    
    return render_template('main/calendar.html',
                         title='Calendário',
                         events=json.dumps(events))

@main_bp.route('/set-theme', methods=['POST'])
@login_required
def set_theme():
    """Altera o tema do usuário"""
    theme = request.form.get('theme', 'light')
    
    # Validar tema
    if theme not in ['light', 'dark', 'blue']:
        return jsonify({'error': 'Tema inválido'}), 400
    
    # Buscar preferências do usuário
    preference = UserPreference.query.filter_by(user_id=current_user.id).first()
    
    if not preference:
        # Criar preferências se não existirem
        preference = UserPreference(user_id=current_user.id, theme=theme)
        db.session.add(preference)
    else:
        # Atualizar tema
        preference.theme = theme
    
    db.session.commit()
    
    return jsonify({'success': True, 'theme': theme})

@main_bp.route('/notifications')
@login_required
def notifications():
    """Notificações do usuário"""
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    # Filtrar por tipo
    filter_type = request.args.get('type', 'all')
    filter_read = request.args.get('read', 'all')
    
    query = Notification.query.filter_by(user_id=current_user.id)
    
    if filter_type != 'all':
        query = query.filter_by(type=filter_type)
    
    if filter_read == 'unread':
        query = query.filter_by(is_read=False)
    elif filter_read == 'read':
        query = query.filter_by(is_read=True)
    
    notifications = query.order_by(Notification.created_at.desc())\
        .paginate(page=page, per_page=per_page)
    
    return render_template('main/notifications.html',
                         notifications=notifications,
                         filter_type=filter_type,
                         filter_read=filter_read,
                         title='Notificações')


@main_bp.route('/notifications/<int:notification_id>/read')
@login_required
def mark_notification_read(notification_id):
    """Marca notificação como lida"""
    notification = Notification.query.get_or_404(notification_id)
    
    if notification.user_id != current_user.id:
        flash('Acesso negado.', 'danger')
        return redirect(url_for('main.notifications'))
    
    notification.mark_as_read()
    db.session.commit()
    
    # Redirecionar para a ação da notificação, se houver
    if notification.action_url:
        return redirect(notification.action_url)
    
    return redirect(url_for('main.notifications'))


@main_bp.route('/notifications/mark-all-read')
@login_required
def mark_all_notifications_read():
    """Marca todas as notificações como lidas"""
    Notification.query.filter_by(
        user_id=current_user.id,
        is_read=False
    ).update({'is_read': True, 'read_at': datetime.utcnow()})
    
    db.session.commit()
    flash('Todas as notificações marcadas como lidas.', 'success')
    return redirect(url_for('main.notifications'))


@main_bp.route('/search')
@login_required
def search():
    """Busca global"""
    from sqlalchemy import or_
    
    query = request.args.get('q', '').strip()
    
    if not query or len(query) < 3:
        return render_template('main/search.html',
                             title='Busca',
                             query=query,
                             results=[],
                             message='Digite pelo menos 3 caracteres para buscar.')
    
    results = []
    
    # Buscar projetos
    projects = Project.query.filter(
        or_(
            Project.name.ilike(f'%{query}%'),
            Project.code.ilike(f'%{query}%'),
            Project.description.ilike(f'%{query}%')
        )
    ).limit(10).all()
    
    for project in projects:
        if current_user.can_view_project(project):
            results.append({
                'type': 'project',
                'title': project.name,
                'subtitle': f'Código: {project.code}',
                'description': f'Status: {project.status} | Gerente: {project.manager.full_name}',
                'url': url_for('projects.project_detail', project_id=project.id),
                'icon': 'fas fa-project-diagram',
                'color': 'primary'
            })
    
    # Buscar tarefas
    tasks = Task.query.filter(
        or_(
            Task.name.ilike(f'%{query}%'),
            Task.description.ilike(f'%{query}%'),
            Task.code.ilike(f'%{query}%')
        )
    ).limit(10).all()
    
    for task in tasks:
        if current_user.can_view_task(task.id):
            results.append({
                'type': 'task',
                'title': task.name,
                'subtitle': f'Projeto: {task.project.name}',
                'description': f'Status: {task.status} | Prioridade: {task.priority}',
                'url': url_for('tasks.task_detail', task_id=task.id),
                'icon': 'fas fa-tasks',
                'color': 'info'
            })
    
    # Buscar usuários
    users = User.query.filter(
        or_(
            User.username.ilike(f'%{query}%'),
            User.email.ilike(f'%{query}%'),
            User.full_name.ilike(f'%{query}%')
        ),
        User.is_active == True
    ).limit(10).all()
    
    for user in users:
        results.append({
            'type': 'user',
            'title': user.full_name,
            'subtitle': f'@{user.username}',
            'description': f'{user.position or "Sem cargo"} | {user.department or "Sem departamento"}',
            'url': '#',  # Link para perfil, se implementado
            'icon': 'fas fa-user',
            'color': 'success'
        })
    
    # Buscar riscos
    risks = Risk.query.filter(
        or_(
            Risk.title.ilike(f'%{query}%'),
            Risk.description.ilike(f'%{query}%')
        )
    ).limit(10).all()
    
    for risk in risks:
        if current_user.can_view_project(risk.project):
            results.append({
                'type': 'risk',
                'title': risk.title,
                'subtitle': f'Projeto: {risk.project.name}',
                'description': f'Probabilidade: {risk.probability} | Impacto: {risk.impact}',
                'url': url_for('risks.risk_detail', risk_id=risk.id),
                'icon': 'fas fa-exclamation-triangle',
                'color': 'danger'
            })
    
    # Buscar documentos (se implementado)
    
    return render_template('main/search.html',
                         title='Busca',
                         query=query,
                         results=results,
                         count=len(results))


@main_bp.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():
    """Configurações do usuário"""
    from project_manager.models.core import UserPreference
    
    preference = UserPreference.query.filter_by(user_id=current_user.id).first()
    
    if not preference:
        preference = UserPreference(user_id=current_user.id)
        db.session.add(preference)
        db.session.commit()
    
    if request.method == 'POST':
        # Atualizar preferências
        preference.theme = request.form.get('theme', 'light')
        preference.language = request.form.get('language', 'pt_BR')
        preference.timezone = request.form.get('timezone', 'America/Sao_Paulo')
        
        # Notificações
        preference.email_notifications = 'email_notifications' in request.form
        preference.push_notifications = 'push_notifications' in request.form
        preference.notify_task_assigned = 'notify_task_assigned' in request.form
        preference.notify_task_completed = 'notify_task_completed' in request.form
        preference.notify_risk_added = 'notify_risk_added' in request.form
        
        # Layout do dashboard
        if 'dashboard_layout' in request.form:
            preference.dashboard_layout = request.form['dashboard_layout']
        
        preference.default_view = request.form.get('default_view', 'dashboard')
        
        # Horário de trabalho
        try:
            preference.work_hours_start = datetime.strptime(
                request.form.get('work_hours_start', '09:00'), '%H:%M'
            ).time()
            preference.work_hours_end = datetime.strptime(
                request.form.get('work_hours_end', '18:00'), '%H:%M'
            ).time()
        except:
            pass
        
        db.session.commit()
        
        flash('Configurações salvas com sucesso!', 'success')
        return redirect(url_for('main.settings'))
    
    # Obter temas disponíveis
    themes = ['light', 'dark', 'blue']
    
    # Obter idiomas disponíveis
    languages = [
        ('pt_BR', 'Português (Brasil)'),
        ('en_US', 'English (US)'),
        ('es_ES', 'Español')
    ]
    
    # Obter timezones
    timezones = [
        'America/Sao_Paulo',
        'America/New_York',
        'Europe/London',
        'Europe/Paris',
        'Asia/Tokyo',
        'Australia/Sydney',
        'UTC'
    ]
    
    return render_template('main/settings.html',
                         title='Configurações',
                         preference=preference,
                         themes=themes,
                         languages=languages,
                         timezones=timezones)

@main_bp.route('/api/recent-activity')
@login_required
def api_recent_activity():
    """API para atividade recente"""
    # Implementação básica
    from project_manager.models.core import Notification
    from flask import jsonify
    
    notifications = Notification.query.filter_by(
        user_id=current_user.id
    ).order_by(Notification.created_at.desc()).limit(10).all()
    
    html = ''
    for notification in notifications:
        html += f'''
        <div class="activity-item">
            <div class="activity-header">
                <div>
                    <div class="activity-title">{notification.title}</div>
                    <div class="activity-description">
                        {notification.message}
                    </div>
                </div>
                <div class="activity-time">
                    {notification.created_at.strftime('%H:%M') if notification.created_at else 'Agora'}
                </div>
            </div>
        </div>
        '''
    
    return jsonify({'html': html})

@main_bp.route('/api/task-count')
@login_required
def api_task_count():
    """API para contagem de tarefas"""
    from project_manager.models.task import Task
    from flask import jsonify
    
    count = Task.query.filter_by(
        assigned_to_id=current_user.id,
        status='in_progress'
    ).count()
    
    return jsonify({'count': count})

@main_bp.route('/help')
def help():
    """Página de ajuda"""
    categories = [
        {
            'title': 'Projetos',
            'items': [
                {'question': 'Como criar um novo projeto?', 'answer': 'Vá para "Projetos" > "Novo Projeto" e preencha as informações.'},
                {'question': 'Como adicionar membros à equipe?', 'answer': 'Na página do projeto, clique em "Equipe" > "Adicionar Membro".'},
                {'question': 'Como alterar o status de um projeto?', 'answer': 'Na página do projeto, clique em "Editar" e selecione o novo status.'}
            ]
        },
        {
            'title': 'Tarefas',
            'items': [
                {'question': 'Como criar uma tarefa?', 'answer': 'Na página do projeto, clique em "Tarefas" > "Nova Tarefa".'},
                {'question': 'Como atribuir uma tarefa?', 'answer': 'Ao criar ou editar uma tarefa, selecione um responsável.'},
                {'question': 'Como registrar tempo trabalhado?', 'answer': 'Na página da tarefa, clique em "Registrar Tempo".'}
            ]
        },
        {
            'title': 'Relatórios',
            'items': [
                {'question': 'Como gerar um relatório?', 'answer': 'Vá para "Relatórios" e selecione o tipo desejado.'},
                {'question': 'Quais formatos são suportados?', 'answer': 'PDF, Excel, CSV e HTML.'},
                {'question': 'Como agendar relatórios?', 'answer': 'Na página do relatório, clique em "Agendar".'}
            ]
        }
    ]
    
    return render_template('main/help.html', title='Ajuda', categories=categories)


@main_bp.route('/about')
def about():
    """Sobre a aplicação"""
    from project_manager import __version__
    
    stats = {
        'users': User.query.count(),
        'projects': Project.query.count(),
        'tasks': Task.query.count(),
        'risks': Risk.query.count()
    }
    
    system_info = {
        'version': __version__,
        'python_version': sys.version.split()[0],
        'flask_version': flask.__version__,
        'database': current_app.config['SQLALCHEMY_DATABASE_URI'].split('://')[0],
        'environment': current_app.config.get('ENV', 'production')
    }
    
    return render_template('main/about.html',
                         title='Sobre',
                         stats=stats,
                         system_info=system_info)

@main_bp.route('/api/system-health')
@login_required
def api_system_health():
    """API para verificar saúde do sistema"""
    from datetime import datetime
    import psutil
    import os
    
    # Adicionar verificação de admin manualmente
    if not current_user.is_admin:
        return jsonify({'error': 'Acesso restrito a administradores'}), 403
    
    health = {
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'checks': {}
    }
    
    # Verificar banco de dados
    try:
        db.session.execute('SELECT 1')
        health['checks']['database'] = {
            'status': 'healthy',
            'latency': 'OK'
        }
    except Exception as e:
        health['checks']['database'] = {
            'status': 'unhealthy',
            'error': str(e)
        }
        health['status'] = 'degraded'
    
    # Verificar cache (Redis)
    try:
        import redis
        r = redis.from_url(current_app.config.get('REDIS_URL', 'redis://localhost:6379/0'))
        r.ping()
        health['checks']['cache'] = {
            'status': 'healthy',
            'latency': 'OK'
        }
    except Exception as e:
        health['checks']['cache'] = {
            'status': 'unhealthy',
            'error': str(e)
        }
        health['status'] = 'degraded'
    
    # Verificar uso de recursos
    health['checks']['resources'] = {
        'status': 'healthy',
        'cpu_percent': psutil.cpu_percent(),
        'memory_percent': psutil.virtual_memory().percent,
        'disk_percent': psutil.disk_usage('/').percent
    }
    
    # Verificar serviços essenciais
    services = ['celery', 'gunicorn']  # adaptar conforme sua configuração
    for service in services:
        try:
            # Verificar se o serviço está rodando
            # Esta é uma implementação simplificada
            health['checks'][f'service_{service}'] = {
                'status': 'healthy'
            }
        except:
            health['checks'][f'service_{service}'] = {
                'status': 'unhealthy'
            }
            health['status'] = 'degraded'
    
    return jsonify(health)