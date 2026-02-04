# project_manager/utils/gantt_utils.py
"""
Utilitários para gráfico Gantt
"""
from datetime import datetime, timedelta
import networkx as nx


def calculate_critical_path(tasks):
    """
    Calcula o caminho crítico das tarefas usando o algoritmo CPM
    
    Args:
        tasks: Lista de tarefas com dependências
    
    Returns:
        Lista de IDs das tarefas no caminho crítico
    """
    if not tasks:
        return []
    
    # Criar grafo direcionado
    G = nx.DiGraph()
    
    # Adicionar nós (tarefas)
    for task in tasks:
        G.add_node(
            task.get('id'),
            duration=task.get('duration', 1),
            es=0,  # early start
            ef=0,  # early finish
            ls=0,  # late start
            lf=0,  # late finish
            slack=0
        )
    
    # Adicionar arestas (dependências)
    for task in tasks:
        task_id = task.get('id')
        dependencies = task.get('dependencies', [])
        
        for dep_id in dependencies:
            if dep_id in G.nodes:
                G.add_edge(dep_id, task_id)
    
    # Verificar se há ciclos
    try:
        if not nx.is_directed_acyclic_graph(G):
            return []
    except:
        return []
    
    # Calcular forward pass (early start/finish)
    for node in nx.topological_sort(G):
        if G.in_degree(node) == 0:
            G.nodes[node]['es'] = 0
            G.nodes[node]['ef'] = G.nodes[node]['es'] + G.nodes[node]['duration']
        else:
            max_ef = max(G.nodes[pred]['ef'] for pred in G.predecessors(node))
            G.nodes[node]['es'] = max_ef
            G.nodes[node]['ef'] = G.nodes[node]['es'] + G.nodes[node]['duration']
    
    # Calcular backward pass (late start/finish)
    reverse_order = list(reversed(list(nx.topological_sort(G))))
    
    for node in reverse_order:
        if G.out_degree(node) == 0:
            G.nodes[node]['lf'] = G.nodes[node]['ef']
            G.nodes[node]['ls'] = G.nodes[node]['lf'] - G.nodes[node]['duration']
        else:
            min_ls = min(G.nodes[succ]['ls'] for succ in G.successors(node))
            G.nodes[node]['lf'] = min_ls
            G.nodes[node]['ls'] = G.nodes[node]['lf'] - G.nodes[node]['duration']
    
    # Calcular slack
    for node in G.nodes():
        G.nodes[node]['slack'] = G.nodes[node]['ls'] - G.nodes[node]['es']
    
    # Identificar caminho crítico (slack = 0)
    critical_path = []
    for node in nx.topological_sort(G):
        if G.nodes[node]['slack'] == 0:
            critical_path.append(node)
    
    return critical_path


def generate_gantt_data(project_tasks):
    """
    Gera dados para o gráfico Gantt
    
    Args:
        project_tasks: Lista de tarefas do projeto
    
    Returns:
        Dicionário formatado para o gráfico Gantt
    """
    gantt_data = {
        'tasks': [],
        'links': []
    }
    
    # Processar tarefas
    for task in project_tasks:
        task_data = {
            'id': task.id,
            'text': task.name,
            'start_date': task.planned_start_date.strftime('%Y-%m-%d') if task.planned_start_date else '',
            'end_date': task.planned_end_date.strftime('%Y-%m-%d') if task.planned_end_date else '',
            'duration': (task.planned_end_date - task.planned_start_date).days + 1 if task.planned_start_date and task.planned_end_date else 1,
            'progress': task.progress / 100 if task.progress else 0,
            'parent': task.parent_task_id or 0,
            'open': True
        }
        
        # Adicionar cor baseada no status
        if task.status == 'completed':
            task_data['color'] = '#28a745'
        elif task.status == 'in_progress':
            task_data['color'] = '#007bff'
        elif task.status == 'on_hold':
            task_data['color'] = '#ffc107'
        elif task.status == 'cancelled':
            task_data['color'] = '#dc3545'
        else:
            task_data['color'] = '#6c757d'
        
        gantt_data['tasks'].append(task_data)
    
    # Processar dependências
    for task in project_tasks:
        if task.dependencies:
            for dep_id in task.dependencies.split(','):
                if dep_id.strip():
                    link_data = {
                        'id': f'{dep_id}-{task.id}',
                        'source': int(dep_id.strip()),
                        'target': task.id,
                        'type': '0'  # Finish to start
                    }
                    gantt_data['links'].append(link_data)
    
    return gantt_data


def optimize_schedule(tasks, available_resources):
    """
    Otimiza o cronograma considerando recursos disponíveis
    
    Args:
        tasks: Lista de tarefas
        available_resources: Recursos disponíveis por dia
    
    Returns:
        Cronograma otimizado
    """
    if not tasks or not available_resources:
        return tasks
    
    # Implementação simplificada
    # Em um sistema real, isso seria mais complexo
    
    optimized_tasks = sorted(tasks, key=lambda x: (
        x.get('priority', 0),
        x.get('duration', 0)
    ))
    
    current_date = datetime.now()
    schedule = []
    
    for task in optimized_tasks:
        duration = task.get('duration', 1)
        start_date = current_date
        end_date = current_date + timedelta(days=duration - 1)
        
        schedule.append({
            'task_id': task.get('id'),
            'name': task.get('name'),
            'start_date': start_date,
            'end_date': end_date,
            'duration': duration
        })
        
        # Avançar data para próxima tarefa
        current_date = end_date + timedelta(days=1)
    
    return schedule


def calculate_project_duration(tasks):
    """
    Calcula duração total do projeto
    """
    if not tasks:
        return 0
    
    start_dates = []
    end_dates = []
    
    for task in tasks:
        if task.get('planned_start_date'):
            start_dates.append(task['planned_start_date'])
        if task.get('planned_end_date'):
            end_dates.append(task['planned_end_date'])
    
    if not start_dates or not end_dates:
        return 0
    
    min_start = min(start_dates)
    max_end = max(end_dates)
    
    if isinstance(min_start, str):
        min_start = datetime.strptime(min_start, '%Y-%m-%d')
    if isinstance(max_end, str):
        max_end = datetime.strptime(max_end, '%Y-%m-%d')
    
    duration = (max_end - min_start).days + 1
    return max(0, duration)


def calculate_resource_utilization(tasks, resources):
    """
    Calcula utilização de recursos
    """
    if not tasks or not resources:
        return {}
    
    utilization = {}
    
    for resource in resources:
        resource_id = resource.get('id')
        resource_name = resource.get('name')
        
        assigned_tasks = [t for t in tasks if t.get('assigned_to') == resource_id]
        
        total_hours = sum(t.get('estimated_hours', 0) for t in assigned_tasks)
        completed_hours = sum(t.get('actual_hours', 0) for t in assigned_tasks)
        
        utilization[resource_id] = {
            'name': resource_name,
            'assigned_tasks': len(assigned_tasks),
            'total_hours': total_hours,
            'completed_hours': completed_hours,
            'utilization_rate': (completed_hours / total_hours * 100) if total_hours > 0 else 0
        }
    
    return utilization