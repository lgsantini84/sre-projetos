"""
Filtros customizados para templates Jinja2
"""
from datetime import datetime
import json
from decimal import Decimal


def format_date(value, format='%d/%m/%Y'):
    """Formata uma data"""
    if value is None:
        return ''
    
    if isinstance(value, str):
        try:
            value = datetime.strptime(value, '%Y-%m-%d')
        except ValueError:
            try:
                value = datetime.strptime(value, '%Y-%m-%d %H:%M:%S')
            except ValueError:
                return value
    
    if isinstance(value, datetime):
        return value.strftime(format)
    
    return value


def format_datetime(value, format='%d/%m/%Y %H:%M'):
    """Formata uma data e hora"""
    if value is None:
        return ''
    
    if isinstance(value, str):
        try:
            value = datetime.strptime(value, '%Y-%m-%d %H:%M:%S')
        except ValueError:
            try:
                value = datetime.strptime(value, '%Y-%m-%d')
            except ValueError:
                return value
    
    if isinstance(value, datetime):
        return value.strftime(format)
    
    return value


def format_currency(value):
    """Formata um valor monetário"""
    if value is None:
        return 'R$ 0,00'
    
    try:
        # Converte para float se for Decimal
        if isinstance(value, Decimal):
            value = float(value)
        
        return f'R$ {value:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
    except (ValueError, TypeError):
        return f'R$ {value}'


def truncate(value, length=100, suffix='...'):
    """Trunca um texto"""
    if not value:
        return ''
    
    value = str(value)
    if len(value) <= length:
        return value
    
    return value[:length] + suffix


def pluralize(count, singular, plural=None):
    """Retorna singular ou plural baseado no count"""
    if plural is None:
        plural = singular + 's'
    
    return singular if count == 1 else plural


def get_status_badge(status):
    """Retorna classe CSS para badge de status"""
    status_classes = {
        'planning': 'bg-secondary',
        'active': 'bg-primary',
        'on_hold': 'bg-warning',
        'completed': 'bg-success',
        'cancelled': 'bg-danger',
        'not_started': 'bg-secondary',
        'in_progress': 'bg-info',
        'open': 'bg-danger',
        'closed': 'bg-success',
        'mitigated': 'bg-warning',
        'low': 'bg-success',
        'medium': 'bg-warning',
        'high': 'bg-danger',
        'critical': 'bg-dark',
    }
    return status_classes.get(status, 'bg-secondary')


def get_priority_badge(priority):
    """Retorna classe CSS para badge de prioridade"""
    priority_classes = {
        'low': 'bg-success',
        'medium': 'bg-warning',
        'high': 'bg-danger',
        'critical': 'bg-dark',
    }
    return priority_classes.get(priority, 'bg-secondary')


def json_loads(value):
    """Carrega um JSON string"""
    if not value:
        return {}
    try:
        return json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return {}


def time_ago(value):
    """Retorna tempo relativo (ex: "há 2 dias")"""
    if not value:
        return ''
    
    if isinstance(value, str):
        try:
            value = datetime.strptime(value, '%Y-%m-%d %H:%M:%S')
        except ValueError:
            return value
    
    now = datetime.now()
    diff = now - value
    
    # Calcular diferença em segundos
    seconds = diff.total_seconds()
    
    if seconds < 60:
        return 'agora mesmo'
    elif seconds < 3600:
        minutes = int(seconds / 60)
        return f'há {minutes} minuto{"s" if minutes > 1 else ""}'
    elif seconds < 86400:
        hours = int(seconds / 3600)
        return f'há {hours} hora{"s" if hours > 1 else ""}'
    elif seconds < 604800:
        days = int(seconds / 86400)
        return f'há {days} dia{"s" if days > 1 else ""}'
    elif seconds < 2592000:
        weeks = int(seconds / 604800)
        return f'há {weeks} semana{"s" if weeks > 1 else ""}'
    elif seconds < 31536000:
        months = int(seconds / 2592000)
        return f'há {months} mês{"es" if months > 1 else ""}'
    else:
        years = int(seconds / 31536000)
        return f'há {years} ano{"s" if years > 1 else ""}'


def percentage(value):
    """Formata como porcentagem"""
    if value is None:
        return '0%'
    
    try:
        if isinstance(value, (int, float, Decimal)):
            return f'{float(value):.1f}%'
        return f'{value}%'
    except (ValueError, TypeError):
        return '0%'


def humanize_filesize(value):
    """Formata tamanho de arquivo em formato legível"""
    if value is None:
        return '0 B'
    
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if value < 1024.0:
            return f'{value:.1f} {unit}'
        value /= 1024.0
    
    return f'{value:.1f} PB'


def get_project_health_color(value):
    """Retorna cor baseada na saúde do projeto"""
    health_colors = {
        'on_track': 'success',
        'at_risk': 'warning',
        'off_track': 'danger',
    }
    return health_colors.get(value, 'secondary')


def get_task_color(value):
    """Retorna cor baseada no status da tarefa"""
    task_colors = {
        'not_started': 'secondary',
        'in_progress': 'info',
        'completed': 'success',
        'on_hold': 'warning',
        'cancelled': 'danger',
    }
    return task_colors.get(value, 'secondary')