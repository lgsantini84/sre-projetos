"""
Modelos principais do sistema
"""
from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from project_manager.extensions import db

class User(UserMixin, db.Model):
    """Modelo de usuário"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    full_name = db.Column(db.String(128), nullable=False)
    avatar = db.Column(db.String(256))
    
    # Roles
    role = db.Column(db.String(32), default='team_member', nullable=False)
    
    # Informações profissionais
    department = db.Column(db.String(64))
    position = db.Column(db.String(64))
    phone = db.Column(db.String(20))
    bio = db.Column(db.Text)
    
    # Status
    is_active = db.Column(db.Boolean, default=True)
    is_verified = db.Column(db.Boolean, default=False)
    last_login = db.Column(db.DateTime)
    last_seen = db.Column(db.DateTime)
    
    # Controles
    login_attempts = db.Column(db.Integer, default=0)
    password_changed_at = db.Column(db.DateTime)
    email_confirmed_at = db.Column(db.DateTime)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    preferences = db.relationship('UserPreference', backref='user', uselist=False, lazy=True)
    notifications = db.relationship('Notification', backref='user', lazy=True, cascade='all, delete-orphan')
    
    def set_password(self, password):
        """Define a senha do usuário"""
        self.password_hash = generate_password_hash(password)
        self.password_changed_at = datetime.utcnow()
    
    def check_password(self, password):
        """Verifica a senha do usuário"""
        return check_password_hash(self.password_hash, password)
    
    def update_last_seen(self):
        """Atualiza o último acesso"""
        self.last_seen = datetime.utcnow()
        db.session.commit()
    
    @property
    def is_admin(self):
        """Verifica se é administrador"""
        return self.role == 'admin'
    
    @property
    def is_project_manager(self):
        """Verifica se é gerente de projetos"""
        return self.role in ['admin', 'project_manager']
    
    @property
    def is_staff(self):
        """Verifica se é staff (admin ou gerente)"""
        return self.role in ['admin', 'project_manager']
    
    def can_access_project(self, project):
        """Verifica se pode acessar o projeto (alias para can_view_project)"""
        return self.can_view_project(project)

    def can_view_project(self, project):
        """Verifica se pode visualizar o projeto"""
        if self.is_admin:
            return True
        if project.manager_id == self.id:
            return True
        # Verificar se tem tarefas no projeto
        from project_manager.models.task import Task
        return Task.query.filter_by(project_id=project.id, assigned_to_id=self.id).first() is not None
    
    def can_edit_project(self, project):
        """Verifica se pode editar o projeto"""
        return self.is_admin or project.manager_id == self.id
    
    def can_delete_project(self, project):
        """Verifica se pode deletar o projeto"""
        return self.is_admin
    
    def get_dashboard_stats(self):
        """Obtém estatísticas para o dashboard do usuário"""
        from project_manager.models.project import Project
        from project_manager.models.task import Task
        
        stats = {}
        
        if self.is_admin:
            stats['total_projects'] = Project.query.count()
            stats['active_projects'] = Project.query.filter_by(status='active').count()
            stats['total_tasks'] = Task.query.count()
            stats['completed_tasks'] = Task.query.filter_by(status='completed').count()
        elif self.is_project_manager:
            projects = Project.query.filter_by(manager_id=self.id)
            stats['total_projects'] = projects.count()
            stats['active_projects'] = projects.filter_by(status='active').count()
            
            project_ids = [p.id for p in projects.all()]
            tasks = Task.query.filter(Task.project_id.in_(project_ids))
            stats['total_tasks'] = tasks.count()
            stats['completed_tasks'] = tasks.filter_by(status='completed').count()
        else:
            tasks = Task.query.filter_by(assigned_to_id=self.id)
            stats['total_tasks'] = tasks.count()
            stats['completed_tasks'] = tasks.filter_by(status='completed').count()
            
            stats['total_projects'] = Project.query.join(Task, Task.project_id == Project.id)\
                .filter(Task.assigned_to_id == self.id).distinct().count()
            stats['active_projects'] = Project.query.join(Task, Task.project_id == Project.id)\
                .filter(Task.assigned_to_id == self.id, Project.status == 'active').distinct().count()
        
        return stats
    
    def __repr__(self):
        return f'<User {self.username}>'


class UserPreference(db.Model):
    """Preferências do usuário"""
    __tablename__ = 'user_preferences'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False)
    
    # UI/UX
    theme = db.Column(db.String(32), default='light')
    language = db.Column(db.String(32), default='pt_BR')
    timezone = db.Column(db.String(64), default='America/Sao_Paulo')
    
    # Notificações
    email_notifications = db.Column(db.Boolean, default=True)
    push_notifications = db.Column(db.Boolean, default=True)
    notify_task_assigned = db.Column(db.Boolean, default=True)
    notify_task_completed = db.Column(db.Boolean, default=True)
    notify_risk_added = db.Column(db.Boolean, default=True)
    
    # Dashboard
    dashboard_layout = db.Column(db.Text)  # JSON com layout
    default_view = db.Column(db.String(32), default='dashboard')
    
    # Calendar
    calendar_view = db.Column(db.String(32), default='month')
    
    # CORREÇÃO: Mudar de Time para String para evitar problemas com SQLite
    work_hours_start = db.Column(db.String(8), default='09:00')  # Formato HH:MM
    work_hours_end = db.Column(db.String(8), default='18:00')    # Formato HH:MM
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<UserPreference user_id={self.user_id}>'
    
    # Métodos auxiliares para converter strings em objetos time
    def get_work_hours_start(self):
        """Retorna work_hours_start como objeto time"""
        from datetime import time
        try:
            hour, minute = map(int, self.work_hours_start.split(':'))
            return time(hour, minute)
        except:
            return time(9, 0)  # Default
    
    def get_work_hours_end(self):
        """Retorna work_hours_end como objeto time"""
        from datetime import time
        try:
            hour, minute = map(int, self.work_hours_end.split(':'))
            return time(hour, minute)
        except:
            return time(18, 0)  # Default
    
    def set_work_hours_start(self, time_obj):
        """Define work_hours_start a partir de objeto time"""
        self.work_hours_start = time_obj.strftime('%H:%M')
    
    def set_work_hours_end(self, time_obj):
        """Define work_hours_end a partir de objeto time"""
        self.work_hours_end = time_obj.strftime('%H:%M')


class Notification(db.Model):
    """Notificações do sistema"""
    __tablename__ = 'notifications'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    
    # Conteúdo
    title = db.Column(db.String(256), nullable=False)
    message = db.Column(db.Text, nullable=False)
    type = db.Column(db.String(32), default='info')  # info, success, warning, danger
    icon = db.Column(db.String(64))
    
    # Ação
    action_url = db.Column(db.String(512))
    action_text = db.Column(db.String(128))
    
    # Status
    is_read = db.Column(db.Boolean, default=False)
    is_archived = db.Column(db.Boolean, default=False)
    
    # Metadata
    source_type = db.Column(db.String(64))  # task, project, risk, etc.
    source_id = db.Column(db.Integer)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    read_at = db.Column(db.DateTime)
    
    # Índices
    __table_args__ = (
        db.Index('idx_notifications_user_unread', 'user_id', 'is_read'),
        db.Index('idx_notifications_created', 'created_at'),
    )
    
    def mark_as_read(self):
        """Marca notificação como lida"""
        if not self.is_read:
            self.is_read = True
            self.read_at = datetime.utcnow()
    
    def __repr__(self):
        return f'<Notification {self.id}: {self.title}>'


class AuditLog(db.Model):
    """Log de auditoria do sistema"""
    __tablename__ = 'audit_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Usuário
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    username = db.Column(db.String(64))
    ip_address = db.Column(db.String(45))  # IPv6 pode ter até 45 caracteres
    
    # Ação
    action = db.Column(db.String(64), nullable=False)  # create, update, delete, login, logout
    table_name = db.Column(db.String(64))
    record_id = db.Column(db.Integer)
    
    # Dados
    old_values = db.Column(db.Text)  # JSON
    new_values = db.Column(db.Text)  # JSON
    changes = db.Column(db.Text)  # JSON com diferenças
    
    # Contexto
    url = db.Column(db.String(512))
    user_agent = db.Column(db.Text)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Relacionamentos
    user = db.relationship('User', backref='audit_logs', foreign_keys=[user_id])
    
    # Índices
    __table_args__ = (
        db.Index('idx_audit_logs_user', 'user_id'),
        db.Index('idx_audit_logs_action', 'action'),
        db.Index('idx_audit_logs_created', 'created_at'),
        db.Index('idx_audit_logs_table', 'table_name', 'record_id'),
    )
    
    def __repr__(self):
        return f'<AuditLog {self.id}: {self.action} by {self.username}>'


class SystemSetting(db.Model):
    """Configurações do sistema"""
    __tablename__ = 'system_settings'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Chave e valor
    key = db.Column(db.String(128), unique=True, nullable=False, index=True)
    value = db.Column(db.Text)
    
    # Metadata
    data_type = db.Column(db.String(32), default='string')  # string, integer, float, boolean, json
    category = db.Column(db.String(64), default='general')
    description = db.Column(db.Text)
    
    # Controle
    is_public = db.Column(db.Boolean, default=False)
    is_encrypted = db.Column(db.Boolean, default=False)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def get_value(self):
        """Retorna o valor convertido para o tipo correto"""
        import json
        from datetime import datetime
        
        if self.value is None:
            return None
        
        if self.data_type == 'integer':
            return int(self.value)
        elif self.data_type == 'float':
            return float(self.value)
        elif self.data_type == 'boolean':
            return self.value.lower() == 'true'
        elif self.data_type == 'json':
            return json.loads(self.value)
        elif self.data_type == 'datetime':
            return datetime.fromisoformat(self.value)
        else:
            return self.value
    
    def set_value(self, value):
        """Define o valor convertendo para string"""
        import json
        
        if value is None:
            self.value = None
            return
        
        if self.data_type == 'json':
            self.value = json.dumps(value)
        elif self.data_type == 'boolean':
            self.value = str(bool(value)).lower()
        elif self.data_type == 'datetime':
            self.value = value.isoformat()
        else:
            self.value = str(value)
    
    @classmethod
    def get_setting(cls, key, default=None):
        """Obtém uma configuração do sistema"""
        setting = cls.query.filter_by(key=key).first()
        if setting:
            return setting.get_value()
        return default
    
    @classmethod
    def set_setting(cls, key, value, data_type='string', category='general', description=''):
        """Define uma configuração do sistema"""
        setting = cls.query.filter_by(key=key).first()
        
        if not setting:
            setting = cls(
                key=key,
                data_type=data_type,
                category=category,
                description=description
            )
            db.session.add(setting)
        
        setting.set_value(value)
        db.session.commit()
        return setting
    
    def __repr__(self):
        return f'<SystemSetting {self.key}>'