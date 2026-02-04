"""
Modelos para funcionalidades de IA - CORRIGIDO
"""
from datetime import datetime
from project_manager.extensions import db

class AIPrediction(db.Model):
    """Previsões geradas por IA"""
    __tablename__ = 'ai_predictions'
    
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False, index=True)
    
    # Tipo de previsão
    prediction_type = db.Column(db.String(64), nullable=False)
    model_version = db.Column(db.String(32), nullable=False)
    
    # Dados de entrada
    input_data = db.Column(db.Text)
    input_features = db.Column(db.Text)
    
    # Previsão
    prediction_result = db.Column(db.Text)
    confidence_score = db.Column(db.Numeric(5, 4))
    
    # Análise
    explanation = db.Column(db.Text)
    key_factors = db.Column(db.Text)
    
    # Status
    status = db.Column(db.String(32), default='generated')
    reviewed_by_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    reviewed_at = db.Column(db.DateTime)
    review_notes = db.Column(db.Text)
    
    # Verificação posterior
    actual_outcome = db.Column(db.Text)
    prediction_accuracy = db.Column(db.Numeric(5, 4))
    was_correct = db.Column(db.Boolean)
    
    # Metadata
    processing_time = db.Column(db.Integer)
    tokens_used = db.Column(db.Integer)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos - CORRIGIDO
    project = db.relationship('Project', back_populates='ai_predictions')
    reviewer = db.relationship('User', backref='reviewed_predictions')
    
    def get_prediction_result(self):
        import json
        if self.prediction_result:
            return json.loads(self.prediction_result)
        return {}
    
    def get_key_factors(self):
        import json
        if self.key_factors:
            return json.loads(self.key_factors)
        return []
    
    def review(self, user, status, notes=''):
        self.status = status
        self.reviewed_by_id = user.id
        self.reviewed_at = datetime.utcnow()
        self.review_notes = notes
    
    def __repr__(self):
        return f'<AIPrediction {self.id}: {self.prediction_type} for Project {self.project_id}>'


class AIRiskAnalysis(db.Model):
    """Análise de riscos por IA"""
    __tablename__ = 'ai_risk_analyses'
    
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False, index=True)
    
    # Análise
    analysis_type = db.Column(db.String(64), default='comprehensive')
    scope = db.Column(db.Text)
    
    # Resultados
    identified_risks = db.Column(db.Text)
    risk_clusters = db.Column(db.Text)
    risk_trends = db.Column(db.Text)
    
    # Recomendações
    recommendations = db.Column(db.Text)
    priority_actions = db.Column(db.Text)
    
    # Métricas
    risk_score = db.Column(db.Numeric(5, 2))
    confidence_level = db.Column(db.String(32))
    
    # Status
    status = db.Column(db.String(32), default='generated')
    reviewed_by_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    reviewed_at = db.Column(db.DateTime)
    
    # Metadata
    model_version = db.Column(db.String(32))
    processing_time = db.Column(db.Integer)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos - CORRIGIDO
    project = db.relationship('Project', back_populates='ai_risk_analyses')
    reviewer = db.relationship('User', backref='reviewed_risk_analyses')
    
    def get_identified_risks(self):
        import json
        if self.identified_risks:
            return json.loads(self.identified_risks)
        return []
    
    def get_recommendations(self):
        import json
        if self.recommendations:
            return json.loads(self.recommendations)
        return []
    
    def __repr__(self):
        return f'<AIRiskAnalysis {self.id} for Project {self.project_id}>'


class AIScheduleOptimization(db.Model):
    """Otimização de cronograma por IA"""
    __tablename__ = 'ai_schedule_optimizations'
    
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False, index=True)
    
    # Otimização
    optimization_goal = db.Column(db.String(64), nullable=False)
    constraints = db.Column(db.Text)
    
    # Resultados
    optimized_schedule = db.Column(db.Text)
    original_schedule = db.Column(db.Text)
    improvements = db.Column(db.Text)
    
    # Métricas
    time_reduction = db.Column(db.Numeric(5, 2))
    cost_reduction = db.Column(db.Numeric(5, 2))
    resource_utilization_improvement = db.Column(db.Numeric(5, 2))
    
    # Status
    status = db.Column(db.String(32), default='generated')
    applied_to_project = db.Column(db.Boolean, default=False)
    applied_at = db.Column(db.DateTime)
    applied_by_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Metadata
    model_version = db.Column(db.String(32))
    processing_time = db.Column(db.Integer)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos - CORRIGIDO
    project = db.relationship('Project', back_populates='ai_schedule_optimizations')
    applier = db.relationship('User', backref='applied_optimizations')
    
    def get_optimized_schedule(self):
        import json
        if self.optimized_schedule:
            return json.loads(self.optimized_schedule)
        return {}
    
    def __repr__(self):
        return f'<AIScheduleOptimization {self.id} for Project {self.project_id}>'


class AIResourceRecommendation(db.Model):
    """Recomendações de recursos por IA"""
    __tablename__ = 'ai_resource_recommendations'
    
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False, index=True)
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'), index=True)
    
    # Recomendação
    recommendation_type = db.Column(db.String(64), nullable=False)
    recommended_user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    recommended_skill = db.Column(db.String(128))
    
    # Justificativa
    match_score = db.Column(db.Numeric(5, 4))
    justification = db.Column(db.Text)
    factors = db.Column(db.Text)
    
    # Status
    status = db.Column(db.String(32), default='generated')
    accepted = db.Column(db.Boolean)
    accepted_at = db.Column(db.DateTime)
    accepted_by_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Metadata
    model_version = db.Column(db.String(32))
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos - CORRIGIDO
    project = db.relationship('Project', back_populates='ai_resource_recommendations')
    task = db.relationship('Task', backref='ai_resource_recommendations')
    recommended_user = db.relationship('User', foreign_keys=[recommended_user_id], backref='ai_recommendations')
    accepter = db.relationship('User', foreign_keys=[accepted_by_id], backref='accepted_recommendations')
    
    def accept(self, user):
        self.accepted = True
        self.accepted_at = datetime.utcnow()
        self.accepted_by_id = user.id
        self.status = 'accepted'
        
        if self.recommendation_type == 'allocation' and self.task and self.recommended_user:
            self.task.assigned_to_id = self.recommended_user.id
        
        db.session.commit()
    
    def reject(self, user, reason=''):
        self.accepted = False
        self.accepted_at = datetime.utcnow()
        self.accepted_by_id = user.id
        self.status = 'rejected'
        
        if reason:
            self.justification = f"{self.justification or ''}\nRejeitado: {reason}"
        
        db.session.commit()
    
    def __repr__(self):
        return f'<AIResourceRecommendation {self.id}: {self.recommendation_type}>'


class AIModelTraining(db.Model):
    """Treinamento de modelos de IA"""
    __tablename__ = 'ai_model_trainings'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Treinamento
    model_type = db.Column(db.String(64), nullable=False)
    training_data_range = db.Column(db.Text)
    training_parameters = db.Column(db.Text)
    
    # Resultados
    model_version = db.Column(db.String(32), nullable=False)
    model_path = db.Column(db.String(512))
    metrics = db.Column(db.Text)
    feature_importance = db.Column(db.Text)
    
    # Status
    status = db.Column(db.String(32), default='training')
    progress = db.Column(db.Integer, default=0)
    
    # Execução
    started_at = db.Column(db.DateTime)
    completed_at = db.Column(db.DateTime)
    duration = db.Column(db.Integer)
    
    # Metadata
    trained_by_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    training_size = db.Column(db.Integer)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    trainer = db.relationship('User', backref='trained_models')
    
    def get_metrics(self):
        import json
        if self.metrics:
            return json.loads(self.metrics)
        return {}
    
    def complete_training(self, model_path, metrics, feature_importance=None):
        import json
        
        self.status = 'evaluating'
        self.progress = 100
        self.completed_at = datetime.utcnow()
        self.model_path = model_path
        self.metrics = json.dumps(metrics)
        
        if feature_importance:
            self.feature_importance = json.dumps(feature_importance)
        
        if self.started_at:
            self.duration = int((self.completed_at - self.started_at).total_seconds())
    
    def deploy(self):
        self.status = 'deployed'
    
    def fail(self, error_message):
        import json
        self.status = 'failed'
        self.completed_at = datetime.utcnow()
        
        if error_message:
            self.metrics = json.dumps({'error': error_message})
    
    def __repr__(self):
        return f'<AIModelTraining {self.id}: {self.model_type} v{self.model_version}>'