"""
Project Manager TI - Aplicação completa com estrutura modular
Versão 4.0.0
"""
import os
import sys
from datetime import datetime

# Configurar caminhos de importação
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)
sys.path.insert(0, os.path.join(current_dir, 'project_manager'))

from project_manager import create_app
from project_manager.extensions import db
from project_manager.models.core import User, SystemSetting
from project_manager.models.project import Project
from project_manager.models.task import Task
from project_manager.models.risk import Risk
from flask_login import current_user, login_required
from flask import render_template, redirect, url_for, flash, request, jsonify, g

# Criar a aplicação Flask usando a factory function
app = create_app()

# ========== FUNÇÕES AUXILIARES ==========

def ensure_directories():
    """Garantir que diretórios necessários existam"""
    directories = [
        'database',  # CORREÇÃO: Adicionado diretório database
        'logs',
        'backups',
        'static/uploads/avatars',
        'static/uploads/documents',
        'temp',
        'exports'
    ]
    
    for directory in directories:
        full_path = os.path.join(current_dir, directory)
        if not os.path.exists(full_path):
            os.makedirs(full_path, exist_ok=True)
            print(f"📁 Criado diretório: {directory}")

def get_db_stats():
    """Obter estatísticas do banco de dados"""
    try:
        with app.app_context():
            return {
                'projects': Project.query.count(),
                'tasks': Task.query.count(),
                'users': User.query.count(),
                'risks': Risk.query.count(),
                'system_settings': SystemSetting.query.count()
            }
    except Exception as e:
        app.logger.error(f"Erro ao obter estatísticas: {e}")
        return {}

# ========== ROTAS COMPATIBILIDADE (para não quebrar URLs antigas) ==========

@app.route('/')
def index():
    """Redireciona para o dashboard da nova estrutura"""
    return redirect(url_for('main.dashboard'))

@app.route('/login', methods=['GET', 'POST'])
def login_legacy():
    """Redireciona para o login da nova estrutura"""
    return redirect(url_for('auth.login'))

@app.route('/logout')
def logout_legacy():
    """Redireciona para o logout da nova estrutura"""
    return redirect(url_for('auth.logout'))

@app.route('/projects')
def projects_legacy():
    """Redireciona para a lista de projetos da nova estrutura"""
    return redirect(url_for('projects.list_projects'))

@app.route('/projects/<int:project_id>')
def project_detail_legacy(project_id):
    """Redireciona para os detalhes do projeto da nova estrutura"""
    return redirect(url_for('projects.project_detail', project_id=project_id))

@app.route('/tasks')
def tasks_legacy():
    """Redireciona para a lista de tarefas da nova estrutura"""
    return redirect(url_for('tasks.list_tasks'))

@app.route('/admin')
def admin_dashboard_legacy():
    """Redireciona para o dashboard de admin da nova estrutura"""
    return redirect(url_for('admin.dashboard'))

@app.route('/routes')
def list_routes():
    """Listar todas as rotas disponíveis"""
    import urllib
    output = []
    for rule in app.url_map.iter_rules():
        methods = ','.join(rule.methods)
        line = urllib.parse.unquote(f"{rule.endpoint:50s} {methods:20s} {rule}")
        output.append(line)
    
    return '<pre>' + '\n'.join(sorted(output)) + '</pre>'

# Adicione ao app.py
@app.route('/debug-endpoints')
def debug_endpoints():
    """Listar todos os endpoints"""
    endpoints = []
    for rule in app.url_map.iter_rules():
        endpoints.append({
            'endpoint': rule.endpoint,
            'methods': list(rule.methods - {'OPTIONS', 'HEAD'}),
            'rule': rule.rule
        })
    
    # Ordenar por endpoint
    endpoints.sort(key=lambda x: x['endpoint'])
    
    html = "<h1>Endpoints Disponíveis</h1><table border='1'><tr><th>Endpoint</th><th>Methods</th><th>URL</th></tr>"
    for ep in endpoints:
        html += f"<tr><td>{ep['endpoint']}</td><td>{', '.join(ep['methods'])}</td><td>{ep['rule']}</td></tr>"
    html += "</table>"
    
    return html

# ========== ROTAS DE SISTEMA ==========

@app.route('/system/info')
@login_required
def system_info():
    """Informações do sistema"""
    if not current_user.is_admin():
        flash('Acesso não autorizado.', 'danger')
        return redirect(url_for('main.dashboard'))
    
    info = {
        'app_name': app.config.get('APP_NAME'),
        'app_version': app.config.get('APP_VERSION'),
        'python_version': sys.version,
        'flask_version': '2.3.3',
        'database_path': app.config.get('SQLALCHEMY_DATABASE_URI'),
        'debug_mode': app.debug,
        'environment': app.config.get('ENV', 'development'),
        'statistics': get_db_stats()
    }
    
    return render_template('system/info.html', info=info)

@app.route('/system/health')
def system_health():
    """Health check da aplicação"""
    health_status = {
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': app.config.get('APP_VERSION'),
        'database': 'connected' if db else 'disconnected',
        'checks': []
    }
    
    try:
        # Testar conexão com o banco
        with app.app_context():
            db.session.execute('SELECT 1')
        health_status['checks'].append({'database': 'ok'})
    except Exception as e:
        health_status['status'] = 'unhealthy'
        health_status['checks'].append({'database': f'error: {str(e)}'})
    
    return jsonify(health_status)

# ========== API COMPATIBILIDADE ==========

@app.route('/api/stats')
def api_stats_legacy():
    """API de estatísticas (legado)"""
    if not current_user.is_authenticated:
        return jsonify({'error': 'Não autenticado'}), 401
    
    try:
        stats = get_db_stats()
        return jsonify(stats)
    except Exception as e:
        app.logger.error(f"Erro na API stats: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/version')
def api_version():
    """API para obter versão da aplicação"""
    return jsonify({
        'name': app.config.get('APP_NAME'),
        'version': app.config.get('APP_VERSION'),
        'description': app.config.get('APP_DESCRIPTION'),
        'environment': app.config.get('ENV', 'development')
    })

# ========== COMANDOS CLI ==========

@app.cli.command('init-db')
def init_db_command():
    """Inicializa o banco de dados"""
    print("🔄 Inicializando banco de dados...")
    ensure_directories()
    
    try:
        with app.app_context():
            # Criar todas as tabelas
            print("📊 Criando tabelas...")
            db.create_all()
            
            # Criar configurações do sistema
            print("⚙️ Criando configurações do sistema...")
            
            # Configurações gerais
            settings = [
                ('app_name', 'Project Manager TI', 'string', 'general', 'Nome da aplicação'),
                ('app_version', '4.0.0', 'string', 'general', 'Versão da aplicação'),
                ('app_description', 'Sistema profissional de gerenciamento de projetos', 'string', 'general', 'Descrição da aplicação'),
                ('company_name', 'Sua Empresa', 'string', 'general', 'Nome da empresa'),
                ('contact_email', 'contato@suaempresa.com', 'string', 'general', 'Email de contato'),
                
                # Configurações de UI
                ('default_theme', 'light', 'string', 'ui', 'Tema padrão'),
                ('items_per_page', 25, 'integer', 'ui', 'Itens por página'),
                ('language', 'pt_BR', 'string', 'ui', 'Idioma padrão'),
                ('date_format', 'DD/MM/YYYY', 'string', 'ui', 'Formato de data'),
                ('time_format', '24h', 'string', 'ui', 'Formato de hora'),
                
                # Configurações de projeto
                ('default_project_status', 'planning', 'string', 'project', 'Status padrão de projetos'),
                ('default_task_status', 'not_started', 'string', 'project', 'Status padrão de tarefas'),
                ('default_risk_status', 'open', 'string', 'project', 'Status padrão de riscos'),
                ('auto_generate_project_code', True, 'boolean', 'project', 'Gerar código de projeto automaticamente'),
                ('project_code_prefix', 'PROJ-', 'string', 'project', 'Prefixo do código do projeto'),
                
                # Configurações de notificação
                ('email_notifications', True, 'boolean', 'notifications', 'Habilitar notificações por email'),
                ('task_assignment_notify', True, 'boolean', 'notifications', 'Notificar atribuição de tarefas'),
                ('project_update_notify', True, 'boolean', 'notifications', 'Notificar atualizações de projetos'),
                ('risk_alert_notify', True, 'boolean', 'notifications', 'Notificar alertas de riscos'),
                
                # Configurações de backup
                ('backup_enabled', True, 'boolean', 'backup', 'Habilitar backups automáticos'),
                ('backup_schedule', '0 2 * * *', 'string', 'backup', 'Agendamento de backup (cron)'),
                ('backup_retention_days', 30, 'integer', 'backup', 'Dias de retenção de backup'),
                
                # Configurações de segurança
                ('password_min_length', 8, 'integer', 'security', 'Tamanho mínimo da senha'),
                ('password_require_uppercase', True, 'boolean', 'security', 'Requer letra maiúscula na senha'),
                ('password_require_lowercase', True, 'boolean', 'security', 'Requer letra minúscula na senha'),
                ('password_require_numbers', True, 'boolean', 'security', 'Requer números na senha'),
                ('password_require_special', True, 'boolean', 'security', 'Requer caracteres especiais na senha'),
                ('session_timeout', 480, 'integer', 'security', 'Tempo de sessão (minutos)'),
                ('max_login_attempts', 5, 'integer', 'security', 'Máximo de tentativas de login'),
                ('login_lockout_time', 15, 'integer', 'security', 'Tempo de bloqueio (minutos)'),
                
                # Configurações de email
                ('smtp_server', 'smtp.gmail.com', 'string', 'email', 'Servidor SMTP'),
                ('smtp_port', 587, 'integer', 'email', 'Porta SMTP'),
                ('smtp_use_tls', True, 'boolean', 'email', 'Usar TLS'),
                ('smtp_username', '', 'string', 'email', 'Usuário SMTP'),
                ('smtp_from_name', 'Project Manager TI', 'string', 'email', 'Nome do remetente'),
                
                # Configurações de relatórios
                ('report_default_format', 'pdf', 'string', 'reports', 'Formato padrão de relatórios'),
                ('report_include_logo', True, 'boolean', 'reports', 'Incluir logo nos relatórios'),
                ('report_company_info', True, 'boolean', 'reports', 'Incluir informações da empresa'),
                
                # Configurações de exportação
                ('export_max_rows', 10000, 'integer', 'export', 'Máximo de linhas para exportação'),
                ('export_allow_csv', True, 'boolean', 'export', 'Permitir exportação CSV'),
                ('export_allow_excel', True, 'boolean', 'export', 'Permitir exportação Excel'),
                ('export_allow_pdf', True, 'boolean', 'export', 'Permitir exportação PDF'),
                ('export_allow_json', True, 'boolean', 'export', 'Permitir exportação JSON'),
            ]
            
            for key, value, value_type, category, description in settings:
                SystemSetting.set_setting(key, value, value_type, category, description)
            
            # Criar usuários padrão
            print("👥 Criando usuários padrão...")
            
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
                    print(f"   ✅ Usuário {user_data['username']} criado")
                else:
                    print(f"   ⚠️ Usuário {user_data['username']} já existe")
            
            db.session.commit()
            
            print("\n" + "="*50)
            print("✅ Banco de dados inicializado com sucesso!")
            print("="*50)
            print("\n📊 Estatísticas:")
            stats = get_db_stats()
            for key, value in stats.items():
                print(f"   {key.replace('_', ' ').title()}: {value}")
            
            print("\n👥 Usuários disponíveis:")
            print("   admin / Admin@123! (Administrador)")
            print("   pm / Pm@123! (Gerente de Projetos)")
            print("   analista / Analista@123! (Analista)")
            print("   dev / Dev@123! (Desenvolvedor)")
            print("   tester / Tester@123! (Testador)")
            
            print("\n🌐 Acesse: http://localhost:5000")
            print("🔑 Use as credenciais acima para fazer login")
            
    except Exception as e:
        print(f"❌ Erro ao inicializar banco de dados: {e}")
        import traceback
        traceback.print_exc()

@app.cli.command('create-demo')
def create_demo_command():
    """Cria dados de demonstração"""
    from datetime import date, timedelta
    import random
    from faker import Faker
    
    print("📊 Criando dados de demonstração...")
    fake = Faker('pt_BR')
    
    try:
        with app.app_context():
            # Obter usuários existentes
            users = User.query.all()
            if len(users) < 3:
                print("❌ Execute primeiro: flask init-db")
                return
            
            # Criar projetos
            print("📁 Criando projetos...")
            projects_data = [
                {
                    'name': 'Sistema ERP Corporativo',
                    'code': 'ERP-2024',
                    'description': 'Desenvolvimento de sistema ERP completo para gestão empresarial',
                    'budget': 500000.00,
                    'duration': 180,
                    'manager': random.choice([u for u in users if u.role == 'admin' or u.role == 'project_manager'])
                },
                {
                    'name': 'Portal do Cliente Web',
                    'code': 'PORTAL-2024',
                    'description': 'Portal web para clientes com autoatendimento',
                    'budget': 150000.00,
                    'duration': 90,
                    'manager': random.choice([u for u in users if u.role == 'project_manager'])
                },
                {
                    'name': 'Migração para Nuvem AWS',
                    'code': 'AWS-2024',
                    'description': 'Migração completa da infraestrutura para Amazon Web Services',
                    'budget': 300000.00,
                    'duration': 120,
                    'manager': random.choice([u for u in users if u.role == 'admin'])
                },
                {
                    'name': 'App Mobile Vendas',
                    'code': 'APP-2024',
                    'description': 'Aplicativo mobile para força de vendas',
                    'budget': 200000.00,
                    'duration': 150,
                    'manager': random.choice([u for u in users if u.role == 'project_manager'])
                },
                {
                    'name': 'Business Intelligence',
                    'code': 'BI-2024',
                    'description': 'Sistema de Business Intelligence com dashboards',
                    'budget': 250000.00,
                    'duration': 100,
                    'manager': random.choice([u for u in users if u.role == 'admin'])
                },
                {
                    'name': 'Sistema de E-commerce',
                    'code': 'ECOMM-2024',
                    'description': 'Plataforma de e-commerce com múltiplos vendedores',
                    'budget': 400000.00,
                    'duration': 200,
                    'manager': random.choice([u for u in users if u.role == 'project_manager'])
                },
                {
                    'name': 'Redesign Website Corporativo',
                    'code': 'WEB-2024',
                    'description': 'Redesign completo do website corporativo',
                    'budget': 80000.00,
                    'duration': 60,
                    'manager': random.choice([u for u in users if u.role == 'project_manager'])
                },
                {
                    'name': 'Sistema de Gestão de Ativos',
                    'code': 'ASSET-2024',
                    'description': 'Sistema para gestão de ativos da empresa',
                    'budget': 120000.00,
                    'duration': 75,
                    'manager': random.choice([u for u in users if u.role == 'admin'])
                }
            ]
            
            projects = []
            for i, data in enumerate(projects_data):
                project = Project(
                    name=data['name'],
                    code=data['code'],
                    description=data['description'],
                    start_date=date.today() - timedelta(days=30 * i),
                    target_end_date=date.today() + timedelta(days=data['duration'] - 30 * i),
                    budget=data['budget'],
                    manager=data['manager'],
                    status=random.choice(['planning', 'active', 'active', 'active', 'on_hold', 'completed']),
                    priority=random.choice(['low', 'medium', 'high', 'critical']),
                    progress=random.randint(0, 100),
                    actual_end_date=date.today() + timedelta(days=random.randint(-30, 30)) if random.random() > 0.7 else None
                )
                db.session.add(project)
                projects.append(project)
                print(f"   📁 Projeto {project.code} criado")
            
            db.session.commit()
            
            # Criar tarefas
            print("✅ Criando tarefas...")
            task_statuses = ['not_started', 'in_progress', 'completed']
            task_descriptions = [
                'Análise de requisitos com stakeholders',
                'Desenvolvimento do módulo principal',
                'Testes unitários e integração',
                'Documentação técnica',
                'Treinamento dos usuários',
                'Implementação em produção',
                'Monitoramento pós-implantação',
                'Otimização de performance',
                'Correção de bugs reportados',
                'Atualização de segurança',
                'Configuração de ambiente',
                'Integração com APIs externas',
                'Desenvolvimento de relatórios',
                'Criação de interface de usuário',
                'Testes de aceitação do usuário'
            ]
            
            task_counter = 0
            for project in projects:
                num_tasks = random.randint(10, 25)  # 10-25 tarefas por projeto
                for j in range(1, num_tasks + 1):
                    planned_start = project.start_date + timedelta(days=random.randint(0, project.duration // 3))
                    planned_end = planned_start + timedelta(days=random.randint(5, 30))
                    
                    task = Task(
                        project=project,
                        name=f'Tarefa {j}: {fake.catch_phrase()}',
                        description=random.choice(task_descriptions),
                        status=random.choice(task_statuses),
                        priority=random.choice(['low', 'medium', 'high']),
                        progress=random.choice([0, 25, 50, 75, 100]),
                        planned_start_date=planned_start,
                        planned_end_date=planned_end,
                        actual_start_date=planned_start if random.random() > 0.3 else None,
                        actual_end_date=planned_end if random.random() > 0.5 else None,
                        estimated_hours=random.randint(8, 80),
                        actual_hours=random.randint(4, 100) if random.random() > 0.4 else None,
                        assigned_to=random.choice(users),
                        created_by=project.manager,
                        task_type=random.choice(['task', 'feature', 'bug', 'improvement', 'documentation']),
                        category=random.choice(['development', 'testing', 'documentation', 'meeting', 'design', 'planning'])
                    )
                    db.session.add(task)
                    task_counter += 1
            
            print(f"   ✅ {task_counter} tarefas criadas")
            db.session.commit()
            
            # Criar riscos
            print("⚠️ Criando riscos...")
            risk_titles = [
                'Atraso na entrega de componentes',
                'Aumento de custos não previstos',
                'Mudança nos requisitos do cliente',
                'Problemas técnicos complexos',
                'Rotatividade da equipe',
                'Dependência de fornecedor externo',
                'Problemas de integração com sistemas legados',
                'Falta de expertise técnica',
                'Conflitos de agenda',
                'Riscos de segurança',
                'Problemas de performance',
                'Limitações de orçamento',
                'Problemas de comunicação',
                'Falta de recursos',
                'Riscos regulatórios'
            ]
            
            risk_counter = 0
            for project in projects:
                num_risks = random.randint(3, 8)  # 3-8 riscos por projeto
                for i in range(num_risks):
                    risk = Risk(
                        project=project,
                        title=f'Risco {i+1}: {random.choice(risk_titles)}',
                        description=fake.paragraph(nb_sentences=3),
                        probability=random.choice(['low', 'medium', 'high']),
                        impact=random.choice(['low', 'medium', 'high']),
                        status=random.choice(['open', 'monitoring', 'mitigated', 'closed']),
                        owner=random.choice(users),
                        created_by=project.manager,
                        identified_date=date.today() - timedelta(days=random.randint(1, 30)),
                        due_date=date.today() + timedelta(days=random.randint(30, 90)) if random.random() > 0.3 else None
                    )
                    risk.calculate_risk_score()
                    risk.update_priority()
                    db.session.add(risk)
                    risk_counter += 1
            
            print(f"   ⚠️ {risk_counter} riscos criados")
            db.session.commit()
            
            # Criar membros da equipe
            print("👥 Criando equipes...")
            from project_manager.models.project import ProjectMember
            
            for project in projects:
                # Adicionar todos os usuários como membros em projetos diferentes
                for user in users:
                    if random.choice([True, False, False]):  # 33% chance de ser membro
                        member = ProjectMember(
                            project=project,
                            user=user,
                            role=random.choice(['member', 'lead', 'stakeholder', 'contributor']),
                            allocated_hours=random.randint(20, 40),
                            start_date=project.start_date,
                            end_date=project.target_end_date
                        )
                        db.session.add(member)
            
            db.session.commit()
            print(f"   👥 Equipes configuradas")
            
            print("\n" + "="*50)
            print("🎯 Dados de demonstração criados com sucesso!")
            print("="*50)
            print(f"📊 {len(projects)} projetos criados")
            print(f"✅ {task_counter} tarefas criadas")
            print(f"⚠️ {risk_counter} riscos criados")
            
            # Exibir estatísticas
            stats = get_db_stats()
            print("\n📈 Estatísticas atuais:")
            for key, value in stats.items():
                print(f"   {key.replace('_', ' ').title()}: {value}")
            
            print("\n🔑 Usuários para acesso:")
            for user in users[:5]:  # Mostrar apenas os 5 primeiros
                print(f"   {user.username} / {user.role}")
            
            print("\n🌐 Acesse: http://localhost:5000")
            print("👤 Recomendado: admin / Admin@123!")
            
    except Exception as e:
        print(f"❌ Erro ao criar dados de demonstração: {e}")
        import traceback
        traceback.print_exc()

@app.cli.command('reset-db')
def reset_db_command():
    """Reseta o banco de dados (cuidado!)"""
    confirmation = input("⚠️  TEM CERTEZA que deseja resetar o banco de dados? (s/N): ").lower()
    
    if confirmation == 's':
        confirm2 = input("⚠️  ⚠️  Esta ação IRÁ APAGAR TODOS OS DADOS. Digite 'CONFIRMAR' para continuar: ")
        
        if confirm2 == 'CONFIRMAR':
            print("🗑️  Resetando banco de dados...")
            try:
                with app.app_context():
                    # Desabilitar constraints para SQLite
                    if app.config['SQLALCHEMY_DATABASE_URI'].startswith('sqlite'):
                        db.session.execute('PRAGMA foreign_keys = OFF')
                    
                    # Limpar todas as tabelas
                    db.drop_all()
                    
                    # Habilitar constraints novamente
                    if app.config['SQLALCHEMY_DATABASE_URI'].startswith('sqlite'):
                        db.session.execute('PRAGMA foreign_keys = ON')
                    
                    print("✅ Banco de dados limpo")
                    
                    # Recriar banco
                    init_db_command()
                    
                    # Opcional: criar dados demo
                    demo = input("\n📊 Criar dados de demonstração? (s/N): ").lower()
                    if demo == 's':
                        create_demo_command()
                    
                    print("\n🔄 Banco de dados resetado com sucesso!")
                    
            except Exception as e:
                print(f"❌ Erro ao resetar banco de dados: {e}")
                import traceback
                traceback.print_exc()
        else:
            print("❌ Operação cancelada (confirmação incorreta)")
    else:
        print("❌ Operação cancelada")

@app.cli.command('create-user')
def create_user_command():
    """Cria um novo usuário"""
    import getpass
    
    print("👤 Criar novo usuário")
    print("="*40)
    
    try:
        with app.app_context():
            username = input("Username: ").strip()
            if User.query.filter_by(username=username).first():
                print(f"❌ Usuário '{username}' já existe!")
                return
            
            email = input("Email: ").strip()
            if User.query.filter_by(email=email).first():
                print(f"❌ Email '{email}' já registrado!")
                return
            
            full_name = input("Nome completo: ").strip()
            
            print("\nRoles disponíveis:")
            print("  1. admin (Administrador)")
            print("  2. project_manager (Gerente de Projetos)")
            print("  3. team_member (Membro da Equipe)")
            print("  4. stakeholder (Interessado)")
            
            role_choice = input("Role (1-4, padrão: 3): ").strip()
            role_map = {
                '1': 'admin',
                '2': 'project_manager', 
                '3': 'team_member',
                '4': 'stakeholder'
            }
            role = role_map.get(role_choice, 'team_member')
            
            print(f"\nStatus do usuário:")
            print("  1. Ativo (padrão)")
            print("  2. Inativo")
            print("  3. Pendente de verificação")
            
            status_choice = input("Status (1-3): ").strip()
            status_map = {
                '1': 'active',
                '2': 'inactive',
                '3': 'pending'
            }
            status = status_map.get(status_choice, 'active')
            
            password = getpass.getpass("Senha: ")
            confirm_password = getpass.getpass("Confirmar senha: ")
            
            if password != confirm_password:
                print("❌ Senhas não conferem!")
                return
            
            if len(password) < 6:
                print("❌ Senha muito curta (mínimo 6 caracteres)")
                return
            
            user = User(
                username=username,
                email=email,
                full_name=full_name,
                role=role,
                is_active=(status == 'active'),
                is_verified=(status != 'pending')
            )
            user.set_password(password)
            
            db.session.add(user)
            db.session.commit()
            
            print(f"\n✅ Usuário criado com sucesso!")
            print(f"   👤 Username: {username}")
            print(f"   📧 Email: {email}")
            print(f"   🎯 Role: {role}")
            print(f"   📊 Status: {status}")
            print(f"   🔑 Senha: {'*' * len(password)}")
            
            if status == 'pending':
                print("\n⚠️  Usuário precisa ser verificado antes de fazer login")
            
    except Exception as e:
        print(f"❌ Erro ao criar usuário: {e}")

@app.cli.command('list-users')
def list_users_command():
    """Lista todos os usuários"""
    try:
        with app.app_context():
            users = User.query.all()
            
            print("👥 Lista de Usuários")
            print("="*70)
            print(f"{'ID':<5} {'Username':<15} {'Email':<25} {'Role':<20} {'Status':<10}")
            print("-"*70)
            
            for user in users:
                status = "✅ Ativo" if user.is_active else "⛔ Inativo"
                if not user.is_verified:
                    status = "🔒 Pendente"
                
                print(f"{user.id:<5} {user.username:<15} {user.email[:25]:<25} {user.role:<20} {status:<10}")
            
            print(f"\n📊 Total: {len(users)} usuários")
            
    except Exception as e:
        print(f"❌ Erro ao listar usuários: {e}")

@app.cli.command('backup-db')
def backup_db_command():
    """Cria backup do banco de dados"""
    import shutil
    from datetime import datetime
    
    print("💾 Criando backup do banco de dados...")
    
    try:
        db_uri = app.config.get('SQLALCHEMY_DATABASE_URI', '')
        if db_uri.startswith('sqlite:///'):
            db_path = db_uri.replace('sqlite:///', '')
            
            if os.path.exists(db_path):
                # Criar diretório de backups se não existir
                backup_dir = os.path.join(current_dir, 'backups')
                os.makedirs(backup_dir, exist_ok=True)
                
                # Nome do arquivo de backup
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                backup_file = os.path.join(backup_dir, f'project_manager_backup_{timestamp}.db')
                
                # Copiar arquivo do banco
                shutil.copy2(db_path, backup_file)
                
                print(f"✅ Backup criado: {backup_file}")
                print(f"📏 Tamanho: {os.path.getsize(backup_file) / 1024 / 1024:.2f} MB")
                
                # Limpar backups antigos (mantém últimos 30 dias)
                cleanup_old_backups(backup_dir)
            else:
                print("❌ Arquivo do banco de dados não encontrado")
        else:
            print("⚠️  Backup automático só disponível para SQLite")
            print("   Para outros bancos, use ferramentas nativas do banco")
    
    except Exception as e:
        print(f"❌ Erro ao criar backup: {e}")

def cleanup_old_backups(backup_dir, days=30):
    """Limpa backups antigos"""
    import time
    from datetime import datetime, timedelta
    
    cutoff = time.time() - (days * 86400)
    
    try:
        for filename in os.listdir(backup_dir):
            if filename.endswith('.db') and 'backup' in filename:
                filepath = os.path.join(backup_dir, filename)
                if os.path.getctime(filepath) < cutoff:
                    os.remove(filepath)
                    print(f"🗑️  Removido backup antigo: {filename}")
    except Exception as e:
        print(f"⚠️  Erro ao limpar backups antigos: {e}")

# ========== CONTEXT PROCESSORS ==========

@app.context_processor
def inject_now():
    return {'now': datetime.now()}

@app.context_processor
def inject_stats():
    """Injetar estatísticas básicas no contexto"""
    try:
        stats = {
            'total_projects': Project.query.count(),
            'total_tasks': Task.query.count(),
            'total_users': User.query.count(),
            'total_risks': Risk.query.count()
        }
    except:
        stats = {
            'total_projects': 0,
            'total_tasks': 0,
            'total_users': 0,
            'total_risks': 0
        }
    
    return {
        'global_stats': stats,
        'app_version': app.config.get('APP_VERSION', '4.0.0')
    }

# ========== ERROR HANDLERS ==========

@app.errorhandler(404)
def page_not_found(e):
    return render_template('errors/404.html'), 404

@app.errorhandler(500)
def internal_server_error(e):
    app.logger.error(f'Erro interno: {e}')
    return render_template('errors/500.html'), 500

@app.errorhandler(403)
def forbidden(e):
    return render_template('errors/403.html'), 403

@app.errorhandler(413)
def request_entity_too_large(e):
    flash('Arquivo muito grande. Tamanho máximo: 50MB', 'danger')
    return redirect(request.referrer or url_for('main.dashboard'))

# ========== INICIALIZAÇÃO ==========

if __name__ == '__main__':
    # Garantir que diretórios existam
    ensure_directories()
    
    print("\n" + "="*60)
    print("🚀 Project Manager TI v4.0.0")
    print("="*60)
    print("📁 Estrutura verificada/criada")
    print("💾 Banco de dados: project_manager.db")
    print("🌐 Servidor: http://localhost:5000")
    print("👤 Modo: " + ("Desenvolvimento 🔧" if app.debug else "Produção 🚀"))
    print("="*60)
    
    # Verificar se banco existe
    db_uri = app.config.get('SQLALCHEMY_DATABASE_URI', '')
    if db_uri.startswith('sqlite:///'):
        db_path = db_uri.replace('sqlite:///', '')
        if not os.path.exists(db_path):
            print("\n⚠️  Banco de dados não encontrado!")
            print("Execute os seguintes comandos:")
            print("  1. flask init-db          (inicializar banco)")
            print("  2. flask create-demo      (dados demo opcional)")
            print("  3. python app.py          (iniciar servidor)")
            print()
        else:
            # Mostrar estatísticas
            try:
                with app.app_context():
                    stats = get_db_stats()
                    print("\n📊 Dados atuais:")
                    for key, value in stats.items():
                        print(f"   {key.replace('_', ' ').title()}: {value}")
            except:
                pass
    
    print("\n📋 Comandos disponíveis:")
    print("  flask init-db          Inicializar banco de dados")
    print("  flask create-demo      Criar dados de demonstração")
    print("  flask create-user      Criar novo usuário")
    print("  flask list-users       Listar usuários")
    print("  flask backup-db        Criar backup do banco")
    print("  flask reset-db         Resetar banco (cuidado!)")
    print("\n🎯 Exemplo rápido:")
    print("  flask init-db")
    print("  flask create-demo")
    print("  python app.py")
    print("\n🔄 Pressione CTRL+C para sair")
    print("="*60 + "\n")
    
    # Iniciar servidor
    try:
        app.run(host='0.0.0.0', port=5000, debug=True)
    except KeyboardInterrupt:
        print("\n👋 Servidor encerrado")
    except Exception as e:
        print(f"❌ Erro ao iniciar servidor: {e}")