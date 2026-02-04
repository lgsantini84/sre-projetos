"""
Validações personalizadas para a aplicação
"""

import re
from datetime import datetime
from flask import current_app


def validate_email(email):
    """Valida formato de email"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def validate_password(password):
    """Valida força da senha"""
    if len(password) < 8:
        return False, "A senha deve ter pelo menos 8 caracteres"
    
    if not re.search(r'[A-Z]', password):
        return False, "A senha deve conter pelo menos uma letra maiúscula"
    
    if not re.search(r'[a-z]', password):
        return False, "A senha deve conter pelo menos uma letra minúscula"
    
    if not re.search(r'\d', password):
        return False, "A senha deve conter pelo menos um número"
    
    if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
        return False, "A senha deve conter pelo menos um caractere especial"
    
    return True, "Senha válida"


def validate_date(date_str, format='%Y-%m-%d'):
    """Valida formato de data"""
    try:
        datetime.strptime(date_str, format)
        return True
    except ValueError:
        return False


def validate_phone(phone):
    """Valida número de telefone (formato brasileiro)"""
    # Remove caracteres não numéricos
    digits = re.sub(r'\D', '', phone)
    
    # Valida se tem entre 10 e 11 dígitos
    if len(digits) not in [10, 11]:
        return False
    
    # Valida DDD (11 a 99)
    ddd = int(digits[:2])
    if ddd < 11 or ddd > 99:
        return False
    
    return True


def validate_cpf(cpf):
    """Valida CPF"""
    # Remove caracteres não numéricos
    cpf = re.sub(r'\D', '', cpf)
    
    if len(cpf) != 11:
        return False
    
    # Verifica se todos os dígitos são iguais
    if cpf == cpf[0] * 11:
        return False
    
    # Calcula primeiro dígito verificador
    sum_ = 0
    for i in range(9):
        sum_ += int(cpf[i]) * (10 - i)
    remainder = sum_ % 11
    digit1 = 0 if remainder < 2 else 11 - remainder
    
    if digit1 != int(cpf[9]):
        return False
    
    # Calcula segundo dígito verificador
    sum_ = 0
    for i in range(10):
        sum_ += int(cpf[i]) * (11 - i)
    remainder = sum_ % 11
    digit2 = 0 if remainder < 2 else 11 - remainder
    
    if digit2 != int(cpf[10]):
        return False
    
    return True


def validate_project_name(name):
    """Valida nome do projeto"""
    if not name or len(name.strip()) == 0:
        return False, "O nome do projeto não pode estar vazio"
    
    if len(name) > 100:
        return False, "O nome do projeto não pode exceder 100 caracteres"
    
    return True, "Nome válido"


def validate_project_code(code):
    """Valida código do projeto"""
    if not code or len(code.strip()) == 0:
        return False, "O código do projeto não pode estar vazio"
    
    pattern = r'^[A-Z]{2,4}-\d{3,6}$'
    if not re.match(pattern, code):
        return False, "Código inválido. Use formato: AAA-123"
    
    return True, "Código válido"