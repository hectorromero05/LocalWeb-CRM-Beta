import io
import json
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import streamlit as st

from crm_utils import (
    ARCHIVO_EXCEL,
    COLUMNAS_EXPORTACION,
    ESTADOS_PIPELINE,
    NICHOS,
    asegurar_columnas,
    asegurar_excel,
    fusionar_registro,
    guardar_excel,
    normalizar_estado,
    preparar_registro,
    siguiente_id,
)

CONFIG_PATH = Path("config.json")
EXPORT_DIR = Path("exportaciones")

DEFAULT_CONFIG = {
    "usuario": "Mi Negocio",
    "archivo": ARCHIVO_EXCEL,
    "export_dir": str(EXPORT_DIR),
    "demo_mode": True,
}

COLUMNAS_TABLA = [
    "ID",
    "Nombre",
    "Nicho",
    "Telefono",
    "Canal",
    "Prioridad",
    "Estado",
    "Proximo_Seguimiento",
    "Valor_Estimado",
    "Notas",
]

ETIQUETAS_COLUMNAS = {
    "Telefono": "Teléfono",
    "Sitio_web": "Sitio web",
    "Proximo_Seguimiento": "Próximo seguimiento",
    "Valor_Estimado": "Valor estimado",
    "Fecha_Creacion": "Fecha creación",
}

CSS = """
<style>
    .block-container {padding-top: 1rem; padding-bottom: 1.25rem; max-width: 1220px;}
    h1 {font-size: 1.7rem !important; margin-bottom: .25rem;}
    h2, h3 {margin-top: .8rem;}
    [data-testid="stMetric"] {
        background: #f8fafc;
        border: 1px solid #e5e7eb;
        border-radius: 8px;
        padding: .5rem .65rem;
    }
    [data-testid="stMetricLabel"] {font-size: .78rem;}
    [data-testid="stMetricValue"] {font-size: 1.2rem;}
    div[data-testid="stVerticalBlockBorderWrapper"] {border-radius: 8px;}
</style>
"""


def row_value(row, column, default=""):
    value = row.get(column, default) if hasattr(row, "get") else default
    return "" if pd.isna(value) else value


def parse_date(value):
    if pd.isna(value) or not str(value).strip():
        return None
    parsed = pd.to_datetime(value, errors="coerce")
    return None if pd.isna(parsed) else parsed.date()


def load_config():
    if CONFIG_PATH.exists():
        try:
            return {**DEFAULT_CONFIG, **json.loads(CONFIG_PATH.read_text(encoding="utf-8"))}
        except json.JSONDecodeError:
            st.warning("config.json no es válido. Se usarán valores por defecto.")
    return DEFAULT_CONFIG.copy()


def save_config(config):
    CONFIG_PATH.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")


def load_prospectos():
    return asegurar_excel(ARCHIVO_EXCEL)


def _idx_por_id(df, prospecto_id):
    matches = df.index[df["ID"].astype(str) == str(prospecto_id)].tolist() if "ID" in df.columns else []
    return matches[0] if matches else None


def _serie_texto(df, column):
    return df.get(column, pd.Series("", index=df.index)).fillna("").astype(str)


def format_money(value):
    numero = pd.to_numeric(value, errors="coerce")
    if pd.isna(numero) or float(numero) == 0:
        return "$0"
    return f"${float(numero):,.0f}"


def metric_count(df, estado):
    return int(_serie_texto(df, "Estado").apply(normalizar_estado).eq(estado).sum())


def render_metrics(df):
    metricas = [
        ("Total prospectos", len(df)),
        ("Pendientes", metric_count(df, "Pendiente")),
        ("Contactados", metric_count(df, "Contactado")),
        ("Respondieron", metric_count(df, "Respondió")),
        ("Interesados", metric_count(df, "Interesado")),
        ("Cotizaciones enviadas", metric_count(df, "Cotización enviada")),
        ("Clientes", metric_count(df, "Cliente")),
        ("Perdidos", metric_count(df, "Perdido")),
    ]
    for col, (label, value) in zip(st.columns(4), metricas[:4]):
        col.metric(label, value)
    for col, (label, value) in zip(st.columns(4), metricas[4:]):
        col.metric(label, value)


def filtros_basicos(df, prefix="filtros"):
    c1, c2, c3, c4 = st.columns([1.4, 1, 1, 1])
    buscar = c1.text_input("Buscar", key=f"{prefix}_buscar")
    estado = c2.selectbox("Estado", ["Todos"] + ESTADOS_PIPELINE, key=f"{prefix}_estado")
    prioridad = c3.selectbox("Prioridad", ["Todas", "Alta", "Media", "Baja"], key=f"{prefix}_prioridad")
    nichos = ["Todos"] + sorted([x for x in _serie_texto(df, "Nicho").unique() if x])
    nicho = c4.selectbox("Nicho", nichos, key=f"{prefix}_nicho")

    filtered = df.copy()
    if buscar:
        mask = filtered.astype(str).apply(lambda col: col.str.contains(buscar, case=False, na=False)).any(axis=1)
        filtered = filtered[mask]
    if estado != "Todos":
        filtered = filtered[_serie_texto(filtered, "Estado").apply(normalizar_estado) == estado]
    if prioridad != "Todas":
        filtered = filtered[_serie_texto(filtered, "Prioridad") == prioridad]
    if nicho != "Todos":
        filtered = filtered[_serie_texto(filtered, "Nicho") == nicho]
    return filtered


def render_pipeline(df):
    st.subheader("Pipeline")
    filas_pipeline = [
        ["Pendiente", "Contactado", "Respondió", "Interesado", "Cotización enviada"],
        ["Negociación", "Cliente", "Perdido", "Pospuesto"],
    ]
    estados_normalizados = _serie_texto(df, "Estado").apply(normalizar_estado) if not df.empty else pd.Series(dtype=str)

    for estados in filas_pipeline:
        cols = st.columns(len(estados), gap="medium")
        for col, estado in zip(cols, estados):
            subset = df[estados_normalizados == estado] if not df.empty else df
            with col:
                st.metric(estado, len(subset))
                for idx, row in subset.head(2).iterrows():
                    with st.container(border=True):
                        st.markdown(f"**{row_value(row, 'Nombre', 'Sin nombre')}**")
                        st.caption(f"Estado: {normalizar_estado(row_value(row, 'Estado'))}")
                        st.caption(f"Prioridad: {row_value(row, 'Prioridad') or 'Media'}")
                        st.caption(f"Próximo seguimiento: {row_value(row, 'Proximo_Seguimiento') or 'Sin fecha'}")
                        st.caption(f"Valor estimado: {format_money(row_value(row, 'Valor_Estimado'))}")
                if len(subset) > 2:
                    st.caption(f"+{len(subset) - 2} más")


def render_table_editor(df, filtered, key):
    tabla = filtered[[c for c in COLUMNAS_TABLA if c in filtered.columns]].copy()
    edited = st.data_editor(
        tabla,
        hide_index=True,
        use_container_width=True,
        disabled=["ID"],
        column_config={
            "Estado": st.column_config.SelectboxColumn("Estado", options=ESTADOS_PIPELINE),
            "Telefono": st.column_config.TextColumn("Teléfono"),
            "Proximo_Seguimiento": st.column_config.TextColumn("Próximo seguimiento"),
            "Prioridad": st.column_config.SelectboxColumn("Prioridad", options=["Alta", "Media", "Baja"]),
            "Valor_Estimado": st.column_config.NumberColumn("Valor estimado", min_value=0, step=500),
        },
        key=key,
    )
    cambios = 0
    for _, edited_row in edited.iterrows():
        idx = _idx_por_id(df, edited_row.get("ID"))
        if idx is None:
            continue
        for column in COLUMNAS_TABLA:
            if column == "ID" or column not in edited_row:
                continue
            old = "" if pd.isna(df.at[idx, column]) else df.at[idx, column]
            new = "" if pd.isna(edited_row[column]) else edited_row[column]
            if str(old) != str(new):
                df.at[idx, column] = normalizar_estado(new) if column == "Estado" else new
                cambios += 1
    if cambios:
        guardar_excel(df, ARCHIVO_EXCEL)
        st.success(f"{cambios} cambio(s) guardado(s).")
        st.rerun()


def render_detalle(df, filtered):
    st.subheader("Detalle rápido")
    if filtered.empty:
        st.info("No hay prospectos con los filtros actuales.")
        return
    options = [f"{row.ID} - {row.Nombre}" for row in filtered[["ID", "Nombre"]].itertuples(index=False)]
    selected = st.selectbox("Prospecto", options)
    prospecto_id = selected.split(" - ", 1)[0]
    idx = _idx_por_id(df, prospecto_id)
    row = df.loc[idx]

    with st.form(f"detalle_{prospecto_id}"):
        c1, c2, c3 = st.columns(3)
        estado = c1.selectbox(
            "Estado",
            ESTADOS_PIPELINE,
            index=ESTADOS_PIPELINE.index(normalizar_estado(row_value(row, "Estado"))),
        )
        prioridad = c2.selectbox(
            "Prioridad",
            ["Alta", "Media", "Baja"],
            index=["Alta", "Media", "Baja"].index(row_value(row, "Prioridad") or "Media"),
        )
        valor = c3.number_input("Valor estimado", min_value=0.0, value=float(row_value(row, "Valor_Estimado") or 0), step=500.0)
        c1, c2 = st.columns(2)
        proximo = c1.date_input("Próximo seguimiento", value=parse_date(row_value(row, "Proximo_Seguimiento")) or date.today())
        canal = c2.text_input("Canal", str(row_value(row, "Canal")))
        notas = st.text_area("Notas", str(row_value(row, "Notas")), height=90)
        if st.form_submit_button("Guardar detalle", type="primary"):
            df.at[idx, "Estado"] = estado
            df.at[idx, "Prioridad"] = prioridad
            df.at[idx, "Valor_Estimado"] = valor
            df.at[idx, "Proximo_Seguimiento"] = proximo.isoformat() if proximo else ""
            df.at[idx, "Canal"] = canal
            df.at[idx, "Notas"] = notas
            guardar_excel(df, ARCHIVO_EXCEL)
            st.success("Detalle guardado.")
            st.rerun()


def propuesta_texto(row, precio, tiempo, condiciones):
    nombre = row_value(row, "Nombre", "tu negocio")
    condiciones_txt = condiciones.strip() or "Para iniciar se confirma alcance, materiales disponibles y forma de pago."
    return f"""Hola, {nombre}.

Te comparto una propuesta sencilla para apoyar la presencia digital de tu negocio.

Incluye:
- Página web informativa de una sección
- Información del negocio
- Servicios o menú básico
- Botón de contacto
- Ubicación o datos generales
- Diseño adaptable a celular

Precio estimado:
${precio:,.0f} MXN

Tiempo de entrega:
{tiempo}

Condiciones:
{condiciones_txt}

La idea es que tus clientes puedan encontrar rápidamente la información más importante de tu negocio y contactarte con facilidad.

Quedo atento por si te interesa avanzar o ajustar la propuesta.
"""


def excel_bytes(df):
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Prospectos")
    output.seek(0)
    return output.getvalue()


def guardar_exportacion(df, extension):
    EXPORT_DIR.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = EXPORT_DIR / f"localweb_prospectos_{timestamp}.{extension}"
    if extension == "xlsx":
        df.to_excel(path, index=False)
    else:
        df.to_csv(path, index=False, encoding="utf-8-sig")
    return path


st.set_page_config(page_title="LocalWeb CRM Beta", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)
st.title("LocalWeb CRM Beta")
st.caption("CRM simple para organizar prospectos y generar cotizaciones.")

section = st.sidebar.radio(
    "Menú",
    [
        "Dashboard",
        "Agregar prospecto",
        "Importar Excel/CSV",
        "Ver prospectos",
        "Pipeline",
        "Generar cotización",
        "Exportar",
        "Configuración",
    ],
)

if section == "Dashboard":
    df = load_prospectos()
    render_metrics(df)
    st.subheader("Seguimientos")
    hoy = date.today()
    pendientes = df[df["Proximo_Seguimiento"].apply(lambda value: (parse_date(value) or date.max) <= hoy)]
    if pendientes.empty:
        st.success("No hay seguimientos vencidos para hoy.")
    else:
        st.dataframe(pendientes[COLUMNAS_TABLA].rename(columns=ETIQUETAS_COLUMNAS), use_container_width=True, hide_index=True)
    render_pipeline(df)

elif section == "Agregar prospecto":
    st.header("Agregar prospecto")
    df = load_prospectos()
    with st.form("nuevo_prospecto"):
        c1, c2, c3 = st.columns(3)
        nombre = c1.text_input("Nombre del negocio *")
        nicho = c2.selectbox("Nicho", [""] + NICHOS)
        telefono = c3.text_input("Teléfono")

        c1, c2, c3 = st.columns(3)
        canal = c1.text_input("Canal de contacto")
        sitio = c2.text_input("Sitio web")
        prioridad = c3.selectbox("Prioridad", ["Alta", "Media", "Baja"], index=1)

        c1, c2 = st.columns(2)
        estado = c1.selectbox("Estado", ESTADOS_PIPELINE, index=0, disabled=True)
        valor = c2.number_input("Valor estimado", min_value=0.0, step=500.0)

        proximo = st.date_input("Próximo seguimiento", value=date.today())
        notas = st.text_area("Notas")

        if st.form_submit_button("Guardar prospecto", type="primary"):
            if not nombre.strip():
                st.warning("El nombre del negocio es obligatorio.")
            else:
                registro = preparar_registro(
                    {
                        "Nombre": nombre,
                        "Nicho": nicho,
                        "Telefono": telefono,
                        "Canal": canal,
                        "Sitio_web": sitio,
                        "Prioridad": prioridad,
                        "Estado": estado or "Pendiente",
                        "Notas": notas,
                        "Valor_Estimado": valor,
                        "Proximo_Seguimiento": proximo.isoformat() if proximo else "",
                    },
                    siguiente_id(df),
                )
                registro["Estado"] = "Pendiente"
                df, nuevo = fusionar_registro(df, registro)
                guardar_excel(df, ARCHIVO_EXCEL)
                st.success("Prospecto guardado." if nuevo else "Prospecto actualizado por coincidencia.")
                st.rerun()

elif section == "Importar Excel/CSV":
    st.header("Importar Excel/CSV")
    uploaded = st.file_uploader("Archivo", type=["xlsx", "xls", "csv"])
    if uploaded:
        if uploaded.name.lower().endswith(".csv"):
            incoming = pd.read_csv(uploaded)
        else:
            incoming = pd.read_excel(uploaded)
        st.dataframe(incoming.head(20), use_container_width=True, hide_index=True)
        if st.button("Importar filas", type="primary"):
            df = load_prospectos()
            nuevos = 0
            for _, row in incoming.iterrows():
                datos = {col: row.get(col, "") for col in incoming.columns}
                normalizados = {str(col).lower().strip(): row.get(col, "") for col in incoming.columns}
                datos["Nombre"] = datos.get("Nombre") or normalizados.get("nombre") or normalizados.get("negocio") or normalizados.get("business") or ""
                datos["Nicho"] = datos.get("Nicho") or normalizados.get("nicho") or normalizados.get("categoria") or ""
                datos["Telefono"] = datos.get("Telefono") or normalizados.get("telefono") or normalizados.get("teléfono") or normalizados.get("phone") or ""
                datos["Canal"] = datos.get("Canal") or normalizados.get("canal de contacto") or ""
                datos["Sitio_web"] = datos.get("Sitio_web") or normalizados.get("sitio web") or normalizados.get("web") or ""
                datos["Prioridad"] = datos.get("Prioridad") or normalizados.get("prioridad") or "Media"
                datos["Estado"] = datos.get("Estado") or "Pendiente"
                datos["Proximo_Seguimiento"] = datos.get("Proximo_Seguimiento") or normalizados.get("proximo seguimiento") or normalizados.get("próximo seguimiento") or ""
                datos["Valor_Estimado"] = datos.get("Valor_Estimado") or normalizados.get("valor estimado") or 0
                datos["Notas"] = datos.get("Notas") or normalizados.get("notas") or ""
                if not str(datos["Nombre"]).strip():
                    continue
                df, creado = fusionar_registro(df, preparar_registro(datos, siguiente_id(df)))
                nuevos += int(creado)
            guardar_excel(asegurar_columnas(df), ARCHIVO_EXCEL)
            st.success(f"Importación lista. Prospectos agregados: {nuevos}.")
            st.rerun()

elif section == "Ver prospectos":
    st.header("Ver prospectos")
    df = load_prospectos()
    filtered = filtros_basicos(df, "ver")
    st.caption(f"Mostrando {len(filtered)} de {len(df)} prospectos")
    render_table_editor(df, filtered, "ver_editor")
    render_detalle(df, filtered)

elif section == "Pipeline":
    df = load_prospectos()
    render_metrics(df)
    render_pipeline(df)

elif section == "Generar cotización":
    st.header("Generar cotización")
    df = load_prospectos()
    if df.empty:
        st.info("No hay prospectos guardados.")
    else:
        options = [f"{row.ID} - {row.Nombre}" for row in df[["ID", "Nombre"]].itertuples(index=False)]
        selected = st.selectbox("Prospecto", options)
        id_prospecto = selected.split(" - ", 1)[0]
        idx = _idx_por_id(df, id_prospecto)
        row = df.loc[idx]
        c1, c2 = st.columns(2)
        precio_base = float(row_value(row, "Valor_Estimado") or 8500)
        precio = c1.number_input("Precio editable MXN", min_value=0.0, value=precio_base, step=500.0)
        tiempo = c2.text_input("Tiempo estimado", "3 a 5 días hábiles")
        condiciones = st.text_area("Condiciones", "50% de anticipo y 50% contra entrega.")

        texto = propuesta_texto(row, precio, tiempo, condiciones)
        st.markdown("### Texto copiable")
        st.text_area("Cotización", texto, height=390)
        if st.button("Marcar como cotización enviada"):
            df.at[idx, "Estado"] = "Cotización enviada"
            guardar_excel(df, ARCHIVO_EXCEL)
            st.success("Prospecto actualizado.")

elif section == "Exportar":
    st.header("Exportar")
    df = load_prospectos()
    filtered = filtros_basicos(df, "exportar")
    limpio = filtered[[c for c in COLUMNAS_EXPORTACION if c in filtered.columns]].copy()
    st.caption(f"Se exportarán {len(limpio)} registros.")
    c1, c2 = st.columns(2)
    with c1:
        st.download_button(
            "Descargar Excel limpio",
            excel_bytes(limpio),
            "localweb_prospectos.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )
        if st.button("Guardar Excel en exportaciones", use_container_width=True):
            st.success(f"Excel guardado: {guardar_exportacion(limpio, 'xlsx')}")
    with c2:
        csv = limpio.to_csv(index=False).encode("utf-8-sig")
        st.download_button("Descargar CSV limpio", csv, "localweb_prospectos.csv", "text/csv", use_container_width=True)
        if st.button("Guardar CSV en exportaciones", use_container_width=True):
            st.success(f"CSV guardado: {guardar_exportacion(limpio, 'csv')}")

elif section == "Configuración":
    st.header("Configuración")
    config = load_config()
    with st.form("config_form"):
        usuario = st.text_input("Nombre del usuario o negocio", config.get("usuario", "Mi Negocio"))
        archivo = st.text_input("Archivo CRM usado", ARCHIVO_EXCEL, disabled=True)
        export_dir = st.text_input("Carpeta de exportaciones", config.get("export_dir", str(EXPORT_DIR)))
        demo_mode = st.checkbox("Datos ficticios activados/desactivados", value=bool(config.get("demo_mode", True)))

        if st.form_submit_button("Guardar configuración", type="primary"):
            config.update(
                {
                    "usuario": usuario,
                    "archivo": archivo,
                    "export_dir": export_dir,
                    "demo_mode": demo_mode,
                }
            )
            save_config(config)
            st.success(f"Configuración guardada en {CONFIG_PATH}")
