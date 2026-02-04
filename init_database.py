"""
Script para inicializar banco de dados sem problemas de encoding
"""
import os
import sys

# Configurar encoding UTF-8 para Windows
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

# Adicionar diretório atual ao path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from project_manager import create_app
from project_manager.extensions import db
from project_manager.models.core import User, SystemSetting
from datetime import datetime

def main():
    print("="*60)
    print("Inicializando Banco de Dados - Project Manager TI v4.0.0")
    print("="*60)

    app = create_app()

    with app.app_context():
        try:
            print("\n[1/4] Criando tabelas do banco de dados...")
            db.create_all()
            print("OK - Tabelas criadas com sucesso")

            print("\n[2/4] Criando configuracoes do sistema...")
            settings = [
                ('app_name', 'Project Manager TI', 'string', 'general', 'Nome da aplicacao'),
                ('app_version', '4.0.0', 'string', 'general', 'Versao da aplicacao'),
                ('app_description', 'Sistema profissional de gerenciamento de projetos', 'string', 'general', 'Descricao da aplicacao'),
                ('company_name', 'Sua Empresa', 'string', 'general', 'Nome da empresa'),
                ('contact_email', 'contato@suaempresa.com', 'string', 'general', 'Email de contato'),

                # Configuracoes de UI
                ('default_theme', 'light', 'string', 'ui', 'Tema padrao'),
                ('items_per_page', 25, 'integer', 'ui', 'Itens por pagina'),
                ('language', 'pt_BR', 'string', 'ui', 'Idioma padrao'),
                ('date_format', 'DD/MM/YYYY', 'string', 'ui', 'Formato de data'),
                ('time_format', '24h', 'string', 'ui', 'Formato de hora'),

                # Configuracoes de projeto
                ('default_project_status', 'planning', 'string', 'project', 'Status padrao de projetos'),
                ('default_task_status', 'not_started', 'string', 'project', 'Status padrao de tarefas'),
                ('default_risk_status', 'open', 'string', 'project', 'Status padrao de riscos'),
                ('auto_generate_project_code', True, 'boolean', 'project', 'Gerar codigo de projeto automaticamente'),
                ('project_code_prefix', 'PROJ-', 'string', 'project', 'Prefixo do codigo do projeto'),

                # Configuracoes de notificacao
                ('email_notifications', True, 'boolean', 'notifications', 'Habilitar notificacoes por email'),
                ('task_assignment_notify', True, 'boolean', 'notifications', 'Notificar atribuicao de tarefas'),
                ('project_update_notify', True, 'boolean', 'notifications', 'Notificar atualizacoes de projetos'),
                ('risk_alert_notify', True, 'boolean', 'notifications', 'Notificar alertas de riscos'),

                # Configuracoes de backup
                ('backup_enabled', True, 'boolean', 'backup', 'Habilitar backups automaticos'),
                ('backup_schedule', '0 2 * * *', 'string', 'backup', 'Agendamento de backup (cron)'),
                ('backup_retention_days', 30, 'integer', 'backup', 'Dias de retencao de backup'),

                # Configuracoes de seguranca
                ('password_min_length', 8, 'integer', 'security', 'Tamanho minimo da senha'),
                ('password_require_uppercase', True, 'boolean', 'security', 'Requer letra maiuscula na senha'),
                ('password_require_lowercase', True, 'boolean', 'security', 'Requer letra minuscula na senha'),
                ('password_require_numbers', True, 'boolean', 'security', 'Requer numeros na senha'),
                ('password_require_special', True, 'boolean', 'security', 'Requer caracteres especiais na senha'),
                ('session_timeout', 480, 'integer', 'security', 'Tempo de sessao (minutos)'),
                ('max_login_attempts', 5, 'integer', 'security', 'Maximo de tentativas de login'),
                ('login_lockout_time', 15, 'integer', 'security', 'Tempo de bloqueio (minutos)'),
            ]

            for key, value, value_type, category, description in settings:
                SystemSetting.set_setting(key, value, value_type, category, description)

            print(f"OK - {len(settings)} configuracoes criadas")

            print("\n[3/4] Criando usuarios padrão...")
            users = [
                {
                    'username': 'admin',
                    'email': 'admin@projectmanager.com',
                    'full_name': 'Administrador do Sistema',
                    'role': 'admin',
                    'password': 'Admin@123!',
                    'is_verified': True,
                    'is_active': True
                },
                {
                    'username': 'pm',
                    'email': 'pm@projectmanager.com',
                    'full_name': 'Gerente de Projetos',
                    'role': 'project_manager',
                    'password': 'Pm@123!',
                    'is_verified': True,
                    'is_active': True
                },
                {
                    'username': 'analista',
                    'email': 'analista@projectmanager.com',
                    'full_name': 'Analista de Sistemas',
                    'role': 'team_member',
                    'password': 'Analista@123!',
                    'is_verified': True,
                    'is_active': True
                },
                {
                    'username': 'dev',
                    'email': 'dev@projectmanager.com',
                    'full_name': 'Desenvolvedor',
                    'role': 'team_member',
                    'password': 'Dev@123!',
                    'is_verified': True,
                    'is_active': True
                },
                {
                    'username': 'tester',
                    'email': 'tester@projectmanager.com',
                    'full_name': 'Testador QA',
                    'role': 'team_member',
                    'password': 'Tester@123!',
                    'is_verified': True,
                    'is_active': True
                }
            ]

            created_count = 0
            for user_data in users:
                if not User.query.filter_by(username=user_data['username']).first():
                    user = User(
                        username=user_data['username'],
                        email=user_data['email'],
                        full_name=user_data['full_name'],
                        role=user_data['role'],
                        is_verified=user_data['is_verified'],
                        is_active=user_data['is_active']
                    )
                    user.set_password(user_data['password'])
                    db.session.add(user)
                    created_count += 1

            db.session.commit()
            print(f"OK - {created_count} usuarios criados")

            print("\n[4/4] Finalizando...")

            print("\n" + "="*60)
            print("SUCESSO! Banco de dados inicializado")
            print("="*60)

            print("\nUsuarios disponiveis:")
            print("  admin     / Admin@123!     (Administrador)")
            print("  pm        / Pm@123!        (Gerente de Projetos)")
            print("  analista  / Analista@123!  (Analista)")
            print("  dev       / Dev@123!       (Desenvolvedor)")
            print("  tester    / Tester@123!    (Testador)")

            print("\nAcesse: http://localhost:5000")
            print("Use as credenciais acima para fazer login")
            print("\nPara iniciar o servidor:")
            print("  python app.py")

        except Exception as e:
            print(f"\nERRO ao inicializar banco de dados: {e}")
            import traceback
            traceback.print_exc()
            return 1

    return 0

if __name__ == '__main__':
    sys.exit(main())
