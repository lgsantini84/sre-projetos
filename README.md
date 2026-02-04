# Project Manager TI

Sistema profissional de gerenciamento de projetos de TI com interface responsiva e intuitiva.

## 🚀 Funcionalidades

### 🔐 Autenticação e Segurança
- Login/Logout com Flask-Login
- Controle de acesso por roles (Admin, Gerente, Membro)
- Proteção CSRF
- Rate Limiting
- Sessões seguras

### 📊 Gestão de Projetos
- CRUD completo de projetos
- Código único de projeto
- Status e prioridade
- Orçamento e datas
- Gerenciamento de gerentes
- Progresso automático

### ✅ Gestão de Tarefas
- Tarefas hierárquicas
- Atribuição a membros
- Status e progresso
- Datas planejadas
- Dependências entre tarefas
- Kanban board

### 📈 Gráfico de Gantt
- Visualização interativa
- Dependências entre tarefas
- Linha do tempo
- Zoom e navegação
- Exportação para PDF/Excel

### ⚠️ Gestão de Riscos
- Identificação de riscos
- Probabilidade e impacto
- Status de tratamento
- Plano de mitigação
- Matriz de riscos

### 📋 Relatórios
- Status de projetos
- Progresso de tarefas
- Alocação de recursos
- Análise de riscos
- Relatórios financeiros
- Exportação (PDF, Excel, CSV)

### 🤖 Recursos de IA
- Previsão de prazos
- Análise de riscos automática
- Sugestões de alocação
- Otimização de cronograma
- Geração automática de relatórios

### 👥 Administração
- Gestão de usuários
- Controle de acessos
- Logs do sistema
- Backup automático
- Monitoramento

## 🛠️ Tecnologias

- **Backend:** Flask, SQLAlchemy, Redis
- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5
- **Database:** PostgreSQL/MySQL/SQLite
- **Cache:** Redis
- **Async:** Celery
- **Relatórios:** ReportLab, Pandas
- **IA:** OpenAI API

## 📦 Instalação

### 1. Clone o repositório
```bash
git clone https://github.com/lgsantini84/project-manager-ti.git
cd project-manager-ti