"""
Modelos financeiros - CORRIGIDO
"""
from datetime import datetime
from project_manager.extensions import db

class Contract(db.Model):
    """Contratos com clientes"""
    __tablename__ = 'contracts'
    
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False, index=True)
    client_id = db.Column(db.Integer, db.ForeignKey('clients.id'), nullable=False, index=True)
    
    # Identificação
    contract_number = db.Column(db.String(50), unique=True, nullable=False, index=True)
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text)
    
    # Tipo e status
    contract_type = db.Column(db.String(50))
    status = db.Column(db.String(32), default='draft', index=True)
    
    # Valores
    total_value = db.Column(db.Numeric(12, 2), nullable=False)
    paid_value = db.Column(db.Numeric(12, 2), default=0)
    balance = db.Column(db.Numeric(12, 2))
    
    # Datas
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date)
    signed_date = db.Column(db.Date)
    
    # Termos
    payment_terms = db.Column(db.Text)
    deliverables = db.Column(db.Text)
    terms_and_conditions = db.Column(db.Text)
    
    # Arquivos
    document_path = db.Column(db.String(500))
    document_filename = db.Column(db.String(255))
    
    # Contatos
    contact_person = db.Column(db.String(128))
    contact_email = db.Column(db.String(120))
    contact_phone = db.Column(db.String(20))
    
    # Metadata
    created_by_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos - CORRIGIDO
    project = db.relationship('Project', back_populates='project_contracts')
    client = db.relationship('Client', back_populates='client_contracts')
    creator = db.relationship('User', foreign_keys=[created_by_id], backref='created_contracts')
    invoices = db.relationship('Invoice', back_populates='contract', lazy=True)
    
    # Métodos
    def calculate_balance(self):
        """Calcula saldo do contrato"""
        self.balance = self.total_value - self.paid_value
        return self.balance
    
    def get_status_color(self):
        """Retorna cor do status para exibição"""
        colors = {
            'draft': 'secondary',
            'active': 'primary',
            'completed': 'success',
            'terminated': 'danger',
            'cancelled': 'warning'
        }
        return colors.get(self.status, 'secondary')
    
    def is_overdue(self):
        """Verifica se o contrato está vencido"""
        from datetime import date
        if self.end_date and self.status == 'active':
            return date.today() > self.end_date
        return False
    
    def __repr__(self):
        return f'<Contract {self.contract_number}: {self.title}>'


class Invoice(db.Model):
    """Faturas"""
    __tablename__ = 'invoices'
    
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False, index=True)
    client_id = db.Column(db.Integer, db.ForeignKey('clients.id'), nullable=False, index=True)
    contract_id = db.Column(db.Integer, db.ForeignKey('contracts.id'), index=True)
    
    # Identificação
    invoice_number = db.Column(db.String(50), unique=True, nullable=False, index=True)
    description = db.Column(db.Text)
    
    # Status
    status = db.Column(db.String(32), default='draft', index=True)
    
    # Valores
    subtotal = db.Column(db.Numeric(12, 2), nullable=False)
    tax_amount = db.Column(db.Numeric(12, 2), default=0)
    discount_amount = db.Column(db.Numeric(12, 2), default=0)
    total_amount = db.Column(db.Numeric(12, 2), nullable=False)
    paid_amount = db.Column(db.Numeric(12, 2), default=0)
    balance = db.Column(db.Numeric(12, 2))
    
    # Datas
    invoice_date = db.Column(db.Date, nullable=False)
    due_date = db.Column(db.Date, nullable=False)
    sent_date = db.Column(db.Date)
    paid_date = db.Column(db.Date)
    
    # Detalhes do pagamento
    payment_method = db.Column(db.String(50))
    payment_reference = db.Column(db.String(100))
    payment_notes = db.Column(db.Text)
    
    # Dados fiscais
    tax_rate = db.Column(db.Numeric(5, 2))
    tax_id = db.Column(db.String(50))
    
    # Anexos
    document_path = db.Column(db.String(500))
    receipt_path = db.Column(db.String(500))
    
    # Metadata
    created_by_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos - CORRIGIDO
    project = db.relationship('Project', back_populates='project_invoices')
    client = db.relationship('Client', back_populates='client_invoices')
    contract = db.relationship('Contract', back_populates='invoices')
    creator = db.relationship('User', foreign_keys=[created_by_id], backref='created_invoices')
    items = db.relationship('InvoiceItem', back_populates='invoice', lazy='dynamic', cascade='all, delete-orphan')
    
    # Métodos
    def calculate_totals(self):
        """Calcula totais da fatura baseado nos itens"""
        from sqlalchemy import func
        
        if self.items.count() > 0:
            subtotal = db.session.query(func.sum(InvoiceItem.total)).filter(
                InvoiceItem.invoice_id == self.id
            ).scalar() or 0
            
            self.subtotal = subtotal
        
        self.tax_amount = self.subtotal * (self.tax_rate / 100) if self.tax_rate else 0
        self.total_amount = self.subtotal + self.tax_amount - self.discount_amount
        self.balance = self.total_amount - self.paid_amount
        
        if self.paid_amount >= self.total_amount and self.status != 'paid':
            self.status = 'paid'
            self.paid_date = datetime.utcnow().date()
    
    def is_overdue(self):
        """Verifica se está vencida"""
        from datetime import date
        return self.due_date < date.today() and self.status not in ['paid', 'cancelled']
    
    def get_overdue_days(self):
        """Retorna dias de atraso"""
        from datetime import date
        if self.is_overdue():
            return (date.today() - self.due_date).days
        return 0
    
    def get_status_color(self):
        """Retorna cor do status"""
        colors = {
            'draft': 'secondary',
            'sent': 'info',
            'paid': 'success',
            'overdue': 'danger',
            'cancelled': 'warning'
        }
        return colors.get(self.status, 'secondary')
    
    def __repr__(self):
        return f'<Invoice {self.invoice_number}: {self.total_amount}>'


class InvoiceItem(db.Model):
    """Itens da fatura"""
    __tablename__ = 'invoice_items'
    
    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey('invoices.id'), nullable=False, index=True)
    
    # Descrição
    description = db.Column(db.String(255), nullable=False)
    details = db.Column(db.Text)
    
    # Quantidade e preço
    quantity = db.Column(db.Numeric(10, 2), nullable=False, default=1)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    unit_type = db.Column(db.String(20), default='unit')
    
    # Valores
    discount = db.Column(db.Numeric(5, 2), default=0)
    tax_rate = db.Column(db.Numeric(5, 2))
    
    # Relacionamento com tarefa (opcional)
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'))
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relacionamentos - CORRIGIDO
    task = db.relationship('Task', backref='task_invoice_items')
    invoice = db.relationship('Invoice', back_populates='items')
    
    # Propriedades
    @property
    def discount_amount(self):
        """Calcula valor do desconto"""
        base = self.quantity * self.unit_price
        return base * (self.discount / 100) if self.discount else 0
    
    @property
    def subtotal(self):
        """Calcula subtotal do item"""
        return self.quantity * self.unit_price
    
    @property
    def total(self):
        """Calcula total do item (com desconto)"""
        return self.subtotal - self.discount_amount
    
    @property
    def tax_amount(self):
        """Calcula imposto do item"""
        return self.total * (self.tax_rate / 100) if self.tax_rate else 0
    
    @property
    def total_with_tax(self):
        """Calcula total com imposto"""
        return self.total + self.tax_amount
    
    def __repr__(self):
        return f'<InvoiceItem {self.id}: {self.description[:30]}...>'


class Expense(db.Model):
    """Despesas do projeto"""
    __tablename__ = 'expenses'
    
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False, index=True)
    
    # Descrição
    description = db.Column(db.String(255), nullable=False)
    category = db.Column(db.String(50))
    receipt_number = db.Column(db.String(100))
    
    # Valores
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    tax_amount = db.Column(db.Numeric(10, 2), default=0)
    total_amount = db.Column(db.Numeric(10, 2), nullable=False)
    
    # Status
    status = db.Column(db.String(32), default='pending')
    payment_method = db.Column(db.String(50))
    
    # Datas
    expense_date = db.Column(db.Date, nullable=False)
    payment_date = db.Column(db.Date)
    
    # Responsáveis
    submitted_by_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    approved_by_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    paid_by_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Anexos
    receipt_path = db.Column(db.String(500))
    
    # Metadata
    notes = db.Column(db.Text)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos - CORRIGIDO
    project = db.relationship('Project', back_populates='expenses')
    submitted_by = db.relationship('User', foreign_keys=[submitted_by_id], backref='submitted_expenses')
    approved_by = db.relationship('User', foreign_keys=[approved_by_id], backref='approved_expenses')
    paid_by = db.relationship('User', foreign_keys=[paid_by_id], backref='paid_expenses')
    
    # Métodos
    def get_status_color(self):
        """Retorna cor do status"""
        colors = {
            'pending': 'warning',
            'approved': 'info',
            'reimbursed': 'success',
            'rejected': 'danger'
        }
        return colors.get(self.status, 'secondary')
    
    def approve(self, user):
        """Aprova a despesa"""
        self.status = 'approved'
        self.approved_by_id = user.id
        self.updated_at = datetime.utcnow()
    
    def reimburse(self, user, payment_date=None):
        """Marca como reembolsado"""
        self.status = 'reimbursed'
        self.paid_by_id = user.id
        self.payment_date = payment_date or datetime.utcnow().date()
        self.updated_at = datetime.utcnow()
    
    def __repr__(self):
        return f'<Expense {self.id}: {self.description[:30]}...>'