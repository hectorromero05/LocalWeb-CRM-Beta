# LocalWeb CRM Beta

LocalWeb CRM Beta es una herramienta gratuita y local para organizar prospectos, dar seguimiento comercial y generar cotizaciones básicas.

Funciona localmente en tu computadora. Usa Streamlit y guarda la información en `data/prospectos_demo.xlsx`.

## Qué incluye

- Dashboard simple
- Agregar prospectos
- Importar Excel/CSV
- Ver y editar prospectos
- Pipeline comercial
- Generador de cotizaciones
- Exportación limpia en Excel o CSV
- Configuración básica

## Qué no incluye

- No extrae datos automáticamente de plataformas externas.
- No automatiza mensajes.
- No incluye bases de datos de prospectos.
- No usa WhatsApp automático.
- No requiere GitHub.
- No requiere Vercel.
- No requiere APIs pagadas.
- No incluye publicación web.
- Usa datos ficticios de prueba.
- El usuario puede importar sus propios prospectos.

## Instalación

1. Instalar Python.
2. Ejecutar `instalar.bat`.
3. Ejecutar `iniciar.bat`.
4. Abrir `http://localhost:8501`.

También puedes iniciar manualmente con:

```bash
python -m streamlit run app.py
```

## Datos ficticios de prueba

Si no existe, la app crea automáticamente `data/prospectos_demo.xlsx` con prospectos ficticios. Estos negocios no son reales y solo sirven para probar la herramienta:

- Café Nube
- Tacos Cometa
- Mar Azul
- Pizza Brisa
- Barbería Prisma
- Clínica Horizonte
- Taller Meteoro
- Estudio Norte

## Diferencias con versión Pro

Versión Beta gratis:

- CRM simple
- Prospectos
- Pipeline
- Cotizaciones
- Exportación

Versión Pro:

- Generación de demos
- Plantillas web
- Publicación web
- Configuración personalizada
- Soporte e instalación

## Archivos principales

- `app.py`: app principal de Streamlit.
- `crm_utils.py`: funciones para datos, importación y guardado.
- `data/prospectos_demo.xlsx`: archivo CRM local.
- `requirements.txt`: dependencias mínimas.
- `instalar.bat`: instala dependencias.
- `iniciar.bat`: abre la app.
