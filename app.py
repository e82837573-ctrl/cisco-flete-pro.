import streamlit as st
import pandas as pd
from decimal import Decimal as D
from engine import parse_pdf, distribute, classify, rnd

st.set_page_config(page_title="Cisco Flete Pro | Importaciones", page_icon="📦", layout="wide", initial_sidebar_state="collapsed")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');
:root {--navy:#102b46;--teal:#087f87;--blue:#1269b0;--muted:#64748b;--line:#dce7ef}
html,body,[class*="css"],.stApp {font-family:'DM Sans',sans-serif}
.stApp {background:linear-gradient(180deg,#f1f7fb 0,#f8fbfd 380px,#ffffff 900px);color:#20344b}
.block-container {max-width:1320px;padding-top:2rem;padding-bottom:4rem}
h1,h2,h3 {color:var(--navy);letter-spacing:-.035em}
p {line-height:1.55}
[data-testid="stMetric"] {background:#fff;border:1px solid var(--line);border-radius:18px;padding:17px 19px;box-shadow:0 8px 25px rgba(21,58,89,.045)}
[data-testid="stMetricLabel"] {color:#567087}
[data-testid="stMetricValue"] {color:#102f4d;font-weight:800}
[data-testid="stFileUploader"] {background:#fff;border:1px dashed #9abed2;border-radius:16px;padding:10px}
[data-testid="stDataFrame"] {border:1px solid #e0e9f0;border-radius:14px;overflow:hidden}
[data-testid="stExpander"] {background:white;border:1px solid var(--line);border-radius:14px;overflow:hidden}
.stButton button[kind="primary"],.stDownloadButton button {background:#087f87;color:white;border:0;border-radius:11px;font-weight:700;min-height:44px}
.stButton button:hover,.stDownloadButton button:hover {border-color:#087f87;color:#087f87}
.stSelectbox,.stMultiSelect,.stNumberInput,.stTextInput {border-radius:12px}
.hero {position:relative;background:linear-gradient(120deg,#0e2947 0%,#105577 55%,#0b8b8a 100%);color:white;border-radius:24px;padding:35px 40px 32px;margin-bottom:18px;box-shadow:0 16px 36px rgba(16,55,83,.16);overflow:hidden}
.hero:after {content:'';position:absolute;right:-70px;top:-130px;width:370px;height:370px;border-radius:50%;border:65px solid rgba(255,255,255,.055);pointer-events:none}
.hero .eyebrow {display:inline-block;background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.2);border-radius:50px;padding:5px 13px;font-size:12px;font-weight:800;letter-spacing:.09em;text-transform:uppercase}
.hero h1 {color:white;margin:12px 0 0;font-size:clamp(2rem,4vw,3.15rem);font-weight:800;letter-spacing:-.045em}
.hero p {color:#d7f0f4;margin:10px 0 0;font-size:1rem;max-width:720px}
.flow {display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:0 0 18px}
.flow div {background:#fff;border:1px solid #dfeaf1;border-radius:13px;padding:13px 15px;color:#466179;font-size:13px;font-weight:700;box-shadow:0 4px 14px rgba(20,60,90,.03)}
.flow b {display:inline-flex;align-items:center;justify-content:center;background:#e4f5f3;color:#087f87;width:27px;height:27px;border-radius:9px;margin-right:7px}
.step {font-size:1.22rem;font-weight:800;color:#153d58;margin-top:30px;margin-bottom:11px;padding:10px 0 10px 16px;border-left:5px solid #0b8b8a;letter-spacing:-.025em}
.note {background:#fff6e7;border:1px solid #f4dfbd;border-left:5px solid #e8a33e;padding:15px 18px;border-radius:12px;color:#755014;margin-top:16px}
.tip {background:#eaf7f6;border:1px solid #c9e7e3;border-radius:13px;padding:13px 18px;color:#165c5c;margin:12px 0 18px}
.footer {text-align:center;color:#73869a;font-size:12px;padding:32px 0 5px}
@media(max-width:800px){.flow{grid-template-columns:repeat(2,1fr)}.hero{padding:25px 22px}.block-container{padding-left:1rem;padding-right:1rem}}
</style>""", unsafe_allow_html=True)
st.markdown("""<div class="hero"><span class="eyebrow">IMPORTACIONES · HERRAMIENTA DE ANÁLISIS</span><h1>Cisco Flete Pro</h1><p>De la factura al resultado conciliado. Revisa artículos, documenta posibles licencias y distribuye el flete con trazabilidad.</p></div><div class="flow"><div><b>01</b> Cargar factura</div><div><b>02</b> Revisar productos</div><div><b>03</b> Asignar flete</div><div><b>04</b> Conciliar</div></div>""",unsafe_allow_html=True)
st.markdown('<div class="tip"><strong>Tu flujo, paso a paso.</strong> Los enlaces de investigación facilitan consultar cada SKU; la clasificación requiere evidencia y confirmación. Los importes se calculan por separado con precisión decimal.</div>',unsafe_allow_html=True)
with st.expander('🔎 ¿Cómo detecta posibles licencias? Lee esto antes de usarla'):
    st.markdown('''**Actualmente no busca productos en internet ni en Cisco Commerce.** Revisa el SKU y la descripción de la factura en busca de términos como `Licensed`, `License`, `Software`, `Subscription`, `Entitlement`, `Support`, `Service`, `SmartNet` y `DNA Essentials`.

- **Alerta**: significa *requiere verificación*, no que el artículo sea intangible.
- **Sin alerta textual**: tampoco garantiza que sea hardware físico.
- Una **Licensed Card** puede ser una tarjeta física con funcionalidad licenciada. Revisa *Physical Delivery*, SKU, documentación técnica y confirmación del equipo Cisco.
- Para incorporar consultas reales de productos se necesita una fuente autorizada (catálogo aprobado, fichas Cisco o API con permisos), y guardar evidencia por SKU. No inventamos resultados de búsqueda.''')
st.markdown('<div class="step">01 · Carga y validación de la factura</div>',unsafe_allow_html=True)
upload=st.file_uploader('Selecciona una factura Cisco en PDF',type=['pdf'],help='PDF con texto seleccionable. No subir facturas confidenciales sin autorización para el alojamiento en la nube.')
if upload is None:
    st.info('Selecciona un PDF para visualizar los artículos, las alertas y el cuadro de flete. No es necesario exportar a Excel.')
    st.stop()
try:data=parse_pdf(upload.getvalue())
except Exception as exc:
    st.error('No se pudo interpretar la factura con seguridad: '+str(exc))
    st.warning('Proceso detenido. No se distribuye flete si faltan líneas, si los subtotales no concilian o si el formato no es reconocido.')
    st.stop()
lines=data['lines']
st.success(f"Factura {data['invoice']} · {len(lines)} líneas reconocidas · subtotal original conciliado")
a,b,c=st.columns(3)
a.metric('Subtotal productos',f"USD {data['subtotal']:,.2f}")
b.metric('Flete',f"USD {data['freight']:,.2f}")
c.metric('Total factura',f"USD {data['total']:,.2f}")
st.markdown('<div class="step">02 · Revisión de artículos y licencias</div>',unsafe_allow_html=True)
review=[]
for x in lines:
    status,evidence=classify(x.sku,x.description)
    review.append({'Página':x.page,'Línea':x.line,'SKU':x.sku,'Descripción':x.description,'Cantidad':x.qty,'Unitario USD':float(x.unit),'Subtotal USD':float(x.subtotal),'Estado':status,'Motivo':evidence})
if any(x.alert for x in lines):st.warning('Hay artículos con indicios de licencia o servicio. Se incluyen en el cuadro, pero se excluyen inicialmente del prorrateo hasta revisión.')
st.dataframe(pd.DataFrame(review),hide_index=True,use_container_width=True,height=min(420,90+len(lines)*38))
st.markdown('<div class="step">02B · Investigación de SKU sin créditos de IA</div>',unsafe_allow_html=True)
st.caption('Búsqueda asistida en documentación pública de Cisco. Los enlaces abren búsquedas, no son resultados verificados. El estado se confirma manualmente con evidencia.')
import urllib.parse
from evidence import evidence_table, load_catalog, merge_catalog
catalog_file=st.file_uploader('Catálogo de SKU verificados (CSV opcional)',type=['csv'],key='catalog_file',help='Archivo de clasificaciones previamente aprobadas. Nunca contiene datos de facturas.')
try:catalog=load_catalog(catalog_file.getvalue()) if catalog_file else {}
except ValueError as exc:
    st.error(str(exc));catalog={}
research_rows=[]
for item in lines:
    q=urllib.parse.quote(f'site:cisco.com "{item.sku}"')
    q2=urllib.parse.quote(f'"{item.sku}" Cisco datasheet physical delivery license')
    saved=catalog.get(item.sku.upper(),{})
    research_rows.append({'SKU':item.sku,'Descripción factura':item.description,'Alerta automática':('Revisar' if item.alert else 'Sin alerta textual'),'Clasificación documentada':saved.get('clasificacion','SIN VERIFICAR'),'Fuente guardada':saved.get('fuente',''),'Buscar en Cisco':f'https://www.google.com/search?q={q}','Búsqueda ampliada':f'https://www.bing.com/search?q={q2}'})
st.dataframe(pd.DataFrame(research_rows),hide_index=True,use_container_width=True,column_config={'Buscar en Cisco':st.column_config.LinkColumn('Buscar en Cisco'),'Búsqueda ampliada':st.column_config.LinkColumn('Búsqueda ampliada'),'Fuente guardada':st.column_config.LinkColumn('Fuente guardada')})
st.markdown('**Guardar un producto investigado**')
with st.form('catalog_editor'):
    col1,col2,col3=st.columns([2,2,3])
    chosen_sku=col1.selectbox('SKU',options=[v.sku for v in lines])
    classification=col2.selectbox('Clasificación',['PENDIENTE','FISICO','INTANGIBLE','MIXTO'])
    evidence_url=col3.text_input('Enlace a la evidencia (https://...)')
    notes=st.text_area('Justificación y confirmación del responsable',placeholder='Ej.: ficha oficial Cisco indica tarjeta física. Confirmación de PM pendiente...')
    approver=st.text_input('Responsable que verificó',placeholder='Nombre o equipo responsable')
    save=st.form_submit_button('Guardar en catálogo descargable')
if save:
    try:
        catalog=merge_catalog(catalog,chosen_sku,classification,evidence_url,notes,approver)
        st.session_state['catalog_generated']=catalog
        st.success('Registro agregado al catálogo de esta sesión. Descarga el CSV para conservarlo.')
    except ValueError as exc:st.error(str(exc))
if 'catalog_generated' in st.session_state:
    catalog={**catalog,**st.session_state['catalog_generated']}
st.download_button('Descargar catálogo actualizado CSV',data=evidence_table(catalog),file_name='catalogo_cisco_verificado.csv',mime='text/csv')
st.warning('No clasifiques como intangible únicamente por “Licensed”. Un enlace de búsqueda no equivale a evidencia. Revisa el SKU exacto y documenta la fuente antes de aprobarlo.')
st.markdown('<div class="step">03 · Política de distribución</div>',unsafe_allow_html=True)
x,y,z=st.columns([2,1,1])
mode=x.selectbox('Criterio sugerido',['Top por precio unitario','Todos los elegibles','Cobertura del 80% del valor'],help='La selección es una propuesta, no una norma. Puedes modificarla.')
top=y.number_input('Número de artículos TOP',min_value=1,max_value=len(lines),value=min(3,len(lines)))
precision=z.selectbox('Decimales unitarios admitidos',[2,3,4,5,6],index=1)
include=st.checkbox('Considerar posibles licencias en la selección automática (solo con confirmación)',value=False)
eligible=[i for i,v in enumerate(lines) if include or not v.alert]
eligible.sort(key=lambda i:(lines[i].unit,lines[i].subtotal),reverse=True)
if mode=='Top por precio unitario':chosen=eligible[:top]
elif mode=='Todos los elegibles':chosen=eligible
else:
    threshold=sum((lines[i].subtotal for i in eligible),D(0))*D('.8')
    chosen=[];acc=D(0)
    for i in eligible:
        if acc>=threshold:break
        chosen.append(i);acc+=lines[i].subtotal
# Keep user modifications across ordinary reruns; reset when input invoice or selection policy changes.
policy=(upload.name,len(upload.getvalue()),data['invoice'],mode,top,include)
if st.session_state.get('policy')!=policy:
    st.session_state.pop('ai_findings',None)
    st.session_state.pop('research_skus',None)
    st.session_state['policy']=policy
    st.session_state['selected_skus']=sorted(chosen)
selected=st.multiselect('Artículos que recibirán flete',options=list(range(len(lines))),key='selected_skus',format_func=lambda i:f'{lines[i].sku} · {lines[i].description[:55]} · USD {lines[i].unit:,.2f}')
if not selected:st.error('Selecciona al menos un artículo.');st.stop()
if any(lines[i].alert for i in selected):st.error('⚠️ Incluiste posibles licencias. Requieren confirmación de su tratamiento antes de registrar el resultado.')
st.markdown('<div class="step">04 · Cuadro final de doble entrada</div>',unsafe_allow_html=True)
try:units,freight_diff,calculated=distribute(lines,data['freight'],selected,precision)
except Exception as exc:st.error(str(exc));st.stop()
records=[]
for i,v in enumerate(lines):
    adjusted=v.unit+units[i]
    records.append({'Ítem':v.sku,'Cantidad':v.qty,'Precio unitario original':float(v.unit),'Flete unitario':float(units[i]),'Nuevo precio unitario':float(adjusted),'Total ajustado':float(rnd(adjusted*v.qty)),'Revisión':('⚠️ Posible licencia' if v.alert else 'Sin alerta textual')})
frame=pd.DataFrame(records)
st.dataframe(frame,hide_index=True,use_container_width=True,height=min(600,100+len(lines)*40),column_config={
'Precio unitario original':st.column_config.NumberColumn(format='%.2f'),
'Flete unitario':st.column_config.NumberColumn(format=f'%.{precision}f'),
'Nuevo precio unitario':st.column_config.NumberColumn(format=f'%.{precision}f'),
'Total ajustado':st.column_config.NumberColumn(format='%.2f')})
difference=data['total']-calculated
m1,m2,m3=st.columns(3)
m1.metric('Flete asignado',f'USD {data["freight"]-freight_diff:,.{precision}f}')
m2.metric('Total ajustado',f'USD {calculated:,.2f}')
m3.metric('Diferencia',f'USD {difference:,.2f}')
if freight_diff==0 and difference==0:
    st.success('✅ CONCILIACIÓN MATEMÁTICA: diferencia USD 0,00 con la precisión seleccionada.')
else:
    st.error(f'❌ NO CONCILIA. Diferencia de flete USD {freight_diff:.{precision}f}; diferencia de factura USD {difference:.2f}. No registrar estos valores.')
st.markdown('<div class="note"><strong>Control obligatorio:</strong> que la diferencia sea cero no confirma que el reparto sea el aprobado por Intcomex ni que los artículos estén correctamente tratados como físicos o intangibles. Comprueba también la precisión que acepta TRAX.</div>',unsafe_allow_html=True)
with st.expander('Método de cálculo y casos especiales'):
    st.markdown('''- **Base:** subtotal de cada línea seleccionada = cantidad × precio unitario original.
- **Flete por línea:** flete total × subtotal de línea / suma de subtotales seleccionados.
- **Flete unitario:** flete por línea / cantidad. Se redondea a la precisión elegida y se intenta ajustar el residuo sin modificar el subtotal original.
- **Cantidad 1:** se puede asignar un ajuste de centavos más fácilmente.
- **Cantidad múltiple:** puede ser imposible alcanzar el total con 2 decimales. La app informa la diferencia, no la oculta.
- **Flete cero:** los precios permanecen iguales.
- **Impuestos, descuentos especiales, PDF escaneado, formato distinto o discrepancias:** la extracción se detiene para revisión.''')
st.markdown('<div class="footer">Cisco Flete Pro · Herramienta de apoyo para revisión documental · Validar antes de registrar en TRAX</div>',unsafe_allow_html=True)
