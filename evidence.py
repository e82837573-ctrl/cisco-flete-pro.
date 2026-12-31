"""Evidence catalog: no invoice or customer data is stored."""
import csv,io
from datetime import date
from urllib.parse import urlparse
FIELDS=['sku','clasificacion','fuente','justificacion','responsable','fecha']
def load_catalog(data):
    try:
        text=data.decode('utf-8-sig')
        reader=csv.DictReader(io.StringIO(text))
        if not set(FIELDS).issubset(reader.fieldnames or []):raise ValueError('El CSV no tiene las columnas requeridas: '+', '.join(FIELDS))
        rows={}
        for row in reader:
            sku=row.get('sku','').strip().upper()
            if sku:rows[sku]={k:row.get(k,'').strip() for k in FIELDS}
        return rows
    except UnicodeError:raise ValueError('El catálogo debe ser CSV UTF-8.')
def merge_catalog(catalog,sku,classification,url,notes,approver):
    if not sku or classification=='PENDIENTE':raise ValueError('Elige un SKU y una clasificación confirmada.')
    if not notes.strip() or not approver.strip():raise ValueError('Escribe justificación y responsable de la revisión.')
    parsed=urlparse(url)
    if parsed.scheme!='https' or not parsed.netloc:raise ValueError('Incluye un enlace HTTPS de evidencia verificable.')
    result=dict(catalog)
    result[sku.upper()]={'sku':sku.upper(),'clasificacion':classification,'fuente':url,'justificacion':notes.strip()[:1500],'responsable':approver.strip()[:100],'fecha':date.today().isoformat()}
    return result
def evidence_table(catalog):
    output=io.StringIO();writer=csv.DictWriter(output,fieldnames=FIELDS);writer.writeheader()
    for row in sorted(catalog.values(),key=lambda x:x['sku']):writer.writerow({k:row.get(k,'') for k in FIELDS})
    return output.getvalue().encode('utf-8-sig')
