"""
Formulários de autenticação
"""
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField
from wtforms.validators import (
    DataRequired, Email, Length, EqualTo, ValidationError, Regexp
)
from project_manager.models.core import User


class LoginForm(FlaskForm):
    """Formulário de login"""
    username = StringField('Usuário', validators=[
        DataRequired(message='Usuário é obrigatório')
    ])
    password = PasswordField('Senha', validators=[
        DataRequired(message='Senha é obrigatória')
    ])
    remember_me = BooleanField('Lembrar-me')
    submit = SubmitField('Entrar')


class RegistrationForm(FlaskForm):
    """Formulário de registro"""
    username = StringField('Usuário', validators=[
        DataRequired(message='Usuário é obrigatório'),
        Length(min=3, max=64, message='Usuário deve ter entre 3 e 64 caracteres'),
        Regexp('^[A-Za-z0-9_-]+$', message='Usuário deve conter apenas letras, números, - e _')
    ])
    
    email = StringField('Email', validators=[
        DataRequired(message='Email é obrigatório'),
        Email(message='Email inválido'),
        Length(max=120, message='Email muito longo')
    ])
    
    full_name = StringField('Nome Completo', validators=[
        DataRequired(message='Nome completo é obrigatório'),
        Length(min=3, max=120, message='Nome deve ter entre 3 e 120 caracteres')
    ])
    
    password = PasswordField('Senha', validators=[
        DataRequired(message='Senha é obrigatória'),
        Length(min=8, message='Senha deve ter no mínimo 8 caracteres')
    ])
    
    password_confirm = PasswordField('Confirmar Senha', validators=[
        DataRequired(message='Confirmação de senha é obrigatória'),
        EqualTo('password', message='As senhas devem ser iguais')
    ])
    
    submit = SubmitField('Registrar')
    
    def validate_username(self, username):
        """Valida se o username já existe"""
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError('Este usuário já está em uso. Escolha outro.')
    
    def validate_email(self, email):
        """Valida se o email já existe"""
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('Este email já está cadastrado.')
    
    def validate_password(self, password):
        """Valida força da senha"""
        pwd = password.data
        
        if not any(c.isupper() for c in pwd):
            raise ValidationError('Senha deve conter pelo menos uma letra maiúscula')
        
        if not any(c.islower() for c in pwd):
            raise ValidationError('Senha deve conter pelo menos uma letra minúscula')
        
        if not any(c.isdigit() for c in pwd):
            raise ValidationError('Senha deve conter pelo menos um número')
        
        special_chars = '!@#$%^&*(),.?":{}|<>_-+='
        if not any(c in special_chars for c in pwd):
            raise ValidationError('Senha deve conter pelo menos um caractere especial')


class ForgotPasswordForm(FlaskForm):
    """Formulário de recuperação de senha"""
    email = StringField('Email', validators=[
        DataRequired(message='Email é obrigatório'),
        Email(message='Email inválido')
    ])
    submit = SubmitField('Enviar Link de Recuperação')
    
    def validate_email(self, email):
        """Valida se o email existe no sistema"""
        user = User.query.filter_by(email=email.data).first()
        if not user:
            raise ValidationError('Email não encontrado no sistema.')


class ResetPasswordForm(FlaskForm):
    """Formulário de redefinição de senha"""
    password = PasswordField('Nova Senha', validators=[
        DataRequired(message='Senha é obrigatória'),
        Length(min=8, message='Senha deve ter no mínimo 8 caracteres')
    ])
    
    password_confirm = PasswordField('Confirmar Nova Senha', validators=[
        DataRequired(message='Confirmação de senha é obrigatória'),
        EqualTo('password', message='As senhas devem ser iguais')
    ])
    
    submit = SubmitField('Redefinir Senha')
    
    def validate_password(self, password):
        """Valida força da senha"""
        pwd = password.data
        
        if not any(c.isupper() for c in pwd):
            raise ValidationError('Senha deve conter pelo menos uma letra maiúscula')
        
        if not any(c.islower() for c in pwd):
            raise ValidationError('Senha deve conter pelo menos uma letra minúscula')
        
        if not any(c.isdigit() for c in pwd):
            raise ValidationError('Senha deve conter pelo menos um número')
        
        special_chars = '!@#$%^&*(),.?":{}|<>_-+='
        if not any(c in special_chars for c in pwd):
            raise ValidationError('Senha deve conter pelo menos um caractere especial')


class ChangePasswordForm(FlaskForm):
    """Formulário de alteração de senha"""
    current_password = PasswordField('Senha Atual', validators=[
        DataRequired(message='Senha atual é obrigatória')
    ])
    
    new_password = PasswordField('Nova Senha', validators=[
        DataRequired(message='Nova senha é obrigatória'),
        Length(min=8, message='Senha deve ter no mínimo 8 caracteres')
    ])
    
    confirm_password = PasswordField('Confirmar Nova Senha', validators=[
        DataRequired(message='Confirmação de senha é obrigatória'),
        EqualTo('new_password', message='As senhas devem ser iguais')
    ])
    
    submit = SubmitField('Alterar Senha')
    
    def validate_new_password(self, new_password):
        """Valida força da nova senha"""
        pwd = new_password.data
        
        if not any(c.isupper() for c in pwd):
            raise ValidationError('Senha deve conter pelo menos uma letra maiúscula')
        
        if not any(c.islower() for c in pwd):
            raise ValidationError('Senha deve conter pelo menos uma letra minúscula')
        
        if not any(c.isdigit() for c in pwd):
            raise ValidationError('Senha deve conter pelo menos um número')
        
        special_chars = '!@#$%^&*(),.?":{}|<>_-+='
        if not any(c in special_chars for c in pwd):
            raise ValidationError('Senha deve conter pelo menos um caractere especial')


class UpdateProfileForm(FlaskForm):
    """Formulário de atualização de perfil"""
    full_name = StringField('Nome Completo', validators=[
        DataRequired(message='Nome completo é obrigatório'),
        Length(min=3, max=120, message='Nome deve ter entre 3 e 120 caracteres')
    ])
    
    email = StringField('Email', validators=[
        DataRequired(message='Email é obrigatório'),
        Email(message='Email inválido'),
        Length(max=120, message='Email muito longo')
    ])
    
    phone = StringField('Telefone', validators=[
        Length(max=20, message='Telefone muito longo')
    ])
    
    position = StringField('Cargo', validators=[
        Length(max=100, message='Cargo muito longo')
    ])
    
    department = StringField('Departamento', validators=[
        Length(max=100, message='Departamento muito longo')
    ])
    
    bio = StringField('Biografia', validators=[
        Length(max=500, message='Biografia muito longa')
    ])
    
    submit = SubmitField('Salvar Alterações')
    
    def __init__(self, original_email, *args, **kwargs):
        super(UpdateProfileForm, self).__init__(*args, **kwargs)
        self.original_email = original_email
    
    def validate_email(self, email):
        """Valida se o email já existe (exceto o próprio usuário)"""
        if email.data != self.original_email:
            user = User.query.filter_by(email=email.data).first()
            if user:
                raise ValidationError('Este email já está cadastrado.')
            
class ProfileForm(FlaskForm):
    """Formulário de perfil do usuário"""
    
    full_name = StringField('Nome Completo', validators=[
        DataRequired(message='Nome completo é obrigatório'),
        Length(min=3, max=120, message='Nome deve ter entre 3 e 120 caracteres')
    ])
    
    email = StringField('Email', validators=[
        DataRequired(message='Email é obrigatório'),
        Email(message='Email inválido'),
        Length(max=120, message='Email muito longo')
    ])
    
    phone = StringField('Telefone', validators=[
        Length(max=20, message='Telefone muito longo')
    ])
    
    department = StringField('Departamento', validators=[
        Length(max=100, message='Departamento muito longo')
    ])
    
    position = StringField('Cargo', validators=[
        Length(max=100, message='Cargo muito longo')
    ])
    
    bio = StringField('Biografia', validators=[
        Length(max=500, message='Biografia muito longa')
    ])
    
    submit = SubmitField('Salvar Alterações')
    
    def __init__(self, original_email, *args, **kwargs):
        super(ProfileForm, self).__init__(*args, **kwargs)
        self.original_email = original_email
    
    def validate_email(self, email):
        """Valida se o email já existe (exceto o próprio usuário)"""
        if email.data != self.original_email:
            from project_manager.models.core import User
            user = User.query.filter_by(email=email.data).first()
            if user:
                raise ValidationError('Este email já está cadastrado.')