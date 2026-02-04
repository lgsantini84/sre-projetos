"""
Modelos para gráfico de Gantt
"""
from datetime import datetime, date, timedelta
from project_manager.extensions import db
import networkx as nx

class GanttChart(db.Model):
    """Configuração do gráfico de Gantt"""
    __tablename__ = 'gantt_charts'
    
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), unique=True, nullable=False)
    
    # Configuração
    name = db.Column(db.String(128), nullable=False)
    description = db.Column(db.Text)
    
    # Parâmetros
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    zoom_level = db.Column(db.String(32), default='month')  # day, week, month, quarter, year
    
    # Configurações de exibição
    show_critical_path = db.Column(db.Boolean, default=True)
    show_milestones = db.Column(db.Boolean, default=True)
    show_dependencies = db.Column(db.Boolean, default=True)
    show_resources = db.Column(db.Boolean, default=False)
    
    # Cores
    color_scheme = db.Column(db.String(64), default='status')  # status, priority, resource, custom
    custom_colors = db.Column(db.Text)  # JSON com cores personalizadas
    
    # Filtros
    included_task_statuses = db.Column(db.Text, default='["not_started", "in_progress"]')  # JSON
    included_task_types = db.Column(db.Text)  # JSON
    excluded_categories = db.Column(db.Text)  # JSON
    
    # Layout
    row_height = db.Column(db.Integer, default=40)
    column_width = db.Column(db.Integer, default=50)
    
    # Controle de versão
    version = db.Column(db.Integer, default=1)
    is_published = db.Column(db.Boolean, default=False)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    published_at = db.Column(db.DateTime)
    
    # Relacionamentos
    project = db.relationship('Project', back_populates='gantt_chart', uselist=False)
    
    def generate_gantt_data(self):
        """Gera dados para o gráfico de Gantt"""
        from project_manager.models.task import Task
        from project_manager.models.project import Milestone
        
        tasks = Task.query.filter_by(project_id=self.project_id).all()
        milestones = Milestone.query.filter_by(project_id=self.project_id).all()
        
        # Calcular datas mínimas e máximas
        task_dates = []
        for task in tasks:
            if task.planned_start_date:
                task_dates.append(task.planned_start_date)
            if task.planned_end_date:
                task_dates.append(task.planned_end_date)
        
        if task_dates:
            self.start_date = min(task_dates)
            self.end_date = max(task_dates)
        else:
            self.start_date = self.project.start_date
            self.end_date = self.project.target_end_date or self.project.start_date + timedelta(days=30)
        
        # Preparar dados das tarefas
        gantt_tasks = []
        for task in tasks:
            if not task.planned_start_date or not task.planned_end_date:
                continue
            
            gantt_task = {
                'id': task.id,
                'text': task.name,
                'start_date': task.planned_start_date.isoformat(),
                'end_date': task.planned_end_date.isoformat(),
                'duration': (task.planned_end_date - task.planned_start_date).days,
                'progress': task.progress / 100 if task.progress else 0,
                'parent': task.parent_id or 0,
                'type': 'task',
                'color': self._get_task_color(task),
                'status': task.status,
                'priority': task.priority,
                'assigned_to': task.assigned_to.full_name if task.assigned_to else None,
                'open': True
            }
            gantt_tasks.append(gantt_task)
        
        # Adicionar marcos
        for milestone in milestones:
            if not milestone.target_date:
                continue
            
            gantt_task = {
                'id': f'milestone_{milestone.id}',
                'text': milestone.name,
                'start_date': milestone.target_date.isoformat(),
                'end_date': milestone.target_date.isoformat(),
                'duration': 0,
                'type': 'milestone',
                'color': '#FF6B6B',
                'status': milestone.status,
                'open': True
            }
            gantt_tasks.append(gantt_task)
        
        # Adicionar links (dependências)
        links = []
        for task in tasks:
            if task.dependencies:
                import json
                deps = json.loads(task.dependencies)
                for dep_id in deps:
                    links.append({
                        'id': f'link_{task.id}_{dep_id}',
                        'source': dep_id,
                        'target': task.id,
                        'type': '0'  # finish to start
                    })
        
        return {
            'tasks': gantt_tasks,
            'links': links,
            'start_date': self.start_date.isoformat(),
            'end_date': self.end_date.isoformat(),
            'zoom': self.zoom_level
        }
    
    def _get_task_color(self, task):
        """Retorna a cor da tarefa baseada na configuração"""
        if self.color_scheme == 'status':
            colors = {
                'not_started': '#6c757d',
                'in_progress': '#007bff',
                'in_review': '#17a2b8',
                'completed': '#28a745',
                'on_hold': '#ffc107',
                'cancelled': '#dc3545',
                'blocked': '#343a40'
            }
            return colors.get(task.status, '#6c757d')
        
        elif self.color_scheme == 'priority':
            colors = {
                'low': '#28a745',
                'medium': '#ffc107',
                'high': '#fd7e14',
                'critical': '#dc3545'
            }
            return colors.get(task.priority, '#6c757d')
        
        else:  # custom ou resource
            return '#007bff'
    
    def calculate_critical_path(self):
        """Calcula o caminho crítico do projeto"""
        from project_manager.models.task import Task
        
        tasks = Task.query.filter_by(project_id=self.project_id).all()
        
        # Criar grafo direcionado
        G = nx.DiGraph()
        
        # Adicionar nós (tarefas)
        for task in tasks:
            if task.planned_start_date and task.planned_end_date:
                duration = (task.planned_end_date - task.planned_start_date).days
                G.add_node(task.id, duration=duration, task=task)
        
        # Adicionar arestas (dependências)
        for task in tasks:
            if task.dependencies:
                import json
                deps = json.loads(task.dependencies)
                for dep_id in deps:
                    if dep_id in G.nodes and task.id in G.nodes:
                        G.add_edge(dep_id, task.id)
        
        # Calcular datas mais cedo
        early_start = {}
        early_finish = {}
        
        # Ordenar topologicamente
        try:
            topo_order = list(nx.topological_sort(G))
        except nx.NetworkXUnfeasible:
            # Grafo tem ciclos, não é possível calcular caminho crítico
            return []
        
        # Calcular datas mais cedo (forward pass)
        for node in topo_order:
            preds = list(G.predecessors(node))
            if not preds:
                early_start[node] = 0
            else:
                early_start[node] = max(early_finish[p] for p in preds)
            
            duration = G.nodes[node]['duration']
            early_finish[node] = early_start[node] + duration
        
        # Calcular datas mais tarde (backward pass)
        total_duration = max(early_finish.values())
        late_finish = {}
        late_start = {}
        
        for node in reversed(topo_order):
            succs = list(G.successors(node))
            if not succs:
                late_finish[node] = total_duration
            else:
                late_finish[node] = min(late_start[s] for s in succs)
            
            duration = G.nodes[node]['duration']
            late_start[node] = late_finish[node] - duration
        
        # Calcular folga
        slack = {}
        critical_tasks = []
        
        for node in G.nodes():
            slack[node] = late_start[node] - early_start[node]
            if slack[node] == 0:
                critical_tasks.append(node)
        
        return critical_tasks
    
    def export_to_pdf(self, output_path):
        """Exporta gráfico de Gantt para PDF"""
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter, landscape
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        import datetime
        
        doc = SimpleDocTemplate(
            output_path,
            pagesize=landscape(letter),
            rightMargin=0.5*inch,
            leftMargin=0.5*inch,
            topMargin=0.5*inch,
            bottomMargin=0.5*inch
        )
        
        elements = []
        styles = getSampleStyleSheet()
        
        # Título
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Title'],
            fontSize=16,
            spaceAfter=12
        )
        
        elements.append(Paragraph(f"Gráfico de Gantt - {self.project.name}", title_style))
        elements.append(Paragraph(f"Período: {self.start_date} a {self.end_date}", styles['Normal']))
        elements.append(Spacer(1, 12))
        
        # Tabela de tarefas
        from project_manager.models.task import Task
        
        tasks = Task.query.filter_by(project_id=self.project_id).order_by(Task.planned_start_date).all()
        
        data = [['Tarefa', 'Responsável', 'Início', 'Término', 'Duração', 'Progresso', 'Status']]
        
        for task in tasks:
            if task.planned_start_date and task.planned_end_date:
                duration = (task.planned_end_date - task.planned_start_date).days
                data.append([
                    task.name,
                    task.assigned_to.full_name if task.assigned_to else '',
                    task.planned_start_date.strftime('%d/%m/%Y'),
                    task.planned_end_date.strftime('%d/%m/%Y'),
                    f'{duration} dias',
                    f'{task.progress}%',
                    task.status
                ])
        
        table = Table(data, colWidths=[2*inch, 1.5*inch, inch, inch, 0.8*inch, 0.8*inch, inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        elements.append(table)
        doc.build(elements)
        
        return output_path
    
    def export_to_excel(self, output_path):
        """Exporta gráfico de Gantt para Excel"""
        import pandas as pd
        from project_manager.models.task import Task
        from openpyxl import Workbook
        from openpyxl.styles import PatternFill, Font, Border, Side
        
        tasks = Task.query.filter_by(project_id=self.project_id).order_by(Task.planned_start_date).all()
        
        data = []
        for task in tasks:
            if task.planned_start_date and task.planned_end_date:
                duration = (task.planned_end_date - task.planned_start_date).days
                data.append({
                    'Tarefa': task.name,
                    'Código': task.code or '',
                    'Responsável': task.assigned_to.full_name if task.assigned_to else '',
                    'Início Planejado': task.planned_start_date,
                    'Término Planejado': task.planned_end_date,
                    'Início Real': task.actual_start_date,
                    'Término Real': task.actual_end_date,
                    'Duração (dias)': duration,
                    'Progresso (%)': task.progress,
                    'Status': task.status,
                    'Prioridade': task.priority,
                    'Horas Estimadas': float(task.estimated_hours) if task.estimated_hours else 0,
                    'Horas Reais': float(task.actual_hours) if task.actual_hours else 0
                })
        
        df = pd.DataFrame(data)
        
        # Salvar para Excel com formatação
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Gantt', index=False)
            
            workbook = writer.book
            worksheet = writer.sheets['Gantt']
            
            # Ajustar largura das colunas
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                worksheet.column_dimensions[column_letter].width = adjusted_width
            
            # Adicionar formatação condicional para status
            status_colors = {
                'completed': 'C6EFCE',
                'in_progress': 'FFEB9C',
                'not_started': 'D9D9D9',
                'on_hold': 'FCE4D6',
                'cancelled': 'F2DCDB'
            }
            
            for row in range(2, len(df) + 2):
                status = worksheet.cell(row=row, column=10).value
                if status in status_colors:
                    fill = PatternFill(start_color=status_colors[status], end_color=status_colors[status], fill_type='solid')
                    worksheet.cell(row=row, column=10).fill = fill
        
        return output_path
    
    def __repr__(self):
        return f'<GanttChart {self.name} for Project {self.project_id}>'


class ResourceAllocation(db.Model):
    """Alocação de recursos no Gantt"""
    __tablename__ = 'resource_allocations'
    
    id = db.Column(db.Integer, primary_key=True)
    gantt_chart_id = db.Column(db.Integer, db.ForeignKey('gantt_charts.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'), nullable=False, index=True)
    
    # Alocação
    allocation_percentage = db.Column(db.Integer, default=100)  # 0-100%
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    
    # Controle
    is_confirmed = db.Column(db.Boolean, default=False)
    confirmed_by_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    confirmed_at = db.Column(db.DateTime)
    
    # Notas
    notes = db.Column(db.Text)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    gantt_chart = db.relationship('GanttChart', backref='resource_allocations')
    user = db.relationship('User', foreign_keys=[user_id], backref='resource_allocations')
    task = db.relationship('Task', backref='resource_allocations')
    confirmer = db.relationship('User', foreign_keys=[confirmed_by_id], backref='confirmed_allocations')
    
    # Índices compostos
    __table_args__ = (
        db.Index('idx_resource_user_date', 'user_id', 'start_date', 'end_date'),
        db.UniqueConstraint('gantt_chart_id', 'user_id', 'task_id', name='uq_resource_allocation'),
    )
    
    def is_overallocated(self):
        """Verifica se o recurso está sobrealocado"""
        # Verificar outras alocações no mesmo período
        overlapping = ResourceAllocation.query.filter(
            ResourceAllocation.user_id == self.user_id,
            ResourceAllocation.id != self.id,
            ResourceAllocation.start_date <= self.end_date,
            ResourceAllocation.end_date >= self.start_date
        ).all()
        
        # Calcular alocação total em períodos sobrepostos
        total_allocation = self.allocation_percentage
        for alloc in overlapping:
            total_allocation += alloc.allocation_percentage
        
        return total_allocation > 100
    
    def __repr__(self):
        return f'<ResourceAllocation {self.user.username} on {self.task.name}: {self.allocation_percentage}%>'