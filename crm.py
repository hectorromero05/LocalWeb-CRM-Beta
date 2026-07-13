from datetime import datetime

from crm_utils import (
    ARCHIVO_EXCEL,
    COLUMNAS_EXPORTACION,
    ESTADOS_PIPELINE,
    asegurar_excel,
    fusionar_registro,
    guardar_excel,
    preparar_registro,
    siguiente_id,
)


def agregar_prospecto():
    df = asegurar_excel(ARCHIVO_EXCEL)
    datos = {
        "Nombre": input("Nombre del negocio: "),
        "Nicho": input("Nicho: "),
        "Telefono": input("Teléfono: "),
        "Canal": input("Canal de contacto: "),
        "Sitio_web": input("Sitio web: "),
        "Prioridad": input("Prioridad (Alta/Media/Baja): ") or "Media",
        "Estado": "Pendiente",
        "Valor_Estimado": input("Valor estimado: ") or 0,
        "Proximo_Seguimiento": input("Próximo seguimiento (YYYY-MM-DD): "),
        "Notas": input("Notas: "),
        "Fecha_Creacion": datetime.now().strftime("%Y-%m-%d"),
    }
    df, nuevo = fusionar_registro(df, preparar_registro(datos, siguiente_id(df)))
    guardar_excel(df, ARCHIVO_EXCEL)
    print("Prospecto guardado." if nuevo else "Prospecto actualizado.")


def ver_prospectos():
    df = asegurar_excel(ARCHIVO_EXCEL)
    if df.empty:
        print("Todavía no hay prospectos.")
        return
    print(df[[c for c in COLUMNAS_EXPORTACION if c in df.columns]].to_string(index=False))


def cambiar_estado():
    df = asegurar_excel(ARCHIVO_EXCEL)
    if df.empty:
        print("No hay prospectos.")
        return
    print(df[["ID", "Nombre", "Estado"]].to_string(index=False))
    prospecto_id = input("ID a modificar: ").strip()
    matches = df.index[df["ID"].astype(str) == prospecto_id].tolist()
    if not matches:
        print("ID no encontrado.")
        return
    print("\nEstados:")
    for idx, estado in enumerate(ESTADOS_PIPELINE, start=1):
        print(f"{idx}. {estado}")
    nuevo_estado = input("Estado elegido: ").strip()
    if nuevo_estado.isdigit() and 1 <= int(nuevo_estado) <= len(ESTADOS_PIPELINE):
        nuevo_estado = ESTADOS_PIPELINE[int(nuevo_estado) - 1]
    df.loc[matches[0], "Estado"] = nuevo_estado or "Pendiente"
    guardar_excel(df, ARCHIVO_EXCEL)
    print("Estado actualizado.")


def menu():
    asegurar_excel(ARCHIVO_EXCEL)
    while True:
        print(
            """
LocalWeb CRM Beta

1. Agregar prospecto
2. Ver prospectos
3. Cambiar estado
4. Salir
"""
        )
        opcion = input("Elige una opción: ")
        if opcion == "1":
            agregar_prospecto()
        elif opcion == "2":
            ver_prospectos()
        elif opcion == "3":
            cambiar_estado()
        elif opcion == "4":
            print("Saliendo...")
            break
        else:
            print("Opción no válida.")


if __name__ == "__main__":
    menu()
