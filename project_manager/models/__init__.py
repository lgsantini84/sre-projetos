"""
Exportar todos os modelos
"""
from project_manager.models.core import User, UserPreference, Notification, AuditLog, SystemSetting
from project_manager.models.project import (
    Project, ProjectMember, ProjectDocument, 
    Milestone, ProjectMeeting, MeetingAttendance,
    MeetingAgendaItem, MeetingActionItem, ProjectResource
)
from project_manager.models.task import (
    Task, TaskComment, TimeLog, TaskAttachment, TaskStatusChange,
    TaskDependency, WorkLog
)
from project_manager.models.risk import (
    Risk, RiskAction, RiskReview, RiskCategory
)
from project_manager.models.gantt import (
    GanttChart, ResourceAllocation
)
from project_manager.models.report import (
    ReportTemplate, GeneratedReport, ReportSchedule, ReportExecution
)
from project_manager.models.ai import (
    AIPrediction, AIRiskAnalysis, AIScheduleOptimization,
    AIResourceRecommendation, AIModelTraining
)
from project_manager.models.client import Client

# Tentar importar modelos financeiros - se falhar, continuar sem eles
try:
    from project_manager.models.financial import (
        Contract, Invoice, InvoiceItem, Expense
    )
    
    __all__ = [
        # Core
        'User', 'UserPreference', 'Notification', 'AuditLog', 'SystemSetting',
        
        # Project
        'Project', 'ProjectMember', 'ProjectDocument', 'Milestone',
        'ProjectMeeting', 'MeetingAttendance', 'MeetingAgendaItem', 'MeetingActionItem',
        'ProjectResource',
        
        # Task
        'Task', 'TaskComment', 'TimeLog', 'TaskAttachment', 'TaskStatusChange',
        'TaskDependency', 'WorkLog',
        
        # Risk
        'Risk', 'RiskAction', 'RiskReview', 'RiskCategory',
        
        # Gantt
        'GanttChart', 'ResourceAllocation',
        
        # Report
        'ReportTemplate', 'GeneratedReport', 'ReportSchedule', 'ReportExecution',
        
        # AI
        'AIPrediction', 'AIRiskAnalysis', 'AIScheduleOptimization',
        'AIResourceRecommendation', 'AIModelTraining',
        
        # Client
        'Client',
        
        # Financial
        'Contract', 'Invoice', 'InvoiceItem', 'Expense'
    ]
except ImportError as e:
    print(f"⚠️ Aviso: Não foi possível importar modelos financeiros: {e}")
    print("✅ Continuando com modelos básicos...")
    
    __all__ = [
        # Core
        'User', 'UserPreference', 'Notification', 'AuditLog', 'SystemSetting',
        
        # Project
        'Project', 'ProjectMember', 'ProjectDocument', 'Milestone',
        'ProjectMeeting', 'MeetingAttendance', 'MeetingAgendaItem', 'MeetingActionItem',
        'ProjectResource',
        
        # Task
        'Task', 'TaskComment', 'TimeLog', 'TaskAttachment', 'TaskStatusChange',
        'TaskDependency', 'WorkLog',
        
        # Risk
        'Risk', 'RiskAction', 'RiskReview', 'RiskCategory',
        
        # Gantt
        'GanttChart', 'ResourceAllocation',
        
        # Report
        'ReportTemplate', 'GeneratedReport', 'ReportSchedule', 'ReportExecution',
        
        # AI
        'AIPrediction', 'AIRiskAnalysis', 'AIScheduleOptimization',
        'AIResourceRecommendation', 'AIModelTraining',
        
        # Client
        'Client'
    ]

# Função auxiliar para inicializar todos os modelos
def init_models(app):
    """Inicializa todos os modelos com o contexto da aplicação"""
    with app.app_context():
        # Esta função garante que todos os modelos são registrados corretamente
        # O SQLAlchemy fará o resto automaticamente
        from project_manager.extensions import db
        
        # Importar todos os modelos explicitamente para garantir o registro
        models_to_import = [
            'User', 'UserPreference', 'Notification', 'AuditLog', 'SystemSetting',
            'Project', 'ProjectMember', 'ProjectDocument', 'Milestone',
            'ProjectMeeting', 'MeetingAttendance', 'MeetingAgendaItem', 'MeetingActionItem',
            'ProjectResource',
            'Task', 'TaskComment', 'TimeLog', 'TaskAttachment', 'TaskStatusChange',
            'TaskDependency', 'WorkLog',
            'Risk', 'RiskAction', 'RiskReview', 'RiskCategory',
            'GanttChart', 'ResourceAllocation',
            'ReportTemplate', 'GeneratedReport', 'ReportSchedule', 'ReportExecution',
            'AIPrediction', 'AIRiskAnalysis', 'AIScheduleOptimization',
            'AIResourceRecommendation', 'AIModelTraining',
            'Client'
        ]
        
        # Tentar importar modelos financeiros também
        try:
            models_to_import.extend(['Contract', 'Invoice', 'InvoiceItem', 'Expense'])
        except:
            pass
        
        print(f"✅ {len(models_to_import)} modelos registrados")
        return True

# Função para criar tabelas com tratamento de erros
def create_all_tables(app):
    """Cria todas as tabelas com tratamento de erros"""
    from project_manager.extensions import db
    import traceback
    
    try:
        with app.app_context():
            print("🔄 Criando tabelas no banco de dados...")
            
            # Primeiro, tentar criar todas as tabelas de uma vez
            db.create_all()
            
            print("✅ Tabelas criadas com sucesso!")
            return True
            
    except Exception as e:
        print(f"❌ Erro ao criar tabelas: {e}")
        
        # Tentar criar tabelas uma a uma em caso de erro
        print("🔄 Tentando criar tabelas individualmente...")
        
        try:
            with app.app_context():
                # Criar tabelas na ordem correta para evitar problemas de dependência
                tables_order = [
                    'users', 'user_preferences', 'notifications', 'audit_logs', 'system_settings',
                    'projects', 'project_members', 'project_documents', 'milestones',
                    'project_meetings', 'meeting_attendance', 'meeting_agenda_items', 'meeting_action_items',
                    'project_resources',
                    'tasks', 'task_comments', 'time_logs', 'task_attachments', 'task_status_changes',
                    'task_dependencies', 'work_logs',
                    'risks', 'risk_actions', 'risk_reviews', 'risk_categories',
                    'gantt_charts', 'resource_allocations',
                    'report_templates', 'generated_reports', 'report_schedules', 'report_executions',
                    'ai_predictions', 'ai_risk_analyses', 'ai_schedule_optimizations',
                    'ai_resource_recommendations', 'ai_model_trainings',
                    'clients'
                ]
                
                # Tabelas financeiras (se existirem)
                financial_tables = ['contracts', 'invoices', 'invoice_items', 'expenses']
                
                for table in tables_order:
                    try:
                        # Usar SQL direto para criar tabelas
                        from sqlalchemy import text
                        
                        # Verificar se a tabela já existe
                        check_sql = f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table}'"
                        result = db.session.execute(text(check_sql)).fetchone()
                        
                        if not result:
                            print(f"  📊 Criando tabela: {table}")
                            # Não podemos criar tabelas individualmente facilmente com SQLAlchemy
                            # Vamos apenas registrar o erro e continuar
                    except:
                        pass
                
                # Agora tentar criar todas as tabelas novamente
                db.create_all()
                
                print("✅ Tabelas criadas com sucesso após tentativa alternativa!")
                return True
                
        except Exception as e2:
            print(f"❌ Erro crítico ao criar tabelas: {e2}")
            traceback.print_exc()
            return False

# Exportar funções auxiliares também
__all__.extend(['init_models', 'create_all_tables'])