import re
from dataclasses import dataclass
from decimal import Decimal as D, ROUND_HALF_UP
from math import gcd
import fitz

CENT=D('0.01')
def dec(x): return D(str(x).replace(',',''))
def rnd(x,p=2):return x.quantize(D(1).scaleb(-p),rounding=ROUND_HALF_UP)
@dataclass
class Line:
    line:str; sku:str; description:str; qty:int; unit:D; subtotal:D; page:int; alert:str

PAT=re.compile(r'^\s*(\d+(?:\.\d+)*)\s+([A-Z0-9][A-Z0-9=+./-]+)\s+(.+?)\s+(\d+)\s+(\d+)\s+([\d,]+\.\d{2})\s+[NY]\s+([\d,]+\.\d{2})\s+([\d,]+\.\d{2})\s+([\d,]+\.\d{2})\s+([\d,]+\.\d{2})\s*$',re.M)
WARN=re.compile(r'licen[cs]|software|subscription|entitlement|saas|support|service|renewal|maintenance|smartnet|dna[ -]?essentials|dna[ -]?advantage',re.I)
PHYSICAL=re.compile(r'physical delivery|hardware|chassis|card|module|power supply|transceiver',re.I)
def classify(sku,desc,context=''):
    reasons=[]
    if WARN.search(desc+' '+sku):reasons.append('Término de licencia/software/servicio en descripción o SKU')
    if PHYSICAL.search(desc):reasons.append('Indicio de equipo físico en descripción')
    if not reasons:return 'Sin alerta textual','Sin términos de alerta; no equivale a certificación de producto físico.'
    if reasons[0].startswith('Término'):
        return 'REVISAR POSIBLE LICENCIA', '; '.join(reasons)+'. Confirmar con Cisco/PM; no clasificar automáticamente como intangible.'
    return 'REVISAR NATURALEZA', '; '.join(reasons)+'. Confirmar naturaleza del producto.'

def parse_pdf(blob):
    doc=fitz.open(stream=blob,filetype='pdf'); pages=[p.get_text(sort=True) for p in doc]
    text='\n'.join(pages)
    if not text.strip():raise ValueError('El PDF no contiene texto seleccionable. Requiere OCR o revisión manual.')
    m=re.search(r'INVNUM\s*:\s*(\d+)',text) or re.search(r'\b(10\d{7})\b',text)
    if not m:raise ValueError('No se identificó el número de factura.')
    lines=[]
    for pn,page in enumerate(pages,1):
        for x in PAT.finditer(page):
            line,sku,desc,ordered,shipped,unit,taxrate,extended,tax,incl=x.groups()
            qty=int(shipped);price=dec(unit);sub=dec(extended)
            if qty<=0 or rnd(qty*price)!=sub:raise ValueError(f'Inconsistencia en {sku}: cantidad por precio no coincide.')
            if dec(tax)!=0 or dec(incl)!=sub:raise ValueError(f'{sku}: impuesto por línea, requiere revisión.')
            # Cisco imprime descripciones largas en la siguiente línea física del PDF.
            # Solo aceptar continuación inmediatamente después del renglón monetario.
            after=page[x.end():].splitlines()
            continuation=[]
            for raw in after[:3]:
                piece=raw.strip()
                if not piece: continue
                if re.match(r'(?i)^(SHIP/INSTALL|Physical Delivery|Serial|CLEI|Shipment|VID|Finance|Invoice|FREIGHT|\d+(?:\.\d+)*\s+[A-Z0-9])',piece): break
                if len(raw)-len(raw.lstrip()) < 4: break
                if re.search(r'\b[\d,]+\.\d{2}\b',piece): break
                continuation.append(piece)
            full_desc=' '.join([desc.strip()]+continuation)
            nearby='\n'.join(after[len(continuation):len(continuation)+8])
            delivery=bool(re.search(r'Physical Delivery(?:/Mandatory Attachment)?\s*:\s*Physical Delivery',nearby,re.I))
            status,reason=classify(sku,full_desc)
            if delivery and status=='REVISAR POSIBLE LICENCIA':reason+='; factura indica Physical Delivery (no resuelve por sí solo la naturaleza).'
            alert=status if status!='Sin alerta textual' else ''
            lines.append(Line(line,sku,full_desc,qty,price,sub,pn,alert))
    if not lines:raise ValueError('No se reconocieron líneas con el formato Cisco esperado.')
    if len(set((x.line,x.sku) for x in lines))!=len(lines):raise ValueError('Líneas duplicadas detectadas.')
    sum_pattern=re.compile(r'\b([\d,]+\.\d{2})\s+([\d,]+\.\d{2})\s+([\d,]+\.\d{2})\s+([\d,]+\.\d{2})\s+([\d,]+\.\d{2})\s*$',re.M)
    found=[]
    for x in sum_pattern.finditer(pages[-1]):
        duty,freight,subtotal,tax,total=map(dec,x.groups())
        if subtotal>0 and duty+freight+subtotal+tax==total:found.append((duty,freight,subtotal,tax,total))
    if len(found)!=1:raise ValueError('No se pudo identificar un único resumen final confiable.')
    duty,freight,subtotal,tax,total=found[0]
    if duty or tax:raise ValueError('Hay impuestos/aranceles adicionales: requiere revisión manual.')
    if sum((x.subtotal for x in lines),D(0))!=subtotal:raise ValueError('La suma de artículos no coincide con el subtotal: posible línea omitida.')
    return {'invoice':m.group(1),'lines':lines,'freight':freight,'subtotal':subtotal,'total':total}

def distribute(lines,freight,selected,precision):
    if not selected:raise ValueError('Selecciona al menos un artículo.')
    step=D(1).scaleb(-precision)
    base=sum((lines[i].subtotal for i in selected),D(0))
    if base<=0:raise ValueError('Base de distribución inválida.')
    values=[D(0)]*len(lines)
    for i in selected:values[i]=rnd(freight*lines[i].unit/base,precision)
    # Ajuste discreto: cada incremento del precio unitario afecta cantidad * 10^-precision.
    target=int(freight/step)
    current=sum(int(values[i]/step)*lines[i].qty for i in selected)
    residual=target-current
    if residual:
        states={0:(0,[])}
        for i in selected:
            next_states={}
            original=int(values[i]/step)
            for off in range(-min(30,original),31):
                for delta,(cost,changes) in states.items():
                    d=delta+off*lines[i].qty
                    if abs(d-residual)>250:continue
                    c=cost+abs(off)/max(float(lines[i].unit),1)
                    if d not in next_states or c<next_states[d][0]:next_states[d]=(c,changes+[(i,off)])
            states=next_states
        if residual in states:
            for i,off in states[residual][1]:values[i]+=off*step
    assigned=sum((values[i]*lines[i].qty for i in selected),D(0))
    total=sum((rnd(lines[i].qty*(lines[i].unit+values[i])) for i in range(len(lines))),D(0))
    return values,freight-assigned,total
