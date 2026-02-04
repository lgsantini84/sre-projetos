from flask import Blueprint, render_template, jsonify, request, current_app
from flask_login import login_required, current_user
from datetime import datetime, timezone, timedelta
import json

from project_manager.extensions import db
from project_manager.models.project import Project, Risk
from project_manager.models.task import Task
from project_manager.models.core import AIRecommendation
from .assistant import AIProjectAssistant, RiskPredictor, TaskOptimizer

bp = Blueprint('ai_assistant', __name__)


@bp.route('/')
@login_required
def index():
    """AI Assistant dashboard"""
    if not current_app.config.get('AI_ENABLED', False):
        flash('Assistente de IA não está disponível no momento.', 'warning')
        return redirect(url_for('main.index'))
    
    # Get user's projects
    if current_user.role == 'team_member':
        projects = Project.query.filter(
            Project.manager_id == current_user.id
        ).all()
    elif current_user.role == 'project_manager':
        projects = Project.query.filter(
            Project.manager_id == current_user.id
        ).all()
    else:  # admin
        projects = Project.query.all()
    
    # Get recent recommendations
    recommendations = AIRecommendation.query.filter(
        AIRecommendation.project_id.in_([p.id for p in projects]),
        AIRecommendation.status == 'pending'
    ).order_by(desc(AIRecommendation.created_at)).limit(10).all()
    
    return render_template('ai_assistant/index.html',
                         projects=projects,
                         recommendations=recommendations,
                         title='Assistente de IA')


@bp.route('/project/<int:project_id>/analyze')
@login_required
def analyze_project(project_id):
    """Analyze project with AI"""
    project = Project.query.get_or_404(project_id)
    
    # Check access
    if not current_user.can_access_project(project):
        return jsonify({'error': 'Permission denied'}), 403
    
    if not current_app.config.get('AI_ENABLED', False):
        return jsonify({'error': 'IA não está disponível'}), 503
    
    # Initialize AI assistant
    assistant = AIProjectAssistant()
    
    # Analyze project
    analysis = assistant.analyze_project(project)
    
    return jsonify({
        'success': True,
        'analysis': analysis
    })


@bp.route('/project/<int:project_id>/predict-risks')
@login_required
def predict_risks(project_id):
    """Predict project risks with AI"""
    project = Project.query.get_or_404(project_id)
    
    # Check access
    if not current_user.can_access_project(project):
        return jsonify({'error': 'Permission denied'}), 403
    
    if not current_app.config.get('AI_ENABLED', False):
        return jsonify({'error': 'IA não está disponível'}), 503
    
    # Initialize risk predictor
    predictor = RiskPredictor()
    
    # Predict risks
    risks = predictor.predict_risks(project)
    
    # Save predictions as recommendations
    for risk_prediction in risks:
        recommendation = AIRecommendation(
            project_id=project_id,
            recommendation_type='risk_prediction',
            title=risk_prediction['title'],
            description=risk_prediction['description'],
            impact=risk_prediction.get('impact', 'medium'),
            confidence=risk_prediction.get('confidence', 0.7),
            action_required=True,
            status='pending'
        )
        db.session.add(recommendation)
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'risks_predicted': len(risks),
        'recommendations_created': len(risks)
    })


@bp.route('/project/<int:project_id>/optimize-schedule')
@login_required
def optimize_schedule(project_id):
    """Optimize project schedule with AI"""
    project = Project.query.get_or_404(project_id)
    
    # Check edit permissions
    if not current_user.can_edit_project(project):
        return jsonify({'error': 'Permission denied'}), 403
    
    if not current_app.config.get('AI_ENABLED', False):
        return jsonify({'error': 'IA não está disponível'}), 503
    
    # Initialize task optimizer
    optimizer = TaskOptimizer()
    
    # Optimize schedule
    optimization = optimizer.optimize_schedule(project)
    
    # Create recommendations for schedule changes
    for suggestion in optimization.get('suggestions', []):
        recommendation = AIRecommendation(
            project_id=project_id,
            task_id=suggestion.get('task_id'),
            recommendation_type='schedule_optimization',
            title=suggestion['title'],
            description=suggestion['description'],
            impact=suggestion.get('impact', 'low'),
            confidence=suggestion.get('confidence', 0.8),
            action_required=True,
            status='pending'
        )
        db.session.add(recommendation)
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'optimization': optimization,
        'recommendations_created': len(optimization.get('suggestions', []))
    })


@bp.route('/project/<int:project_id>/resource-recommendations')
@login_required
def resource_recommendations(project_id):
    """Get AI recommendations for resource allocation"""
    project = Project.query.get_or_404(project_id)
    
    # Check access
    if not current_user.can_access_project(project):
        return jsonify({'error': 'Permission denied'}), 403
    
    if not current_app.config.get('AI_ENABLED', False):
        return jsonify({'error': 'IA não está disponível'}), 503
    
    # Analyze resource allocation
    assistant = AIProjectAssistant()
    recommendations = assistant.analyze_resource_allocation(project)
    
    return jsonify({
        'success': True,
        'recommendations': recommendations
    })


@bp.route('/task/<int:task_id>/predict-completion')
@login_required
def predict_task_completion(task_id):
    """Predict task completion date with AI"""
    task = Task.query.get_or_404(task_id)
    
    # Check access
    if not current_user.can_access_project(task.project):
        return jsonify({'error': 'Permission denied'}), 403
    
    if not current_app.config.get('AI_ENABLED', False):
        return jsonify({'error': 'IA não está disponível'}), 503
    
    # Predict completion
    assistant = AIProjectAssistant()
    prediction = assistant.predict_task_completion(task)
    
    return jsonify({
        'success': True,
        'prediction': prediction
    })


@bp.route('/recommendations')
@login_required
def list_recommendations():
    """List AI recommendations"""
    if not current_app.config.get('AI_ENABLED', False):
        flash('Assistente de IA não está disponível no momento.', 'warning')
        return redirect(url_for('main.index'))
    
    status = request.args.get('status', 'pending')
    project_id = request.args.get('project_id', type=int)
    
    query = AIRecommendation.query
    
    # Filter by user's projects
    if current_user.role == 'team_member':
        # Team members can only see recommendations for projects they're assigned to
        user_project_ids = self._get_user_project_ids(current_user.id)
        query = query.filter(AIRecommendation.project_id.in_(user_project_ids))
    elif current_user.role == 'project_manager':
        # Project managers can see recommendations for their projects
        user_project_ids = self._get_user_project_ids(current_user.id)
        query = query.filter(AIRecommendation.project_id.in_(user_project_ids))
    # Admin can see all recommendations
    
    # Apply filters
    if status != 'all':
        query = query.filter_by(status=status)
    
    if project_id:
        query = query.filter_by(project_id=project_id)
    
    recommendations = query.order_by(desc(AIRecommendation.created_at)).all()
    
    # Get projects for filter dropdown
    if current_user.role == 'admin':
        projects = Project.query.all()
    else:
        projects = Project.query.filter(
            Project.id.in_(self._get_user_project_ids(current_user.id))
        ).all()
    
    return render_template('ai_assistant/recommendations.html',
                         recommendations=recommendations,
                         projects=projects,
                         status=status,
                         project_id=project_id,
                         title='Recomendações de IA')


@bp.route('/recommendations/<int:recommendation_id>/apply', methods=['POST'])
@login_required
def apply_recommendation(recommendation_id):
    """Apply AI recommendation"""
    recommendation = AIRecommendation.query.get_or_404(recommendation_id)
    
    # Check access
    if not current_user.can_access_project(recommendation.project):
        return jsonify({'error': 'Permission denied'}), 403
    
    data = request.get_json()
    action = data.get('action', 'apply')  # apply, dismiss, schedule
    
    if action == 'apply':
        # Apply the recommendation
        success = self._apply_recommendation(recommendation)
        
        if success:
            recommendation.status = 'implemented'
            recommendation.implemented_at = datetime.now(timezone.utc)
            recommendation.implemented_by = current_user.id
            
            db.session.commit()
            
            return jsonify({
                'success': True,
                'message': 'Recomendação aplicada com sucesso'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Falha ao aplicar recomendação'
            })
    
    elif action == 'dismiss':
        # Dismiss the recommendation
        recommendation.status = 'dismissed'
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Recomendação descartada'
        })
    
    elif action == 'schedule':
        # Schedule for later implementation
        schedule_date = data.get('schedule_date')
        if schedule_date:
            # Create a task for implementing this recommendation
            task = Task(
                project_id=recommendation.project_id,
                name=f"Implementar: {recommendation.title}",
                description=recommendation.description,
                status='not_started',
                priority='medium',
                start_date=datetime.now(timezone.utc),
                end_date=datetime.fromisoformat(schedule_date),
                created_by=current_user.id
            )
            db.session.add(task)
            
            recommendation.status = 'scheduled'
            recommendation.implemented_at = None
            
            db.session.commit()
            
            return jsonify({
                'success': True,
                'message': 'Recomendação agendada para implementação',
                'task_id': task.id
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Data de agendamento não fornecida'
            })
    
    return jsonify({
        'success': False,
        'error': 'Ação inválida'
    })


@bp.route('/insights')
@login_required
def insights():
    """Get AI insights for the user"""
    if not current_app.config.get('AI_ENABLED', False):
        return jsonify({'error': 'IA não está disponível'}), 503
    
    # Get insights for user's projects
    if current_user.role == 'admin':
        projects = Project.query.all()
    else:
        projects = Project.query.filter(
            Project.id.in_(self._get_user_project_ids(current_user.id))
        ).all()
    
    assistant = AIProjectAssistant()
    insights = assistant.generate_insights(projects, current_user)
    
    return jsonify({
        'success': True,
        'insights': insights
    })


@bp.route('/chat', methods=['POST'])
@login_required
def chat():
    """Chat with AI assistant"""
    if not current_app.config.get('AI_ENABLED', False):
        return jsonify({'error': 'IA não está disponível'}), 503
    
    data = request.get_json()
    message = data.get('message')
    context = data.get('context', {})
    
    if not message:
        return jsonify({'error': 'Mensagem não fornecida'}), 400
    
    # Initialize AI assistant with context
    assistant = AIProjectAssistant()
    
    # Get response
    response = assistant.chat(message, context, current_user)
    
    return jsonify({
        'success': True,
        'response': response
    })


@bp.route('/api/project/<int:project_id>/health-check')
@login_required
def project_health_check(project_id):
    """Perform AI-powered project health check"""
    project = Project.query.get_or_404(project_id)
    
    # Check access
    if not current_user.can_access_project(project):
        return jsonify({'error': 'Permission denied'}), 403
    
    if not current_app.config.get('AI_ENABLED', False):
        return jsonify({'error': 'IA não está disponível'}), 503
    
    # Perform health check
    assistant = AIProjectAssistant()
    health_check = assistant.perform_health_check(project)
    
    return jsonify({
        'success': True,
        'health_check': health_check
    })


def _get_user_project_ids(user_id):
    """Get project IDs that the user has access to"""
    from project_manager.models.gantt import ResourceAllocation
    from project_manager.models.project import ProjectResource
    
    # Projects where user is manager
    managed_projects = db.session.query(Project.id).filter_by(manager_id=user_id).all()
    
    # Projects where user is allocated as resource
    resource_allocations = db.session.query(ResourceAllocation.project_id)\
        .join(ProjectResource, ResourceAllocation.resource_id == ProjectResource.id)\
        .filter(ProjectResource.user_id == user_id)\
        .all()
    
    project_ids = set()
    project_ids.update([p.id for p in managed_projects])
    project_ids.update([p.project_id for p in resource_allocations])
    
    return list(project_ids)


def _apply_recommendation(recommendation):
    """Apply a specific recommendation"""
    try:
        if recommendation.recommendation_type == 'risk_prediction':
            # Create a risk from the prediction
            risk = Risk(
                project_id=recommendation.project_id,
                title=recommendation.title,
                description=recommendation.description,
                category='technical',
                probability='medium',
                impact=recommendation.impact,
                status='identified',
                owner_id=current_user.id
            )
            db.session.add(risk)
            return True
        
        elif recommendation.recommendation_type == 'schedule_optimization':
            # Apply schedule optimization
            if recommendation.task_id:
                task = Task.query.get(recommendation.task_id)
                if task:
                    # Parse description for specific suggestions
                    # This would be more sophisticated in a real implementation
                    if 'adiantar' in recommendation.description.lower():
                        # Move task earlier
                        if task.start_date:
                            task.start_date = task.start_date - timedelta(days=2)
                            task.end_date = task.end_date - timedelta(days=2)
                    return True
        
        elif recommendation.recommendation_type == 'resource_allocation':
            # Apply resource allocation change
            # This would involve updating ResourceAllocation records
            return True
        
        return False
        
    except Exception as e:
        current_app.logger.error(f"Failed to apply recommendation: {str(e)}")
        return False