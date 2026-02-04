"""Formulários para administração"""
from flask_wtf import FlaskForm
from wtforms import (
    StringField, TextAreaField, SelectField, BooleanField,
    DateField, IntegerField, FloatField, SubmitField,
    PasswordField, TextAreaField, HiddenField
)
from wtforms.validators import DataRequired, Length, Optional, NumberRange, Email, ValidationError
from datetime import date

class UserForm(FlaskForm):
    """Formulário para criar/editar usuário"""
    username = StringField('Username', validators=[
        DataRequired(message='Username é obrigatório'),
        Length(min=3, max=50, message='Username deve ter entre 3 e 50 caracteres')
    ])
    
    email = StringField('Email', validators=[
        DataRequired(message='Email é obrigatório'),
        Email(message='Email inválido'),
        Length(max=120)
    ])
    
    full_name = StringField('Nome Completo', validators=[
        DataRequired(message='Nome completo é obrigatório'),
        Length(max=100)
    ])
    
    password = PasswordField('Senha', validators=[
        Optional(),
        Length(min=6, message='Senha deve ter no mínimo 6 caracteres')
    ])
    
    role = SelectField('Função', choices=[
        ('admin', 'Administrador'),
        ('project_manager', 'Gerente de Projetos'),
        ('team_member', 'Membro da Equipe')
    ], validators=[DataRequired()])
    
    department = StringField('Departamento', validators=[
        Optional(),
        Length(max=50)
    ])
    
    position = StringField('Cargo', validators=[
        Optional(),
        Length(max=50)
    ])
    
    phone = StringField('Telefone', validators=[
        Optional(),
        Length(max=20)
    ])
    
    bio = TextAreaField('Biografia', validators=[
        Optional(),
        Length(max=500)
    ])
    
    is_active = BooleanField('Usuário Ativo', default=True)
    
    is_verified = BooleanField('Email Verificado', default=True)
    
    submit = SubmitField('Salvar Usuário')

class UserEditForm(FlaskForm):
    """Formulário para editar usuário (similar ao UserForm mas com campo de senha opcional)"""
    username = StringField('Username', validators=[
        DataRequired(message='Username é obrigatório'),
        Length(min=3, max=50, message='Username deve ter entre 3 e 50 caracteres')
    ])
    
    email = StringField('Email', validators=[
        DataRequired(message='Email é obrigatório'),
        Email(message='Email inválido'),
        Length(max=120)
    ])
    
    full_name = StringField('Nome Completo', validators=[
        DataRequired(message='Nome completo é obrigatório'),
        Length(max=100)
    ])
    
    password = PasswordField('Senha (deixe em branco para manter a atual)', validators=[
        Optional(),
        Length(min=6, message='Senha deve ter no mínimo 6 caracteres')
    ])
    
    role = SelectField('Função', choices=[
        ('admin', 'Administrador'),
        ('project_manager', 'Gerente de Projetos'),
        ('team_member', 'Membro da Equipe')
    ], validators=[DataRequired()])
    
    department = StringField('Departamento', validators=[
        Optional(),
        Length(max=50)
    ])
    
    position = StringField('Cargo', validators=[
        Optional(),
        Length(max=50)
    ])
    
    phone = StringField('Telefone', validators=[
        Optional(),
        Length(max=20)
    ])
    
    bio = TextAreaField('Biografia', validators=[
        Optional(),
        Length(max=500)
    ])
    
    is_active = BooleanField('Usuário Ativo', default=True)
    
    is_verified = BooleanField('Email Verificado', default=True)
    
    submit = SubmitField('Atualizar Usuário')

class SystemSettingForm(FlaskForm):
    """Formulário para configurações do sistema"""
    key = StringField('Chave', validators=[
        DataRequired(message='Chave é obrigatória'),
        Length(max=128)
    ])
    
    value = StringField('Valor', validators=[
        DataRequired(message='Valor é obrigatório')
    ])
    
    data_type = SelectField('Tipo de Dado', choices=[
        ('string', 'Texto'),
        ('integer', 'Número Inteiro'),
        ('float', 'Número Decimal'),
        ('boolean', 'Verdadeiro/Falso'),
        ('json', 'JSON'),
        ('datetime', 'Data/Hora')
    ], default='string')
    
    category = SelectField('Categoria', choices=[
        ('general', 'Geral'),
        ('email', 'Email'),
        ('security', 'Segurança'),
        ('ui', 'Interface'),
        ('backup', 'Backup'),
        ('api', 'API')
    ], default='general')
    
    description = TextAreaField('Descrição', validators=[
        Optional(),
        Length(max=500)
    ])
    
    is_public = BooleanField('Configuração Pública', default=False)
    
    is_encrypted = BooleanField('Criptografar Valor', default=False)
    
    submit = SubmitField('Salvar Configuração')

class SystemNotificationForm(FlaskForm):
    """Formulário para enviar notificação para todos os usuários"""
    title = StringField('Título da Notificação', validators=[
        DataRequired(message='Título é obrigatório'),
        Length(max=256)
    ])
    
    message = TextAreaField('Mensagem', validators=[
        DataRequired(message='Mensagem é obrigatória'),
        Length(max=2000)
    ])
    
    notification_type = SelectField('Tipo', choices=[
        ('info', 'Informativo'),
        ('success', 'Sucesso'),
        ('warning', 'Aviso'),
        ('danger', 'Erro')
    ], default='info')
    
    icon = StringField('Ícone (Font Awesome)', validators=[
        Optional(),
        Length(max=64)
    ], default='fas fa-bell')
    
    action_url = StringField('URL de Ação', validators=[
        Optional(),
        Length(max=512)
    ])
    
    action_text = StringField('Texto do Botão', validators=[
        Optional(),
        Length(max=128)
    ])
    
    submit = SubmitField('Enviar Notificação')

class BackupForm(FlaskForm):
    """Formulário para backup do sistema"""
    backup_name = StringField('Nome do Backup', validators=[
        Optional(),
        Length(max=50)
    ], default='Backup Manual')
    
    include_database = BooleanField('Incluir Banco de Dados', default=True)
    
    include_uploads = BooleanField('Incluir Uploads', default=True)
    
    include_logs = BooleanField('Incluir Logs', default=False)
    
    compress = BooleanField('Comprimir Backup', default=True)
    
    submit = SubmitField('Criar Backup')

class ProjectFilterForm(FlaskForm):
    """Formulário para filtrar projetos"""
    status = SelectField('Status', choices=[
        ('', 'Todos os Status'),
        ('planning', 'Planejamento'),
        ('active', 'Ativo'),
        ('on_hold', 'Em Espera'),
        ('completed', 'Concluído'),
        ('cancelled', 'Cancelado')
    ], default='')
    
    priority = SelectField('Prioridade', choices=[
        ('', 'Todas as Prioridades'),
        ('low', 'Baixa'),
        ('medium', 'Média'),
        ('high', 'Alta'),
        ('critical', 'Crítica')
    ], default='')
    
    manager_id = SelectField('Gerente', coerce=int, choices=[], default=0)
    
    search = StringField('Buscar', validators=[
        Optional(),
        Length(max=100)
    ])
    
    sort_by = SelectField('Ordenar por', choices=[
        ('created_at', 'Data de Criação'),
        ('name', 'Nome'),
        ('start_date', 'Data de Início'),
        ('target_end_date', 'Data de Término'),
        ('priority', 'Prioridade'),
        ('progress', 'Progresso')
    ], default='created_at')
    
    sort_order = SelectField('Ordem', choices=[
        ('desc', 'Decrescente'),
        ('asc', 'Crescente')
    ], default='desc')
    
    submit = SubmitField('Aplicar Filtros')

class UserFilterForm(FlaskForm):
    """Formulário para filtrar usuários"""
    role = SelectField('Função', choices=[
        ('', 'Todas as Funções'),
        ('admin', 'Administrador'),
        ('project_manager', 'Gerente de Projetos'),
        ('team_member', 'Membro da Equipe')
    ], default='')
    
    status = SelectField('Status', choices=[
        ('', 'Todos os Status'),
        ('active', 'Ativo'),
        ('inactive', 'Inativo')
    ], default='')
    
    search = StringField('Buscar', validators=[
        Optional(),
        Length(max=100)
    ])
    
    sort_by = SelectField('Ordenar por', choices=[
        ('created_at', 'Data de Registro'),
        ('username', 'Username'),
        ('full_name', 'Nome Completo'),
        ('last_login', 'Último Login')
    ], default='created_at')
    
    sort_order = SelectField('Ordem', choices=[
        ('desc', 'Decrescente'),
        ('asc', 'Crescente')
    ], default='desc')
    
    submit = SubmitField('Aplicar Filtros')

class AuditFilterForm(FlaskForm):
    """Formulário para filtrar logs de auditoria"""
    action = SelectField('Ação', choices=[
        ('', 'Todas as Ações'),
        ('create', 'Criar'),
        ('update', 'Atualizar'),
        ('delete', 'Excluir'),
        ('login', 'Login'),
        ('logout', 'Logout')
    ], default='')
    
    table_name = SelectField('Tabela', choices=[
        ('', 'Todas as Tabelas'),
        ('users', 'Usuários'),
        ('projects', 'Projetos'),
        ('tasks', 'Tarefas'),
        ('risks', 'Riscos'),
        ('audit_logs', 'Logs de Auditoria')
    ], default='')
    
    user_id = SelectField('Usuário', coerce=int, choices=[], default=0)
    
    date_from = DateField('Data Inicial', format='%Y-%m-%d', validators=[Optional()])
    
    date_to = DateField('Data Final', format='%Y-%m-%d', validators=[Optional()])
    
    submit = SubmitField('Aplicar Filtros')