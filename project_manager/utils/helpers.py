"""
Funções auxiliares para templates e utilitários
"""
from datetime import datetime, timedelta
import re
import math

def format_date(value, date_format='%d/%m/%Y'):
    """Formata uma data para exibição"""
    if not value:
        return ''
    
    if isinstance(value, str):
        try:
            # Tentar converter string para datetime
            for fmt in ['%Y-%m-%d', '%Y-%m-%d %H:%M:%S', '%d/%m/%Y', '%d/%m/%Y %H:%M']:
                try:
                    value = datetime.strptime(value, fmt)
                    break
                except:
                    continue
        
        except:
            return value
    
    if isinstance(value, datetime) or hasattr(value, 'strftime'):
        return value.strftime(date_format)
    
    return str(value)

def format_currency(value, currency='R$'):
    """Formata um valor monetário"""
    if value is None:
        return f'{currency} 0,00'
    
    try:
        value = float(value)
        return f'{currency} {value:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
    except (ValueError, TypeError):
        return f'{currency} {value}'

def truncate(text, length=100, suffix='...'):
    """Trunca um texto no comprimento especificado"""
    if not text:
        return ''
    
    if len(str(text)) <= length:
        return text
    
    return str(text)[:length].rsplit(' ', 1)[0] + suffix

def time_ago(value):
    """Retorna 'há x tempo' em relação ao tempo atual"""
    if not value:
        return ''
    
    now = datetime.utcnow()
    if isinstance(value, str):
        try:
            value = datetime.strptime(value, '%Y-%m-%d %H:%M:%S')
        except:
            return value
    
    diff = now - value
    
    if diff.days > 365:
        years = diff.days // 365
        return f'há {years} ano{"s" if years > 1 else ""}'
    elif diff.days > 30:
        months = diff.days // 30
        return f'há {months} mês{"es" if months > 1 else ""}'
    elif diff.days > 0:
        return f'há {diff.days} dia{"s" if diff.days > 1 else ""}'
    elif diff.seconds > 3600:
        hours = diff.seconds // 3600
        return f'há {hours} hora{"s" if hours > 1 else ""}'
    elif diff.seconds > 60:
        minutes = diff.seconds // 60
        return f'há {minutes} minuto{"s" if minutes > 1 else ""}'
    else:
        return 'agora mesmo'

def human_readable_size(size_bytes):
    """Converte bytes para formato legível (KB, MB, GB)"""
    if size_bytes == 0:
        return "0 Bytes"
    
    size_names = ["Bytes", "KB", "MB", "GB", "TB"]
    i = int(math.floor(math.log(size_bytes, 1024)))
    p = math.pow(1024, i)
    s = round(size_bytes / p, 2)
    return f"{s} {size_names[i]}"

def sanitize_filename(filename):
    """Remove caracteres especiais de um nome de arquivo"""
    filename = re.sub(r'[^\w\s.-]', '', filename)
    filename = re.sub(r'\s+', '_', filename)
    return filename

def calculate_percentage(part, total):
    """Calcula porcentagem"""
    if total == 0:
        return 0
    return round((part / total) * 100, 2)

def get_priority_color(priority):
    """Retorna cor CSS baseada na prioridade"""
    colors = {
        'critical': 'danger',
        'high': 'warning',
        'medium': 'info',
        'low': 'secondary'
    }
    return colors.get(priority.lower(), 'secondary')

def get_status_color(status):
    """Retorna cor CSS baseada no status"""
    colors = {
        'completed': 'success',
        'in_progress': 'primary',
        'not_started': 'secondary',
        'on_hold': 'warning',
        'cancelled': 'danger'
    }
    return colors.get(status.lower(), 'secondary')