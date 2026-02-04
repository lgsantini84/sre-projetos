"""
Modelo de riscos
"""
from datetime import datetime, date
from project_manager.extensions import db

class Risk(db.Model):
    """Modelo de risco do projeto"""
    __tablename__ = 'risks'
    
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False, index=True)
    
    # Identificação
    title = db.Column(db.String(256), nullable=False, index=True)
    description = db.Column(db.Text)
    risk_type = db.Column(db.String(64))  # technical, schedule, cost, resource, etc.
    category = db.Column(db.String(64))  # internal, external, strategic, operational
    
    # Avaliação
    probability = db.Column(db.String(32), default='medium')  # low, medium, high, very_high
    impact = db.Column(db.String(32), default='medium')  # low, medium, high, very_high
    risk_score = db.Column(db.Integer)  # probability * impact
    
    # Status
    status = db.Column(db.String(32), default='open', index=True)  # open, monitoring, mitigated, closed
    priority = db.Column(db.String(32), default='medium')  # low, medium, high, critical
    
    # Tratamento
    response_strategy = db.Column(db.String(64))  # avoid, mitigate, transfer, accept
    mitigation_plan = db.Column(db.Text)
    contingency_plan = db.Column(db.Text)
    
    # Responsáveis
    owner_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_by_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Datas
    identified_date = db.Column(db.Date, default=date.today, nullable=False)
    target_mitigation_date = db.Column(db.Date)
    actual_mitigation_date = db.Column(db.Date)
    next_review_date = db.Column(db.Date)
    
    # Acompanhamento
    triggers = db.Column(db.Text)  # sinais de que o risco pode se materializar
    early_warning_indicators = db.Column(db.Text)
    
    # Impacto real (se o risco ocorrer)
    actual_impact = db.Column(db.Text)
    actual_cost_impact = db.Column(db.Numeric(12, 2))
    actual_schedule_impact = db.Column(db.Integer)  # dias de atraso
    
    # Lições aprendidas
    lessons_learned = db.Column(db.Text)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    closed_at = db.Column(db.DateTime)
    
    # Relacionamentos - CORRIGIDO: usando back_populates
    project = db.relationship('Project', back_populates='risks')
    owner = db.relationship('User', foreign_keys=[owner_id], backref='owned_risks')
    creator = db.relationship('User', foreign_keys=[created_by_id], backref='created_risks')
    actions = db.relationship('RiskAction', back_populates='risk', lazy=True, cascade='all, delete-orphan')
    reviews = db.relationship('RiskReview', back_populates='risk', lazy=True, cascade='all, delete-orphan')
    
    # Índices
    __table_args__ = (
        db.Index('idx_risks_status', 'status'),
        db.Index('idx_risks_priority', 'priority'),
        db.Index('idx_risks_score', 'risk_score'),
        db.Index('idx_risks_project_status', 'project_id', 'status'),
    )
    
    def calculate_risk_score(self):
        """Calcula o score do risco baseado em probabilidade e impacto"""
        probability_scores = {
            'low': 1,
            'medium': 2,
            'high': 3,
            'very_high': 4
        }
        
        impact_scores = {
            'low': 1,
            'medium': 2,
            'high': 3,
            'very_high': 4
        }
        
        prob_score = probability_scores.get(self.probability, 1)
        impact_score = impact_scores.get(self.impact, 1)
        
        self.risk_score = prob_score * impact_score
        return self.risk_score
    
    def update_priority(self):
        """Atualiza a prioridade baseada no score"""
        if self.risk_score >= 12:
            self.priority = 'critical'
        elif self.risk_score >= 8:
            self.priority = 'high'
        elif self.risk_score >= 4:
            self.priority = 'medium'
        else:
            self.priority = 'low'
    
    def get_risk_matrix_position(self):
        """Retorna posição na matriz de riscos"""
        positions = {
            ('low', 'low'): (1, 1),
            ('low', 'medium'): (1, 2),
            ('low', 'high'): (1, 3),
            ('low', 'very_high'): (1, 4),
            ('medium', 'low'): (2, 1),
            ('medium', 'medium'): (2, 2),
            ('medium', 'high'): (2, 3),
            ('medium', 'very_high'): (2, 4),
            ('high', 'low'): (3, 1),
            ('high', 'medium'): (3, 2),
            ('high', 'high'): (3, 3),
            ('high', 'very_high'): (3, 4),
            ('very_high', 'low'): (4, 1),
            ('very_high', 'medium'): (4, 2),
            ('very_high', 'high'): (4, 3),
            ('very_high', 'very_high'): (4, 4),
        }
        return positions.get((self.probability, self.impact), (1, 1))
    
    def get_status_color(self):
        """Retorna a cor do status para exibição"""
        colors = {
            'open': 'danger',
            'monitoring': 'warning',
            'mitigated': 'success',
            'closed': 'secondary'
        }
        return colors.get(self.status, 'secondary')
    
    def get_priority_color(self):
        """Retorna a cor da prioridade para exibição"""
        colors = {
            'low': 'success',
            'medium': 'warning',
            'high': 'danger',
            'critical': 'dark'
        }
        return colors.get(self.priority, 'secondary')
    
    def is_overdue(self):
        """Verifica se a mitigação está atrasada"""
        if not self.target_mitigation_date or self.status in ['mitigated', 'closed']:
            return False
        return date.today() > self.target_mitigation_date
    
    def add_action(self, description, owner_id, due_date=None):
        """Adiciona ação de mitigação"""
        action = RiskAction(
            risk_id=self.id,
            description=description,
            owner_id=owner_id,
            due_date=due_date,
            status='pending'
        )
        db.session.add(action)
        db.session.commit()
        return action
    
    def add_review(self, user, comments, status=None):
        """Adiciona revisão do risco"""
        review = RiskReview(
            risk_id=self.id,
            reviewed_by_id=user.id,
            comments=comments,
            risk_status=self.status,
            probability=self.probability,
            impact=self.impact
        )
        
        if status:
            review.recommended_action = status
        
        db.session.add(review)
        
        # Atualizar próxima data de revisão
        if not self.next_review_date or self.next_review_date < date.today():
            from datetime import timedelta
            self.next_review_date = date.today() + timedelta(days=30)
        
        db.session.commit()
        return review
    
    def close(self, user, resolution='mitigated'):
        """Fecha o risco"""
        self.status = 'closed' if resolution == 'resolved' else resolution
        self.closed_at = datetime.utcnow()
        
        # Adicionar revisão final
        review = RiskReview(
            risk_id=self.id,
            reviewed_by_id=user.id,
            comments=f'Risco {resolution}.',
            risk_status=self.status,
            probability=self.probability,
            impact=self.impact,
            is_final_review=True
        )
        
        db.session.add(review)
        db.session.commit()
    
    def __repr__(self):
        return f'<Risk {self.id}: {self.title}>'


class RiskAction(db.Model):
    """Ações de mitigação de riscos"""
    __tablename__ = 'risk_actions'
    
    id = db.Column(db.Integer, primary_key=True)
    risk_id = db.Column(db.Integer, db.ForeignKey('risks.id'), nullable=False, index=True)
    
    # Descrição
    description = db.Column(db.Text, nullable=False)
    
    # Responsável
    owner_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Datas
    due_date = db.Column(db.Date, index=True)
    completed_date = db.Column(db.Date)
    
    # Status
    status = db.Column(db.String(32), default='pending')  # pending, in_progress, completed, cancelled
    
    # Acompanhamento
    progress_notes = db.Column(db.Text)
    blockers = db.Column(db.Text)
    
    # Resultado
    effectiveness = db.Column(db.String(32))  # high, medium, low, none
    result_notes = db.Column(db.Text)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    owner = db.relationship('User', backref='risk_actions')
    risk = db.relationship('Risk', back_populates='actions')
    
    def is_overdue(self):
        """Verifica se a ação está atrasada"""
        if not self.due_date or self.status in ['completed', 'cancelled']:
            return False
        return date.today() > self.due_date
    
    def complete(self, effectiveness='medium', notes=''):
        """Marca ação como completada"""
        self.status = 'completed'
        self.completed_date = date.today()
        self.effectiveness = effectiveness
        self.result_notes = notes
        self.updated_at = datetime.utcnow()
    
    def __repr__(self):
        return f'<RiskAction {self.id}: {self.description[:50]}...>'


class RiskReview(db.Model):
    """Revisões periódicas de riscos"""
    __tablename__ = 'risk_reviews'
    
    id = db.Column(db.Integer, primary_key=True)
    risk_id = db.Column(db.Integer, db.ForeignKey('risks.id'), nullable=False, index=True)
    
    # Revisor
    reviewed_by_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Avaliação
    comments = db.Column(db.Text, nullable=False)
    risk_status = db.Column(db.String(32))  # status na época da revisão
    probability = db.Column(db.String(32))
    impact = db.Column(db.String(32))
    risk_score = db.Column(db.Integer)
    
    # Recomendações
    recommended_action = db.Column(db.String(64))  # escalate, maintain, close, etc.
    
    # Controle
    is_final_review = db.Column(db.Boolean, default=False)
    
    # Timestamps
    reviewed_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Relacionamentos
    reviewer = db.relationship('User', backref='risk_reviews')
    risk = db.relationship('Risk', back_populates='reviews')
    
    def __repr__(self):
        return f'<RiskReview {self.id} for Risk {self.risk_id}>'


class RiskCategory(db.Model):
    """Categorias de riscos padrão"""
    __tablename__ = 'risk_categories'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Categoria
    name = db.Column(db.String(128), unique=True, nullable=False)
    description = db.Column(db.Text)
    
    # Exemplos
    examples = db.Column(db.Text)
    mitigation_strategies = db.Column(db.Text)
    
    # Metadata
    is_active = db.Column(db.Boolean, default=True)
    display_order = db.Column(db.Integer, default=0)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<RiskCategory {self.name}>'