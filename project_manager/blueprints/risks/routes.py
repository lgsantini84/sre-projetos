"""
Rotas de gerenciamento de riscos
"""
from flask import render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from datetime import datetime

from project_manager import db
from project_manager.models.risk import Risk
from project_manager.models.project import Project
from . import risks_bp
from ..main.decorators import admin_required, project_manager_required


@risks_bp.route('/')
@login_required
def list_risks():
    """Lista de riscos"""
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    # Filtros
    project_id = request.args.get('project_id', type=int)
    status = request.args.get('status')
    priority = request.args.get('priority')
    probability = request.args.get('probability')
    
    query = Risk.query
    
    if project_id:
        query = query.filter_by(project_id=project_id)
    
    if status:
        query = query.filter_by(status=status)
    
    if priority:
        query = query.filter_by(priority=priority)
    
    if probability:
        query = query.filter_by(probability=probability)
    
    # Permissões
    if not current_user.is_admin:
        if current_user.is_project_manager:
            # Riscos dos projetos que o usuário gerencia
            managed_projects = Project.query.filter_by(manager_id=current_user.id).all()
            project_ids = [p.id for p in managed_projects]
            query = query.filter(Risk.project_id.in_(project_ids))
        else:
            # Apenas riscos dos projetos em que o usuário participa
            # (implementação simplificada)
            flash('Acesso restrito a gerentes de projeto.', 'info')
            return redirect(url_for('main.dashboard'))
    
    risks = query.order_by(Risk.created_at.desc()).paginate(page=page, per_page=per_page)
    
    # Obter lista de projetos para filtro
    if current_user.is_admin:
        projects = Project.query.all()
    elif current_user.is_project_manager:
        projects = Project.query.filter_by(manager_id=current_user.id).all()
    else:
        projects = []
    
    return render_template('risks/list.html',
                         risks=risks,
                         projects=projects,
                         title='Riscos')


@risks_bp.route('/<int:risk_id>')
@login_required
def risk_detail(risk_id):
    """Detalhes de um risco"""
    risk = Risk.query.get_or_404(risk_id)
    
    # Verificar permissão
    if not current_user.can_view_project(risk.project):
        flash('Acesso negado.', 'danger')
        return redirect(url_for('risks.list_risks'))
    
    return render_template('risks/detail.html',
                         risk=risk,
                         title=f'Risco: {risk.title}')


@risks_bp.route('/create', methods=['GET', 'POST'])
@login_required
@project_manager_required
def create_risk():
    """Criar novo risco"""
    from project_manager.models.risk import RiskResponse, RiskMonitor
    
    # Obter projetos disponíveis
    if current_user.is_admin:
        projects = Project.query.all()
    else:
        projects = Project.query.filter_by(manager_id=current_user.id).all()
    
    if request.method == 'POST':
        project_id = request.form.get('project_id')
        title = request.form.get('title')
        description = request.form.get('description')
        probability = request.form.get('probability')
        impact = request.form.get('impact')
        category = request.form.get('category')
        
        if not all([project_id, title, probability, impact]):
            flash('Preencha todos os campos obrigatórios.', 'danger')
            return redirect(url_for('risks.create_risk'))
        
        project = Project.query.get(project_id)
        if not project:
            flash('Projeto não encontrado.', 'danger')
            return redirect(url_for('risks.create_risk'))
        
        # Criar risco
        risk = Risk(
            project_id=project_id,
            title=title,
            description=description,
            probability=probability,
            impact=impact,
            category=category,
            status='open',
            owner_id=current_user.id,
            created_by_id=current_user.id,
            identified_date=datetime.utcnow().date()
        )
        
        risk.calculate_risk_score()
        risk.update_priority()
        
        db.session.add(risk)
        db.session.commit()
        
        flash('Risco criado com sucesso!', 'success')
        return redirect(url_for('risks.risk_detail', risk_id=risk.id))
    
    return render_template('risks/create.html',
                         projects=projects,
                         title='Novo Risco')


@risks_bp.route('/<int:risk_id>/update-status', methods=['POST'])
@login_required
def update_risk_status(risk_id):
    """Atualizar status de um risco"""
    risk = Risk.query.get_or_404(risk_id)
    
    # Verificar permissão
    if not current_user.can_view_project(risk.project):
        flash('Acesso negado.', 'danger')
        return redirect(url_for('risks.list_risks'))
    
    new_status = request.form.get('status')
    notes = request.form.get('notes')
    
    if new_status not in ['open', 'monitoring', 'mitigated', 'resolved', 'occurred']:
        flash('Status inválido.', 'danger')
        return redirect(url_for('risks.risk_detail', risk_id=risk_id))
    
    risk.status = new_status
    risk.updated_at = datetime.utcnow()
    
    if notes:
        from project_manager.models.risk import RiskUpdate
        update = RiskUpdate(
            risk_id=risk.id,
            user_id=current_user.id,
            notes=notes,
            status=new_status
        )
        db.session.add(update)
    
    db.session.commit()
    
    flash(f'Status do risco atualizado para {new_status}.', 'success')
    return redirect(url_for('risks.risk_detail', risk_id=risk_id))


@risks_bp.route('/<int:risk_id>/add-response', methods=['POST'])
@login_required
def add_risk_response(risk_id):
    """Adicionar resposta/mitigação a um risco"""
    risk = Risk.query.get_or_404(risk_id)
    
    # Verificar permissão
    if not current_user.can_view_project(risk.project):
        flash('Acesso negado.', 'danger')
        return redirect(url_for('risks.list_risks'))
    
    response_type = request.form.get('response_type')
    description = request.form.get('description')
    assigned_to_id = request.form.get('assigned_to_id')
    target_date = request.form.get('target_date')
    
    if not all([response_type, description]):
        flash('Preencha todos os campos obrigatórios.', 'danger')
        return redirect(url_for('risks.risk_detail', risk_id=risk_id))
    
    if response_type not in ['accept', 'avoid', 'mitigate', 'transfer']:
        flash('Tipo de resposta inválido.', 'danger')
        return redirect(url_for('risks.risk_detail', risk_id=risk_id))
    
    # Converter data
    try:
        target_date = datetime.strptime(target_date, '%Y-%m-%d').date() if target_date else None
    except:
        target_date = None
    
    from project_manager.models.risk import RiskResponse
    
    response = RiskResponse(
        risk_id=risk.id,
        response_type=response_type,
        description=description,
        assigned_to_id=assigned_to_id or current_user.id,
        created_by_id=current_user.id,
        target_date=target_date,
        status='pending'
    )
    
    db.session.add(response)
    risk.status = 'mitigating' if response_type == 'mitigate' else risk.status
    risk.updated_at = datetime.utcnow()
    
    db.session.commit()
    
    flash('Resposta ao risco adicionada com sucesso!', 'success')
    return redirect(url_for('risks.risk_detail', risk_id=risk_id))


@risks_bp.route('/api/project/<int:project_id>/risks')
@login_required
def api_project_risks(project_id):
    """API: Riscos de um projeto (para gráficos)"""
    project = Project.query.get_or_404(project_id)
    
    if not current_user.can_view_project(project):
        return jsonify({'error': 'Acesso negado'}), 403
    
    risks = Risk.query.filter_by(project_id=project_id).all()
    
    data = {
        'total': len(risks),
        'by_status': {},
        'by_priority': {},
        'by_category': {}
    }
    
    for risk in risks:
        # Por status
        data['by_status'][risk.status] = data['by_status'].get(risk.status, 0) + 1
        
        # Por prioridade
        data['by_priority'][risk.priority] = data['by_priority'].get(risk.priority, 0) + 1
        
        # Por categoria
        if risk.category:
            data['by_category'][risk.category] = data['by_category'].get(risk.category, 0) + 1
    
    return jsonify(data)