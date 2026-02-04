"""
Rotas de autenticação
"""
from datetime import datetime
from flask import render_template, redirect, url_for, flash, request, current_app
from flask_login import login_user, logout_user, current_user, login_required
from werkzeug.security import generate_password_hash
from itsdangerous import URLSafeTimedSerializer
from project_manager import db
from project_manager.models.core import User, UserPreference, AuditLog
from project_manager.utils.notifications import send_welcome_email, send_password_reset_email
from . import auth_bp
from .forms import (
    LoginForm, RegistrationForm, ForgotPasswordForm,
    ResetPasswordForm, ChangePasswordForm, ProfileForm
)
from .decorators import admin_required


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    form = LoginForm()
    
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        
        if user and user.check_password(form.password.data):
            if not user.is_active:
                flash('Conta desativada.', 'danger')
                return redirect(url_for('auth.login'))
            
            # Tornar sessão permanente
            from flask import session
            session.permanent = True
            
            # Fazer login
            login_user(user, remember=form.remember_me.data)
            
            # Atualizar último login
            from datetime import datetime
            user.last_login = datetime.utcnow()
            user.last_seen = datetime.utcnow()
            db.session.commit()
            
            flash('Login realizado com sucesso!', 'success')
            
            next_page = request.args.get('next')
            if not next_page or not next_page.startswith('/'):
                next_page = url_for('main.dashboard')
            
            return redirect(next_page)
        else:
            flash('Usuário ou senha inválidos', 'danger')
    
    return render_template('auth/login.html', form=form, title='Login')


@auth_bp.route('/logout')
@login_required
def logout():
    """Logout do usuário"""
    # Log de auditoria
    log = AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action='logout',
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string,
        url=request.url
    )
    db.session.add(log)
    db.session.commit()
    
    logout_user()
    flash('Logout realizado com sucesso!', 'info')
    return redirect(url_for('auth.login'))


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """Página de registro"""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    form = RegistrationForm()
    
    if form.validate_on_submit():
        # Criar usuário
        user = User(
            username=form.username.data,
            email=form.email.data,
            full_name=form.full_name.data
        )
        user.set_password(form.password.data)
        
        # Configurar preferências padrão
        preference = UserPreference(user=user)
        
        db.session.add(user)
        db.session.add(preference)
        db.session.commit()
        
        # Log de auditoria
        log = AuditLog(
            user_id=user.id,
            username=user.username,
            action='register',
            ip_address=request.remote_addr,
            user_agent=request.user_agent.string,
            url=request.url
        )
        db.session.add(log)
        db.session.commit()
        
        # Enviar email de boas-vindas
        try:
            send_welcome_email(user)
        except Exception as e:
            current_app.logger.error(f'Erro ao enviar email de boas-vindas: {e}')
        
        flash('Registro realizado com sucesso! Faça login para continuar.', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('auth/register.html', form=form, title='Registro')


@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    """Página de recuperação de senha"""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    form = ForgotPasswordForm()
    
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        
        if user:
            # Gerar token de recuperação
            serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
            token = serializer.dumps(user.email, salt='password-reset-salt')
            
            # Enviar email com link de recuperação
            try:
                send_password_reset_email(user, token)
                flash('Email de recuperação enviado! Verifique sua caixa de entrada.', 'success')
            except Exception as e:
                current_app.logger.error(f'Erro ao enviar email de recuperação: {e}')
                flash('Erro ao enviar email. Tente novamente mais tarde.', 'danger')
        else:
            # Por segurança, não informamos se o email existe
            flash('Se o email existir em nosso sistema, você receberá um link de recuperação.', 'info')
        
        return redirect(url_for('auth.login'))
    
    return render_template('auth/forgot_password.html', form=form, title='Recuperar Senha')


@auth_bp.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    """Página de redefinição de senha"""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    form = ResetPasswordForm()
    
    try:
        serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
        email = serializer.loads(token, salt='password-reset-salt', max_age=3600)  # 1 hora
    except:
        flash('Link de recuperação inválido ou expirado.', 'danger')
        return redirect(url_for('auth.forgot_password'))
    
    user = User.query.filter_by(email=email).first()
    if not user:
        flash('Usuário não encontrado.', 'danger')
        return redirect(url_for('auth.forgot_password'))
    
    if form.validate_on_submit():
        user.set_password(form.password.data)
        user.login_attempts = 0  # Resetar tentativas de login
        user.password_changed_at = datetime.utcnow()
        db.session.commit()
        
        # Log de auditoria
        log = AuditLog(
            user_id=user.id,
            username=user.username,
            action='password_reset',
            ip_address=request.remote_addr,
            user_agent=request.user_agent.string,
            url=request.url
        )
        db.session.add(log)
        db.session.commit()
        
        flash('Senha redefinida com sucesso! Faça login com sua nova senha.', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('auth/reset_password.html', form=form, title='Redefinir Senha')


@auth_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """Página de perfil do usuário"""
    form = ProfileForm(original_email=current_user.email)
    
    if request.method == 'GET':
        form.full_name.data = current_user.full_name
        form.email.data = current_user.email
        form.phone.data = current_user.phone
        form.department.data = current_user.department
        form.position.data = current_user.position
        form.bio.data = current_user.bio
    
    if form.validate_on_submit():
        current_user.full_name = form.full_name.data
        current_user.email = form.email.data
        current_user.phone = form.phone.data
        current_user.department = form.department.data
        current_user.position = form.position.data
        current_user.bio = form.bio.data
        
        db.session.commit()
        
        # Log de auditoria
        log = AuditLog(
            user_id=current_user.id,
            username=current_user.username,
            action='update_profile',
            ip_address=request.remote_addr,
            user_agent=request.user_agent.string,
            url=request.url,
            changes=f"Updated profile information"
        )
        db.session.add(log)
        db.session.commit()
        
        flash('Perfil atualizado com sucesso!', 'success')
        return redirect(url_for('auth.profile'))
    
    return render_template('auth/profile.html', form=form, title='Meu Perfil')


@auth_bp.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    """Página de alteração de senha"""
    form = ChangePasswordForm()
    
    if form.validate_on_submit():
        if not current_user.check_password(form.current_password.data):
            flash('Senha atual incorreta.', 'danger')
            return redirect(url_for('auth.change_password'))
        
        current_user.set_password(form.new_password.data)
        db.session.commit()
        
        # Log de auditoria
        log = AuditLog(
            user_id=current_user.id,
            username=current_user.username,
            action='change_password',
            ip_address=request.remote_addr,
            user_agent=request.user_agent.string,
            url=request.url
        )
        db.session.add(log)
        db.session.commit()
        
        flash('Senha alterada com sucesso!', 'success')
        return redirect(url_for('auth.profile'))
    
    return render_template('auth/change_password.html', form=form, title='Alterar Senha')


@auth_bp.route('/users')
@login_required
@admin_required
def user_list():
    """Lista de usuários (apenas admin)"""
    page = request.args.get('page', 1, type=int)
    per_page = 25
    
    search = request.args.get('search', '')
    role_filter = request.args.get('role', '')
    status_filter = request.args.get('status', '')
    
    query = User.query
    
    if search:
        query = query.filter(
            db.or_(
                User.username.ilike(f'%{search}%'),
                User.email.ilike(f'%{search}%'),
                User.full_name.ilike(f'%{search}%')
            )
        )
    
    if role_filter:
        query = query.filter(User.role == role_filter)
    
    if status_filter == 'active':
        query = query.filter(User.is_active == True)
    elif status_filter == 'inactive':
        query = query.filter(User.is_active == False)
    
    users = query.order_by(User.created_at.desc()).paginate(page=page, per_page=per_page)
    
    return render_template('auth/users.html', 
                         users=users,
                         search=search,
                         role_filter=role_filter,
                         status_filter=status_filter,
                         title='Gerenciar Usuários')


@auth_bp.route('/users/<int:user_id>/toggle-active')
@login_required
@admin_required
def toggle_user_active(user_id):
    """Ativa/desativa usuário"""
    user = User.query.get_or_404(user_id)
    
    if user.id == current_user.id:
        flash('Você não pode desativar sua própria conta.', 'danger')
        return redirect(url_for('auth.user_list'))
    
    user.is_active = not user.is_active
    db.session.commit()
    
    action = 'ativada' if user.is_active else 'desativada'
    flash(f'Conta de {user.username} {action}.', 'success')
    
    return redirect(url_for('auth.user_list'))


@auth_bp.route('/users/<int:user_id>/change-role', methods=['POST'])
@login_required
@admin_required
def change_user_role(user_id):
    """Altera role do usuário"""
    user = User.query.get_or_404(user_id)
    new_role = request.form.get('role')
    
    if user.id == current_user.id and new_role != 'admin':
        flash('Você não pode remover seu próprio acesso de administrador.', 'danger')
        return redirect(url_for('auth.user_list'))
    
    if new_role in ['admin', 'project_manager', 'team_member']:
        user.role = new_role
        db.session.commit()
        
        # Log de auditoria
        log = AuditLog(
            user_id=current_user.id,
            username=current_user.username,
            action='change_user_role',
            table_name='users',
            record_id=user.id,
            old_values=f'{{"role": "{user.role}"}}',
            new_values=f'{{"role": "{new_role}"}}',
            changes=f'Changed role from {user.role} to {new_role}',
            ip_address=request.remote_addr,
            user_agent=request.user_agent.string,
            url=request.url
        )
        db.session.add(log)
        db.session.commit()
        
        flash(f'Role de {user.username} alterada para {new_role}.', 'success')
    
    return redirect(url_for('auth.user_list'))