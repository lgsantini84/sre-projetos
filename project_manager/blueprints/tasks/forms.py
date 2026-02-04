"""
Formulários para tarefas
"""
from flask_wtf import FlaskForm
from wtforms import (
    StringField, TextAreaField, DateField, SelectField,
    IntegerField, DecimalField, BooleanField, SubmitField
)
from wtforms.validators import DataRequired, Length, Optional, NumberRange, ValidationError
from datetime import date
from project_manager.models.core import User
from project_manager.models.project import Project
from project_manager.models.task import Task

class TaskForm(FlaskForm):
    """Formulário para criar/editar tarefa"""
    name = StringField('Nome da Tarefa', validators=[
        DataRequired(message='Nome da tarefa é obrigatório'),
        Length(min=3, max=256, message='Nome deve ter entre 3 e 256 caracteres')
    ])
    
    description = TextAreaField('Descrição', validators=[
        Optional(),
        Length(max=2000, message='Descrição muito longa')
    ])
    
    project_id = SelectField('Projeto', coerce=int, validators=[
        DataRequired(message='Projeto é obrigatório')
    ])
    
    parent_id = SelectField('Tarefa Pai', coerce=int, validators=[
        Optional()
    ])
    
    assigned_to_id = SelectField('Atribuída a', coerce=int, validators=[
        Optional()
    ])
    
    planned_start_date = DateField('Data Início Planejada', validators=[
        Optional()
    ], format='%Y-%m-%d')
    
    planned_end_date = DateField('Data Término Planejada', validators=[
        Optional()
    ], format='%Y-%m-%d')
    
    estimated_hours = DecimalField('Horas Estimadas', validators=[
        Optional(),
        NumberRange(min=0, message='Horas não podem ser negativas')
    ])
    
    task_type = SelectField('Tipo de Tarefa', choices=[
        ('task', 'Tarefa'),
        ('bug', 'Bug'),
        ('feature', 'Funcionalidade'),
        ('improvement', 'Melhoria'),
        ('research', 'Pesquisa')
    ], default='task')
    
    priority = SelectField('Prioridade', choices=[
        ('low', 'Baixa'),
        ('medium', 'Média'),
        ('high', 'Alta'),
        ('critical', 'Crítica')
    ], default='medium')
    
    category = SelectField('Categoria', choices=[
        ('development', 'Desenvolvimento'),
        ('testing', 'Testes'),
        ('design', 'Design'),
        ('documentation', 'Documentação'),
        ('meeting', 'Reunião'),
        ('other', 'Outro')
    ], default='development')
    
    acceptance_criteria = TextAreaField('Critérios de Aceitação', validators=[
        Optional(),
        Length(max=1000, message='Texto muito longo')
    ])
    
    definition_of_done = TextAreaField('Definição de Pronto', validators=[
        Optional(),
        Length(max=1000, message='Texto muito longo')
    ])
    
    submit = SubmitField('Salvar Tarefa')
    
    def __init__(self, current_user, *args, **kwargs):
        super(TaskForm, self).__init__(*args, **kwargs)
        self.current_user = current_user
        
        # Projetos disponíveis
        if current_user.is_admin:
            projects = Project.query.filter_by(status='active').order_by(Project.name).all()
        elif current_user.is_project_manager:
            projects = Project.query.filter_by(
                manager_id=current_user.id,
                status='active'
            ).order_by(Project.name).all()
        else:
            # Projetos onde o usuário é membro da equipe
            from project_manager.models.project import ProjectMember
            member_projects = ProjectMember.query.filter_by(
                user_id=current_user.id,
                is_active=True
            ).all()
            project_ids = [mp.project_id for mp in member_projects]
            projects = Project.query.filter(
                Project.id.in_(project_ids),
                Project.status == 'active'
            ).order_by(Project.name).all()
        
        self.project_id.choices = [(0, 'Selecione um projeto')] + [
            (p.id, f"{p.name} ({p.code})") for p in projects
        ]
        
        # Tarefas pai disponíveis (após selecionar projeto)
        self.parent_id.choices = [(0, 'Nenhuma (tarefa raiz)')]
        
        # Usuários para atribuição
        self.assigned_to_id.choices = [(0, 'Não atribuída')] + [
            (u.id, f"{u.full_name} ({u.username})")
            for u in User.query.filter_by(is_active=True).order_by(User.full_name).all()
        ]
    
    def validate_planned_end_date(self, field):
        """Valida data de término"""
        if (field.data and self.planned_start_date.data and 
            field.data < self.planned_start_date.data):
            raise ValidationError('Data de término não pode ser anterior à data de início.')
    
    def validate_project_id(self, field):
        """Valida projeto"""
        if field.data == 0:
            raise ValidationError('Selecione um projeto.')


class TaskCommentForm(FlaskForm):
    """Formulário para comentários em tarefas"""
    content = TextAreaField('Comentário', validators=[
        DataRequired(message='Comentário é obrigatório'),
        Length(min=1, max=2000, message='Comentário muito longo')
    ])
    
    is_private = BooleanField('Comentário Privado', default=False)
    
    submit = SubmitField('Adicionar Comentário')


class TimeLogForm(FlaskForm):
    """Formulário para registro de tempo"""
    hours = DecimalField('Horas Trabalhadas', validators=[
        DataRequired(message='Horas são obrigatórias'),
        NumberRange(min=0.25, max=24, message='Horas devem estar entre 0.25 e 24')
    ])
    
    date_logged = DateField('Data', validators=[
        DataRequired(message='Data é obrigatória')
    ], format='%Y-%m-%d', default=date.today)
    
    description = TextAreaField('Descrição do Trabalho', validators=[
        Optional(),
        Length(max=500, message='Descrição muito longa')
    ])
    
    activity_type = SelectField('Tipo de Atividade', choices=[
        ('coding', 'Programação'),
        ('testing', 'Testes'),
        ('design', 'Design'),
        ('meeting', 'Reunião'),
        ('research', 'Pesquisa'),
        ('documentation', 'Documentação'),
        ('debugging', 'Depuração'),
        ('review', 'Revisão'),
        ('other', 'Outro')
    ], default='coding')
    
    is_billable = BooleanField('Faturável', default=True)
    
    submit = SubmitField('Registrar Tempo')


class TaskFilterForm(FlaskForm):
    """Formulário para filtrar tarefas"""
    status = SelectField('Status', choices=[
        ('all', 'Todos'),
        ('not_started', 'Não Iniciada'),
        ('in_progress', 'Em Progresso'),
        ('in_review', 'Em Revisão'),
        ('completed', 'Concluída'),
        ('on_hold', 'Em Espera'),
        ('cancelled', 'Cancelada')
    ], default='all')
    
    priority = SelectField('Prioridade', choices=[
        ('all', 'Todas'),
        ('low', 'Baixa'),
        ('medium', 'Média'),
        ('high', 'Alta'),
        ('critical', 'Crítica')
    ], default='all')
    
    project_id = SelectField('Projeto', coerce=int, default=0)
    
    assigned_to_id = SelectField('Atribuída a', coerce=int, default=0)
    
    category = SelectField('Categoria', choices=[
        ('all', 'Todas'),
        ('development', 'Desenvolvimento'),
        ('testing', 'Testes'),
        ('design', 'Design'),
        ('documentation', 'Documentação'),
        ('meeting', 'Reunião'),
        ('other', 'Outro')
    ], default='all')
    
    submit = SubmitField('Filtrar')
    
    def __init__(self, current_user, *args, **kwargs):
        super(TaskFilterForm, self).__init__(*args, **kwargs)
        
        # Projetos disponíveis
        if current_user.is_admin:
            projects = Project.query.order_by(Project.name).all()
        elif current_user.is_project_manager:
            projects = Project.query.filter_by(manager_id=current_user.id).order_by(Project.name).all()
        else:
            # Projetos onde o usuário tem tarefas ou é membro
            from project_manager.models.project import ProjectMember
            member_projects = ProjectMember.query.filter_by(
                user_id=current_user.id,
                is_active=True
            ).all()
            project_ids = [mp.project_id for mp in member_projects]
            
            # Adicionar projetos onde tem tarefas
            task_projects = Task.query.filter_by(assigned_to_id=current_user.id)\
                .with_entities(Task.project_id).distinct().all()
            project_ids.extend([tp[0] for tp in task_projects])
            
            projects = Project.query.filter(Project.id.in_(set(project_ids)))\
                .order_by(Project.name).all()
        
        self.project_id.choices = [(0, 'Todos os Projetos')] + [
            (p.id, f"{p.name} ({p.code})") for p in projects
        ]
        
        # Usuários para filtro
        if current_user.is_admin or current_user.is_project_manager:
            users = User.query.filter_by(is_active=True).order_by(User.full_name).all()
            self.assigned_to_id.choices = [(0, 'Todos')] + [
                (u.id, u.full_name) for u in users
            ]
        else:
            self.assigned_to_id.choices = [(0, 'Todos'), (current_user.id, 'Minhas Tarefas')]


class TaskStatusForm(FlaskForm):
    """Formulário para alterar status da tarefa"""
    status = SelectField('Novo Status', choices=[
        ('not_started', 'Não Iniciada'),
        ('in_progress', 'Em Progresso'),
        ('in_review', 'Em Revisão'),
        ('completed', 'Concluída'),
        ('on_hold', 'Em Espera'),
        ('cancelled', 'Cancelada')
    ], validators=[DataRequired()])
    
    progress = IntegerField('Progresso (%)', validators=[
        Optional(),
        NumberRange(min=0, max=100, message='Progresso deve estar entre 0 e 100')
    ])
    
    reason = TextAreaField('Motivo da Mudança', validators=[
        Optional(),
        Length(max=500, message='Texto muito longo')
    ])
    
    submit = SubmitField('Atualizar Status')