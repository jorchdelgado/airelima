# 🌫️ AireLima — Dashboard de Calidad del Aire en Lima Metropolitana

Proyecto Aplicativo del curso **Lenguaje de Ciencia de Datos II (4364)**
Carrera: Arquitectura de Datos Empresariales con mención en Big Data Developer
Instituto: CIBERTEC

**Coordinador / Integrante:** Jonathan Jorch Delgado Paima

---

## 📋 Descripción

AireLima es una solución analítica que automatiza la ingesta, transformación y visualización
de datos de calidad del aire en distritos de Lima Metropolitana, integrando tres fuentes
heterogéneas (API REST, Web Scraping y archivos CSV) y exponiendo los resultados mediante
una Data App interactiva construida con Streamlit.

## 🏗️ Estructura del proyecto

```
airelima/
├── data/
│   ├── raw/              # Datos crudos descargados (API, scraping, CSV)
│   └── processed/        # Datasets limpios listos para la app
├── src/
│   ├── ingesta/          # Scripts de extracción de datos
│   │   ├── api_openweather.py
│   │   ├── scraping_senamhi.py
│   │   └── carga_distritos.py
│   └── transformacion/   # Scripts de limpieza y validación
│       └── transformar.py
├── app/
│   └── streamlit_app.py  # Data App interactiva
├── notebooks/            # Notebooks exploratorios
├── docs/                 # Informe y presentación
├── .env.example          # Plantilla de variables de entorno
├── .gitignore
├── requirements.txt
└── README.md
```

## ⚙️ Instalación

```bash
# 1. Clonar o descargar el proyecto
cd airelima

# 2. Crear entorno virtual
python -m venv venv

# 3. Activar entorno virtual
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# 4. Instalar dependencias
pip install -r requirements.txt

# 5. Configurar variables de entorno
cp .env.example .env
# Editar .env y colocar tu API KEY de OpenWeatherMap
```

## ▶️ Ejecución

```bash
# Paso 1: Ejecutar pipeline de ingesta
python src/ingesta/api_openweather.py
python src/ingesta/scraping_senamhi.py
python src/ingesta/carga_distritos.py

# Paso 2: Transformar datos
python src/transformacion/transformar.py

# Paso 3: Levantar la Data App
streamlit run app/streamlit_app.py
```

## 🌐 Despliegue

La aplicación está desplegada en Streamlit Community Cloud:
👉 [URL de la app — pendiente]

## 📚 Tecnologías

- **Python 3.11+**
- **pandas** — Manipulación de datos
- **requests** — Cliente HTTP para APIs
- **BeautifulSoup4** — Web Scraping
- **streamlit** — Data App
- **plotly** — Visualizaciones interactivas
- **pydeck** — Mapas

## 📄 Licencia

Proyecto académico — CIBERTEC 2026
