# =============================================================
# FUENTE 3: Archivo estático CSV - Distritos de Lima
# Curso: Lenguaje de Ciencia de Datos II (4364) - CIBERTEC
# Autor: Jonathan Jorch Delgado Paima
# Descripción: Carga, valida y enriquece el archivo CSV con
#              datos geográficos y demográficos de los 25
#              distritos de Lima Metropolitana. Esta fuente
#              actúa como tabla maestra del proyecto.
# =============================================================

import pandas as pd
import os
from datetime import datetime

# ── 1. Rutas ────────────────────────────────────────────────
RUTA_ENTRADA = "data/raw/distritos_lima.csv"
RUTA_SALIDA  = "data/raw/distritos_validados.csv"

# ── 2. Reglas de validación ─────────────────────────────────
# Definimos los rangos válidos para los datos de Lima
LATITUD_MIN,  LATITUD_MAX  = -12.50, -11.50
LONGITUD_MIN, LONGITUD_MAX = -77.50, -76.50
POBLACION_MIN              = 1000
AREA_MIN                   = 1.0

ZONAS_VALIDAS = {"Norte", "Sur", "Este", "Oeste", "Centro", "Callao"}

# ── 3. Función de carga ──────────────────────────────────────
def cargar_csv(ruta: str) -> pd.DataFrame:
    """
    Carga el archivo CSV de distritos.

    Parámetros:
        ruta (str): Ruta al archivo CSV

    Retorna:
        DataFrame con los datos cargados.
    """
    print(f"\n📂 Cargando archivo: {ruta}")

    if not os.path.exists(ruta):
        raise FileNotFoundError(f"No se encontró el archivo: {ruta}")

    df = pd.read_csv(ruta, encoding="utf-8")
    print(f"   ✅ {len(df)} filas y {len(df.columns)} columnas cargadas.")
    print(f"   📋 Columnas: {list(df.columns)}")

    return df

# ── 4. Función de validación ────────────────────────────────
def validar_datos(df: pd.DataFrame) -> pd.DataFrame:
    """
    Valida la integridad y coherencia de los datos.
    Registra cualquier anomalía encontrada.

    Parámetros:
        df (DataFrame): DataFrame a validar

    Retorna:
        DataFrame solo con registros válidos.
    """
    print("\n🔍 Iniciando validación de datos...")
    total_inicial = len(df)
    errores = []

    # ── 4.1 Verificar columnas requeridas ────────────────────
    columnas_requeridas = ["distrito", "latitud", "longitud", "poblacion", "area_km2", "zona"]
    columnas_faltantes  = [c for c in columnas_requeridas if c not in df.columns]

    if columnas_faltantes:
        raise ValueError(f"Faltan columnas requeridas: {columnas_faltantes}")
    print(f"   ✅ Todas las columnas requeridas presentes.")

    # ── 4.2 Verificar valores nulos ──────────────────────────
    nulos_por_columna = df[columnas_requeridas].isnull().sum()
    columnas_con_nulos = nulos_por_columna[nulos_por_columna > 0]

    if not columnas_con_nulos.empty:
        print(f"   ⚠️  Valores nulos encontrados:")
        for col, cant in columnas_con_nulos.items():
            print(f"       - {col}: {cant} nulo(s)")
        errores.append("nulos")
    else:
        print(f"   ✅ Sin valores nulos.")

    # ── 4.3 Validar rango de coordenadas ────────────────────
    mask_lat_invalida = ~df["latitud"].between(LATITUD_MIN, LATITUD_MAX)
    mask_lon_invalida = ~df["longitud"].between(LONGITUD_MIN, LONGITUD_MAX)

    invalidos_coords = df[mask_lat_invalida | mask_lon_invalida]
    if not invalidos_coords.empty:
        print(f"   ⚠️  {len(invalidos_coords)} distrito(s) con coordenadas fuera de Lima:")
        for _, fila in invalidos_coords.iterrows():
            print(f"       - {fila['distrito']}: lat={fila['latitud']}, lon={fila['longitud']}")
        df = df[~(mask_lat_invalida | mask_lon_invalida)]
        errores.append("coordenadas_invalidas")
    else:
        print(f"   ✅ Coordenadas dentro del rango válido de Lima.")

    # ── 4.4 Validar población ────────────────────────────────
    mask_pob_invalida = df["poblacion"] < POBLACION_MIN
    if mask_pob_invalida.any():
        print(f"   ⚠️  {mask_pob_invalida.sum()} registro(s) con población < {POBLACION_MIN}:")
        print(df[mask_pob_invalida][["distrito", "poblacion"]].to_string(index=False))
        df = df[~mask_pob_invalida]
        errores.append("poblacion_invalida")
    else:
        print(f"   ✅ Valores de población válidos.")

    # ── 4.5 Validar zonas ────────────────────────────────────
    zonas_invalidas = df[~df["zona"].isin(ZONAS_VALIDAS)]
    if not zonas_invalidas.empty:
        print(f"   ⚠️  Zonas no reconocidas: {zonas_invalidas['zona'].unique()}")
        errores.append("zonas_invalidas")
    else:
        print(f"   ✅ Todas las zonas son válidas.")

    # ── 4.6 Verificar duplicados ─────────────────────────────
    duplicados = df[df.duplicated(subset=["distrito"], keep=False)]
    if not duplicados.empty:
        print(f"   ⚠️  {len(duplicados)} distrito(s) duplicados. Eliminando duplicados...")
        df = df.drop_duplicates(subset=["distrito"], keep="first")
        errores.append("duplicados")
    else:
        print(f"   ✅ Sin distritos duplicados.")

    # ── 4.7 Resumen de validación ────────────────────────────
    total_final = len(df)
    eliminados  = total_inicial - total_final

    print(f"\n   📊 Resultado de validación:")
    print(f"      - Registros iniciales:  {total_inicial}")
    print(f"      - Registros eliminados: {eliminados}")
    print(f"      - Registros válidos:    {total_final}")

    if errores:
        print(f"      - Problemas detectados: {', '.join(errores)}")
    else:
        print(f"      - Sin problemas: dataset limpio ✅")

    return df

# ── 5. Función de enriquecimiento ────────────────────────────
def enriquecer_datos(df: pd.DataFrame) -> pd.DataFrame:
    """
    Agrega columnas calculadas que enriquecen el análisis.

    Parámetros:
        df (DataFrame): DataFrame validado

    Retorna:
        DataFrame enriquecido con nuevas columnas.
    """
    print("\n🔧 Enriqueciendo datos con columnas calculadas...")

    # Densidad poblacional (personas por km²)
    df["densidad_pob"] = (df["poblacion"] / df["area_km2"]).round(1)

    # Clasificación de tamaño de distrito por población
    def clasificar_tamano(poblacion):
        if poblacion < 100_000:
            return "Pequeño"
        elif poblacion < 300_000:
            return "Mediano"
        elif poblacion < 500_000:
            return "Grande"
        else:
            return "Muy grande"

    df["tamano_distrito"] = df["poblacion"].apply(clasificar_tamano)

    # Fecha de carga del archivo
    df["fecha_carga"] = datetime.now().strftime("%Y-%m-%d")

    print(f"   ✅ Columnas añadidas: densidad_pob, tamano_distrito, fecha_carga")

    return df

# ── 6. Función para guardar resultados ──────────────────────
def guardar_resultados(df: pd.DataFrame) -> None:
    """Guarda el DataFrame validado y enriquecido en CSV."""
    os.makedirs("data/raw", exist_ok=True)
    df.to_csv(RUTA_SALIDA, index=False, encoding="utf-8")
    print(f"\n  ✅ CSV validado guardado en: {RUTA_SALIDA}")

# ── 7. Ejecución principal ───────────────────────────────────
def main():
    print("=" * 60)
    print("  AireLima - Carga y Validación de Distritos Lima")
    print("  Fuente: Archivo CSV estático (INEI / MML)")
    print("=" * 60)

    # Cargar datos
    df = cargar_csv(RUTA_ENTRADA)

    # Validar datos
    df = validar_datos(df)

    # Enriquecer datos
    df = enriquecer_datos(df)

    # Guardar resultado
    guardar_resultados(df)

    # Preview final
    print("\n👀 Preview del dataset final:")
    print(df[["distrito", "zona", "poblacion", "densidad_pob", "tamano_distrito"]].to_string(index=False))

    print("\n✅ Carga de archivo estático completada exitosamente.")
    print("=" * 60)

# ── 8. Punto de entrada ─────────────────────────────────────
if __name__ == "__main__":
    main()
