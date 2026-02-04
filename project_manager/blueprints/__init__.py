"""
Blueprints de fallback - versão simplificada que sempre funciona
"""
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, current_user, login_required
from datetime import datetime

def register_blueprints(app):
    """Registra todos os blueprints da aplicação (versão fallback)"""
    
    # Criar blueprints
    auth_bp = Blueprint('auth', __name__, template_folder='templates')
    main_bp = Blueprint('main', __name__, template_folder='templates')
    projects_bp = Blueprint('projects', __name__, template_folder='templates', url_prefix='/projects')
    tasks_bp = Blueprint('tasks', __name__, template_folder='templates', url_prefix='/tasks')
    
    # ========== ROTAS DE AUTENTICAÇÃO ==========
    @auth_bp.route('/login', methods=['GET', 'POST'])
    def login():
        from project_manager.models.core import User
        from project_manager import db
        
        if current_user.is_authenticated:
            return redirect(url_for('main.dashboard'))
        
        if request.method == 'POST':
            username = request.form.get('username')
            password = request.form.get('password')
            
            user = User.query.filter_by(username=username).first()
            
            if user and user.check_password(password) and user.is_active:
                login_user(user, remember=True)
                flash('Login realizado com sucesso!', 'success')
                next_page = request.args.get('next')
                return redirect(next_page or url_for('main.dashboard'))
            
            flash('Usuário ou senha inválidos', 'danger')
        
        return render_template('auth/login.html')
    
    @auth_bp.route('/logout')
    def logout():
        logout_user()
        flash('Logout realizado com sucesso!', 'info')
        return redirect(url_for('auth.login'))
    
    # ========== ROTAS PRINCIPAIS ==========
    @main_bp.route('/')
    @main_bp.route('/dashboard')
    @login_required
    def dashboard():
        from project_manager.models.project import Project
        from project_manager.models.task import Task
        
        # Dashboard básico
        try:
            if current_user.is_admin:
                projects = Project.query.order_by(Project.created_at.desc()).limit(5).all()
                total_projects = Project.query.count()
                active_projects = Project.query.filter_by(status='active').count()
                total_tasks = Task.query.count()
                completed_tasks = Task.query.filter_by(status='completed').count()
                
            elif current_user.is_project_manager:
                projects = Project.query.filter_by(manager_id=current_user.id).order_by(Project.created_at.desc()).limit(5).all()
                total_projects = Project.query.filter_by(manager_id=current_user.id).count()
                active_projects = Project.query.filter_by(manager_id=current_user.id, status='active').count()
                
                project_ids = [p.id for p in Project.query.filter_by(manager_id=current_user.id).all()]
                total_tasks = Task.query.filter(Task.project_id.in_(project_ids)).count()
                completed_tasks = Task.query.filter(Task.project_id.in_(project_ids), Task.status == 'completed').count()
                
            else:
                projects = Project.query.join(Task, Task.project_id == Project.id).filter(
                    Task.assigned_to_id == current_user.id
                ).distinct().order_by(Project.created_at.desc()).limit(5).all()
                total_projects = Project.query.join(Task, Task.project_id == Project.id).filter(
                    Task.assigned_to_id == current_user.id
                ).distinct().count()
                active_projects = 0
                
                total_tasks = Task.query.filter_by(assigned_to_id=current_user.id).count()
                completed_tasks = Task.query.filter_by(assigned_to_id=current_user.id, status='completed').count()
            
            stats = {
                'total_projects': total_projects,
                'active_projects': active_projects,
                'total_tasks': total_tasks,
                'completed_tasks': completed_tasks,
                'task_completion_rate': round((completed_tasks / total_tasks * 100) if total_tasks > 0 else 0, 1)
            }
            
            pending_tasks = Task.query.filter_by(assigned_to_id=current_user.id)\
                .filter(Task.status.in_(['not_started', 'in_progress']))\
                .order_by(Task.planned_end_date).limit(10).all()
            
        except Exception as e:
            app.logger.error(f'Erro ao carregar dashboard: {e}')
            projects = []
            stats = {
                'total_projects': 0,
                'active_projects': 0,
                'total_tasks': 0,
                'completed_tasks': 0,
                'task_completion_rate': 0
            }
            pending_tasks = []
        
        return render_template('main/dashboard.html', 
                              projects=projects,
                              total_projects=stats['total_projects'],
                              stats=stats,
                              pending_tasks=pending_tasks,
                              user=current_user)
    
    @main_bp.route('/profile')
    @login_required
    def profile():
        return render_template('main/profile.html', user=current_user)
    
    @main_bp.route('/notifications')
    @login_required
    def notifications():
        return render_template('main/notifications.html', notifications=[])
    
    @main_bp.route('/settings')
    @login_required
    def settings():
        return render_template('main/settings.html')
    
    @main_bp.route('/help')
    def help():
        return render_template('main/help.html')
    
    @main_bp.route('/about')
    def about():
        return render_template('main/about.html')
    
    # ========== ROTAS DE PROJETOS ==========
    @projects_bp.route('/')
    @login_required
    def list_projects():
        from project_manager.models.project import Project
        from project_manager.models.task import Task
        
        if current_user.is_admin:
            projects = Project.query.order_by(Project.created_at.desc()).all()
        elif current_user.is_project_manager:
            projects = Project.query.filter_by(manager_id=current_user.id).order_by(Project.created_at.desc()).all()
        else:
            projects = Project.query.join(Task, Task.project_id == Project.id).filter(
                Task.assigned_to_id == current_user.id
            ).distinct().order_by(Project.created_at.desc()).all()
        
        return render_template('projects/list.html', projects=projects)
    
    @projects_bp.route('/<int:project_id>')
    @login_required
    def project_detail(project_id):
        from project_manager.models.project import Project
        from project_manager.models.task import Task
        
        project = Project.query.get_or_404(project_id)
        
        # Verificar permissão
        if not current_user.is_admin:
            if current_user.is_project_manager and project.manager_id != current_user.id:
                # Verificar se usuário tem tarefas no projeto
                has_tasks = Task.query.filter_by(
                    project_id=project_id,
                    assigned_to_id=current_user.id
                ).first()
                
                if not has_tasks:
                    flash('Acesso negado.', 'danger')
                    return redirect(url_for('projects.list_projects'))
            elif not current_user.is_project_manager:
                # Apenas tarefas atribuídas ao usuário
                has_tasks = Task.query.filter_by(
                    project_id=project_id,
                    assigned_to_id=current_user.id
                ).first()
                
                if not has_tasks:
                    flash('Acesso negado.', 'danger')
                    return redirect(url_for('projects.list_projects'))
        
        tasks = Task.query.filter_by(project_id=project_id).all()
        
        return render_template('projects/detail.html', 
                              project=project, 
                              tasks=tasks,
                              can_edit=current_user.is_admin or project.manager_id == current_user.id)
    
    # ========== ROTAS DE TAREFAS ==========
    @tasks_bp.route('/')
    @login_required
    def list_tasks():
        from project_manager.models.task import Task
        from project_manager.models.project import Project
        
        if current_user.is_admin:
            tasks = Task.query.order_by(Task.created_at.desc()).all()
        elif current_user.is_project_manager:
            managed_projects = Project.query.filter_by(manager_id=current_user.id).all()
            project_ids = [p.id for p in managed_projects]
            tasks = Task.query.filter(
                (Task.project_id.in_(project_ids)) | (Task.assigned_to_id == current_user.id)
            ).order_by(Task.created_at.desc()).all()
        else:
            tasks = Task.query.filter_by(assigned_to_id=current_user.id)\
                             .order_by(Task.created_at.desc()).all()
        
        return render_template('tasks/list.html', tasks=tasks)
    
    @tasks_bp.route('/<int:task_id>')
    @login_required
    def task_detail(task_id):
        from project_manager.models.task import Task
        from project_manager.models.project import Project
        
        task = Task.query.get_or_404(task_id)
        
        # Verificar acesso
        if not current_user.is_admin:
            if current_user.is_project_manager:
                project = Project.query.get(task.project_id)
                if project.manager_id != current_user.id and task.assigned_to_id != current_user.id:
                    flash('Acesso negado.', 'danger')
                    return redirect(url_for('tasks.list_tasks'))
            else:
                if task.assigned_to_id != current_user.id:
                    flash('Acesso negado.', 'danger')
                    return redirect(url_for('tasks.list_tasks'))
        
        return render_template('tasks/detail.html', task=task)
    
    # Registrar blueprints
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(main_bp)
    app.register_blueprint(projects_bp)
    app.register_blueprint(tasks_bp)
    
    app.logger.info('✅ Blueprints de fallback registrados com sucesso')