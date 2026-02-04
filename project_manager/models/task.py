"""
Modelo de tarefas
"""
from datetime import datetime, date
from project_manager.extensions import db

class Task(db.Model):
    """Modelo de tarefa"""
    __tablename__ = 'tasks'
    
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False, index=True)
    
    # Informações básicas
    name = db.Column(db.String(256), nullable=False, index=True)
    description = db.Column(db.Text)
    code = db.Column(db.String(32))  # Código único da tarefa (ex: TASK-001)
    
    # Hierarquia
    parent_id = db.Column(db.Integer, db.ForeignKey('tasks.id'))
    level = db.Column(db.Integer, default=0)  # 0 = tarefa raiz, 1 = subtarefa, etc.
    
    # Status e prioridade
    status = db.Column(db.String(32), default='not_started', nullable=False, index=True)
    priority = db.Column(db.String(32), default='medium', nullable=False)
    
    # Progresso
    progress = db.Column(db.Integer, default=0)  # 0-100
    progress_type = db.Column(db.String(32), default='manual')  # manual, auto
    
    # Datas
    planned_start_date = db.Column(db.Date, index=True)
    planned_end_date = db.Column(db.Date, index=True)
    actual_start_date = db.Column(db.Date)
    actual_end_date = db.Column(db.Date)

    # Baseline (para comparação)
    baseline_start = db.Column(db.Date)
    baseline_end = db.Column(db.Date)
    
    # Esforço
    estimated_hours = db.Column(db.Numeric(10, 2))
    actual_hours = db.Column(db.Numeric(10, 2))
    remaining_hours = db.Column(db.Numeric(10, 2))
    
    # Atribuição
    assigned_to_id = db.Column(db.Integer, db.ForeignKey('users.id'), index=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Categorização
    task_type = db.Column(db.String(64))  # bug, feature, improvement, task
    category = db.Column(db.String(64))  # development, testing, documentation, etc.
    tags = db.Column(db.String(256))  # tags separadas por vírgula
    
    # Dependências
    dependencies = db.Column(db.Text)  # JSON com IDs de tarefas dependentes
    
    # Critérios de aceitação
    acceptance_criteria = db.Column(db.Text)
    definition_of_done = db.Column(db.Text)
    
    # Bloqueios
    is_blocked = db.Column(db.Boolean, default=False)
    blocker_description = db.Column(db.Text)
    blocker_resolved_at = db.Column(db.DateTime)
    
    # Revisão
    needs_review = db.Column(db.Boolean, default=False)
    reviewed_by_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    reviewed_at = db.Column(db.DateTime)
    review_comments = db.Column(db.Text)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    archived_at = db.Column(db.DateTime)
    
    # Relacionamentos - CORREÇÃO: usando back_populates corretamente
    project = db.relationship('Project', backref='tasks')
    assigned_to = db.relationship('User', foreign_keys=[assigned_to_id], backref='assigned_tasks')
    created_by = db.relationship('User', foreign_keys=[created_by_id], backref='created_tasks')
    reviewer = db.relationship('User', foreign_keys=[reviewed_by_id], backref='reviewed_tasks')
    parent = db.relationship('Task', remote_side=[id], backref='subtasks')
    comments = db.relationship('TaskComment', back_populates='task', lazy=True, cascade='all, delete-orphan')
    time_logs = db.relationship('TimeLog', back_populates='task', lazy=True, cascade='all, delete-orphan')
    attachments = db.relationship('TaskAttachment', back_populates='task', lazy=True, cascade='all, delete-orphan')
    status_history = db.relationship('TaskStatusChange', back_populates='task', lazy=True, cascade='all, delete-orphan')
    
    # Índices
    __table_args__ = (
        db.Index('idx_tasks_status', 'status'),
        db.Index('idx_tasks_assigned', 'assigned_to_id', 'status'),
        db.Index('idx_tasks_dates', 'planned_start_date', 'planned_end_date'),
        db.Index('idx_tasks_priority', 'priority', 'status'),
        db.Index('idx_tasks_project_status', 'project_id', 'status'),
    )
    
    def update_progress(self):
        """Atualiza o progresso da tarefa"""
        if self.progress_type == 'auto' and self.subtasks:
            # Calcular progresso baseado nas subtarefas
            total_subtasks = len(self.subtasks)
            if total_subtasks > 0:
                completed_subtasks = sum(1 for t in self.subtasks if t.status == 'completed')
                self.progress = round((completed_subtasks / total_subtasks) * 100)
        elif self.progress == 100:
            self.status = 'completed'
            if not self.actual_end_date:
                self.actual_end_date = date.today()
    
    def get_status_color(self):
        """Retorna a cor do status para exibição"""
        colors = {
            'not_started': 'secondary',
            'in_progress': 'primary',
            'in_review': 'info',
            'completed': 'success',
            'on_hold': 'warning',
            'cancelled': 'danger',
            'blocked': 'dark'
        }
        return colors.get(self.status, 'secondary')
    
    def get_priority_color(self):
        """Retorna a cor da prioridade para exibição"""
        colors = {
            'low': 'success',
            'medium': 'warning',
            'high': 'danger',
            'critical': 'dark'
        }
        return colors.get(self.priority, 'secondary')
    
    def is_overdue(self):
        """Verifica se a tarefa está atrasada"""
        if not self.planned_end_date or self.status == 'completed':
            return False
        return date.today() > self.planned_end_date
    
    def get_days_overdue(self):
        """Retorna dias de atraso"""
        if not self.is_overdue():
            return 0
        return (date.today() - self.planned_end_date).days
    
    def get_remaining_days(self):
        """Retorna dias restantes"""
        if not self.planned_end_date or self.status == 'completed':
            return None
        remaining = (self.planned_end_date - date.today()).days
        return max(0, remaining)
    
    def log_time(self, user, hours, description='', date_logged=None):
        """Registra tempo trabalhado na tarefa"""
        from project_manager.models.task import TimeLog
        
        if not date_logged:
            date_logged = date.today()
        
        time_log = TimeLog(
            task_id=self.id,
            user_id=user.id,
            hours=hours,
            description=description,
            date_logged=date_logged
        )
        
        db.session.add(time_log)
        
        # Atualizar horas reais
        if not self.actual_hours:
            self.actual_hours = 0
        self.actual_hours += hours
        
        # Atualizar horas restantes
        if self.estimated_hours and self.actual_hours:
            self.remaining_hours = max(0, self.estimated_hours - self.actual_hours)
        
        db.session.commit()
        return time_log
    
    def add_comment(self, user, content, is_private=False):
        """Adiciona comentário à tarefa"""
        from project_manager.models.task import TaskComment
        
        comment = TaskComment(
            task_id=self.id,
            user_id=user.id,
            content=content,
            is_private=is_private
        )
        
        db.session.add(comment)
        db.session.commit()
        return comment
    
    def add_attachment(self, user, file_path, file_name, file_size, description=''):
        """Adiciona anexo à tarefa"""
        from project_manager.models.task import TaskAttachment
        
        attachment = TaskAttachment(
            task_id=self.id,
            user_id=user.id,
            file_path=file_path,
            file_name=file_name,
            file_size=file_size,
            description=description
        )
        
        db.session.add(attachment)
        db.session.commit()
        return attachment
    
    def get_dependency_ids(self):
        """Retorna IDs das tarefas dependentes"""
        import json
        if self.dependencies:
            return json.loads(self.dependencies)
        return []
    
    def add_dependency(self, task_id):
        """Adiciona dependência"""
        import json
        deps = self.get_dependency_ids()
        if task_id not in deps:
            deps.append(task_id)
            self.dependencies = json.dumps(deps)
            db.session.commit()
            return True
        return False
    
    def remove_dependency(self, task_id):
        """Remove dependência"""
        import json
        deps = self.get_dependency_ids()
        if task_id in deps:
            deps.remove(task_id)
            self.dependencies = json.dumps(deps)
            db.session.commit()
            return True
        return False
    
    def can_be_started(self):
        """Verifica se a tarefa pode ser iniciada"""
        if self.status != 'not_started':
            return False
        
        # Verificar dependências
        from project_manager.models.task import Task
        deps = self.get_dependency_ids()
        if deps:
            completed_deps = Task.query.filter(
                Task.id.in_(deps),
                Task.status == 'completed'
            ).count()
            return completed_deps == len(deps)
        
        return True
    
    def __repr__(self):
        return f'<Task {self.code or self.id}: {self.name}>'


class TaskComment(db.Model):
    """Comentários em tarefas"""
    __tablename__ = 'task_comments'
    
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Conteúdo
    content = db.Column(db.Text, nullable=False)
    is_private = db.Column(db.Boolean, default=False)
    
    # Metadata
    mentions = db.Column(db.Text)  # JSON com IDs de usuários mencionados
    attachments = db.Column(db.Text)  # JSON com informações de anexos
    
    # Reações
    reactions = db.Column(db.Text)  # JSON com reações
    
    # Controle
    edited = db.Column(db.Boolean, default=False)
    edit_history = db.Column(db.Text)  # JSON com histórico de edições
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    user = db.relationship('User', backref='task_comments')
    task = db.relationship('Task', back_populates='comments')
    
    def __repr__(self):
        return f'<TaskComment {self.id} by {self.user.username}>'


class TimeLog(db.Model):
    """Registro de tempo trabalhado"""
    __tablename__ = 'time_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False, index=True)
    
    # Tempo
    hours = db.Column(db.Numeric(5, 2), nullable=False)  # até 999.99 horas
    date_logged = db.Column(db.Date, nullable=False, index=True)
    
    # Descrição
    description = db.Column(db.Text)
    activity_type = db.Column(db.String(64))  # coding, testing, meeting, etc.
    
    # Controle
    is_billable = db.Column(db.Boolean, default=True)
    is_approved = db.Column(db.Boolean, default=False)
    approved_by_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    approved_at = db.Column(db.DateTime)
    
    # Metadata
    start_time = db.Column(db.DateTime)
    end_time = db.Column(db.DateTime)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    user = db.relationship('User', foreign_keys=[user_id], backref='time_logs')
    approver = db.relationship('User', foreign_keys=[approved_by_id], backref='approved_time_logs')
    project = db.relationship('Project', backref='time_logs')
    task = db.relationship('Task', back_populates='time_logs')
    
    # Índices
    __table_args__ = (
        db.Index('idx_time_logs_user_date', 'user_id', 'date_logged'),
        db.Index('idx_time_logs_project_date', 'project_id', 'date_logged'),
        db.Index('idx_time_logs_task_user', 'task_id', 'user_id'),
    )
    
    def approve(self, approver):
        """Aprova o registro de tempo"""
        self.is_approved = True
        self.approved_by_id = approver.id
        self.approved_at = datetime.utcnow()
        db.session.commit()
    
    def __repr__(self):
        return f'<TimeLog {self.id}: {self.hours}h on {self.date_logged}>'


class TaskAttachment(db.Model):
    """Anexos de tarefas"""
    __tablename__ = 'task_attachments'
    
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Arquivo
    file_path = db.Column(db.String(512), nullable=False)
    file_name = db.Column(db.String(256), nullable=False)
    file_size = db.Column(db.Integer)  # em bytes
    file_type = db.Column(db.String(128))
    
    # Metadata
    description = db.Column(db.Text)
    version = db.Column(db.String(32), default='1.0')
    
    # Controle de acesso
    is_public = db.Column(db.Boolean, default=True)
    
    # Checksum
    checksum = db.Column(db.String(64))
    
    # Timestamps
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Relacionamentos
    user = db.relationship('User', backref='task_attachments')
    task = db.relationship('Task', back_populates='attachments')
    
    def __repr__(self):
        return f'<TaskAttachment {self.file_name}>'


class TaskStatusChange(db.Model):
    """Histórico de mudanças de status de tarefas"""
    __tablename__ = 'task_status_changes'
    
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Mudança
    old_status = db.Column(db.String(32))
    new_status = db.Column(db.String(32), nullable=False)
    
    # Metadata
    reason = db.Column(db.Text)
    
    # Timestamps
    changed_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Relacionamentos
    user = db.relationship('User', backref='task_status_changes')
    task = db.relationship('Task', back_populates='status_history')
    
    # Índices
    __table_args__ = (
        db.Index('idx_task_status_changes_task', 'task_id', 'changed_at'),
    )
    
    def __repr__(self):
        return f'<TaskStatusChange {self.task_id}: {self.old_status} -> {self.new_status}>'


class TaskDependency(db.Model):
    """Dependência entre tarefas"""
    __tablename__ = 'task_dependencies'
    
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'), nullable=False)
    depends_on_id = db.Column(db.Integer, db.ForeignKey('tasks.id'), nullable=False)
    dependency_type = db.Column(db.String(20), default='finish_start')  # finish_start, start_start, finish_finish, start_finish
    lag_days = db.Column(db.Integer, default=0)  # Dias de atraso
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Relacionamentos
    task = db.relationship('Task', foreign_keys=[task_id], backref='task_dependencies')
    depends_on = db.relationship('Task', foreign_keys=[depends_on_id], backref='dependents')
    created_by = db.relationship('User', foreign_keys=[created_by_id])
    
    def __repr__(self):
        return f'<TaskDependency {self.task_id} -> {self.depends_on_id}>'


class WorkLog(db.Model):
    """Registro de trabalho em tarefas"""
    __tablename__ = 'work_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    hours = db.Column(db.Float, nullable=False)  # Horas trabalhadas
    date = db.Column(db.Date, nullable=False)  # Data do trabalho
    description = db.Column(db.Text)
    billable = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    task = db.relationship('Task', backref='work_logs')
    user = db.relationship('User', backref='work_logs')
    
    def __repr__(self):
        return f'<WorkLog {self.id}: {self.hours}h on {self.date}>'