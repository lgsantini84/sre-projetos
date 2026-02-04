"""
Modelos para relatórios
"""
from datetime import datetime, date
from project_manager.extensions import db

class ReportTemplate(db.Model):
    """Template de relatório"""
    __tablename__ = 'report_templates'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Identificação
    name = db.Column(db.String(128), unique=True, nullable=False)
    description = db.Column(db.Text)
    code = db.Column(db.String(32), unique=True, nullable=False)  # ex: PROJ_STATUS, TASK_PROGRESS
    
    # Configuração
    report_type = db.Column(db.String(64), nullable=False)  # project, task, risk, financial, resource
    output_format = db.Column(db.String(32), default='pdf')  # pdf, excel, html, csv
    frequency = db.Column(db.String(32))  # daily, weekly, monthly, quarterly, yearly, on_demand
    
    # Template
    template_path = db.Column(db.String(512))  # caminho para o template
    template_content = db.Column(db.Text)  # conteúdo do template (Jinja2)
    
    # Parâmetros
    parameters_schema = db.Column(db.Text)  # JSON schema para parâmetros
    default_parameters = db.Column(db.Text)  # JSON com parâmetros padrão
    
    # Configurações de execução
    is_scheduled = db.Column(db.Boolean, default=False)
    schedule_cron = db.Column(db.String(64))  # expressão cron
    last_scheduled_run = db.Column(db.DateTime)
    next_scheduled_run = db.Column(db.DateTime)
    
    # Destinatários
    recipient_emails = db.Column(db.Text)  # emails separados por vírgula
    cc_emails = db.Column(db.Text)
    bcc_emails = db.Column(db.Text)
    
    # Metadata
    is_active = db.Column(db.Boolean, default=True)
    requires_approval = db.Column(db.Boolean, default=False)
    approval_role = db.Column(db.String(64))  # role necessário para aprovação
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    generated_reports = db.relationship('GeneratedReport', backref='template', lazy=True)
    
    def get_parameters(self):
        """Retorna parâmetros como dicionário"""
        import json
        if self.default_parameters:
            return json.loads(self.default_parameters)
        return {}
    
    def set_parameters(self, params):
        """Define parâmetros"""
        import json
        self.default_parameters = json.dumps(params)
    
    def calculate_next_run(self):
        """Calcula próxima execução agendada"""
        if not self.is_scheduled or not self.schedule_cron:
            return None
        
        from croniter import croniter
        from datetime import datetime
        
        base_time = self.last_scheduled_run or datetime.utcnow()
        cron = croniter(self.schedule_cron, base_time)
        self.next_scheduled_run = cron.get_next(datetime)
        return self.next_scheduled_run
    
    def __repr__(self):
        return f'<ReportTemplate {self.code}: {self.name}>'


class GeneratedReport(db.Model):
    """Relatório gerado"""
    __tablename__ = 'generated_reports'
    
    id = db.Column(db.Integer, primary_key=True)
    template_id = db.Column(db.Integer, db.ForeignKey('report_templates.id'), nullable=False, index=True)
    
    # Identificação
    name = db.Column(db.String(256), nullable=False)
    description = db.Column(db.Text)
    
    # Configuração
    report_type = db.Column(db.String(64), nullable=False)
    output_format = db.Column(db.String(32), nullable=False)
    parameters = db.Column(db.Text)  # JSON com parâmetros usados
    
    # Arquivo
    file_path = db.Column(db.String(512))
    file_name = db.Column(db.String(256))
    file_size = db.Column(db.Integer)  # em bytes
    download_url = db.Column(db.String(512))
    
    # Status
    status = db.Column(db.String(32), default='generating')  # generating, completed, failed, archived
    generation_progress = db.Column(db.Integer, default=0)  # 0-100
    
    # Execução
    generated_by_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    generation_started_at = db.Column(db.DateTime)
    generation_completed_at = db.Column(db.DateTime)
    generation_duration = db.Column(db.Integer)  # em segundos
    
    # Aprovação
    requires_approval = db.Column(db.Boolean, default=False)
    is_approved = db.Column(db.Boolean, default=False)
    approved_by_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    approved_at = db.Column(db.DateTime)
    approval_notes = db.Column(db.Text)
    
    # Distribuição
    sent_via_email = db.Column(db.Boolean, default=False)
    email_sent_at = db.Column(db.DateTime)
    email_recipients = db.Column(db.Text)  # JSON com destinatários
    
    # Metadata
    is_scheduled = db.Column(db.Boolean, default=False)
    schedule_id = db.Column(db.Integer)  # ID do agendamento, se aplicável
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    archived_at = db.Column(db.DateTime)
    
    # Relacionamentos
    generator = db.relationship('User', foreign_keys=[generated_by_id], backref='generated_reports')
    approver = db.relationship('User', foreign_keys=[approved_by_id], backref='approved_reports')
    
    # Índices
    __table_args__ = (
        db.Index('idx_reports_status', 'status'),
        db.Index('idx_reports_created', 'created_at'),
        db.Index('idx_reports_type', 'report_type', 'created_at'),
    )
    
    def get_parameters(self):
        """Retorna parâmetros como dicionário"""
        import json
        if self.parameters:
            return json.loads(self.parameters)
        return {}
    
    def mark_as_completed(self, file_path, file_name, file_size):
        """Marca relatório como completado"""
        self.status = 'completed'
        self.file_path = file_path
        self.file_name = file_name
        self.file_size = file_size
        self.generation_completed_at = datetime.utcnow()
        
        if self.generation_started_at:
            duration = (self.generation_completed_at - self.generation_started_at).total_seconds()
            self.generation_duration = int(duration)
        
        self.generation_progress = 100
    
    def mark_as_failed(self, error_message=None):
        """Marca relatório como falhou"""
        self.status = 'failed'
        self.generation_completed_at = datetime.utcnow()
        
        if error_message:
            self.description = f"{self.description or ''}\nErro: {error_message}"
    
    def approve(self, approver, notes=''):
        """Aprova relatório"""
        self.is_approved = True
        self.approved_by_id = approver.id
        self.approved_at = datetime.utcnow()
        self.approval_notes = notes
    
    def send_email(self, recipients=None, subject=None):
        """Marca relatório como enviado por email"""
        import json
        
        self.sent_via_email = True
        self.email_sent_at = datetime.utcnow()
        
        if recipients:
            self.email_recipients = json.dumps(recipients)
        
        # Aqui você implementaria o envio real de email
        # Por enquanto, apenas marca como enviado
    
    def get_file_extension(self):
        """Retorna extensão do arquivo baseada no formato"""
        extensions = {
            'pdf': '.pdf',
            'excel': '.xlsx',
            'csv': '.csv',
            'html': '.html',
            'json': '.json'
        }
        return extensions.get(self.output_format, '.pdf')
    
    def __repr__(self):
        return f'<GeneratedReport {self.id}: {self.name}>'


class ReportSchedule(db.Model):
    """Agendamento de relatórios"""
    __tablename__ = 'report_schedules'
    
    id = db.Column(db.Integer, primary_key=True)
    template_id = db.Column(db.Integer, db.ForeignKey('report_templates.id'), nullable=False, index=True)
    
    # Agendamento
    name = db.Column(db.String(128), nullable=False)
    description = db.Column(db.Text)
    
    # Frequência
    schedule_type = db.Column(db.String(32), default='cron')  # cron, interval, date
    schedule_expression = db.Column(db.String(128))  # cron expression ou intervalo
    start_date = db.Column(db.DateTime, nullable=False)
    end_date = db.Column(db.DateTime)
    timezone = db.Column(db.String(64), default='UTC')
    
    # Parâmetros
    parameters = db.Column(db.Text)  # JSON com parâmetros específicos do agendamento
    recipients = db.Column(db.Text)  # JSON com destinatários específicos
    
    # Status
    is_active = db.Column(db.Boolean, default=True)
    last_run_at = db.Column(db.DateTime)
    next_run_at = db.Column(db.DateTime)
    
    # Controle de execução
    max_retries = db.Column(db.Integer, default=3)
    retry_delay = db.Column(db.Integer, default=300)  # segundos
    timeout = db.Column(db.Integer, default=3600)  # segundos
    
    # Metadata
    created_by_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    template = db.relationship('ReportTemplate', backref='schedules')
    creator = db.relationship('User', backref='report_schedules')
    executions = db.relationship('ReportExecution', backref='schedule', lazy=True)
    
    def calculate_next_run(self):
        """Calcula próxima execução"""
        if not self.is_active:
            return None
        
        if self.schedule_type == 'cron' and self.schedule_expression:
            from croniter import croniter
            from datetime import datetime
            
            base_time = self.last_run_at or datetime.utcnow()
            cron = croniter(self.schedule_expression, base_time)
            self.next_run_at = cron.get_next(datetime)
            return self.next_run_at
        
        elif self.schedule_type == 'interval' and self.schedule_expression:
            # schedule_expression deve ser em segundos
            try:
                interval = int(self.schedule_expression)
                base_time = self.last_run_at or datetime.utcnow()
                self.next_run_at = base_time + datetime.timedelta(seconds=interval)
                return self.next_run_at
            except:
                pass
        
        return None
    
    def should_run_now(self):
        """Verifica se deve executar agora"""
        if not self.is_active or not self.next_run_at:
            return False
        
        return datetime.utcnow() >= self.next_run_at
    
    def get_parameters(self):
        """Retorna parâmetros como dicionário"""
        import json
        params = {}
        
        # Parâmetros do template
        if self.template and self.template.default_parameters:
            params.update(json.loads(self.template.default_parameters))
        
        # Parâmetros específicos do agendamento
        if self.parameters:
            params.update(json.loads(self.parameters))
        
        return params
    
    def __repr__(self):
        return f'<ReportSchedule {self.name} for Template {self.template_id}>'


class ReportExecution(db.Model):
    """Execução de relatório agendado"""
    __tablename__ = 'report_executions'
    
    id = db.Column(db.Integer, primary_key=True)
    schedule_id = db.Column(db.Integer, db.ForeignKey('report_schedules.id'), nullable=False, index=True)
    generated_report_id = db.Column(db.Integer, db.ForeignKey('generated_reports.id'), index=True)
    
    # Status da execução
    status = db.Column(db.String(32), default='pending')  # pending, running, completed, failed, cancelled
    attempt_number = db.Column(db.Integer, default=1)
    
    # Resultado
    result = db.Column(db.Text)  # JSON com resultado da execução
    error_message = db.Column(db.Text)
    stack_trace = db.Column(db.Text)
    
    # Performance
    started_at = db.Column(db.DateTime)
    completed_at = db.Column(db.DateTime)
    duration = db.Column(db.Integer)  # em segundos
    
    # Controle
    retry_count = db.Column(db.Integer, default=0)
    max_retries = db.Column(db.Integer, default=3)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    generated_report = db.relationship('GeneratedReport', backref='executions')
    
    def start(self):
        """Inicia a execução"""
        self.status = 'running'
        self.started_at = datetime.utcnow()
    
    def complete(self, generated_report=None, result=None):
        """Completa a execução com sucesso"""
        self.status = 'completed'
        self.completed_at = datetime.utcnow()
        
        if self.started_at:
            self.duration = int((self.completed_at - self.started_at).total_seconds())
        
        if generated_report:
            self.generated_report_id = generated_report.id
        
        if result:
            self.result = result
    
    def fail(self, error_message, stack_trace=None):
        """Marca execução como falha"""
        self.status = 'failed'
        self.completed_at = datetime.utcnow()
        self.error_message = error_message
        self.stack_trace = stack_trace
        
        if self.started_at:
            self.duration = int((self.completed_at - self.started_at).total_seconds())
    
    def can_retry(self):
        """Verifica se pode tentar novamente"""
        return self.retry_count < self.max_retries and self.status == 'failed'
    
    def retry(self):
        """Prepara para nova tentativa"""
        if self.can_retry():
            self.retry_count += 1
            self.attempt_number += 1
            self.status = 'pending'
            self.started_at = None
            self.completed_at = None
            self.duration = None
            self.error_message = None
            self.stack_trace = None
            return True
        return False
    
    def __repr__(self):
        return f'<ReportExecution {self.id} for Schedule {self.schedule_id}>'