"""
Sistema de notificações
"""
from flask import current_app, render_template
from flask_mail import Message
from project_manager.extensions import mail, db
from datetime import datetime
import sys
import os

# Adicionar o diretório pai ao path para importar outros módulos
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def send_notification(user, subject, message, notification_type='info'):
    """Função base para enviar notificações"""
    from project_manager.models.core import Notification
    
    try:
        notification = Notification(
            user_id=user.id,
            title=subject,
            message=message,
            type=notification_type
        )
        db.session.add(notification)
        db.session.commit()
        return True
    except Exception as e:
        current_app.logger.error(f"Erro ao criar notificação: {e}")
        return False

def send_email_notification(user, subject, body, template=None, context=None):
    """Envia email de notificação"""
    if not user.email or not current_app.config.get('MAIL_SERVER'):
        return False
    
    try:
        if template:
            # Renderizar template de email
            html_body = render_template(f'emails/{template}', **(context or {}))
        else:
            html_body = body
        
        msg = Message(
            subject=f"[Project Manager] {subject}",
            recipients=[user.email],
            html=html_body,
            sender=current_app.config['MAIL_DEFAULT_SENDER']
        )
        
        mail.send(msg)
        return True
        
    except Exception as e:
        current_app.logger.error(f"Erro ao enviar email: {e}")
        return False


def send_welcome_email(user):
    """Envia email de boas-vindas para novos usuários"""
    subject = "Bem-vindo ao Project Manager TI!"
    body = f"""
    <h3>Bem-vindo ao Project Manager TI!</h3>
    <p>Olá {user.full_name},</p>
    <p>Sua conta foi criada com sucesso!</p>
    <div style="background: #f8f9fa; padding: 15px; border-radius: 5px; margin: 15px 0;">
        <strong>Usuário:</strong> {user.username}<br>
        <strong>Email:</strong> {user.email}<br>
        <strong>Conta criada em:</strong> {datetime.now().strftime('%d/%m/%Y %H:%M')}
    </div>
    <p>Acesse o sistema para começar a gerenciar seus projetos:</p>
    <p><a href="{current_app.config.get('APP_URL', 'http://localhost:5000')}" 
          style="background: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">
          Acessar Project Manager TI
    </a></p>
    <p>Se você não criou esta conta, por favor ignore este email.</p>
    <p>Atenciosamente,<br>Equipe Project Manager TI</p>
    """
    
    return send_email_notification(user, subject, body)


def send_password_reset_email(user, token):
    """Envia email de recuperação de senha"""
    reset_url = f"{current_app.config.get('APP_URL', 'http://localhost:5000')}/auth/reset-password/{token}"
    
    subject = "Recuperação de Senha - Project Manager TI"
    body = f"""
    <h3>Recuperação de Senha</h3>
    <p>Olá {user.full_name},</p>
    <p>Recebemos uma solicitação para redefinir sua senha.</p>
    <div style="background: #f8f9fa; padding: 15px; border-radius: 5px; margin: 15px 0;">
        <strong>Usuário:</strong> {user.username}<br>
        <strong>Solicitação em:</strong> {datetime.now().strftime('%d/%m/%Y %H:%M')}
    </div>
    <p>Clique no link abaixo para redefinir sua senha:</p>
    <p><a href="{reset_url}" 
          style="background: #28a745; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">
          Redefinir Senha
    </a></p>
    <p>Se o botão não funcionar, copie e cole este link no seu navegador:</p>
    <p><code>{reset_url}</code></p>
    <p><strong>Este link expira em 1 hora.</strong></p>
    <p>Se você não solicitou a redefinição de senha, por favor ignore este email.</p>
    <p>Atenciosamente,<br>Equipe Project Manager TI</p>
    """
    
    return send_email_notification(user, subject, body)


def send_task_assignment_notification(task, assigner):
    """Notificação de atribuição de tarefa"""
    subject = f"Nova tarefa atribuída: {task.name}"
    body = f"""
    <h3>Nova Tarefa Atribuída</h3>
    <p>Olá {task.assigned_to.full_name},</p>
    <p>Uma nova tarefa foi atribuída a você:</p>
    <div style="background: #f8f9fa; padding: 15px; border-radius: 5px; margin: 15px 0;">
        <strong>Tarefa:</strong> {task.name}<br>
        <strong>Projeto:</strong> {task.project.name}<br>
        <strong>Prioridade:</strong> {task.priority}<br>
        <strong>Prazo:</strong> {task.planned_end_date.strftime('%d/%m/%Y')}<br>
        <strong>Atribuída por:</strong> {assigner.full_name}
    </div>
    <p>Acesse a tarefa para mais detalhes e atualize o progresso conforme necessário.</p>
    """
    
    return send_email_notification(task.assigned_to, subject, body)


def send_task_due_soon_notification(task):
    """Notificação de prazo próximo"""
    subject = f"Tarefa próxima do prazo: {task.name}"
    body = f"""
    <h3>Tarefa Próxima do Prazo</h3>
    <p>Olá {task.assigned_to.full_name},</p>
    <p>A tarefa abaixo está próxima do prazo de conclusão:</p>
    <div style="background: #fff3cd; padding: 15px; border-radius: 5px; margin: 15px 0;">
        <strong>Tarefa:</strong> {task.name}<br>
        <strong>Projeto:</strong> {task.project.name}<br>
        <strong>Prazo:</strong> {task.planned_end_date.strftime('%d/%m/%Y')}<br>
        <strong>Progresso atual:</strong> {task.progress}%
    </div>
    <p>Por favor, verifique o status e atualize conforme necessário.</p>
    """
    
    return send_email_notification(task.assigned_to, subject, body)


def send_task_overdue_notification(task):
    """Notificação de tarefa atrasada"""
    subject = f"Tarefa ATRASADA: {task.name}"
    body = f"""
    <h3>Tarefa Atrasada ⚠️</h3>
    <p>Olá {task.assigned_to.full_name},</p>
    <p>A tarefa abaixo está ATRASADA:</p>
    <div style="background: #f8d7da; padding: 15px; border-radius: 5px; margin: 15px 0;">
        <strong>Tarefa:</strong> {task.name}<br>
        <strong>Projeto:</strong> {task.project.name}<br>
        <strong>Prazo original:</strong> {task.planned_end_date.strftime('%d/%m/%Y')}<br>
        <strong>Dias de atraso:</strong> {(datetime.now().date() - task.planned_end_date).days}<br>
        <strong>Progresso atual:</strong> {task.progress}%
    </div>
    <p>Por favor, atualize o status urgentemente e informe o gerente do projeto.</p>
    """
    
    # Enviar para o responsável e gerente
    send_email_notification(task.assigned_to, subject, body)
    if task.project.manager and task.project.manager.id != task.assigned_to.id:
        body_manager = body.replace(f"Olá {task.assigned_to.full_name}", 
                                  f"Olá {task.project.manager.full_name}")
        send_email_notification(task.project.manager, subject, body_manager)


def send_milestone_achieved_notification(milestone):
    """Notificação de milestone alcançado"""
    subject = f"Milestone Alcançado: {milestone.name}"
    body = f"""
    <h3>🎉 Milestone Alcançado!</h3>
    <p>Parabéns à equipe do projeto {milestone.project.name}!</p>
    <div style="background: #d1ecf1; padding: 15px; border-radius: 5px; margin: 15px 0;">
        <strong>Milestone:</strong> {milestone.name}<br>
        <strong>Projeto:</strong> {milestone.project.name}<br>
        <strong>Data Alcançada:</strong> {milestone.completed_date.strftime('%d/%m/%Y')}<br>
        <strong>Descrição:</strong> {milestone.description}
    </div>
    <p>Continue o excelente trabalho!</p>
    """
    
    # Enviar para todos os recursos do projeto
    from project_manager.models.project import ProjectResource
    resources = ProjectResource.query.filter_by(project_id=milestone.project.id).all()
    
    for resource in resources:
        send_email_notification(resource.user, subject, body)


def schedule_daily_notifications():
    """Agenda notificações diárias"""
    from project_manager.models.task import Task
    from datetime import datetime, timedelta
    
    today = datetime.now().date()
    
    # Tarefas que vencem hoje
    due_today = Task.query.filter(
        Task.planned_end_date == today,
        Task.status != 'completed'
    ).all()
    
    for task in due_today:
        if task.assigned_to:
            send_task_due_soon_notification(task)
    
    # Tarefas atrasadas
    overdue = Task.query.filter(
        Task.planned_end_date < today,
        Task.status != 'completed'
    ).all()
    
    for task in overdue:
        if task.assigned_to:
            send_task_overdue_notification(task)
    
    # Tarefas que vencem em 3 dias
    three_days = today + timedelta(days=3)
    due_soon = Task.query.filter(
        Task.planned_end_date == three_days,
        Task.status != 'completed'
    ).all()
    
    for task in due_soon:
        if task.assigned_to:
            send_task_due_soon_notification(task)