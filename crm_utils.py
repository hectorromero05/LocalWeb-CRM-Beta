from datetime import datetime
from pathlib import Path
import re
import unicodedata

import pandas as pd

DATA_DIR = Path("data")
ARCHIVO_EXCEL = str(DATA_DIR / "prospectos_demo.xlsx")

ESTADOS_PIPELINE = [
    "Pendiente",
    "Contactado",
    "Respondió",
    "Interesado",
    "Cotización enviada",
    "Negociación",
    "Cliente",
    "Perdido",
    "Pospuesto",
]

NICHOS = [
    "cafetería",
    "taquería",
    "mariscos",
    "pizzería",
    "barbería",
    "clínica",
    "dentista",
    "estética",
    "gimnasio",
    "taller mecánico",
    "florería",
    "escuela",
    "consultorio",
    "servicios digitales",
    "tienda local",
]

COLUMNAS = [
    "ID",
    "Nombre",
    "Nicho",
    "Telefono",
    "Canal",
    "Sitio_web",
    "Prioridad",
    "Estado",
    "Proximo_Seguimiento",
    "Valor_Estimado",
    "Notas",
    "Fecha_Creacion",
]

COLUMNAS_EXPORTACION = [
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

DEMO_PROSPECTOS = [
    ("Café Nube", "cafetería", "3310000001", "Instagram", "Alta", 8500),
    ("Tacos Cometa", "taquería", "3310000002", "Referido", "Alta", 7500),
    ("Mar Azul", "mariscos", "3310000003", "Facebook", "Alta", 9500),
    ("Pizza Brisa", "pizzería", "3310000004", "Instagram", "Media", 8000),
    ("Barbería Prisma", "barbería", "3310000005", "Directo", "Media", 6500),
    ("Clínica Horizonte", "clínica", "3310000006", "Google", "Alta", 12000),
    ("Taller Meteoro", "taller mecánico", "3310000007", "Referido", "Media", 7000),
    ("Estudio Norte", "servicios digitales", "3310000008", "LinkedIn", "Media", 6000),
]

ESTADOS_EQUIVALENTES = {
    "respondio": "Respondió",
    "respondió": "Respondió",
    "cotizacion enviada": "Cotización enviada",
    "cotización enviada": "Cotización enviada",
    "negociacion": "Negociación",
    "negociación": "Negociación",
    "cerrado": "Cliente",
}

NOMBRES_DEMO_EQUIVALENTES = {
    "demo cafe nube": "Café Nube",
    "cafe aurora": "Café Nube",
    "demo tacos cometa": "Tacos Cometa",
    "taqueria el sol": "Tacos Cometa",
    "demo mar azul": "Mar Azul",
    "mariscos pacifico": "Mar Azul",
    "demo pizza brisa": "Pizza Brisa",
    "pizzeria roma": "Pizza Brisa",
    "demo barberia prisma": "Barbería Prisma",
    "barberia central": "Barbería Prisma",
    "demo clinica horizonte": "Clínica Horizonte",
    "clinica vital": "Clínica Horizonte",
    "demo taller meteoro": "Taller Meteoro",
    "estudio creativo norte": "Taller Meteoro",
    "demo estudio norte": "Estudio Norte",
    "consultorio serena": "Estudio Norte",
}


def normalizar_texto(valor):
    if pd.isna(valor) or valor is None:
        return ""
    texto = unicodedata.normalize("NFKD", str(valor).strip().lower())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", texto).strip()


def normalizar_telefono(valor):
    return re.sub(r"\D+", "", "" if pd.isna(valor) else str(valor))


def normalizar_estado(valor):
    estado = str(valor or "").strip()
    if not estado:
        return "Pendiente"
    clave = normalizar_texto(estado)
    if clave in ESTADOS_EQUIVALENTES:
        return ESTADOS_EQUIVALENTES[clave]
    for permitido in ESTADOS_PIPELINE:
        if normalizar_texto(permitido) == clave:
            return permitido
    return "Pendiente"


def _demo_dataframe():
    hoy = datetime.now().strftime("%Y-%m-%d")
    rows = []
    for idx, (nombre, nicho, telefono, canal, prioridad, valor) in enumerate(DEMO_PROSPECTOS, start=1):
        rows.append(
            {
                "ID": idx,
                "Nombre": nombre,
                "Nicho": nicho,
                "Telefono": telefono,
                "Canal": canal,
                "Sitio_web": "",
                "Prioridad": prioridad,
                "Estado": "Pendiente",
                "Proximo_Seguimiento": "",
                "Valor_Estimado": valor,
                "Notas": "Prospecto ficticio de prueba.",
                "Fecha_Creacion": hoy,
            }
        )
    return pd.DataFrame(rows, columns=COLUMNAS)


def asegurar_columnas(df):
    df = df.copy()
    for columna in COLUMNAS:
        if columna not in df.columns:
            df[columna] = ""
    df["ID"] = pd.to_numeric(df["ID"], errors="coerce")
    if df["ID"].isna().any():
        next_id = 1
        for idx in df.index:
            if pd.isna(df.at[idx, "ID"]):
                df.at[idx, "ID"] = next_id
                next_id += 1
    df["ID"] = df["ID"].astype(int)
    df["Nombre"] = df["Nombre"].apply(lambda valor: NOMBRES_DEMO_EQUIVALENTES.get(normalizar_texto(valor), valor))
    df["Estado"] = df["Estado"].apply(normalizar_estado)
    df.loc[df["Prioridad"].astype(str).str.strip().eq(""), "Prioridad"] = "Media"
    df["Valor_Estimado"] = pd.to_numeric(df["Valor_Estimado"], errors="coerce").fillna(0)
    for columna in ["Nombre", "Nicho", "Telefono", "Canal", "Sitio_web", "Prioridad", "Proximo_Seguimiento", "Notas", "Fecha_Creacion"]:
        df[columna] = df[columna].fillna("").astype(str)
    return df[COLUMNAS]


def asegurar_excel(ruta=ARCHIVO_EXCEL):
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    if not ruta.exists():
        _demo_dataframe().to_excel(ruta, index=False)
    df = pd.read_excel(ruta)
    df = asegurar_columnas(df)
    guardar_excel(df, ruta)
    return df


def guardar_excel(df, ruta=ARCHIVO_EXCEL):
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    asegurar_columnas(df).to_excel(ruta, index=False)


def siguiente_id(df):
    if df.empty or "ID" not in df:
        return 1
    ids = pd.to_numeric(df["ID"], errors="coerce").dropna()
    return int(ids.max()) + 1 if not ids.empty else 1


def preparar_registro(datos, nuevo_id):
    registro = {col: datos.get(col, "") for col in COLUMNAS}
    registro["ID"] = datos.get("ID") or nuevo_id
    registro["Telefono"] = normalizar_telefono(registro.get("Telefono"))
    registro["Estado"] = normalizar_estado(registro.get("Estado"))
    registro["Prioridad"] = registro.get("Prioridad") or "Media"
    registro["Fecha_Creacion"] = registro.get("Fecha_Creacion") or datetime.now().strftime("%Y-%m-%d")
    registro["Valor_Estimado"] = pd.to_numeric(registro.get("Valor_Estimado"), errors="coerce")
    if pd.isna(registro["Valor_Estimado"]):
        registro["Valor_Estimado"] = 0
    return registro


def encontrar_duplicado(df, registro):
    nombre = normalizar_texto(registro.get("Nombre"))
    telefono = normalizar_telefono(registro.get("Telefono"))
    for idx, fila in df.iterrows():
        if telefono and telefono == normalizar_telefono(fila.get("Telefono")):
            return idx
        if nombre and nombre == normalizar_texto(fila.get("Nombre")):
            return idx
    return None


def fusionar_registro(df, registro):
    df = asegurar_columnas(df)
    registro = preparar_registro(registro, siguiente_id(df))
    idx = encontrar_duplicado(df, registro)
    if idx is None:
        return pd.concat([df, pd.DataFrame([registro])], ignore_index=True), True
    for columna, valor in registro.items():
        if columna in df.columns and str(valor or "").strip():
            df.at[idx, columna] = valor
    return asegurar_columnas(df), False
