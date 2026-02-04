"""
Formulários para projetos
"""
from flask_wtf import FlaskForm
from wtforms import (
    StringField, TextAreaField, DateField, SelectField,
    DecimalField, IntegerField, BooleanField, SubmitField
)
from wtforms.validators import DataRequired, Length, Optional, NumberRange, ValidationError
from datetime import date
from project_manager.models.core import User
from project_manager.models.project import Project

class ProjectForm(FlaskForm):
    """Formulário para criar/editar projeto"""
    name = StringField('Nome do Projeto', validators=[
        DataRequired(message='Nome do projeto é obrigatório'),
        Length(min=3, max=128, message='Nome deve ter entre 3 e 128 caracteres')
    ])
    
    code = StringField('Código do Projeto', validators=[
        DataRequired(message='Código do projeto é obrigatório'),
        Length(min=2, max=32, message='Código deve ter entre 2 e 32 caracteres')
    ])
    
    description = TextAreaField('Descrição', validators=[
        Optional(),
        Length(max=2000, message='Descrição muito longa')
    ])
    
    start_date = DateField('Data de Início', validators=[
        DataRequired(message='Data de início é obrigatória')
    ], format='%Y-%m-%d')
    
    target_end_date = DateField('Data Prevista de Término', validators=[
        Optional()
    ], format='%Y-%m-%d')
    
    budget = DecimalField('Orçamento', validators=[
        Optional(),
        NumberRange(min=0, message='Orçamento não pode ser negativo')
    ])
    
    manager_id = SelectField('Gerente do Projeto', coerce=int, validators=[
        DataRequired(message='Gerente do projeto é obrigatório')
    ])
    
    department = StringField('Departamento', validators=[
        Optional(),
        Length(max=64, message='Departamento muito longo')
    ])
    
    client = StringField('Cliente', validators=[
        Optional(),
        Length(max=128, message='Nome do cliente muito longo')
    ])
    
    client_contact = StringField('Contato do Cliente', validators=[
        Optional(),
        Length(max=128, message='Contato do cliente muito longo')
    ])
    
    priority = SelectField('Prioridade', choices=[
        ('low', 'Baixa'),
        ('medium', 'Média'),
        ('high', 'Alta'),
        ('critical', 'Crítica')
    ], default='medium')
    
    submit = SubmitField('Salvar Projeto')
    
    def __init__(self, *args, **kwargs):
        super(ProjectForm, self).__init__(*args, **kwargs)
        # Preencher opções de gerentes
        self.manager_id.choices = [
            (user.id, f"{user.full_name} ({user.username})")
            for user in User.query.filter(
                User.role.in_(['admin', 'project_manager']),
                User.is_active == True
            ).order_by(User.full_name).all()
        ]
    
    def validate_code(self, field):
        """Valida se o código do projeto é único"""
        project = Project.query.filter_by(code=field.data).first()
        if project and (not hasattr(self, 'project') or project.id != self.project.id):
            raise ValidationError('Código do projeto já existe. Escolha outro.')
    
    def validate_start_date(self, field):
        """Valida data de início"""
        if field.data and field.data < date.today():
            # Permitir datas passadas para projetos já iniciados
            pass
    
    def validate_target_end_date(self, field):
        """Valida data de término"""
        if field.data and self.start_date.data and field.data < self.start_date.data:
            raise ValidationError('Data de término não pode ser anterior à data de início.')


class ProjectTeamForm(FlaskForm):
    """Formulário para gerenciar equipe do projeto"""
    user_id = SelectField('Membro da Equipe', coerce=int, validators=[
        DataRequired(message='Selecione um membro da equipe')
    ])
    
    role = SelectField('Papel', choices=[
        ('member', 'Membro'),
        ('lead', 'Líder'),
        ('stakeholder', 'Stakeholder')
    ], default='member')
    
    responsibilities = TextAreaField('Responsabilidades', validators=[
        Optional(),
        Length(max=1000, message='Descrição muito longa')
    ])
    
    allocated_hours = IntegerField('Horas Alocadas/Semana', validators=[
        Optional(),
        NumberRange(min=0, max=168, message='Horas devem estar entre 0 e 168')
    ], default=40)
    
    submit = SubmitField('Adicionar à Equipe')
    
    def __init__(self, project_id, *args, **kwargs):
        super(ProjectTeamForm, self).__init__(*args, **kwargs)
        self.project_id = project_id
        
        # Obter usuários que não estão na equipe do projeto
        from project_manager.models.project import ProjectMember
        current_members = ProjectMember.query.filter_by(
            project_id=project_id,
            is_active=True
        ).all()
        current_member_ids = [m.user_id for m in current_members]
        
        self.user_id.choices = [
            (user.id, f"{user.full_name} ({user.username} - {user.position or 'Sem cargo'})")
            for user in User.query.filter(
                User.is_active == True,
                User.id.notin_(current_member_ids)
            ).order_by(User.full_name).all()
        ]


class MilestoneForm(FlaskForm):
    """Formulário para criar/editar marco"""
    name = StringField('Nome do Marco', validators=[
        DataRequired(message='Nome do marco é obrigatório'),
        Length(min=3, max=128, message='Nome deve ter entre 3 e 128 caracteres')
    ])
    
    description = TextAreaField('Descrição', validators=[
        Optional(),
        Length(max=1000, message='Descrição muito longa')
    ])
    
    target_date = DateField('Data Alvo', validators=[
        DataRequired(message='Data alvo é obrigatória')
    ], format='%Y-%m-%d')
    
    is_critical = BooleanField('Marco Crítico')
    
    acceptance_criteria = TextAreaField('Critérios de Aceitação', validators=[
        Optional(),
        Length(max=2000, message='Texto muito longo')
    ])
    
    verification_method = StringField('Método de Verificação', validators=[
        Optional(),
        Length(max=128, message='Texto muito longo')
    ])
    
    responsible_id = SelectField('Responsável', coerce=int, validators=[
        Optional()
    ])
    
    submit = SubmitField('Salvar Marco')
    
    def __init__(self, project_id, *args, **kwargs):
        super(MilestoneForm, self).__init__(*args, **kwargs)
        self.project_id = project_id
        
        # Obter membros da equipe do projeto
        from project_manager.models.project import ProjectMember
        members = ProjectMember.query.filter_by(
            project_id=project_id,
            is_active=True
        ).all()
        
        self.responsible_id.choices = [(0, 'Nenhum')] + [
            (member.user.id, f"{member.user.full_name} ({member.role})")
            for member in members
        ]
    
    def validate_target_date(self, field):
        """Valida data do marco"""
        if field.data and field.data < date.today():
            # Permitir marcos passados
            pass


class ProjectDocumentForm(FlaskForm):
    """Formulário para upload de documentos"""
    title = StringField('Título do Documento', validators=[
        DataRequired(message='Título é obrigatório'),
        Length(min=3, max=256, message='Título deve ter entre 3 e 256 caracteres')
    ])
    
    description = TextAreaField('Descrição', validators=[
        Optional(),
        Length(max=1000, message='Descrição muito longa')
    ])
    
    category = SelectField('Categoria', choices=[
        ('scope', 'Escopo'),
        ('requirements', 'Requisitos'),
        ('design', 'Design'),
        ('test', 'Testes'),
        ('plan', 'Plano'),
        ('other', 'Outro')
    ], default='other')
    
    version = StringField('Versão', validators=[
        Optional(),
        Length(max=32, message='Versão muito longa')
    ], default='1.0')
    
    is_public = BooleanField('Público', default=True)
    can_edit = BooleanField('Permitir Edição', default=False)
    
    submit = SubmitField('Upload Documento')


class ProjectMeetingForm(FlaskForm):
    """Formulário para criar/editar reunião"""
    title = StringField('Título da Reunião', validators=[
        DataRequired(message='Título é obrigatório'),
        Length(min=3, max=256, message='Título deve ter entre 3 e 256 caracteres')
    ])
    
    description = TextAreaField('Descrição/Agenda', validators=[
        Optional(),
        Length(max=2000, message='Descrição muito longa')
    ])
    
    meeting_type = SelectField('Tipo de Reunião', choices=[
        ('kickoff', 'Kick-off'),
        ('status', 'Status'),
        ('review', 'Revisão'),
        ('planning', 'Planejamento'),
        ('retrospective', 'Retrospectiva'),
        ('other', 'Outro')
    ], default='status')
    
    scheduled_date = DateField('Data Agendada', validators=[
        DataRequired(message='Data é obrigatória')
    ], format='%Y-%m-%d')
    
    scheduled_time = StringField('Horário', validators=[
        DataRequired(message='Horário é obrigatório')
    ], default='09:00')
    
    duration = IntegerField('Duração (minutos)', validators=[
        Optional(),
        NumberRange(min=15, max=480, message='Duração deve ser entre 15 e 480 minutos')
    ], default=60)
    
    location = StringField('Localização', validators=[
        Optional(),
        Length(max=256, message='Localização muito longa')
    ])
    
    meeting_url = StringField('URL da Reunião (Online)', validators=[
        Optional(),
        Length(max=512, message='URL muito longa')
    ])
    
    submit = SubmitField('Agendar Reunião')
    
    def validate_scheduled_date(self, field):
        """Valida data da reunião"""
        if field.data and field.data < date.today():
            raise ValidationError('Reunião não pode ser agendada para datas passadas.')