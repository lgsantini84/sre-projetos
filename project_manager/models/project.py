"""
Modelo de projetos - CORRIGIDO
"""
from datetime import datetime, date
from decimal import Decimal
from project_manager.extensions import db

class Project(db.Model):
    """Modelo de projeto"""
    __tablename__ = 'projects'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Informações básicas
    name = db.Column(db.String(128), nullable=False, index=True)
    code = db.Column(db.String(32), unique=True, nullable=False, index=True)
    description = db.Column(db.Text)
    
    # Status e prioridade
    status = db.Column(db.String(32), default='planning', nullable=False, index=True)
    priority = db.Column(db.String(32), default='medium', nullable=False)
    
    # Datas
    start_date = db.Column(db.Date, nullable=False, index=True)
    target_end_date = db.Column(db.Date, index=True)
    actual_end_date = db.Column(db.Date)
    
    # Orçamento
    budget = db.Column(db.Numeric(12, 2), default=0)
    actual_cost = db.Column(db.Numeric(12, 2), default=0)
    
    # Gerenciamento
    manager_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    department = db.Column(db.String(64))
    client = db.Column(db.String(128))
    client_contact = db.Column(db.String(128))
    
    # Métricas
    progress = db.Column(db.Integer, default=0)
    health_score = db.Column(db.Integer)
    
    # Documentação
    scope_document = db.Column(db.String(256))
    requirements_document = db.Column(db.String(256))
    risk_register = db.Column(db.String(256))

    # Baseline (para comparação com planejamento inicial)
    baseline_data = db.Column(db.Text)  # JSON com dados do baseline

    # Controle de versão
    version = db.Column(db.Integer, default=1)
    is_latest_version = db.Column(db.Boolean, default=True)
    previous_version_id = db.Column(db.Integer)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    archived_at = db.Column(db.DateTime)
    
    # Relacionamentos - CORRIGIDO: usando back_populates consistentemente
    manager = db.relationship('User', foreign_keys=[manager_id], backref='managed_projects')
    team_members = db.relationship('ProjectMember', back_populates='project', lazy=True, cascade='all, delete-orphan')
    # tasks já tem backref='tasks' definido no Task model, não precisa duplicar aqui
    risks = db.relationship('Risk', back_populates='project', lazy=True, cascade='all, delete-orphan')
    documents = db.relationship('ProjectDocument', back_populates='project', lazy=True, cascade='all, delete-orphan')
    milestones = db.relationship('Milestone', back_populates='project', lazy=True, cascade='all, delete-orphan')
    meetings = db.relationship('ProjectMeeting', back_populates='project', lazy=True, cascade='all, delete-orphan')
    
    # Relacionamentos financeiros - CORRIGIDO
    project_contracts = db.relationship('Contract', back_populates='project', lazy=True)
    project_invoices = db.relationship('Invoice', back_populates='project', lazy=True)
    expenses = db.relationship('Expense', back_populates='project', lazy=True)
    
    # Relacionamentos AI - CORRIGIDO
    ai_predictions = db.relationship('AIPrediction', back_populates='project', lazy=True)
    ai_risk_analyses = db.relationship('AIRiskAnalysis', back_populates='project', lazy=True)
    ai_schedule_optimizations = db.relationship('AIScheduleOptimization', back_populates='project', lazy=True)
    ai_resource_recommendations = db.relationship('AIResourceRecommendation', back_populates='project', lazy=True)
    
    # Gantt
    gantt_chart = db.relationship('GanttChart', back_populates='project', uselist=False, lazy=True)
    
    # Índices
    __table_args__ = (
        db.Index('idx_projects_status', 'status'),
        db.Index('idx_projects_manager', 'manager_id'),
        db.Index('idx_projects_dates', 'start_date', 'target_end_date'),
        db.Index('idx_projects_priority', 'priority', 'status'),
    )
    
    def calculate_progress(self):
        """Calcula o progresso do projeto baseado nas tarefas"""
        from project_manager.models.task import Task
        
        total_tasks = Task.query.filter_by(project_id=self.id).count()
        if total_tasks == 0:
            return 0
        
        completed_tasks = Task.query.filter_by(
            project_id=self.id, 
            status='completed'
        ).count()
        
        progress = round((completed_tasks / total_tasks) * 100)
        self.progress = progress
        return progress
    
    def calculate_health_score(self):
        """Calcula o score de saúde do projeto"""
        score = 100
        
        # Reduzir score baseado em riscos
        from project_manager.models.risk import Risk
        
        high_risks = Risk.query.filter_by(
            project_id=self.id,
            probability='high',
            impact='high',
            status='open'
        ).count()
        score -= high_risks * 20
        
        # Reduzir score baseado em atrasos
        if self.target_end_date and date.today() > self.target_end_date:
            days_late = (date.today() - self.target_end_date).days
            score -= min(days_late * 2, 40)
        
        # Reduzir score baseado em custo
        if self.budget > 0 and self.actual_cost > self.budget:
            overrun_percent = ((self.actual_cost - self.budget) / self.budget) * 100
            score -= min(overrun_percent / 2, 30)
        
        # Aumentar score baseado em progresso
        score += min(self.progress / 2, 20)
        
        self.health_score = max(0, min(100, int(score)))
        return self.health_score
    
    def get_status_color(self):
        """Retorna a cor do status para exibição"""
        colors = {
            'planning': 'secondary',
            'active': 'primary',
            'on_hold': 'warning',
            'completed': 'success',
            'cancelled': 'danger',
            'archived': 'dark'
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
    
    def is_delayed(self):
        """Verifica se o projeto está atrasado"""
        if not self.target_end_date:
            return False
        return date.today() > self.target_end_date and self.status != 'completed'
    
    def get_delayed_days(self):
        """Retorna dias de atraso"""
        if not self.is_delayed():
            return 0
        return (date.today() - self.target_end_date).days
    
    def get_budget_utilization(self):
        """Retorna percentual de utilização do orçamento"""
        if self.budget == 0:
            return 0
        return round((self.actual_cost / self.budget) * 100, 2)
    
    def get_remaining_days(self):
        """Retorna dias restantes"""
        if not self.target_end_date:
            return None
        if self.status == 'completed':
            return 0
        remaining = (self.target_end_date - date.today()).days
        return max(0, remaining)
    
    def add_team_member(self, user, role='member'):
        """Adiciona membro à equipe do projeto"""
        member = ProjectMember.query.filter_by(
            project_id=self.id,
            user_id=user.id
        ).first()
        
        if not member:
            member = ProjectMember(
                project_id=self.id,
                user_id=user.id,
                role=role,
                joined_at=datetime.utcnow()
            )
            db.session.add(member)
            db.session.commit()
        
        return member
    
    def remove_team_member(self, user):
        """Remove membro da equipe do projeto"""
        member = ProjectMember.query.filter_by(
            project_id=self.id,
            user_id=user.id
        ).first()
        
        if member:
            db.session.delete(member)
            db.session.commit()
            return True
        
        return False
    
    def get_team_members(self, role=None):
        """Retorna membros da equipe"""
        query = ProjectMember.query.filter_by(project_id=self.id)
        if role:
            query = query.filter_by(role=role)
        
        return [member.user for member in query.all()]
    
    def __repr__(self):
        return f'<Project {self.code}: {self.name}>'


class ProjectMember(db.Model):
    """Membros da equipe do projeto"""
    __tablename__ = 'project_members'
    
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    
    # Papel no projeto
    role = db.Column(db.String(32), default='member')
    responsibilities = db.Column(db.Text)
    
    # Datas
    joined_at = db.Column(db.DateTime, default=datetime.utcnow)
    left_at = db.Column(db.DateTime)
    is_active = db.Column(db.Boolean, default=True)
    
    # Métricas
    allocated_hours = db.Column(db.Integer, default=40)
    hourly_rate = db.Column(db.Numeric(10, 2))
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    user = db.relationship('User', backref='project_memberships')
    project = db.relationship('Project', back_populates='team_members')
    
    # Índices compostos
    __table_args__ = (
        db.UniqueConstraint('project_id', 'user_id', name='uq_project_member'),
        db.Index('idx_project_member_active', 'project_id', 'is_active'),
    )
    
    def __repr__(self):
        return f'<ProjectMember project={self.project_id}, user={self.user_id}>'


class ProjectDocument(db.Model):
    """Documentos do projeto"""
    __tablename__ = 'project_documents'
    
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False, index=True)
    
    # Informações do documento
    title = db.Column(db.String(256), nullable=False)
    description = db.Column(db.Text)
    file_path = db.Column(db.String(512), nullable=False)
    file_name = db.Column(db.String(256), nullable=False)
    file_size = db.Column(db.Integer)
    file_type = db.Column(db.String(128))
    
    # Categorização
    category = db.Column(db.String(64))
    version = db.Column(db.String(32), default='1.0')
    is_latest = db.Column(db.Boolean, default=True)
    
    # Controle de acesso
    is_public = db.Column(db.Boolean, default=False)
    can_edit = db.Column(db.Boolean, default=False)
    
    # Metadata
    uploaded_by_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    checksum = db.Column(db.String(64))
    
    # Timestamps
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    uploaded_by = db.relationship('User', backref='uploaded_documents')
    project = db.relationship('Project', back_populates='documents')
    
    def __repr__(self):
        return f'<ProjectDocument {self.title}>'


class Milestone(db.Model):
    """Marcos do projeto"""
    __tablename__ = 'milestones'
    
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False, index=True)
    
    # Informações
    name = db.Column(db.String(128), nullable=False)
    description = db.Column(db.Text)
    sequence = db.Column(db.Integer)
    
    # Datas
    target_date = db.Column(db.Date, nullable=False, index=True)
    actual_date = db.Column(db.Date)
    
    # Status
    status = db.Column(db.String(32), default='pending')
    is_critical = db.Column(db.Boolean, default=False)
    
    # Critérios de aceitação
    acceptance_criteria = db.Column(db.Text)
    verification_method = db.Column(db.String(128))
    
    # Responsável
    responsible_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    responsible = db.relationship('User', backref='milestones')
    project = db.relationship('Project', back_populates='milestones')
    
    def is_achieved(self):
        return self.status == 'achieved'
    
    def is_delayed(self):
        if self.status == 'achieved':
            return False
        return date.today() > self.target_date
    
    def __repr__(self):
        return f'<Milestone {self.name}>'


class ProjectMeeting(db.Model):
    """Reuniões do projeto"""
    __tablename__ = 'project_meetings'
    
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False, index=True)
    
    # Informações
    title = db.Column(db.String(256), nullable=False)
    description = db.Column(db.Text)
    meeting_type = db.Column(db.String(64))
    
    # Datas
    scheduled_date = db.Column(db.DateTime, nullable=False, index=True)
    duration = db.Column(db.Integer)
    actual_start = db.Column(db.DateTime)
    actual_end = db.Column(db.DateTime)
    
    # Localização
    location = db.Column(db.String(256))
    meeting_url = db.Column(db.String(512))
    
    # Status
    status = db.Column(db.String(32), default='scheduled')
    
    # Organizador
    organizer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    organizer = db.relationship('User', backref='organized_meetings')
    attendees = db.relationship('MeetingAttendance', back_populates='meeting', lazy=True, cascade='all, delete-orphan')
    agenda_items = db.relationship('MeetingAgendaItem', back_populates='meeting', lazy=True, cascade='all, delete-orphan')
    action_items = db.relationship('MeetingActionItem', back_populates='meeting', lazy=True, cascade='all, delete-orphan')
    project = db.relationship('Project', back_populates='meetings')
    
    def __repr__(self):
        return f'<ProjectMeeting {self.title}>'


class MeetingAttendance(db.Model):
    """Participação em reuniões"""
    __tablename__ = 'meeting_attendance'
    
    id = db.Column(db.Integer, primary_key=True)
    meeting_id = db.Column(db.Integer, db.ForeignKey('project_meetings.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    
    # Status de participação
    status = db.Column(db.String(32), default='invited')
    attendance_status = db.Column(db.String(32))
    
    # Feedback
    feedback = db.Column(db.Text)
    rating = db.Column(db.Integer)
    
    # Timestamps
    responded_at = db.Column(db.DateTime)
    joined_at = db.Column(db.DateTime)
    left_at = db.Column(db.DateTime)
    
    # Relacionamentos
    user = db.relationship('User', backref='meeting_attendances')
    meeting = db.relationship('ProjectMeeting', back_populates='attendees')
    
    __table_args__ = (
        db.UniqueConstraint('meeting_id', 'user_id', name='uq_meeting_attendance'),
    )
    
    def __repr__(self):
        return f'<MeetingAttendance meeting={self.meeting_id}, user={self.user_id}>'


class MeetingAgendaItem(db.Model):
    """Itens da pauta da reunião"""
    __tablename__ = 'meeting_agenda_items'
    
    id = db.Column(db.Integer, primary_key=True)
    meeting_id = db.Column(db.Integer, db.ForeignKey('project_meetings.id'), nullable=False, index=True)
    
    # Informações
    title = db.Column(db.String(256), nullable=False)
    description = db.Column(db.Text)
    sequence = db.Column(db.Integer)
    
    # Responsável
    presenter_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Tempo
    allocated_time = db.Column(db.Integer)
    actual_time = db.Column(db.Integer)
    
    # Status
    status = db.Column(db.String(32), default='pending')
    
    # Discussão
    discussion_points = db.Column(db.Text)
    decisions = db.Column(db.Text)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    presenter = db.relationship('User', backref='agenda_items')
    meeting = db.relationship('ProjectMeeting', back_populates='agenda_items')
    
    def __repr__(self):
        return f'<MeetingAgendaItem {self.title}>'


class MeetingActionItem(db.Model):
    """Itens de ação da reunião"""
    __tablename__ = 'meeting_action_items'
    
    id = db.Column(db.Integer, primary_key=True)
    meeting_id = db.Column(db.Integer, db.ForeignKey('project_meetings.id'), nullable=False, index=True)
    
    # Informações
    description = db.Column(db.Text, nullable=False)
    priority = db.Column(db.String(32), default='medium')
    
    # Responsável
    assigned_to_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Datas
    due_date = db.Column(db.Date, index=True)
    completed_at = db.Column(db.DateTime)
    
    # Status
    status = db.Column(db.String(32), default='pending')
    
    # Acompanhamento
    progress_notes = db.Column(db.Text)
    blocker_description = db.Column(db.Text)
    
    # Relacionamentos
    assigned_to = db.relationship('User', backref='action_items')
    meeting = db.relationship('ProjectMeeting', back_populates='action_items')
    
    def __repr__(self):
        return f'<MeetingActionItem {self.id}: {self.description[:50]}...>'


class ProjectResource(db.Model):
    """Recursos alocados em projetos"""
    __tablename__ = 'project_resources'
    
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False, index=True)
    
    # Tipo de recurso
    resource_type = db.Column(db.String(32), nullable=False)
    resource_id = db.Column(db.Integer)
    resource_name = db.Column(db.String(128), nullable=False)
    resource_code = db.Column(db.String(32))
    
    # Alocação
    allocation_percentage = db.Column(db.Integer, default=100)
    allocation_start_date = db.Column(db.Date)
    allocation_end_date = db.Column(db.Date)
    allocated_hours = db.Column(db.Numeric(10, 2))
    actual_hours = db.Column(db.Numeric(10, 2))
    
    # Custo
    hourly_rate = db.Column(db.Numeric(10, 2))
    estimated_cost = db.Column(db.Numeric(12, 2))
    actual_cost = db.Column(db.Numeric(12, 2))
    
    # Status
    status = db.Column(db.String(32), default='planned')
    is_billable = db.Column(db.Boolean, default=True)
    
    # Responsável
    manager_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Metadata
    notes = db.Column(db.Text)
    skills_required = db.Column(db.String(256))
    qualifications = db.Column(db.Text)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    project = db.relationship('Project', backref='allocated_resources')
    manager = db.relationship('User', backref='managed_resources')
    
    def __repr__(self):
        return f'<ProjectResource {self.resource_name} ({self.resource_type})>'