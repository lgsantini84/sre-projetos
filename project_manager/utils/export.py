# project_manager/utils/export.py
"""
Funções para exportação de dados
"""
import json
import csv
from io import BytesIO, StringIO
from datetime import datetime
from flask import send_file
import pandas as pd


def export_to_csv(data, filename=None):
    """Exporta dados para CSV"""
    if not data:
        return None
    
    output = StringIO()
    
    if isinstance(data, list) and len(data) > 0:
        # Extrair headers do primeiro dicionário
        headers = list(data[0].keys())
        
        writer = csv.DictWriter(output, fieldnames=headers)
        writer.writeheader()
        
        for row in data:
            # Converter valores para string
            cleaned_row = {}
            for key, value in row.items():
                if value is None:
                    cleaned_row[key] = ''
                elif isinstance(value, (dict, list)):
                    cleaned_row[key] = json.dumps(value, ensure_ascii=False)
                else:
                    cleaned_row[key] = str(value)
            writer.writerow(cleaned_row)
    
    output.seek(0)
    
    if filename:
        return send_file(
            BytesIO(output.getvalue().encode('utf-8')),
            mimetype='text/csv',
            as_attachment=True,
            download_name=filename
        )
    
    return output


def export_to_excel(data, sheet_name='Data', filename=None):
    """Exporta dados para Excel"""
    if isinstance(data, list):
        df = pd.DataFrame(data)
    elif isinstance(data, pd.DataFrame):
        df = data
    else:
        raise ValueError("Data must be a list of dicts or a pandas DataFrame")
    
    output = BytesIO()
    
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name=sheet_name, index=False)
    
    output.seek(0)
    
    if filename:
        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )
    
    return output


def export_to_json(data, filename=None):
    """Exporta dados para JSON"""
    output = BytesIO()
    
    if isinstance(data, str):
        json_data = data
    else:
        # Função para serializar datas
        def json_serializer(obj):
            if isinstance(obj, datetime):
                return obj.isoformat()
            raise TypeError(f"Type {type(obj)} not serializable")
        
        json_data = json.dumps(data, default=json_serializer, ensure_ascii=False, indent=2)
    
    output.write(json_data.encode('utf-8'))
    output.seek(0)
    
    if filename:
        return send_file(
            output,
            mimetype='application/json',
            as_attachment=True,
            download_name=filename
        )
    
    return output


def export_to_pdf(data, title='Relatório', filename=None):
    """Exporta dados para PDF"""
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors
    from reportlab.lib.units import inch
    
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    
    # Estilos personalizados
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=16,
        spaceAfter=30
    )
    
    # Conteúdo
    content = []
    
    # Título
    content.append(Paragraph(title, title_style))
    content.append(Spacer(1, 0.25*inch))
    
    # Data de geração
    date_str = datetime.now().strftime('%d/%m/%Y %H:%M')
    content.append(Paragraph(f"Gerado em: {date_str}", styles['Normal']))
    content.append(Spacer(1, 0.5*inch))
    
    # Tabela de dados
    if isinstance(data, list) and len(data) > 0:
        # Extrair headers do primeiro dicionário
        headers = list(data[0].keys())
        table_data = [headers]
        
        # Adicionar linhas
        for row in data:
            table_data.append([str(row.get(h, '')) for h in headers])
        
        # Criar tabela
        table = Table(table_data)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        content.append(table)
    
    # Construir PDF
    doc.build(content)
    buffer.seek(0)
    
    if filename:
        return send_file(
            buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=filename
        )
    
    return buffer


def format_data_for_export(data, format_type='json'):
    """Formata dados para exportação"""
    if format_type == 'json':
        return json.dumps(data, indent=2, ensure_ascii=False)
    elif format_type == 'csv':
        return export_to_csv(data)
    elif format_type == 'excel':
        return export_to_excel(data)
    elif format_type == 'pdf':
        return export_to_pdf(data)
    else:
        raise ValueError(f"Formato não suportado: {format_type}")


def get_export_formats():
    """Retorna formatos de exportação disponíveis"""
    return ['csv', 'excel', 'json', 'pdf']