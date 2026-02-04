from datetime import datetime, timedelta
from typing import List, Dict, Any
from project_manager.models.task import Task

class GanttUtils:
    """Utilities for Gantt chart operations"""
    
    @staticmethod
    def calculate_early_dates(tasks: List[Task]) -> Dict[int, Dict[str, datetime]]:
        """Calculate early start and early finish dates"""
        early_dates = {}
        
        # Sort tasks by dependencies
        sorted_tasks = GanttUtils.topological_sort(tasks)
        
        for task in sorted_tasks:
            early_start = task.planned_start
            early_finish = task.planned_end
            
            # Consider dependencies
            if task.dependencies:
                for dep in task.dependencies:
                    dep_task = next((t for t in tasks if t.id == dep['task_id']), None)
                    if dep_task and dep_task.id in early_dates:
                        dep_type = dep['type']
                        lag_days = dep.get('lag', 0)
                        
                        if dep_type == 'FS':  # Finish-to-Start
                            early_start = max(
                                early_start,
                                early_dates[dep_task.id]['early_finish'] + 
                                timedelta(days=lag_days)
                            )
                        elif dep_type == 'SS':  # Start-to-Start
                            early_start = max(
                                early_start,
                                early_dates[dep_task.id]['early_start'] + 
                                timedelta(days=lag_days)
                            )
                        elif dep_type == 'FF':  # Finish-to-Finish
                            early_finish = max(
                                early_finish,
                                early_dates[dep_task.id]['early_finish'] + 
                                timedelta(days=lag_days)
                            )
                        elif dep_type == 'SF':  # Start-to-Finish
                            early_finish = max(
                                early_finish,
                                early_dates[dep_task.id]['early_start'] + 
                                timedelta(days=lag_days)
                            )
            
            # Calculate duration
            duration = (early_finish - early_start).days + 1
            early_finish = early_start + timedelta(days=duration - 1)
            
            early_dates[task.id] = {
                'early_start': early_start,
                'early_finish': early_finish,
                'duration': duration
            }
        
        return early_dates
    
    @staticmethod
    def topological_sort(tasks: List[Task]) -> List[Task]:
        """Topological sort of tasks based on dependencies"""
        # Implementation of topological sort
        visited = set()
        result = []
        
        def dfs(task):
            if task.id in visited:
                return
            visited.add(task.id)
            
            # Process dependencies first
            if task.dependencies:
                for dep in task.dependencies:
                    dep_task = next((t for t in tasks if t.id == dep['task_id']), None)
                    if dep_task:
                        dfs(dep_task)
            
            result.append(task)
        
        # Start DFS from tasks without incoming dependencies
        for task in tasks:
            if task.id not in visited:
                dfs(task)
        
        return result
    
    @staticmethod
    def generate_gantt_data(tasks: List[Task]) -> List[Dict[str, Any]]:
        """Generate data for Gantt chart display"""
        gantt_data = []
        
        for task in tasks:
            # Determine task color based on status/priority
            color = GanttUtils.get_task_color(task)
            
            gantt_data.append({
                'id': task.id,
                'text': task.name,
                'start_date': task.planned_start.isoformat(),
                'end_date': task.planned_end.isoformat(),
                'duration': (task.planned_end - task.planned_start).days + 1,
                'progress': task.progress_percentage / 100,
                'parent': task.parent_task_id or 0,
                'type': task.task_type,
                'color': color,
                'textColor': '#ffffff' if color in ['#dc3545', '#198754'] else '#000000',
                'assigned_to': task.assignee.full_name if task.assignee else 'Não atribuído',
                'status': task.status,
                'priority': task.priority,
                'open': True
            })
        
        return gantt_data
    
    @staticmethod
    def get_task_color(task: Task) -> str:
        """Get color for task based on status and priority"""
        if task.status == 'completed':
            return '#198754'  # Green
        elif task.status == 'blocked':
            return '#dc3545'  # Red
        elif task.priority == 'high':
            return '#fd7e14'  # Orange
        elif task.priority == 'critical':
            return '#dc3545'  # Red
        elif task.status == 'in_progress':
            return '#0dcaf0'  # Cyan
        else:
            return '#6c757d'  # Gray