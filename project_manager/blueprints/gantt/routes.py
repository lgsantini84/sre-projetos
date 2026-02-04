from flask import (render_template, jsonify, request, current_app)
from flask_login import login_required, current_user
import json
from datetime import datetime

from . import gantt_bp
from project_manager.models.project import Project
from project_manager.models.task import Task, TaskDependency
from project_manager.models.gantt import Milestone, GanttView
from project_manager.services.gantt_service import GanttService

@gantt_bp.route('/project/<int:project_id>')
@login_required
def project_gantt(project_id):
    """Gráfico de Gantt interativo"""
    project = Project.query.get_or_404(project_id)
    
    if not current_user.can_access_project(project):
        return jsonify({'error': 'Acesso negado'}), 403
    
    # Carregar view salva ou padrão
    view_id = request.args.get('view_id')
    if view_id:
        gantt_view = GanttView.query.get(view_id)
        if gantt_view and (gantt_view.user_id == current_user.id or gantt_view.is_shared):
            view_settings = gantt_view.view_settings
        else:
            gantt_view = None
            view_settings = {}
    else:
        gantt_view = GanttView.query.filter_by(
            user_id=current_user.id,
            project_id=project_id,
            is_default=True
        ).first()
        view_settings = gantt_view.view_settings if gantt_view else {}
    
    # Views salvas do usuário
    user_views = GanttView.query.filter_by(
        user_id=current_user.id,
        project_id=project_id
    ).all()
    
    shared_views = GanttView.query.filter_by(
        project_id=project_id,
        is_shared=True
    ).all() if current_user.can_edit_project(project) else []
    
    return render_template('gantt/view.html',
                          project=project,
                          gantt_view=gantt_view,
                          user_views=user_views,
                          shared_views=shared_views,
                          view_settings=json.dumps(view_settings))

@gantt_bp.route('/api/project/<int:project_id>/data')
@login_required
def gantt_data(project_id):
    """API para dados do Gantt"""
    project = Project.query.get_or_404(project_id)
    
    if not current_user.can_access_project(project):
        return jsonify({'error': 'Acesso negado'}), 403
    
    # Obter filtros
    show_baseline = request.args.get('show_baseline', 'false') == 'true'
    show_critical_path = request.args.get('show_critical_path', 'true') == 'true'
    show_dependencies = request.args.get('show_dependencies', 'true') == 'true'
    
    # Gerar dados
    data = GanttService.generate_gantt_data(
        project_id,
        show_baseline=show_baseline,
        show_critical_path=show_critical_path
    )
    
    return jsonify(data)

@gantt_bp.route('/api/project/<int:project_id>/update_task', methods=['POST'])
@login_required
def update_task(project_id):
    """Atualizar tarefa via Gantt (drag & drop)"""
    project = Project.query.get_or_404(project_id)
    
    if not current_user.can_edit_project(project):
        return jsonify({'error': 'Permissão negada'}), 403
    
    data = request.get_json()
    task_id = data['id']
    
    task = Task.query.get(task_id)
    if not task or task.project_id != project_id:
        return jsonify({'error': 'Tarefa não encontrada'}), 404
    
    # Atualizar datas
    task.planned_start_date = datetime.fromisoformat(data['start_date']).date()
    task.planned_end_date = datetime.fromisoformat(data['end_date']).date()
    
    # Atualizar progresso se fornecido
    if 'progress' in data:
        task.progress = int(float(data['progress']) * 100)
    
    # Atualizar parent se necessário
    if 'parent' in data:
        parent_id = int(data['parent']) if data['parent'] != 0 else None
        task.parent_id = parent_id
    
    db.session.commit()
    
    # Recalcular dependências
    GanttService.recalculate_dates(project_id)
    
    return jsonify({'success': True})

@gantt_bp.route('/api/project/<int:project_id>/add_link', methods=['POST'])
@login_required
def add_link(project_id):
    """Adicionar link de dependência via Gantt"""
    project = Project.query.get_or_404(project_id)
    
    if not current_user.can_edit_project(project):
        return jsonify({'error': 'Permissão negada'}), 403
    
    data = request.get_json()
    
    dependency = TaskDependency(
        predecessor_id=int(data['source']),
        successor_id=int(data['target']),
        dependency_type=data.get('type', 'FS'),
        lag_days=data.get('lag', 0)
    )
    
    # Verificar ciclo
    if GanttService.would_create_cycle(dependency.predecessor_id, 
                                      dependency.successor_id):
        return jsonify({'error': 'Esta dependência criaria um ciclo'}), 400
    
    db.session.add(dependency)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'link': {
            'id': dependency.id,
            'source': dependency.predecessor_id,
            'target': dependency.successor_id,
            'type': dependency.dependency_type,
            'lag': dependency.lag_days
        }
    })

@gantt_bp.route('/api/project/<int:project_id>/critical_path')
@login_required
def critical_path(project_id):
    """Calcular caminho crítico"""
    project = Project.query.get_or_404(project_id)
    
    if not current_user.can_access_project(project):
        return jsonify({'error': 'Acesso negado'}), 403
    
    path_data = GanttService.calculate_critical_path(project_id)
    
    return jsonify(path_data)

@gantt_bp.route('/api/project/<int:project_id>/save_view', methods=['POST'])
@login_required
def save_view(project_id):
    """Salvar configuração da view Gantt"""
    project = Project.query.get_or_404(project_id)
    
    data = request.get_json()
    
    view = GanttView(
        user_id=current_user.id,
        project_id=project_id,
        name=data['name'],
        is_shared=data.get('is_shared', False),
        is_default=data.get('is_default', False),
        filters=data.get('filters', {}),
        visible_columns=data.get('visible_columns', []),
        view_settings=data.get('view_settings', {})
    )
    
    # Se esta for padrão, remover padrão anterior
    if view.is_default:
        GanttView.query.filter_by(
            user_id=current_user.id,
            project_id=project_id,
            is_default=True
        ).update({'is_default': False})
    
    db.session.add(view)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'view_id': view.id
    })