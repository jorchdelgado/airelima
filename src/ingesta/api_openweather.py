# =============================================================
# FUENTE 1: API OpenWeatherMap - Air Pollution
# Curso: Lenguaje de Ciencia de Datos II (4364) - CIBERTEC
# Autor: Jonathan Jorch Delgado Paima
# Descripción: Extrae datos de calidad del aire para 25
#              distritos de Lima usando la API de OpenWeather.
#              Guarda los resultados en formato JSON y CSV.
# =============================================================

import requests
import pandas as pd
import json
import os
from datetime import datetime
from dotenv import load_dotenv
from tqdm import tqdm

# ── 1. Cargar variables de entorno (.env) ───────────────────
load_dotenv()
API_KEY = os.getenv("OPENWEATHER_API_KEY")

# ── 2. Rutas de salida ──────────────────────────────────────
RUTA_DISTRITOS = "data/raw/distritos_lima.csv"
RUTA_SALIDA_JSON = "data/raw/api_calidad_aire.json"
RUTA_SALIDA_CSV  = "data/raw/api_calidad_aire.csv"

# ── 3. URL base de la API ───────────────────────────────────
URL_API = "http://api.openweathermap.org/data/2.5/air_pollution"

# ── 4. Tabla de índice AQI (Air Quality Index) ──────────────
# La API devuelve un valor AQI del 1 al 5.
# Lo convertimos a texto y color para la visualización.
AQI_INFO = {
    1: {"nivel": "Bueno",          "color": "#00C853", "recomendacion": "Condiciones ideales. Puede realizar actividades al aire libre sin restricciones."},
    2: {"nivel": "Aceptable",      "color": "#FFD600", "recomendacion": "Calidad aceptable. Personas muy sensibles deben considerar limitar esfuerzo prolongado."},
    3: {"nivel": "Moderado",       "color": "#FF6D00", "recomendacion": "Grupos sensibles (niños, adultos mayores, asmáticos) deben reducir actividad al aire libre."},
    4: {"nivel": "Malo",           "color": "#D50000", "recomendacion": "Toda la población puede verse afectada. Se recomienda evitar actividades al aire libre."},
    5: {"nivel": "Muy malo",       "color": "#7B1FA2", "recomendacion": "Alerta sanitaria. Evite salir al exterior. Use mascarilla si es indispensable."},
}

# ── 5. Función principal de consulta a la API ───────────────
def consultar_api(lat: float, lon: float, distrito: str) -> dict | None:
    """
    Consulta la API de OpenWeatherMap para obtener datos
    de calidad del aire en una coordenada específica.

    Parámetros:
        lat (float): Latitud del distrito
        lon (float): Longitud del distrito
        distrito (str): Nombre del distrito (para logs)

    Retorna:
        dict con los datos del aire, o None si hay error.
    """
    params = {
        "lat": lat,
        "lon": lon,
        "appid": API_KEY
    }

    try:
        # Hacemos la solicitud HTTP a la API
        respuesta = requests.get(URL_API, params=params, timeout=10)

        # Verificamos que la respuesta sea exitosa (código 200)
        respuesta.raise_for_status()

        # Convertimos la respuesta JSON a diccionario Python
        datos = respuesta.json()

        # Extraemos el primer elemento de la lista (datos actuales)
        item = datos["list"][0]

        # Obtenemos el valor AQI (1-5)
        aqi_valor = item["main"]["aqi"]

        # Enriquecemos con información del AQI
        aqi_detalle = AQI_INFO.get(aqi_valor, {})

        # Construimos el registro final
        registro = {
            "distrito":        distrito,
            "latitud":         lat,
            "longitud":        lon,
            "fecha_consulta":  datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "aqi":             aqi_valor,
            "nivel_aqi":       aqi_detalle.get("nivel", "Desconocido"),
            "color_aqi":       aqi_detalle.get("color", "#999999"),
            "recomendacion":   aqi_detalle.get("recomendacion", ""),
            # Contaminantes principales (µg/m³)
            "co":              item["components"].get("co", None),    # Monóxido de carbono
            "no":              item["components"].get("no", None),    # Óxido nítrico
            "no2":             item["components"].get("no2", None),   # Dióxido de nitrógeno
            "o3":              item["components"].get("o3", None),    # Ozono
            "so2":             item["components"].get("so2", None),   # Dióxido de azufre
            "pm2_5":           item["components"].get("pm2_5", None), # Partículas finas
            "pm10":            item["components"].get("pm10", None),  # Partículas gruesas
            "nh3":             item["components"].get("nh3", None),   # Amoniaco
        }

        return registro

    except requests.exceptions.Timeout:
        print(f"  ⚠️  Timeout al consultar {distrito}. Reintentando puede ayudar.")
        return None

    except requests.exceptions.HTTPError as e:
        print(f"  ❌ Error HTTP en {distrito}: {e}")
        return None

    except requests.exceptions.ConnectionError:
        print(f"  ❌ Sin conexión a internet al consultar {distrito}.")
        return None

    except KeyError as e:
        print(f"  ❌ Estructura inesperada en respuesta de {distrito}: {e}")
        return None

# ── 6. Función para guardar resultados ──────────────────────
def guardar_resultados(registros: list) -> pd.DataFrame:
    """
    Guarda los registros obtenidos en formato JSON y CSV.

    Parámetros:
        registros (list): Lista de diccionarios con datos del aire

    Retorna:
        DataFrame de pandas con todos los registros.
    """
    # Crear carpeta si no existe
    os.makedirs("data/raw", exist_ok=True)

    # Guardar como JSON (datos crudos)
    with open(RUTA_SALIDA_JSON, "w", encoding="utf-8") as f:
        json.dump(registros, f, ensure_ascii=False, indent=2)
    print(f"\n  ✅ JSON guardado en: {RUTA_SALIDA_JSON}")

    # Convertir a DataFrame y guardar como CSV
    df = pd.DataFrame(registros)
    df.to_csv(RUTA_SALIDA_CSV, index=False, encoding="utf-8")
    print(f"  ✅ CSV  guardado en: {RUTA_SALIDA_CSV}")

    return df

# ── 7. Ejecución principal ──────────────────────────────────
def main():
    print("=" * 60)
    print("  AireLima - Ingesta desde API OpenWeatherMap")
    print("=" * 60)

    # Validar que la API key esté configurada
    if not API_KEY:
        print("❌ ERROR: No se encontró OPENWEATHER_API_KEY en el archivo .env")
        print("   Asegúrate de tener el archivo .env con tu API key.")
        return

    # Cargar el CSV de distritos de Lima (Fuente 3 - archivo estático)
    print(f"\n📂 Cargando distritos desde: {RUTA_DISTRITOS}")
    try:
        df_distritos = pd.read_csv(RUTA_DISTRITOS)
        print(f"   ✅ {len(df_distritos)} distritos cargados correctamente.")
    except FileNotFoundError:
        print(f"❌ ERROR: No se encontró el archivo {RUTA_DISTRITOS}")
        return

    # Iterar sobre cada distrito y consultar la API
    print(f"\n🌐 Consultando API para {len(df_distritos)} distritos...")
    print("   (Esto puede tomar 30-60 segundos)\n")

    registros = []

    # tqdm crea una barra de progreso visual en la terminal
    for _, fila in tqdm(df_distritos.iterrows(),
                        total=len(df_distritos),
                        desc="Consultando distritos",
                        unit="distrito"):

        registro = consultar_api(
            lat=fila["latitud"],
            lon=fila["longitud"],
            distrito=fila["distrito"]
        )

        # Solo agregamos si la consulta fue exitosa
        if registro:
            # Enriquecemos con datos del CSV de distritos
            registro["poblacion"] = fila["poblacion"]
            registro["area_km2"]  = fila["area_km2"]
            registro["zona"]      = fila["zona"]
            registros.append(registro)

    # Resumen de la ingesta
    print(f"\n📊 Resumen de la ingesta:")
    print(f"   - Distritos consultados: {len(df_distritos)}")
    print(f"   - Registros exitosos:    {len(registros)}")
    print(f"   - Registros fallidos:    {len(df_distritos) - len(registros)}")

    if not registros:
        print("❌ No se obtuvo ningún registro. Verifica tu API key y conexión.")
        return

    # Guardar resultados
    print("\n💾 Guardando resultados...")
    df_resultado = guardar_resultados(registros)

    # Mostrar preview de los datos
    print("\n👀 Preview de los datos obtenidos:")
    print(df_resultado[["distrito", "aqi", "nivel_aqi", "pm2_5", "pm10", "no2"]].to_string(index=False))

    print("\n✅ Ingesta desde API completada exitosamente.")
    print("=" * 60)

# ── 8. Punto de entrada ─────────────────────────────────────
if __name__ == "__main__":
    main()
