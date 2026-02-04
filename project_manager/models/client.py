"""
Modelo de clientes - CORRIGIDO
"""
from datetime import datetime
from project_manager.extensions import db

class Client(db.Model):
    """Modelo de cliente"""
    __tablename__ = 'clients'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Informações básicas
    name = db.Column(db.String(255), nullable=False, index=True)
    code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    company_name = db.Column(db.String(255))
    tax_id = db.Column(db.String(50))
    email = db.Column(db.String(120))
    phone = db.Column(db.String(20))
    
    # Endereço
    address = db.Column(db.String(255))
    city = db.Column(db.String(100))
    state = db.Column(db.String(50))
    zip_code = db.Column(db.String(20))
    country = db.Column(db.String(100), default='Brasil')
    
    # Status
    status = db.Column(db.String(32), default='active')
    client_type = db.Column(db.String(50))
    
    # Contato principal
    contact_person = db.Column(db.String(128))
    contact_position = db.Column(db.String(100))
    contact_email = db.Column(db.String(120))
    contact_phone = db.Column(db.String(20))
    
    # Informações financeiras
    payment_terms = db.Column(db.String(100))
    credit_limit = db.Column(db.Numeric(12, 2))
    balance = db.Column(db.Numeric(12, 2), default=0)
    
    # Notas
    notes = db.Column(db.Text)
    
    # Metadata
    created_by_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos - CORRIGIDO: mudando nomes para evitar conflitos
    created_by = db.relationship('User', backref='created_clients')
    client_contracts = db.relationship('Contract', back_populates='client', lazy=True)
    client_invoices = db.relationship('Invoice', back_populates='client', lazy=True)
    
    def __repr__(self):
        return f'<Client {self.code}: {self.name}>'