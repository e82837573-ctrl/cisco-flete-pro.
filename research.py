"""Optional evidence assistant. Never sends invoice PDFs, prices, quantities, customers."""
import json,re

def investigate(items, api_key, model='gpt-5.4'):
    from openai import OpenAI
    client=OpenAI(api_key=api_key,timeout=75,max_retries=1)
    payload=[{'sku':sku[:90],'description':desc[:220]} for sku,desc in items]
    prompt='''Investiga productos Cisco por SKU exacto usando búsqueda web. No infieras que un artículo es intangible por "Licensed" ni físico por "Card". Prioriza fichas y documentación oficial de cisco.com y developer.cisco.com. Si no encuentras evidencia exacta, estado INDETERMINADO. Nunca inventes URL ni afirmes que un servicio está incluido o separado sin prueba. Responde en español en formato JSON sin markdown: {"items":[{"sku":"...","tipo_sugerido":"FISICO|INTANGIBLE|MIXTO|INDETERMINADO","justificacion":"...","fuentes":["https://..."],"requiere_confirmacion":true}],"recomendacion_prorrateo":"..."}. Solo usa los SKU enviados. Para recomendar prorrateo recuerda que los artículos de alto precio unitario suelen priorizarse, pero no decides la política ni el monto. No hay precios ni factura en esta solicitud.'''
    response=client.responses.create(model=model,tools=[{'type':'web_search'}],input=[{'role':'system','content':prompt},{'role':'user','content':json.dumps(payload,ensure_ascii=False)}])
    text=response.output_text.strip()
    if text.startswith('```'):
        text=re.sub(r'^```(?:json)?\s*|\s*```$','',text)
    try:
        obj=json.loads(text)
        if not isinstance(obj,dict) or not isinstance(obj.get('items'),list):raise ValueError('Formato de investigación inválido')
        known={sku for sku,_ in items};clean=[]
        for row in obj['items']:
            if not isinstance(row,dict) or row.get('sku') not in known:continue
            sources=[url for url in row.get('fuentes',[]) if isinstance(url,str) and url.startswith('https://') and len(url)<500]
            kind=row.get('tipo_sugerido','INDETERMINADO')
            if kind not in ('FISICO','INTANGIBLE','MIXTO','INDETERMINADO'):kind='INDETERMINADO'
            clean.append({'SKU':row['sku'],'Hipótesis IA':kind,'Explicación':str(row.get('justificacion',''))[:1200],'Enlaces para comprobar': '\n'.join(sources[:5]),'Estado':'PENDIENTE DE VALIDACIÓN HUMANA'})
        return clean,str(obj.get('recomendacion_prorrateo',''))[:1600]
    except (ValueError,TypeError,KeyError):
        return [],'La IA devolvió una respuesta no estructurada. No se aplicaron conclusiones. '+text[:700]
