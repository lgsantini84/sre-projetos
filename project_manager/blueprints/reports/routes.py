"""
Rotas para o módulo de relatórios
"""
from flask import Blueprint, render_template, jsonify, request, send_file, current_app, flash, redirect, url_for
from flask_login import login_required, current_user
from datetime import datetime, timezone, timedelta
from sqlalchemy import func, desc, asc, and_, or_
import pandas as pd
from io import BytesIO
import os
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import json

from project_manager.extensions import db
from project_manager.models.project import Project, Milestone
from project_manager.models.task import Task, WorkLog
from project_manager.models.core import User
from project_manager.models.gantt import ResourceAllocation
from project_manager.models.project import ProjectResource

# Funções placeholder para geradores de relatórios
def generate_executive_report():
    """Gera relatório executivo"""
    # Estatísticas básicas
    total_projects = Project.query.count()
    active_projects = Project.query.filter_by(status='active').count()
    completed_projects = Project.query.filter_by(status='completed').count()
    
    total_tasks = Task.query.count()
    completed_tasks = Task.query.filter_by(status='completed').count()
    
    total_users = User.query.filter_by(is_active=True).count()
    
    # KPIs
    project_completion_rate = (completed_projects / total_projects * 100) if total_projects > 0 else 0
    task_completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
    
    return {
        'summary': {
            'total_projects': total_projects,
            'active_projects': active_projects,
            'completed_projects': completed_projects,
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'total_users': total_users,
            'project_completion_rate': round(project_completion_rate, 1),
            'task_completion_rate': round(task_completion_rate, 1)
        },
        'top_projects': Project.query.order_by(desc(Project.progress)).limit(5).all(),
        'recent_activity': {
            'new_projects': Project.query.order_by(desc(Project.created_at)).limit(3).all(),
            'recent_tasks': Task.query.order_by(desc(Task.created_at)).limit(10).all()
        }
    }

def generate_project_report(project, format='html'):
    """Gera relatório do projeto"""
    # Tarefas do projeto
    tasks = Task.query.filter_by(project_id=project.id).all()
    
    # Milestones
    milestones = Milestone.query.filter_by(project_id=project.id).all()
    
    # Estatísticas de tarefas
    task_stats = {
        'total': len(tasks),
        'completed': len([t for t in tasks if t.status == 'completed']),
        'in_progress': len([t for t in tasks if t.status == 'in_progress']),
        'not_started': len([t for t in tasks if t.status == 'not_started']),
        'overdue': len([t for t in tasks if t.is_overdue]) if hasattr(tasks[0], 'is_overdue') else 0
    }
    
    # Work logs do projeto
    work_logs = db.session.query(WorkLog).join(Task).filter(Task.project_id == project.id).all()
    total_hours = sum(log.hours for log in work_logs) if work_logs else 0
    
    return {
        'project': project,
        'tasks': tasks,
        'milestones': milestones,
        'task_stats': task_stats,
        'total_hours': total_hours,
        'work_logs': work_logs[:10]  # Últimos 10 registros
    }

def generate_portfolio_report(format='html'):
    """Gera relatório de portfólio"""
    projects = Project.query.all()
    
    # Agrupar por status
    by_status = {}
    for project in projects:
        status = project.status
        if status not in by_status:
            by_status[status] = []
        by_status[status].append(project)
    
    # Agrupar por prioridade
    by_priority = {}
    for project in projects:
        priority = project.priority if hasattr(project, 'priority') else 'medium'
        if priority not in by_priority:
            by_priority[priority] = []
        by_priority[priority].append(project)
    
    # KPIs
    total_budget = sum(p.budget for p in projects if p.budget)
    avg_progress = sum(p.progress for p in projects) / len(projects) if projects else 0
    
    return {
        'projects': projects,
        'by_status': by_status,
        'by_priority': by_priority,
        'kpis': {
            'total_projects': len(projects),
            'total_budget': total_budget,
            'avg_progress': round(avg_progress, 1),
            'active_projects': len([p for p in projects if p.status == 'active']),
            'completed_projects': len([p for p in projects if p.status == 'completed'])
        }
    }

def generate_resource_report(start_date, end_date, format='html'):
    """Gera relatório de recursos"""
    try:
        start = datetime.strptime(start_date, '%Y-%m-%d').date()
        end = datetime.strptime(end_date, '%Y-%m-%d').date()
    except:
        start = (datetime.now(timezone.utc) - timedelta(days=30)).date()
        end = datetime.now(timezone.utc).date()
    
    # Work logs no período
    work_logs = WorkLog.query.filter(
        WorkLog.date >= start,
        WorkLog.date <= end
    ).all()
    
    # Agrupar por usuário
    user_hours = {}
    for log in work_logs:
        user_id = log.user_id
        if user_id not in user_hours:
            user_hours[user_id] = 0
        user_hours[user_id] += log.hours
    
    # Obter detalhes dos usuários
    users_data = []
    for user_id, hours in user_hours.items():
        user = User.query.get(user_id)
        if user:
            users_data.append({
                'user': user,
                'hours': hours,
                'tasks': len(set(log.task_id for log in work_logs if log.user_id == user_id))
            })
    
    # Ordenar por horas
    users_data.sort(key=lambda x: x['hours'], reverse=True)
    
    return {
        'period': {'start': start, 'end': end},
        'total_hours': sum(user_hours.values()),
        'users_data': users_data,
        'work_logs': work_logs
    }

def generate_financial_report(start_date, end_date, format='html'):
    """Gera relatório financeiro"""
    try:
        start = datetime.strptime(start_date, '%Y-%m-%d').date()
        end = datetime.strptime(end_date, '%Y-%m-%d').date()
    except:
        start = (datetime.now(timezone.utc) - timedelta(days=90)).date()
        end = datetime.now(timezone.utc).date()
    
    # Projetos
    projects = Project.query.filter(
        Project.start_date.isnot(None)
    ).all()
    
    financial_data = []
    total_budget = 0
    total_actual = 0
    
    for project in projects:
        # Estimativa de custo (simplificada)
        estimated_cost = project.budget or 0
        actual_cost = project.actual_cost or 0
        
        # Calcular variação
        variance = actual_cost - estimated_cost
        variance_percent = (variance / estimated_cost * 100) if estimated_cost > 0 else 0
        
        financial_data.append({
            'project': project,
            'budget': estimated_cost,
            'actual_cost': actual_cost,
            'variance': variance,
            'variance_percent': round(variance_percent, 1)
        })
        
        total_budget += estimated_cost
        total_actual += actual_cost
    
    total_variance = total_actual - total_budget
    total_variance_percent = (total_variance / total_budget * 100) if total_budget > 0 else 0
    
    return {
        'period': {'start': start, 'end': end},
        'financial_data': financial_data,
        'summary': {
            'total_budget': total_budget,
            'total_actual': total_actual,
            'total_variance': total_variance,
            'total_variance_percent': round(total_variance_percent, 1)
        }
    }

# Decoradores
from functools import wraps

def project_access_required(f):
    """Decorador para verificar acesso ao projeto"""
    @wraps(f)
    def decorated_function(project_id, *args, **kwargs):
        # Admin tem acesso a tudo
        if current_user.role == 'admin':
            return f(project_id, *args, **kwargs)
        
        # Gerente de projetos tem acesso aos seus projetos
        if current_user.role == 'project_manager':
            project = Project.query.get(project_id)
            if project and project.manager_id == current_user.id:
                return f(project_id, *args, **kwargs)
        
        # Verificar se usuário tem tarefas no projeto
        has_tasks = Task.query.filter_by(
            project_id=project_id,
            assigned_to_id=current_user.id
        ).first()
        
        if has_tasks:
            return f(project_id, *args, **kwargs)
        
        flash('Você não tem permissão para acessar este projeto.', 'danger')
        return redirect(url_for('reports.index'))
    
    return decorated_function

# Blueprint
reports_bp = Blueprint('reports', __name__, template_folder='templates')


@reports_bp.route('/')
@login_required
def index():
    """Página inicial de relatórios"""
    # Verificar permissões
    if current_user.role not in ['admin', 'project_manager']:
        flash('Você não tem permissão para acessar relatórios.', 'danger')
        return redirect(url_for('main.dashboard'))
    
    # Get user's accessible projects
    if current_user.role == 'team_member':
        # Projetos onde o usuário tem tarefas
        user_tasks = Task.query.filter_by(assigned_to_id=current_user.id).all()
        project_ids = list(set([t.project_id for t in user_tasks]))
        projects = Project.query.filter(Project.id.in_(project_ids)).all() if project_ids else []
    elif current_user.role == 'project_manager':
        projects = Project.query.filter(
            Project.manager_id == current_user.id
        ).all()
    else:  # admin
        projects = Project.query.all()
    
    # Estatísticas rápidas
    quick_stats = {
        'total_projects': Project.query.count(),
        'active_projects': Project.query.filter_by(status='active').count(),
        'completed_projects': Project.query.filter_by(status='completed').count(),
        'total_tasks': Task.query.count(),
        'completed_tasks': Task.query.filter_by(status='completed').count(),
        'active_users': User.query.filter_by(is_active=True).count()
    }
    
    return render_template('reports/index.html',
                         projects=projects,
                         quick_stats=quick_stats,
                         title='Relatórios')


@reports_bp.route('/dashboard')
@login_required
def dashboard():
    """Dashboard de relatórios"""
    # Check permissions
    if current_user.role not in ['admin', 'project_manager']:
        flash('Você não tem permissão para acessar relatórios.', 'danger')
        return redirect(url_for('main.dashboard'))
    
    # Get report data
    report = generate_executive_report()
    
    return render_template('reports/dashboard.html',
                         report=report,
                         title='Dashboard de Relatórios')


@reports_bp.route('/executive')
@login_required
def executive_report():
    """Relatório executivo"""
    # Check permissions
    if current_user.role not in ['admin', 'project_manager']:
        flash('Você não tem permissão para ver relatórios executivos.', 'danger')
        return redirect(url_for('main.dashboard'))
    
    # Get report data
    report = generate_executive_report()
    
    format = request.args.get('format', 'html')
    
    if format == 'excel':
        # Criar DataFrame
        df_data = []
        
        # Adicionar resumo
        df_data.append({
            'Métrica': 'Total de Projetos',
            'Valor': report['summary']['total_projects']
        })
        df_data.append({
            'Métrica': 'Projetos Ativos',
            'Valor': report['summary']['active_projects']
        })
        df_data.append({
            'Métrica': 'Projetos Concluídos',
            'Valor': report['summary']['completed_projects']
        })
        df_data.append({
            'Métrica': 'Total de Tarefas',
            'Valor': report['summary']['total_tasks']
        })
        df_data.append({
            'Métrica': 'Tarefas Concluídas',
            'Valor': report['summary']['completed_tasks']
        })
        df_data.append({
            'Métrica': 'Taxa de Conclusão de Projetos',
            'Valor': f"{report['summary']['project_completion_rate']}%"
        })
        df_data.append({
            'Métrica': 'Taxa de Conclusão de Tarefas',
            'Valor': f"{report['summary']['task_completion_rate']}%"
        })
        
        df = pd.DataFrame(df_data)
        
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Resumo Executivo', index=False)
            
            # Adicionar projetos
            if report['top_projects']:
                projects_df = pd.DataFrame([{
                    'Projeto': p.name,
                    'Código': p.code,
                    'Status': p.status,
                    'Progresso': f"{p.progress}%",
                    'Gerente': p.manager.full_name if p.manager else ''
                } for p in report['top_projects']])
                projects_df.to_excel(writer, sheet_name='Top Projetos', index=False)
        
        output.seek(0)
        
        return send_file(
            output,
            as_attachment=True,
            download_name=f"relatorio_executivo_{datetime.now(timezone.utc).strftime('%Y%m%d')}.xlsx",
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
    
    elif format == 'pdf':
        flash('Exportação PDF em desenvolvimento', 'info')
        return redirect(url_for('reports.executive_report'))
    
    else:
        # HTML report
        return render_template('reports/executive.html',
                             report=report,
                             title='Relatório Executivo')


@reports_bp.route('/project/<int:project_id>')
@login_required
@project_access_required
def project_report(project_id):
    """Relatório específico do projeto"""
    project = Project.query.get_or_404(project_id)
    
    format = request.args.get('format', 'html')
    
    if format == 'pdf':
        # Generate PDF report
        from reportlab.lib.pagesizes import letter
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib import colors
        
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        styles = getSampleStyleSheet()
        
        # Create PDF content
        elements = []
        elements.append(Paragraph(f"Relatório do Projeto: {project.name}", styles['Title']))
        elements.append(Spacer(1, 12))
        
        # Add project details
        elements.append(Paragraph(f"Código: {project.code}", styles['Normal']))
        elements.append(Paragraph(f"Status: {project.status}", styles['Normal']))
        elements.append(Paragraph(f"Progresso: {project.progress:.1f}%", styles['Normal']))
        
        doc.build(elements)
        
        buffer.seek(0)
        
        return send_file(
            buffer,
            as_attachment=True,
            download_name=f"relatorio_{project.code}_{datetime.now(timezone.utc).strftime('%Y%m%d')}.pdf",
            mimetype='application/pdf'
        )
    
    elif format == 'excel':
        # Generate Excel report
        report_data = generate_project_report(project)
        
        # Criar DataFrame
        df_data = []
        for task in report_data['tasks']:
            df_data.append({
                'Tarefa': task.name,
                'Status': task.status,
                'Progresso': f"{task.progress}%",
                'Início Planejado': task.planned_start_date.strftime('%d/%m/%Y') if task.planned_start_date else '',
                'Término Planejado': task.planned_end_date.strftime('%d/%m/%Y') if task.planned_end_date else '',
                'Horas Estimadas': task.estimated_hours
            })
        
        df = pd.DataFrame(df_data)
        
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Tarefas', index=False)
            
            # Adicionar resumo
            summary_df = pd.DataFrame([{
                'Projeto': project.name,
                'Código': project.code,
                'Status': project.status,
                'Progresso': f"{project.progress}%",
                'Total Tarefas': len(report_data['tasks']),
                'Tarefas Concluídas': report_data['task_stats']['completed']
            }])
            summary_df.to_excel(writer, sheet_name='Resumo', index=False)
        
        output.seek(0)
        
        return send_file(
            output,
            as_attachment=True,
            download_name=f"relatorio_{project.code}_{datetime.now(timezone.utc).strftime('%Y%m%d')}.xlsx",
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
    
    else:
        # HTML report
        report = generate_project_report(project, 'html')
        
        return render_template('reports/project.html',
                             project=project,
                             report=report,
                             title=f'Relatório - {project.name}')


@reports_bp.route('/portfolio')
@login_required
def portfolio_report():
    """Relatório de portfólio"""
    if current_user.role not in ['admin', 'project_manager']:
        flash('Você não tem permissão para ver relatórios de portfólio.', 'danger')
        return redirect(url_for('main.dashboard'))
    
    format = request.args.get('format', 'html')
    
    if format == 'excel':
        report = generate_portfolio_report('excel')
        
        # Criar DataFrame
        df_data = []
        for project in report['projects']:
            df_data.append({
                'Projeto': project.name,
                'Código': project.code,
                'Status': project.status,
                'Progresso': f"{project.progress}%",
                'Orçamento': project.budget or 0,
                'Gerente': project.manager.full_name if project.manager else ''
            })
        
        df = pd.DataFrame(df_data)
        
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Projetos', index=False)
            
            # Adicionar resumo
            summary_df = pd.DataFrame([{
                'Total Projetos': report['kpis']['total_projects'],
                'Projetos Ativos': report['kpis']['active_projects'],
                'Projetos Concluídos': report['kpis']['completed_projects'],
                'Progresso Médio': f"{report['kpis']['avg_progress']}%",
                'Orçamento Total': report['kpis']['total_budget']
            }])
            summary_df.to_excel(writer, sheet_name='Resumo', index=False)
        
        output.seek(0)
        
        return send_file(
            output,
            as_attachment=True,
            download_name=f"relatorio_portfolio_{datetime.now(timezone.utc).strftime('%Y%m%d')}.xlsx",
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
    
    else:
        report = generate_portfolio_report('html')
        
        return render_template('reports/portfolio.html',
                             report=report,
                             title='Relatório de Portfólio')


@reports_bp.route('/resource')
@login_required
def resource_report():
    """Relatório de utilização de recursos"""
    if current_user.role not in ['admin', 'project_manager']:
        flash('Você não tem permissão para ver relatórios de recursos.', 'danger')
        return redirect(url_for('main.dashboard'))
    
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    format = request.args.get('format', 'html')
    
    if not start_date:
        start_date = (datetime.now(timezone.utc) - timedelta(days=30)).strftime('%Y-%m-%d')
    if not end_date:
        end_date = datetime.now(timezone.utc).strftime('%Y-%m-%d')
    
    if format == 'excel':
        report = generate_resource_report(start_date, end_date, 'excel')
        
        # Criar DataFrame
        df_data = []
        for user_data in report['users_data']:
            df_data.append({
                'Usuário': user_data['user'].full_name,
                'Horas Trabalhadas': user_data['hours'],
                'Tarefas': user_data['tasks'],
                'Email': user_data['user'].email,
                'Cargo': user_data['user'].position or ''
            })
        
        df = pd.DataFrame(df_data)
        
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Recursos', index=False)
            
            # Adicionar resumo
            summary_df = pd.DataFrame([{
                'Período': f"{start_date} a {end_date}",
                'Total de Horas': report['total_hours'],
                'Total de Recursos': len(report['users_data'])
            }])
            summary_df.to_excel(writer, sheet_name='Resumo', index=False)
        
        output.seek(0)
        
        return send_file(
            output,
            as_attachment=True,
            download_name=f"relatorio_recursos_{datetime.now(timezone.utc).strftime('%Y%m%d')}.xlsx",
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
    
    else:
        report = generate_resource_report(start_date, end_date, 'html')
        
        return render_template('reports/resource.html',
                             report=report,
                             start_date=start_date,
                             end_date=end_date,
                             title='Relatório de Recursos')


@reports_bp.route('/financial')
@login_required
def financial_report():
    """Relatório financeiro"""
    if current_user.role not in ['admin', 'project_manager']:
        flash('Você não tem permissão para ver relatórios financeiros.', 'danger')
        return redirect(url_for('main.dashboard'))
    
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    format = request.args.get('format', 'html')
    
    if not start_date:
        start_date = (datetime.now(timezone.utc) - timedelta(days=90)).strftime('%Y-%m-%d')
    if not end_date:
        end_date = datetime.now(timezone.utc).strftime('%Y-%m-%d')
    
    if format == 'excel':
        report = generate_financial_report(start_date, end_date, 'excel')
        
        # Criar DataFrame
        df_data = []
        for item in report['financial_data']:
            df_data.append({
                'Projeto': item['project'].name,
                'Código': item['project'].code,
                'Orçamento': item['budget'],
                'Custo Real': item['actual_cost'],
                'Variação': item['variance'],
                'Variação %': f"{item['variance_percent']}%",
                'Status': item['project'].status
            })
        
        df = pd.DataFrame(df_data)
        
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Financeiro', index=False)
            
            # Adicionar resumo
            summary_df = pd.DataFrame([{
                'Período': f"{start_date} a {end_date}",
                'Orçamento Total': report['summary']['total_budget'],
                'Custo Total Real': report['summary']['total_actual'],
                'Variação Total': report['summary']['total_variance'],
                'Variação Total %': f"{report['summary']['total_variance_percent']}%"
            }])
            summary_df.to_excel(writer, sheet_name='Resumo', index=False)
        
        output.seek(0)
        
        return send_file(
            output,
            as_attachment=True,
            download_name=f"relatorio_financeiro_{datetime.now(timezone.utc).strftime('%Y%m%d')}.xlsx",
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
    
    else:
        report = generate_financial_report(start_date, end_date, 'html')
        
        return render_template('reports/financial.html',
                             report=report,
                             start_date=start_date,
                             end_date=end_date,
                             title='Relatório Financeiro')


@reports_bp.route('/api/project-metrics')
@login_required
def api_project_metrics():
    """API para métricas de projetos do dashboard"""
    if current_user.role not in ['admin', 'project_manager']:
        return jsonify({'error': 'Permission denied'}), 403
    
    # Get project statistics
    total_projects = Project.query.count()
    active_projects = Project.query.filter_by(status='active').count()
    completed_projects = Project.query.filter_by(status='completed').count()
    overdue_projects = Project.query.filter(
        Project.end_date < datetime.now(timezone.utc),
        Project.status.in_(['active', 'planning'])
    ).count() if hasattr(Project, 'end_date') else 0
    
    # Get project health distribution
    health_distribution = {
        'excellent': Project.query.filter(Project.progress >= 80).count(),
        'good': Project.query.filter(and_(Project.progress >= 60, Project.progress < 80)).count(),
        'fair': Project.query.filter(and_(Project.progress >= 40, Project.progress < 60)).count(),
        'poor': Project.query.filter(Project.progress < 40).count()
    }
    
    # Get recent project activity
    recent_projects = Project.query.order_by(desc(Project.updated_at)).limit(5).all()
    
    return jsonify({
        'success': True,
        'metrics': {
            'total_projects': total_projects,
            'active_projects': active_projects,
            'completed_projects': completed_projects,
            'overdue_projects': overdue_projects
        },
        'health_distribution': health_distribution,
        'recent_projects': [p.to_dict() for p in recent_projects] if hasattr(recent_projects[0], 'to_dict') else []
    })


@reports_bp.route('/api/task-metrics')
@login_required
def api_task_metrics():
    """API para métricas de tarefas do dashboard"""
    if current_user.role not in ['admin', 'project_manager']:
        return jsonify({'error': 'Permission denied'}), 403
    
    # Get task statistics
    total_tasks = Task.query.count()
    completed_tasks = Task.query.filter_by(status='completed').count()
    in_progress_tasks = Task.query.filter_by(status='in_progress').count()
    overdue_tasks = Task.query.filter(
        Task.planned_end_date < datetime.now(timezone.utc).date(),
        Task.status.in_(['not_started', 'in_progress'])
    ).count() if hasattr(Task, 'planned_end_date') else 0
    
    # Get task completion rate (last 30 days)
    thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)
    tasks_completed_recently = Task.query.filter(
        Task.status == 'completed',
        Task.updated_at >= thirty_days_ago
    ).count()
    
    completion_rate = (tasks_completed_recently / total_tasks * 100) if total_tasks > 0 else 0
    
    # Get priority distribution
    priority_distribution = {
        'critical': Task.query.filter_by(priority='critical').count() if hasattr(Task, 'priority') else 0,
        'high': Task.query.filter_by(priority='high').count() if hasattr(Task, 'priority') else 0,
        'medium': Task.query.filter_by(priority='medium').count() if hasattr(Task, 'priority') else 0,
        'low': Task.query.filter_by(priority='low').count() if hasattr(Task, 'priority') else 0
    }
    
    return jsonify({
        'success': True,
        'metrics': {
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'in_progress_tasks': in_progress_tasks,
            'overdue_tasks': overdue_tasks,
            'completion_rate': round(completion_rate, 1)
        },
        'priority_distribution': priority_distribution
    })


@reports_bp.route('/api/resource-metrics')
@login_required
def api_resource_metrics():
    """API para métricas de recursos do dashboard"""
    if current_user.role not in ['admin', 'project_manager']:
        return jsonify({'error': 'Permission denied'}), 403
    
    # Get active users
    active_users = User.query.filter_by(is_active=True).count()
    
    # Get user activity (last 7 days)
    seven_days_ago = datetime.now(timezone.utc) - timedelta(days=7)
    
    active_recently = User.query.filter(
        User.is_active == True,
        User.last_active >= seven_days_ago
    ).count()
    
    # Get work log statistics
    total_hours = db.session.query(func.sum(WorkLog.hours)).scalar() or 0
    hours_last_week = db.session.query(func.sum(WorkLog.hours)).filter(
        WorkLog.date >= seven_days_ago.date()
    ).scalar() or 0
    
    # Get top performers (by hours logged)
    top_performers = db.session.query(
        User.full_name,
        func.sum(WorkLog.hours).label('total_hours')
    ).join(WorkLog, User.id == WorkLog.user_id)\
     .filter(WorkLog.date >= seven_days_ago.date())\
     .group_by(User.id)\
     .order_by(desc('total_hours'))\
     .limit(5).all()
    
    return jsonify({
        'success': True,
        'metrics': {
            'active_users': active_users,
            'active_recently': active_recently,
            'total_hours': float(total_hours),
            'hours_last_week': float(hours_last_week)
        },
        'top_performers': [
            {'name': name, 'hours': float(hours)}
            for name, hours in top_performers
        ]
    })


@reports_bp.route('/api/financial-metrics')
@login_required
def api_financial_metrics():
    """API para métricas financeiras do dashboard"""
    if current_user.role not in ['admin', 'project_manager']:
        return jsonify({'error': 'Permission denied'}), 403
    
    # Get financial statistics
    total_budget = db.session.query(func.sum(Project.budget)).scalar() or 0
    total_actual_cost = db.session.query(func.sum(Project.actual_cost)).scalar() or 0
    
    # Calculate variance
    cost_variance = total_actual_cost - total_budget
    budget_utilization = (total_actual_cost / total_budget * 100) if total_budget > 0 else 0
    
    # Get project financial health
    projects = Project.query.filter(
        Project.budget > 0
    ).all()
    
    financial_health = {
        'under_budget': len([p for p in projects if p.actual_cost < p.budget * 0.9]),
        'on_budget': len([p for p in projects if p.budget * 0.9 <= p.actual_cost <= p.budget * 1.1]),
        'over_budget': len([p for p in projects if p.actual_cost > p.budget * 1.1])
    }
    
    return jsonify({
        'success': True,
        'metrics': {
            'total_budget': float(total_budget),
            'total_actual_cost': float(total_actual_cost),
            'cost_variance': float(cost_variance),
            'budget_utilization': round(budget_utilization, 1)
        },
        'financial_health': financial_health
    })


@reports_bp.route('/api/charts/project-status')
@login_required
def api_project_status_chart():
    """API para gráfico de status de projetos"""
    if current_user.role not in ['admin', 'project_manager']:
        return jsonify({'error': 'Permission denied'}), 403
    
    # Get project status distribution
    status_counts = db.session.query(
        Project.status,
        func.count(Project.id).label('count')
    ).group_by(Project.status).all()
    
    data = {
        'labels': [status for status, _ in status_counts],
        'datasets': [{
            'data': [count for _, count in status_counts],
            'backgroundColor': [
                '#007bff',  # planning - blue
                '#28a745',  # active - green
                '#ffc107',  # on_hold - yellow
                '#6c757d',  # completed - gray
                '#dc3545'   # cancelled - red
            ]
        }]
    }
    
    return jsonify({
        'success': True,
        'chart': {
            'type': 'doughnut',
            'data': data,
            'options': {
                'responsive': True,
                'plugins': {
                    'legend': {
                        'position': 'right'
                    }
                }
            }
        }
    })


@reports_bp.route('/api/charts/project-timeline')
@login_required
def api_project_timeline_chart():
    """API para gráfico de timeline de projetos"""
    if current_user.role not in ['admin', 'project_manager']:
        return jsonify({'error': 'Permission denied'}), 403
    
    # Get projects with start and end dates
    projects = Project.query.filter(
        Project.start_date.isnot(None),
        Project.end_date.isnot(None)
    ).order_by(Project.start_date).limit(20).all()
    
    # Prepare data for Gantt-like chart
    tasks = []
    for project in projects:
        tasks.append({
            'Task': project.name,
            'Start': project.start_date.isoformat() if project.start_date else '',
            'Finish': project.end_date.isoformat() if project.end_date else '',
            'Progress': project.progress,
            'Status': project.status,
            'Resource': project.manager.full_name if project.manager else 'Não Atribuído'
        })
    
    return jsonify({
        'success': True,
        'tasks': tasks
    })


@reports_bp.route('/api/charts/resource-utilization')
@login_required
def api_resource_utilization_chart():
    """API para gráfico de utilização de recursos"""
    if current_user.role not in ['admin', 'project_manager']:
        return jsonify({'error': 'Permission denied'}), 403
    
    try:
        # Get resource allocation data
        resources = ProjectResource.query.filter(
            ProjectResource.resource_type == 'human'
        ).limit(10).all()
        
        data = []
        for resource in resources:
            allocations = ResourceAllocation.query.filter_by(
                resource_id=resource.id
            ).all()
            
            total_allocation = sum(a.allocation_percentage for a in allocations) if allocations else 0
            avg_allocation = total_allocation / len(allocations) if allocations else 0
            
            data.append({
                'resource': resource.resource_name,
                'utilization': min(avg_allocation, 100),  # Cap at 100%
                'projects': len(set(a.project_id for a in allocations))
            })
        
        # Sort by utilization
        data.sort(key=lambda x: x['utilization'], reverse=True)
        
        return jsonify({
            'success': True,
            'data': data
        })
    except Exception as e:
        return jsonify({
            'success': True,
            'data': []  # Retorna array vazio se não houver dados
        })


@reports_bp.route('/custom', methods=['GET', 'POST'])
@login_required
def custom_report():
    """Gerador de relatório personalizado"""
    if current_user.role not in ['admin', 'project_manager']:
        flash('Você não tem permissão para criar relatórios personalizados.', 'danger')
        return redirect(url_for('main.dashboard'))
    
    if request.method == 'POST':
        # Get report parameters
        report_type = request.form.get('report_type')
        start_date = request.form.get('start_date')
        end_date = request.form.get('end_date')
        projects = request.form.getlist('projects')
        metrics = request.form.getlist('metrics')
        format = request.form.get('format', 'html')
        
        # Generate custom report
        report = _generate_custom_report(
            report_type, start_date, end_date, projects, metrics
        )
        
        if format == 'excel':
            return _export_custom_report_to_excel(report)
        elif format == 'pdf':
            return _export_custom_report_to_pdf(report)
        else:
            return render_template('reports/custom_result.html',
                                 report=report,
                                 title='Relatório Personalizado')
    
    # Get available projects for selection
    if current_user.role == 'admin':
        projects = Project.query.all()
    else:
        projects = Project.query.filter(
            or_(
                Project.manager_id == current_user.id,
                Project.manager_id.is_(None)
            )
        ).all()
    
    return render_template('reports/custom.html',
                         projects=projects,
                         title='Relatório Personalizado')


def _generate_custom_report(report_type, start_date, end_date, project_ids, metrics):
    """Generate custom report based on parameters"""
    report = {
        'type': report_type,
        'period': {
            'start': start_date,
            'end': end_date
        },
        'metrics': {},
        'data': []
    }
    
    # Filter projects
    if project_ids:
        projects = Project.query.filter(Project.id.in_(project_ids)).all()
    else:
        projects = Project.query.all()
    
    # Generate report based on type
    if report_type == 'project_performance':
        report['data'] = _generate_project_performance_data(projects, start_date, end_date)
    elif report_type == 'resource_workload':
        report['data'] = _generate_resource_workload_data(projects, start_date, end_date)
    elif report_type == 'financial_summary':
        report['data'] = _generate_financial_summary_data(projects, start_date, end_date)
    
    # Calculate selected metrics
    for metric in metrics:
        if metric == 'total_projects':
            report['metrics']['total_projects'] = len(projects)
        elif metric == 'total_budget':
            report['metrics']['total_budget'] = sum(p.budget for p in projects if p.budget)
        elif metric == 'total_hours':
            report['metrics']['total_hours'] = _calculate_total_hours(projects, start_date, end_date)
    
    return report


def _generate_project_performance_data(projects, start_date, end_date):
    """Generate project performance data"""
    data = []
    
    for project in projects:
        # Calculate performance metrics
        tasks = Task.query.filter_by(project_id=project.id).all()
        
        completed_tasks = len([t for t in tasks if t.status == 'completed'])
        overdue_tasks = 0
        for task in tasks:
            if hasattr(task, 'is_overdue') and task.is_overdue:
                overdue_tasks += 1
        
        # Calculate schedule variance
        schedule_variance = 0
        if hasattr(project, 'baseline_end_date') and hasattr(project, 'end_date'):
            if project.baseline_end_date and project.end_date:
                schedule_variance = (project.end_date - project.baseline_end_date).days
        
        # Calculate cost variance
        cost_variance = 0
        if hasattr(project, 'actual_cost') and hasattr(project, 'estimated_cost'):
            cost_variance = (project.actual_cost or 0) - (project.estimated_cost or 0)
        
        data.append({
            'project': project.name,
            'code': project.code,
            'status': project.status,
            'progress': project.progress,
            'completed_tasks': completed_tasks,
            'overdue_tasks': overdue_tasks,
            'schedule_variance': schedule_variance,
            'cost_variance': cost_variance,
            'manager': project.manager.full_name if project.manager else 'Não Atribuído'
        })
    
    return data


def _generate_resource_workload_data(projects, start_date, end_date):
    """Generate resource workload data"""
    try:
        # Get all resource allocations for selected projects
        allocations = ResourceAllocation.query.filter(
            ResourceAllocation.project_id.in_([p.id for p in projects])
        ).all()
        
        # Group by resource
        resource_data = {}
        for alloc in allocations:
            resource_id = alloc.resource_id
            if resource_id not in resource_data:
                resource_data[resource_id] = {
                    'resource': alloc.resource.resource_name if hasattr(alloc.resource, 'resource_name') else f'Recurso {resource_id}',
                    'total_allocation': 0,
                    'projects': set(),
                    'tasks': 0
                }
            
            resource_data[resource_id]['total_allocation'] += alloc.allocation_percentage
            resource_data[resource_id]['projects'].add(alloc.project_id)
            resource_data[resource_id]['tasks'] += 1
        
        # Convert to list
        data = []
        for resource_id, info in resource_data.items():
            data.append({
                'resource': info['resource'],
                'total_allocation': info['total_allocation'],
                'projects_count': len(info['projects']),
                'tasks_count': info['tasks'],
                'is_overallocated': info['total_allocation'] > 100
            })
        
        # Sort by allocation
        data.sort(key=lambda x: x['total_allocation'], reverse=True)
        
        return data
    except Exception as e:
        return [{
            'resource': 'Dados não disponíveis',
            'total_allocation': 0,
            'projects_count': 0,
            'tasks_count': 0,
            'is_overallocated': False
        }]


def _generate_financial_summary_data(projects, start_date, end_date):
    """Generate financial summary data"""
    data = []
    
    for project in projects:
        # Calculate financial metrics
        budget_utilization = 0
        if hasattr(project, 'budget') and project.budget and project.budget > 0:
            budget_utilization = (project.actual_cost or 0) / project.budget * 100
        
        cost_performance = 0
        if hasattr(project, 'estimated_cost') and project.estimated_cost and project.estimated_cost > 0:
            cost_performance = (project.actual_cost or 0) / project.estimated_cost * 100
        
        data.append({
            'project': project.name,
            'code': project.code,
            'budget': project.budget if hasattr(project, 'budget') else 0,
            'estimated_cost': project.estimated_cost if hasattr(project, 'estimated_cost') else 0,
            'actual_cost': project.actual_cost or 0 if hasattr(project, 'actual_cost') else 0,
            'budget_utilization': round(budget_utilization, 1),
            'cost_performance': round(cost_performance, 1),
            'variance': (project.actual_cost or 0) - (project.estimated_cost if hasattr(project, 'estimated_cost') else 0),
            'status': project.status
        })
    
    return data


def _calculate_total_hours(projects, start_date, end_date):
    """Calculate total hours worked on selected projects"""
    project_ids = [p.id for p in projects]
    
    total_hours = db.session.query(func.sum(WorkLog.hours)).filter(
        WorkLog.task_id.in_(
            db.session.query(Task.id).filter(Task.project_id.in_(project_ids))
        )
    )
    
    if start_date:
        try:
            start = datetime.strptime(start_date, '%Y-%m-%d').date()
            total_hours = total_hours.filter(WorkLog.date >= start)
        except:
            pass
    
    if end_date:
        try:
            end = datetime.strptime(end_date, '%Y-%m-%d').date()
            total_hours = total_hours.filter(WorkLog.date <= end)
        except:
            pass
    
    return total_hours.scalar() or 0


def _export_custom_report_to_excel(report):
    """Export custom report to Excel"""
    try:
        df = pd.DataFrame(report['data'])
        
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Relatório', index=False)
            
            # Add summary sheet
            if report['metrics']:
                summary_data = pd.DataFrame([report['metrics']])
                summary_data.to_excel(writer, sheet_name='Resumo', index=False)
        
        output.seek(0)
        
        filename = f"relatorio_personalizado_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.xlsx"
        
        return send_file(
            output,
            as_attachment=True,
            download_name=filename,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
    except Exception as e:
        flash(f'Erro ao exportar relatório: {str(e)}', 'danger')
        return redirect(url_for('reports.custom_report'))


def _export_custom_report_to_pdf(report):
    """Export custom report to PDF"""
    from io import BytesIO
    from flask import make_response

    # Criar buffer para o PDF
    buffer = BytesIO()

    # Gerar conteúdo HTML simples para o relatório
    html_content = f"""
    <html>
    <head>
        <meta charset="utf-8">
        <style>
            body {{ font-family: Arial, sans-serif; margin: 40px; }}
            h1 {{ color: #333; }}
            table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
            th, td {{ padding: 10px; text-align: left; border: 1px solid #ddd; }}
            th {{ background-color: #007bff; color: white; }}
        </style>
    </head>
    <body>
        <h1>Relatório Personalizado</h1>
        <p><strong>Período:</strong> {report.get('start_date', 'N/A')} a {report.get('end_date', 'N/A')}</p>
        <p>Este relatório contém {len(report.get('projects', []))} projetos.</p>

        <h2>Resumo</h2>
        <p>Gerado em {datetime.now().strftime('%d/%m/%Y %H:%M')}</p>
    </body>
    </html>
    """

    # Por enquanto, retornar como HTML
    # Em produção, usar biblioteca como weasyprint ou reportlab
    response = make_response(html_content)
    response.headers['Content-Type'] = 'text/html; charset=utf-8'
    response.headers['Content-Disposition'] = f'attachment; filename=relatorio_{datetime.now().strftime("%Y%m%d_%H%M%S")}.html'

    return response


# Adicionando rota list_reports para compatibilidade com o template base.html
@reports_bp.route('/list')
@login_required
def list_reports():
    """Listar todos os tipos de relatórios disponíveis"""
    # Check permissions
    if current_user.role not in ['admin', 'project_manager']:
        flash('Você não tem permissão para acessar relatórios.', 'danger')
        return redirect(url_for('main.dashboard'))
    
    # Estatísticas rápidas
    quick_stats = {
        'total_projects': Project.query.count(),
        'active_projects': Project.query.filter_by(status='active').count(),
        'completed_projects': Project.query.filter_by(status='completed').count(),
        'total_tasks': Task.query.count(),
        'completed_tasks': Task.query.filter_by(status='completed').count(),
        'active_users': User.query.filter_by(is_active=True).count()
    }
    
    return render_template('reports/index.html',
                         quick_stats=quick_stats,
                         title='Relatórios')