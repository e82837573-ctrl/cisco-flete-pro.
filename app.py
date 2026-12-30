import streamlit as st
import pandas as pd
from decimal import Decimal as D
from engine import parse_pdf,distribute,dec,rnd

st.set_page_config(page_title='Cisco Flete Pro',page_icon='📦',layout='wide')
st.markdown('''<style>.block-container{padding-top:2rem}.stMetric{background:#f1f6fb;padding:12px;border-radius:10px}</style>''',unsafe_allow_html=True)
st.title('📦 Cisco Flete Pro')
st.caption('Factura PDF → revisión de artículos y licencias → prorrateo de flete → cuadro final. Sin Excel obligatorio.')
st.info('El cálculo es una propuesta para revisión. “Licensed” no demuestra por sí solo que un artículo sea intangible. No se envían registros a TRAX ni ECUAPASS.')
file=st.file_uploader('1. Selecciona la factura Cisco (PDF con texto seleccionable)',type=['pdf'])
if not file:
    st.write('Sube una factura para obtener la tabla con código, cantidad, precio original, flete unitario, precio nuevo y total.')
    st.stop()
try:
    data=parse_pdf(file.getvalue())
except Exception as e:
    st.error('No se pudo extraer con seguridad: '+str(e))
    st.warning('No se realizará un reparto basado en datos incompletos. Comprueba el PDF o envíalo a Copilot para revisión.')
    st.stop()
lines=data['lines'];st.success(f"Factura {data['invoice']} | {len(lines)} líneas reconocidas | subtotal y total documental conciliados")
a,b,c=st.columns(3)
a.metric('Subtotal mercancías',f"${data['subtotal']:,.2f}")
b.metric('Flete',f"${data['freight']:,.2f}")
c.metric('Total factura',f"${data['total']:,.2f}")
if any(x.alert for x in lines):
    st.warning('⚠️ Se encontraron posibles licencias/servicios. Confirma con Cisco o el PM antes de decidir si se importan físicamente o se gestionan como intangibles.')
with st.expander('Ver datos originales extraídos y página de respaldo',expanded=False):
    st.dataframe(pd.DataFrame([{'Página':x.page,'Línea':x.line,'SKU':x.sku,'Descripción':x.description,'Cantidad':x.qty,'Unitario':float(x.unit),'Subtotal':float(x.subtotal),'Alerta':x.alert or 'Sin alerta textual'} for x in lines]),hide_index=True,use_container_width=True)
st.subheader('2. Elige qué artículos reciben flete')
col1,col2,col3=st.columns(3)
mode=col1.selectbox('Criterio sugerido',['Top por precio unitario','Todos los elegibles','Cobertura del 80% del valor'])
top=col2.number_input('Número de artículos TOP',min_value=1,max_value=max(1,len(lines)),value=min(3,len(lines)))
precision=col3.selectbox('Decimales permitidos por el sistema',[2,3,4,5,6],index=1)
include=st.checkbox('Incluir posibles licencias en la selección inicial (solo si se confirma su tratamiento)',value=False)
eligible=[i for i,x in enumerate(lines) if include or not x.alert]
eligible.sort(key=lambda i:(lines[i].unit,lines[i].subtotal),reverse=True)
if mode=='Top por precio unitario':selected=set(eligible[:top])
elif mode=='Todos los elegibles':selected=set(eligible)
else:
    selected=set();threshold=sum((lines[i].subtotal for i in eligible),D(0))*D('.8');acc=D(0)
    for i in eligible:
        if acc>=threshold:break
        selected.add(i);acc+=lines[i].subtotal
choices=st.multiselect('Artículos seleccionados (puedes agregar o quitar)',options=list(range(len(lines))),default=sorted(selected),format_func=lambda i:f'{lines[i].sku} | {lines[i].description[:55]} | ${lines[i].unit:,.2f}')
if not choices:
    st.error('Selecciona al menos un artículo.');st.stop()
if any(lines[i].alert for i in choices):st.error('Atención: seleccionaste artículos con alerta de posible licencia. Requieren confirmación humana.')
st.subheader('3. Cuadro de distribución')
try:units,fdiff,calc_total=distribute(lines,data['freight'],choices,precision)
except Exception as e:st.error(str(e));st.stop()
result=[]
for i,x in enumerate(lines):
    new=x.unit+units[i]
    result.append({'Ítem':x.sku,'Descripción':x.description,'Cantidad':x.qty,'Precio unitario original':float(x.unit),'Flete unitario':float(units[i]),'Nuevo precio unitario':float(new),'Total ajustado':float(rnd(new*x.qty)),'Estado':('⚠️ Revisar licencia' if x.alert else 'Sin alerta textual')})
view=pd.DataFrame(result)
st.dataframe(view,hide_index=True,use_container_width=True,column_config={'Precio unitario original':st.column_config.NumberColumn(format='$%.2f'),'Flete unitario':st.column_config.NumberColumn(format=f'$%.{precision}f'),'Nuevo precio unitario':st.column_config.NumberColumn(format=f'$%.{precision}f'),'Total ajustado':st.column_config.NumberColumn(format='$%.2f')})
difference=data['total']-calc_total
x,y,z=st.columns(3)
x.metric('Flete asignado',f"${data['freight']-fdiff:,.{precision}f}")
y.metric('Total ajustado',f'${calc_total:,.2f}')
z.metric('Diferencia factura',f'${difference:,.2f}')
if fdiff==0 and difference==0:st.success('✅ Cuadra matemáticamente con la precisión elegida. Aún requiere revisar licencias y la política interna de prorrateo.')
else:st.error(f'❌ NO CUADRA. Diferencia de flete: ${fdiff:.{precision}f}. No fuerces el resultado. Prueba otra precisión o selección, según lo que permita TRAX.')
st.caption('La selección de ítems caros es un criterio operativo propuesto, no una regla aduanera. Si un precio unitario necesita más decimales de los admitidos, el programa lo señala.')
