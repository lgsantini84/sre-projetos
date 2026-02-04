"""
Arquivo simplificado para executar a aplicação
"""
import os
import sys

# Adicionar diretório atual ao path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from project_manager import create_app

# Criar a aplicação Flask
app = create_app()

if __name__ == '__main__':
    # Criar diretórios necessários
    directories = ['logs', 'backups', 'static/uploads/avatars', 'static/uploads/documents']
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
    
    print("🚀 Project Manager TI")
    print("🌐 Servidor iniciado em http://localhost:5000")
    print("📁 Diretórios verificados/criados")
    print("\nPressione CTRL+C para sair")
    
    app.run(host='0.0.0.0', port=5000, debug=True)