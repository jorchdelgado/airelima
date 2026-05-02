# =============================================================
# TRANSFORMACIÓN Y CALIDAD DE DATOS (Data Wrangling)
# Curso: Lenguaje de Ciencia de Datos II (4364) - CIBERTEC
# Autor: Jonathan Jorch Delgado Paima
# Descripción: Combina las 3 fuentes de datos (API, Scraping,
#              CSV), aplica limpieza, validación, normalización
#              y genera el dataset final para la Data App.
# =============================================================

import pandas as pd
import numpy as np
import os
from datetime import datetime

# ── 1. Rutas de entrada y salida ────────────────────────────
RUTA_API        = "data/raw/api_calidad_aire.csv"
RUTA_SCRAPING   = "data/raw/scraping_estaciones.csv"
RUTA_DISTRITOS  = "data/raw/distritos_validados.csv"
RUTA_SALIDA_CSV = "data/processed/dataset_final.csv"
RUTA_SALIDA_PRQ = "data/processed/dataset_final.parquet"

# ── 2. Límites de calidad de datos (OMS / MINAM) ────────────
# Valores máximos esperados según estándares ambientales
LIMITES_CONTAMINANTES = {
    "pm2_5": 500.0,   # µg/m³ - máximo absoluto
    "pm10":  600.0,   # µg/m³
    "no2":   200.0,   # µg/m³
    "o3":    180.0,   # µg/m³
    "so2":   350.0,   # µg/m³
    "co":   10000.0,  # µg/m³
}

# Estándares OMS 2021 (valores guía anuales)
ESTANDARES_OMS = {
    "pm2_5": 5.0,    # µg/m³
    "pm10":  15.0,   # µg/m³
    "no2":   10.0,   # µg/m³
    "o3":    60.0,   # µg/m³
    "so2":   40.0,   # µg/m³
}

# ── 3. Cargar fuentes de datos ───────────────────────────────
def cargar_fuentes() -> tuple:
    """
    Carga los 3 archivos generados por los scripts de ingesta.

    Retorna:
        Tupla con (df_api, df_scraping, df_distritos)
    """
    print("\n📂 Cargando fuentes de datos...")

    # Fuente 1: API OpenWeatherMap
    df_api = pd.read_csv(RUTA_API, encoding="utf-8")
    print(f"   ✅ API:       {len(df_api):>3} registros  → {RUTA_API}")

    # Fuente 2: Web Scraping
    df_scraping = pd.read_csv(RUTA_SCRAPING, encoding="utf-8")
    print(f"   ✅ Scraping:  {len(df_scraping):>3} registros  → {RUTA_SCRAPING}")

    # Fuente 3: CSV Distritos
    df_distritos = pd.read_csv(RUTA_DISTRITOS, encoding="utf-8")
    print(f"   ✅ Distritos: {len(df_distritos):>3} registros  → {RUTA_DISTRITOS}")

    return df_api, df_scraping, df_distritos

# ── 4. Limpiar datos de la API ───────────────────────────────
def limpiar_api(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aplica limpieza y validación al dataset de la API.

    Parámetros:
        df (DataFrame): Datos crudos de la API

    Retorna:
        DataFrame limpio y validado.
    """
    print("\n🧹 Limpiando datos de la API...")
    df = df.copy()

    # 4.1 Convertir fecha a tipo datetime
    df["fecha_consulta"] = pd.to_datetime(df["fecha_consulta"])
    print(f"   ✅ Columna 'fecha_consulta' convertida a datetime.")

    # 4.2 Verificar y manejar valores nulos en contaminantes
    contaminantes = ["co", "no", "no2", "o3", "so2", "pm2_5", "pm10", "nh3"]
    nulos_antes = df[contaminantes].isnull().sum().sum()

    if nulos_antes > 0:
        print(f"   ⚠️  {nulos_antes} valores nulos en contaminantes. Imputando con mediana...")
        for col in contaminantes:
            if df[col].isnull().any():
                mediana = df[col].median()
                df[col] = df[col].fillna(mediana)
                print(f"      - {col}: imputado con mediana = {mediana:.4f}")
    else:
        print(f"   ✅ Sin valores nulos en contaminantes.")

    # 4.3 Detectar y eliminar outliers extremos
    print(f"   🔍 Verificando outliers en contaminantes...")
    outliers_total = 0

    for col, limite in LIMITES_CONTAMINANTES.items():
        if col in df.columns:
            mask_outlier = df[col] > limite
            n_outliers   = mask_outlier.sum()
            if n_outliers > 0:
                print(f"      ⚠️  {col}: {n_outliers} valor(es) fuera de rango (>{limite}). Reemplazando con límite.")
                df.loc[mask_outlier, col] = limite
                outliers_total += n_outliers

    if outliers_total == 0:
        print(f"   ✅ Sin outliers detectados.")

    # 4.4 Redondear valores a 4 decimales
    for col in contaminantes:
        if col in df.columns:
            df[col] = df[col].round(4)

    # 4.5 Normalizar nombres de distritos (strip y title case)
    df["distrito"] = df["distrito"].str.strip().str.title()

    # 4.6 Validar que AQI esté en rango 1-5
    mask_aqi_invalido = ~df["aqi"].between(1, 5)
    if mask_aqi_invalido.any():
        print(f"   ⚠️  {mask_aqi_invalido.sum()} registro(s) con AQI fuera de rango (1-5). Eliminando...")
        df = df[~mask_aqi_invalido]
    else:
        print(f"   ✅ Todos los valores AQI en rango válido (1-5).")

    print(f"   📊 Registros después de limpieza: {len(df)}")
    return df

# ── 5. Limpiar datos del scraping ────────────────────────────
def limpiar_scraping(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aplica limpieza al dataset de estaciones (scraping).

    Parámetros:
        df (DataFrame): Datos crudos del scraping

    Retorna:
        DataFrame limpio.
    """
    print("\n🧹 Limpiando datos del scraping...")
    df = df.copy()

    # 5.1 Normalizar textos
    for col in ["nombre_estacion", "distrito", "entidad", "estado"]:
        if col in df.columns:
            df[col] = df[col].str.strip().str.title()

    # 5.2 Normalizar estado (solo valores válidos)
    estados_validos  = ["Operativa", "En Mantenimiento", "Inactiva"]
    mask_est_invalido = ~df["estado"].isin(estados_validos)
    if mask_est_invalido.any():
        print(f"   ⚠️  {mask_est_invalido.sum()} estado(s) no reconocidos. Asignando 'Desconocido'.")
        df.loc[mask_est_invalido, "estado"] = "Desconocido"
    else:
        print(f"   ✅ Todos los estados son válidos.")

    # 5.3 Crear columna de indicador de estación oficial
    df["tiene_estacion"] = True

    print(f"   📊 Estaciones procesadas: {len(df)}")
    return df

# ── 6. Integrar las 3 fuentes ────────────────────────────────
def integrar_fuentes(df_api: pd.DataFrame,
                     df_scraping: pd.DataFrame,
                     df_distritos: pd.DataFrame) -> pd.DataFrame:
    """
    Combina los 3 datasets en uno solo usando el distrito
    como clave de integración.

    Retorna:
        DataFrame integrado con información de las 3 fuentes.
    """
    print("\n🔗 Integrando las 3 fuentes de datos...")

    # Normalizar clave de join en todas las fuentes
    df_api["distrito"]       = df_api["distrito"].str.strip().str.title()
    df_scraping["distrito"]  = df_scraping["distrito"].str.strip().str.title()
    df_distritos["distrito"] = df_distritos["distrito"].str.strip().str.title()

    # 6.1 Join: API + Distritos (left join: mantenemos todos los distritos de la API)
    df_merge1 = pd.merge(
        df_api,
        df_distritos[["distrito", "densidad_pob", "tamano_distrito"]],
        on="distrito",
        how="left"
    )
    print(f"   ✅ API + Distritos: {len(df_merge1)} registros")

    # 6.2 Preparar datos de scraping para el join
    # Agrupamos por distrito (puede haber más de 1 estación por distrito)
    df_estaciones = (
        df_scraping
        .groupby("distrito")
        .agg(
            estaciones_oficiales=("nombre_estacion", "count"),
            entidades=("entidad", lambda x: ", ".join(x.unique())),
            tiene_estacion=("tiene_estacion", "first")
        )
        .reset_index()
    )

    # 6.3 Join: resultado anterior + Estaciones
    df_final = pd.merge(
        df_merge1,
        df_estaciones,
        on="distrito",
        how="left"
    )

    # Rellenar distritos sin estación oficial
    df_final["tiene_estacion"]      = df_final["tiene_estacion"].fillna(False)
    df_final["estaciones_oficiales"] = df_final["estaciones_oficiales"].fillna(0).astype(int)
    df_final["entidades"]            = df_final["entidades"].fillna("Sin estación oficial")

    print(f"   ✅ + Estaciones SENAMHI/MINAM: {len(df_final)} registros")
    print(f"   ✅ Distritos con estación oficial: {df_final['tiene_estacion'].sum()}")
    print(f"   ✅ Distritos sin estación oficial: {(~df_final['tiene_estacion']).sum()}")

    return df_final

# ── 7. Enriquecer el dataset final ───────────────────────────
def enriquecer_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """
    Agrega columnas analíticas calculadas para potenciar
    la exploración en la Data App.

    Parámetros:
        df (DataFrame): Dataset integrado

    Retorna:
        DataFrame enriquecido con métricas adicionales.
    """
    print("\n🔧 Enriqueciendo dataset con métricas analíticas...")

    # 7.1 Índice de contaminación por PM2.5 vs estándar OMS
    # Muestra cuántas veces supera el límite recomendado
    estandar_pm25 = ESTANDARES_OMS["pm2_5"]
    df["ratio_pm25_oms"] = (df["pm2_5"] / estandar_pm25).round(2)
    df["supera_oms_pm25"] = df["pm2_5"] > estandar_pm25

    # 7.2 Score de contaminación compuesto (0-100)
    # Promedio ponderado de los contaminantes más importantes
    # Normalizamos cada contaminante a escala 0-100
    def normalizar(serie: pd.Series, maximo: float) -> pd.Series:
        return (serie / maximo * 100).clip(0, 100)

    score = (
        normalizar(df["pm2_5"], LIMITES_CONTAMINANTES["pm2_5"]) * 0.35 +
        normalizar(df["pm10"],  LIMITES_CONTAMINANTES["pm10"])  * 0.25 +
        normalizar(df["no2"],   LIMITES_CONTAMINANTES["no2"])   * 0.20 +
        normalizar(df["o3"],    LIMITES_CONTAMINANTES["o3"])    * 0.10 +
        normalizar(df["co"],    LIMITES_CONTAMINANTES["co"])    * 0.10
    )
    df["score_contaminacion"] = score.round(2)

    # 7.3 Ranking de distritos por score de contaminación
    df["ranking_contaminacion"] = df["score_contaminacion"].rank(
        ascending=False, method="min"
    ).astype(int)

    # 7.4 Categoría de riesgo para la salud
    def categoria_riesgo(aqi: int) -> str:
        if aqi == 1:   return "🟢 Sin riesgo"
        elif aqi == 2: return "🟡 Riesgo bajo"
        elif aqi == 3: return "🟠 Riesgo moderado"
        elif aqi == 4: return "🔴 Riesgo alto"
        else:          return "🟣 Riesgo muy alto"

    df["categoria_riesgo"] = df["aqi"].apply(categoria_riesgo)

    # 7.5 Hora de consulta extraída
    df["hora_consulta"] = pd.to_datetime(df["fecha_consulta"]).dt.strftime("%H:%M")

    # 7.6 Fecha de procesamiento
    df["fecha_procesamiento"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    print(f"   ✅ Columnas añadidas:")
    print(f"      - ratio_pm25_oms:       veces sobre estándar OMS de PM2.5")
    print(f"      - supera_oms_pm25:      booleano si supera límite OMS")
    print(f"      - score_contaminacion:  score 0-100 ponderado")
    print(f"      - ranking_contaminacion: ranking de 1 (más contaminado) a {len(df)}")
    print(f"      - categoria_riesgo:     etiqueta de riesgo para la salud")
    print(f"      - hora_consulta:        hora de la medición")

    return df

# ── 8. Guardar en formatos optimizados ───────────────────────
def guardar_dataset(df: pd.DataFrame) -> None:
    """
    Guarda el dataset final en CSV y Parquet.
    Parquet es más eficiente para análisis de datos.
    """
    os.makedirs("data/processed", exist_ok=True)

    # CSV (legible para humanos)
    df.to_csv(RUTA_SALIDA_CSV, index=False, encoding="utf-8")
    print(f"\n  ✅ CSV guardado en:     {RUTA_SALIDA_CSV}")

    # Parquet (optimizado para lectura rápida en Streamlit)
    df.to_parquet(RUTA_SALIDA_PRQ, index=False, engine="pyarrow")
    print(f"  ✅ Parquet guardado en: {RUTA_SALIDA_PRQ}")

    # Tamaño de archivos
    tam_csv = os.path.getsize(RUTA_SALIDA_CSV) / 1024
    tam_prq = os.path.getsize(RUTA_SALIDA_PRQ) / 1024
    print(f"\n  📦 Tamaño CSV:     {tam_csv:.1f} KB")
    print(f"  📦 Tamaño Parquet: {tam_prq:.1f} KB  (más eficiente ✅)")

# ── 9. Reporte de calidad del dataset final ──────────────────
def reporte_calidad(df: pd.DataFrame) -> None:
    """Imprime un resumen de calidad del dataset final."""

    print("\n" + "=" * 60)
    print("  📊 REPORTE DE CALIDAD DEL DATASET FINAL")
    print("=" * 60)
    print(f"  Total de registros:    {len(df)}")
    print(f"  Total de columnas:     {len(df.columns)}")
    print(f"  Valores nulos totales: {df.isnull().sum().sum()}")
    print(f"  Duplicados:            {df.duplicated().sum()}")

    print(f"\n  📍 Distribución por zona:")
    zona_counts = df.groupby("zona")["distrito"].count()
    for zona, count in zona_counts.items():
        print(f"     {zona:<10}: {count} distritos")

    print(f"\n  🌫️  Distribución por nivel AQI:")
    aqi_counts = df.groupby("nivel_aqi")["distrito"].count()
    for nivel, count in aqi_counts.items():
        print(f"     {nivel:<12}: {count} distritos")

    print(f"\n  🏆 Top 5 distritos más contaminados (score):")
    top5 = df.nlargest(5, "score_contaminacion")[["distrito", "score_contaminacion", "pm2_5", "nivel_aqi"]]
    print(top5.to_string(index=False))

    print(f"\n  🌿 Top 5 distritos con mejor calidad de aire:")
    bot5 = df.nsmallest(5, "score_contaminacion")[["distrito", "score_contaminacion", "pm2_5", "nivel_aqi"]]
    print(bot5.to_string(index=False))

    print(f"\n  📐 Estadísticas de PM2.5 (µg/m³):")
    print(f"     Promedio Lima: {df['pm2_5'].mean():.2f}")
    print(f"     Máximo:        {df['pm2_5'].max():.2f}")
    print(f"     Mínimo:        {df['pm2_5'].min():.2f}")
    print(f"     Estándar OMS:  {ESTANDARES_OMS['pm2_5']:.2f}")

    supera_oms = df["supera_oms_pm25"].sum()
    print(f"\n  ⚠️  Distritos que superan estándar OMS de PM2.5:")
    print(f"     {supera_oms} de {len(df)} distritos ({supera_oms/len(df)*100:.1f}%)")

    print("=" * 60)

# ── 10. Ejecución principal ──────────────────────────────────
def main():
    print("=" * 60)
    print("  AireLima - Transformación y Calidad de Datos")
    print("  (Data Wrangling Pipeline)")
    print("=" * 60)

    # Paso 1: Cargar fuentes
    df_api, df_scraping, df_distritos = cargar_fuentes()

    # Paso 2: Limpiar cada fuente
    df_api      = limpiar_api(df_api)
    df_scraping = limpiar_scraping(df_scraping)

    # Paso 3: Integrar las 3 fuentes
    df_final = integrar_fuentes(df_api, df_scraping, df_distritos)

    # Paso 4: Enriquecer con métricas analíticas
    df_final = enriquecer_dataset(df_final)

    # Paso 5: Guardar en formatos optimizados
    print("\n💾 Guardando dataset final...")
    guardar_dataset(df_final)

    # Paso 6: Reporte de calidad
    reporte_calidad(df_final)

    print("\n✅ Transformación completada exitosamente.")
    print(f"   Dataset listo en: {RUTA_SALIDA_PRQ}")
    print("=" * 60)

# ── 11. Punto de entrada ─────────────────────────────────────
if __name__ == "__main__":
    main()
