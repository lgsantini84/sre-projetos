"""
Serviço para gerenciamento de gráficos Gantt
"""
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional, Set
import networkx as nx
from sqlalchemy import and_, or_
from collections import defaultdict
import json

from project_manager.extensions import db
from project_manager.models.project import Project
from project_manager.models.task import Task, TaskDependency
from project_manager.models.gantt import Milestone

class GanttService:
    """Serviço para lógica de Gantt e dependências"""
    
    @staticmethod
    def generate_gantt_data(project_id: int, **kwargs) -> Dict:
        """Gerar dados formatados para o gráfico de Gantt"""
        project = Project.query.get(project_id)
        if not project:
            return {'data': [], 'links': []}
        
        show_baseline = kwargs.get('show_baseline', False)
        show_critical_path = kwargs.get('show_critical_path', True)
        user_id = kwargs.get('user_id')
        
        # Filtrar tarefas se usuário específico
        query = Task.query.filter_by(project_id=project_id)
        if user_id:
            query = query.filter_by(assigned_to_id=user_id)
        
        # Coletar tarefas
        tasks = []
        for task in query.filter_by(parent_id=None).order_by(Task.planned_start_date).all():
            tasks.extend(GanttService._task_to_gantt_format(task, show_baseline))
        
        # Coletar milestones
        milestones = []
        for milestone in project.milestones.order_by(Milestone.target_date).all():
            milestones.append(milestone.to_gantt_format())
        
        # Coletar links (dependências)
        links = []
        task_ids = [task['id'] for task in tasks]
        
        deps = TaskDependency.query.join(Task, TaskDependency.predecessor_id == Task.id)\
            .filter(Task.project_id == project_id,
                   TaskDependency.predecessor_id.in_(task_ids),
                   TaskDependency.successor_id.in_(task_ids)).all()
        
        for dependency in deps:
            links.append({
                'id': dependency.id,
                'source': dependency.predecessor_id,
                'target': dependency.successor_id,
                'type': dependency.dependency_type,
                'lag': dependency.lag_days,
                'description': dependency.get_dependency_description()
            })
        
        # Calcular caminho crítico se solicitado
        critical_path_tasks = []
        if show_critical_path and not user_id:  # Não calcular CP para visualização individual
            critical_path = GanttService.calculate_critical_path(project_id)
            critical_path_tasks = critical_path.get('task_ids', [])
        
        return {
            'data': tasks + milestones,
            'links': links,
            'project': project.to_dict(),
            'critical_path': critical_path_tasks,
            'baseline': project.baseline_data if show_baseline else None
        }
    
    @staticmethod
    def _task_to_gantt_format(task: Task, show_baseline: bool) -> List[Dict]:
        """Converter tarefa e subtarefas para formato Gantt"""
        tasks = []
        
        # Tarefa principal
        gantt_task = {
            'id': task.id,
            'text': f"[{task.code}] {task.name}" if task.code else task.name,
            'start_date': task.planned_start_date.isoformat() if task.planned_start_date else None,
            'end_date': task.planned_end_date.isoformat() if task.planned_end_date else None,
            'duration': GanttService._calculate_work_days(
                task.planned_start_date, 
                task.planned_end_date
            ) if task.planned_start_date and task.planned_end_date else 0,
            'progress': task.progress / 100.0,
            'parent': task.parent_id or 0,
            'type': 'task',
            'open': True,
            'code': task.code,
            'priority': task.priority,
            'status': task.status,
            'assigned_to': task.assigned_to.to_dict() if task.assigned_to else None,
            'actual_start': task.actual_start_date.isoformat() if task.actual_start_date else None,
            'actual_end': task.actual_end_date.isoformat() if task.actual_end_date else None
        }
        
        # Adicionar baseline se necessário
        if show_baseline and task.baseline_start and task.baseline_end:
            gantt_task['baseline'] = {
                'start_date': task.baseline_start.isoformat(),
                'end_date': task.baseline_end.isoformat()
            }
        
        tasks.append(gantt_task)
        
        # Adicionar subtarefas
        for subtask in task.subtasks.order_by(Task.planned_start_date).all():
            tasks.extend(GanttService._task_to_gantt_format(subtask, show_baseline))
        
        return tasks
    
    @staticmethod
    def _calculate_work_days(start_date, end_date):
        """Calcular dias úteis entre duas datas"""
        if not start_date or not end_date:
            return 0
        
        days = (end_date - start_date).days + 1
        work_days = 0
        
        current = start_date
        for _ in range(days):
            if current.weekday() < 5:  # Segunda a Sexta (0-4)
                work_days += 1
            current += timedelta(days=1)
        
        return work_days
    
    @staticmethod
    def calculate_critical_path(project_id: int) -> Dict:
        """Calcular caminho crítico usando algoritmo PERT/CPM"""
        project = Project.query.get(project_id)
        if not project:
            return {'task_ids': [], 'project_duration': 0}
        
        # Obter todas as tarefas do projeto
        tasks = {task.id: task for task in project.tasks.all()}
        if not tasks:
            return {'task_ids': [], 'project_duration': 0}
        
        # Criar grafo direcionado
        G = nx.DiGraph()
        
        # Adicionar nós (tarefas)
        for task_id, task in tasks.items():
            if task.planned_start_date and task.planned_end_date:
                duration = GanttService._calculate_work_days(
                    task.planned_start_date, 
                    task.planned_end_date
                )
            else:
                duration = 0
            
            G.add_node(task_id, 
                      duration=duration,
                      early_start=0,
                      early_finish=0,
                      late_start=float('inf'),
                      late_finish=float('inf'),
                      slack=float('inf'),
                      task=task)
        
        # Adicionar arestas (dependências FS)
        for task in tasks.values():
            for dep in task.dependencies.filter_by(dependency_type='FS').all():
                if dep.predecessor_id in tasks and dep.successor_id in tasks:
                    lag = dep.lag_days
                    G.add_edge(dep.predecessor_id, dep.successor_id, lag=lag)
        
        # Verificar se há ciclo
        try:
            sorted_nodes = list(nx.topological_sort(G))
        except nx.NetworkXUnfeasible:
            # Grafo tem ciclo, não pode calcular caminho crítico
            return {'task_ids': [], 'project_duration': 0, 'error': 'cycle_detected'}
        
        # Calcular forward pass (early start/finish)
        for node in sorted_nodes:
            max_early_finish = 0
            for pred in G.predecessors(node):
                edge_data = G[pred][node]
                pred_finish = G.nodes[pred]['early_finish']
                early_start = pred_finish + edge_data.get('lag', 0)
                if early_start > max_early_finish:
                    max_early_finish = early_start
            
            G.nodes[node]['early_start'] = max_early_finish
            G.nodes[node]['early_finish'] = max_early_finish + G.nodes[node]['duration']
        
        # Calcular project duration
        if G.nodes():
            project_duration = max(G.nodes[node]['early_finish'] for node in G.nodes())
        else:
            project_duration = 0
        
        # Calcular backward pass (late start/finish)
        for node in reversed(sorted_nodes):
            min_late_start = project_duration
            for succ in G.successors(node):
                edge_data = G[node][succ]
                succ_start = G.nodes[succ]['late_start']
                late_finish = succ_start - edge_data.get('lag', 0)
                if late_finish < min_late_start:
                    min_late_start = late_finish
            
            if G.out_degree(node) == 0:  # Tarefa final
                G.nodes[node]['late_finish'] = project_duration
                G.nodes[node]['late_start'] = project_duration - G.nodes[node]['duration']
            else:
                G.nodes[node]['late_finish'] = min_late_start
                G.nodes[node]['late_start'] = min_late_start - G.nodes[node]['duration']
            
            G.nodes[node]['slack'] = G.nodes[node]['late_start'] - G.nodes[node]['early_start']
        
        # Identificar caminho crítico (slack = 0)
        critical_path_nodes = []
        for node in sorted_nodes:
            if G.nodes[node]['slack'] == 0:
                critical_path_nodes.append(node)
        
        # Ordenar por early_start
        critical_path_nodes.sort(key=lambda x: G.nodes[x]['early_start'])
        
        return {
            'task_ids': critical_path_nodes,
            'project_duration': project_duration,
            'tasks': {node: {
                'name': G.nodes[node]['task'].name,
                'duration': G.nodes[node]['duration'],
                'early_start': G.nodes[node]['early_start'],
                'early_finish': G.nodes[node]['early_finish'],
                'late_start': G.nodes[node]['late_start'],
                'late_finish': G.nodes[node]['late_finish'],
                'slack': G.nodes[node]['slack']
            } for node in critical_path_nodes}
        }
    
    @staticmethod
    def would_create_cycle(source_id: int, target_id: int) -> bool:
        """Verificar se adicionar dependência criaria ciclo"""
        # Construir grafo atual
        graph = defaultdict(list)
        all_deps = TaskDependency.query.filter_by(dependency_type='FS').all()
        
        for dep in all_deps:
            graph[dep.predecessor_id].append(dep.successor_id)
        
        # Verificar se já existe caminho de target para source
        def has_path(start, end, visited=None):
            if visited is None:
                visited = set()
            
            if start == end:
                return True
            
            visited.add(start)
            
            for neighbor in graph.get(start, []):
                if neighbor not in visited:
                    if has_path(neighbor, end, visited):
                        return True
            
            return False
        
        # Se já existe caminho de target para source, nova aresta criaria ciclo
        return has_path(target_id, source_id)
    
    @staticmethod
    def recalculate_dates(project_id: int, start_from_task: int = None):
        """Recalcular datas baseado em dependências"""
        from project_manager.models.task import TaskDependency
        
        # Obter todas as tarefas do projeto
        tasks = Task.query.filter_by(project_id=project_id).all()
        if not tasks:
            return
        
        # Mapear tarefas por ID
        task_map = {task.id: task for task in tasks}
        
        # Coletar dependências
        dependencies = []
        for task in tasks:
            for dep in task.dependencies.filter_by(dependency_type='FS').all():
                if dep.successor_id in task_map and dep.predecessor_id in task_map:
                    dependencies.append((dep.predecessor_id, dep.successor_id, dep.lag_days))
        
        # Criar grafo
        G = nx.DiGraph()
        for task_id, task in task_map.items():
            if task.planned_start_date and task.planned_end_date:
                duration = GanttService._calculate_work_days(
                    task.planned_start_date,
                    task.planned_end_date
                )
                G.add_node(task_id, duration=duration, original_start=task.planned_start_date)
        
        for pred, succ, lag in dependencies:
            if pred in task_map and succ in task_map:
                G.add_edge(pred, succ, lag=lag)
        
        # Calcular datas usando forward pass
        try:
            sorted_nodes = list(nx.topological_sort(G))
        except nx.NetworkXUnfeasible:
            # Ciclo detectado, não recalcular
            return
        
        # Encontrar data inicial do projeto
        project_start_date = None
        for task in tasks:
            if project_start_date is None or (task.planned_start_date and task.planned_start_date < project_start_date):
                project_start_date = task.planned_start_date
        
        if not project_start_date:
            return
        
        # Calcular novas datas
        for node in sorted_nodes:
            max_early_finish_days = 0
            
            for pred in G.predecessors(node):
                edge_data = G[pred][node]
                pred_task = task_map[pred]
                
                if pred_task.planned_end_date:
                    # Converter data de término para dias desde início do projeto
                    pred_finish_days = (pred_task.planned_end_date - project_start_date).days
                    
                    # Adicionar lag
                    early_start_days = pred_finish_days + edge_data.get('lag', 0) + 1
                    
                    if early_start_days > max_early_finish_days:
                        max_early_finish_days = early_start_days
            
            # Atualizar tarefa atual
            task = task_map[node]
            
            if max_early_finish_days > 0:
                # Calcular nova data de início
                new_start = project_start_date + timedelta(days=max_early_finish_days)
                
                # Ajustar para dia útil
                while new_start.weekday() >= 5:  # Fim de semana
                    new_start += timedelta(days=1)
                
                task.planned_start_date = new_start
                
                # Calcular nova data de término baseada na duração
                duration = G.nodes[node]['duration']
                new_end = new_start
                work_days_added = 0
                
                while work_days_added < duration - 1:
                    new_end += timedelta(days=1)
                    if new_end.weekday() < 5:  # Dia útil
                        work_days_added += 1
                
                task.planned_end_date = new_end
        
        # Salvar mudanças
        db.session.commit()
    
    @staticmethod
    def export_project_tasks(project_id: int) -> List[Dict]:
        """Exportar tarefas para baseline"""
        tasks = Task.query.filter_by(project_id=project_id).all()
        
        result = []
        for task in tasks:
            result.append({
                'id': task.id,
                'name': task.name,
                'code': task.code,
                'description': task.description,
                'planned_start_date': task.planned_start_date.isoformat() if task.planned_start_date else None,
                'planned_end_date': task.planned_end_date.isoformat() if task.planned_end_date else None,
                'actual_start_date': task.actual_start_date.isoformat() if task.actual_start_date else None,
                'actual_end_date': task.actual_end_date.isoformat() if task.actual_end_date else None,
                'estimated_hours': float(task.estimated_hours) if task.estimated_hours else None,
                'actual_hours': float(task.actual_hours) if task.actual_hours else None,
                'progress': task.progress,
                'status': task.status,
                'priority': task.priority,
                'assigned_to_id': task.assigned_to_id,
                'parent_id': task.parent_id,
                'baseline_start': task.baseline_start.isoformat() if task.baseline_start else None,
                'baseline_end': task.baseline_end.isoformat() if task.baseline_end else None,
                'created_at': task.created_at.isoformat() if task.created_at else None
            })
        
        return result
    
    @staticmethod
    def export_project_dependencies(project_id: int) -> List[Dict]:
        """Exportar dependências para baseline"""
        deps = TaskDependency.query.join(Task, TaskDependency.predecessor_id == Task.id)\
            .filter(Task.project_id == project_id).all()
        
        result = []
        for dep in deps:
            result.append({
                'id': dep.id,
                'predecessor_id': dep.predecessor_id,
                'successor_id': dep.successor_id,
                'dependency_type': dep.dependency_type,
                'lag_days': dep.lag_days,
                'description': dep.description,
                'created_at': dep.created_at.isoformat() if dep.created_at else None
            })
        
        return result
    
    @staticmethod
    def validate_dependencies(project_id: int) -> Dict:
        """Validar dependências do projeto"""
        tasks = Task.query.filter_by(project_id=project_id).all()
        task_ids = {task.id for task in tasks}
        
        issues = {
            'missing_tasks': [],
            'circular_dependencies': False,
            'invalid_dependency_types': [],
            'cycles': []
        }
        
        # Verificar tarefas referenciadas que não existem
        all_deps = TaskDependency.query.join(
            Task, TaskDependency.predecessor_id == Task.id
        ).filter(Task.project_id == project_id).all()
        
        for dep in all_deps:
            if dep.predecessor_id not in task_ids:
                issues['missing_tasks'].append({
                    'task_id': dep.predecessor_id,
                    'type': 'predecessor',
                    'dependency_id': dep.id
                })
            
            if dep.successor_id not in task_ids:
                issues['missing_tasks'].append({
                    'task_id': dep.successor_id,
                    'type': 'successor',
                    'dependency_id': dep.id
                })
            
            if dep.dependency_type not in ['FS', 'SS', 'FF', 'SF']:
                issues['invalid_dependency_types'].append({
                    'dependency_id': dep.id,
                    'type': dep.dependency_type
                })
        
        # Verificar dependências circulares
        try:
            G = nx.DiGraph()
            for dep in all_deps:
                if dep.predecessor_id in task_ids and dep.successor_id in task_ids:
                    G.add_edge(dep.predecessor_id, dep.successor_id)
            
            cycles = list(nx.simple_cycles(G))
            if cycles:
                issues['circular_dependencies'] = True
                issues['cycles'] = cycles
                
        except Exception as e:
            issues['circular_dependencies'] = 'error'
            issues['cycle_error'] = str(e)
        
        issues['has_issues'] = any([
            issues['missing_tasks'],
            issues['circular_dependencies'],
            issues['invalid_dependency_types']
        ])
        
        return issues
    
    @staticmethod
    def get_dependency_types():
        """Retorna tipos de dependência disponíveis"""
        return {
            'FS': {
                'code': 'FS',
                'name': 'Finish to Start (Término para Início)',
                'description': 'A tarefa sucessora só pode começar após a predecessora terminar',
                'example': 'A pintura só pode começar após a preparação das paredes terminar'
            },
            'SS': {
                'code': 'SS',
                'name': 'Start to Start (Início para Início)',
                'description': 'A tarefa sucessora só pode começar após a predecessora começar',
                'example': 'A instalação elétrica pode começar após a estrutura começar'
            },
            'FF': {
                'code': 'FF',
                'name': 'Finish to Finish (Término para Término)',
                'description': 'A tarefa sucessora só pode terminar após a predecessora terminar',
                'example': 'Os testes só podem terminar após o desenvolvimento terminar'
            },
            'SF': {
                'code': 'SF',
                'name': 'Start to Finish (Início para Término)',
                'description': 'A tarefa sucessora só pode terminar após a predecessora começar',
                'example': 'O suporte ao cliente antigo só pode terminar após o novo sistema começar'
            }
        }