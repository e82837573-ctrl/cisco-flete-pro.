# Cisco Flete Pro 2.0

Interfaz Streamlit con alertas por descripción y SKU, distribución proporcional y conciliación con Decimal.

## Actualizar la aplicación publicada
1. Abre tu repositorio `e82837573-ctrl/cisco-flete-pro.` en GitHub.
2. Sustituye en la raíz `app.py` y `engine.py` por los archivos de este paquete. Conserva `requirements.txt`.
3. Pulsa **Commit changes**. Streamlit Community Cloud actualizará la aplicación.
4. Abre tu enlace `.streamlit.app` y prueba con datos autorizados.

## Límites
No consulta automáticamente Cisco.com ni una base de datos de SKU. Las alertas se basan en descripción y SKU; el tratamiento de intangibles requiere confirmación. Los PDF se procesan en servidores de Streamlit y necesitan autorización corporativa para documentos confidenciales.

## Investigación opcional con IA
En Streamlit > Manage app > Settings > Secrets añade, con autorización de TI:

    OPENAI_API_KEY = "tu_clave_privada"
    OPENAI_MODEL = "gpt-5.4"

No guardes claves en GitHub. Esta función envía SKU y descripción a OpenAI, usa búsqueda web y muestra hipótesis y enlaces para comprobación. **No valida automáticamente productos ni cambia el reparto**. Tiene coste por uso. Sin clave, la aplicación sigue funcionando en modo determinista.
