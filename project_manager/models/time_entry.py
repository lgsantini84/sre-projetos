"""
Modelo de Time Entry (Registros de tempo)
"""
from datetime import datetime
from project_manager.extensions import db

class TimeEntry(db.Model):
    """Registros de tempo trabalhado"""
    __tablename__ = 'time_entries'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Referências
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'), index=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False, index=True)
    
    # Informações
    description = db.Column(db.String(255), nullable=False)
    date = db.Column(db.Date, nullable=False, index=True)
    start_time = db.Column(db.Time)
    end_time = db.Column(db.Time)
    
    # Duração
    hours = db.Column(db.Numeric(5, 2), nullable=False)  # horas trabalhadas
    
    # Status
    is_billable = db.Column(db.Boolean, default=True)
    is_approved = db.Column(db.Boolean, default=False)
    approved_by_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    approved_at = db.Column(db.DateTime)
    
    # Metadata
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    user = db.relationship('User', foreign_keys=[user_id])
    task = db.relationship('Task')
    project = db.relationship('Project')
    approver = db.relationship('User', foreign_keys=[approved_by_id])
    
    def __repr__(self):
        return f'<TimeEntry {self.id}: {self.hours}h on {self.date}>'