# =============================================================
# DATA APP - AireLima
# Curso: Lenguaje de Ciencia de Datos II (4364) - CIBERTEC
# Autor: Jonathan Jorch Delgado Paima
# Descripción: Dashboard interactivo de calidad del aire
#              en Lima Metropolitana usando Streamlit.
# =============================================================

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os

# ── 1. Configuración de la página ───────────────────────────
st.set_page_config(
    page_title="AireLima 🌫️",
    page_icon="🌫️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── 2. Estilos personalizados ────────────────────────────────
st.markdown("""
<style>
    /* Fondo del sidebar */
    [data-testid="stSidebar"] {
        background-color: #1a1a2e;
    }
    /* Métricas principales */
    [data-testid="metric-container"] {
        background-color: #16213e;
        border: 1px solid #0f3460;
        border-radius: 10px;
        padding: 15px;
    }
    /* Título principal */
    .titulo-principal {
        font-size: 2.5rem;
        font-weight: 800;
        color: #e94560;
        text-align: center;
    }
    .subtitulo {
        font-size: 1rem;
        color: #a8a8b3;
        text-align: center;
        margin-bottom: 20px;
    }
    /* Tarjeta de info */
    .info-card {
        background-color: #16213e;
        border-left: 4px solid #e94560;
        padding: 12px 16px;
        border-radius: 6px;
        margin: 8px 0;
    }
</style>
""", unsafe_allow_html=True)

# ── 3. Cargar datos ──────────────────────────────────────────
@st.cache_data(ttl=300)  # Cache por 5 minutos
def cargar_datos() -> pd.DataFrame:
    """Carga el dataset procesado. Prioriza Parquet sobre CSV."""
    ruta_parquet = "data/processed/dataset_final.parquet"
    ruta_csv     = "data/processed/dataset_final.csv"

    if os.path.exists(ruta_parquet):
        return pd.read_parquet(ruta_parquet)
    elif os.path.exists(ruta_csv):
        return pd.read_csv(ruta_csv)
    else:
        st.error("❌ No se encontró el dataset. Ejecuta primero los scripts de ingesta y transformación.")
        st.stop()

# ── 4. Paleta de colores AQI ─────────────────────────────────
COLORES_AQI = {
    "Bueno":     "#00C853",
    "Aceptable": "#FFD600",
    "Moderado":  "#FF6D00",
    "Malo":      "#D50000",
    "Muy malo":  "#7B1FA2",
}

COLORES_ZONA = {
    "Centro": "#e94560",
    "Norte":  "#0f3460",
    "Sur":    "#533483",
    "Este":   "#2196F3",
    "Oeste":  "#00BCD4",
    "Callao": "#FF9800",
}

# ── 5. Header principal ──────────────────────────────────────
def render_header():
    st.markdown('<p class="titulo-principal">🌫️ AireLima</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="subtitulo">Dashboard interactivo de calidad del aire en Lima Metropolitana</p>',
        unsafe_allow_html=True
    )
    st.markdown("---")

# ── 6. Sidebar con filtros ───────────────────────────────────
def render_sidebar(df: pd.DataFrame) -> pd.DataFrame:
    st.sidebar.image(
        "https://upload.wikimedia.org/wikipedia/commons/thumb/d/df/Escudo_de_Lima.svg/200px-Escudo_de_Lima.svg.png",
        width=80
    )
    st.sidebar.title("🎛️ Filtros")
    st.sidebar.markdown("---")

    # Filtro por zona geográfica
    st.sidebar.subheader("📍 Zona de Lima")
    zonas_disponibles = sorted(df["zona"].unique().tolist())
    zonas_seleccionadas = st.sidebar.multiselect(
        "Selecciona zona(s):",
        options=zonas_disponibles,
        default=zonas_disponibles,
        help="Filtra los distritos por zona geográfica de Lima"
    )

    # Filtro por nivel AQI
    st.sidebar.subheader("🌫️ Nivel de Calidad del Aire")
    niveles_disponibles = sorted(df["nivel_aqi"].unique().tolist())
    niveles_seleccionados = st.sidebar.multiselect(
        "Selecciona nivel(es) AQI:",
        options=niveles_disponibles,
        default=niveles_disponibles,
        help="AQI: Air Quality Index (Índice de Calidad del Aire)"
    )

    # Filtro por contaminante a visualizar
    st.sidebar.subheader("🧪 Contaminante principal")
    contaminante = st.sidebar.selectbox(
        "Contaminante para gráficos:",
        options=["pm2_5", "pm10", "no2", "o3", "so2", "co"],
        format_func=lambda x: {
            "pm2_5": "PM2.5 — Partículas finas",
            "pm10":  "PM10 — Partículas gruesas",
            "no2":   "NO₂ — Dióxido de nitrógeno",
            "o3":    "O₃ — Ozono",
            "so2":   "SO₂ — Dióxido de azufre",
            "co":    "CO — Monóxido de carbono",
        }[x],
        help="Selecciona el contaminante a explorar en los gráficos"
    )

    # Slider de top N distritos
    st.sidebar.subheader("🏆 Ranking")
    top_n = st.sidebar.slider(
        "Mostrar top N distritos:",
        min_value=5,
        max_value=25,
        value=10,
        step=5,
        help="Número de distritos a mostrar en el ranking"
    )

    st.sidebar.markdown("---")
    st.sidebar.markdown(
        "📚 **Fuentes:** OpenWeatherMap API · SENAMHI · INEI\n\n"
        "🎓 CIBERTEC 2026 · Lenguaje de Ciencia de Datos II"
    )

    # Aplicar filtros
    df_filtrado = df[
        (df["zona"].isin(zonas_seleccionadas)) &
        (df["nivel_aqi"].isin(niveles_seleccionados))
    ]

    return df_filtrado, contaminante, top_n

# ── 7. KPIs principales ──────────────────────────────────────
def render_kpis(df: pd.DataFrame, df_filtrado: pd.DataFrame):
    st.subheader("📊 Resumen General")

    col1, col2, col3, col4, col5 = st.columns(5)

    # KPI 1: Distrito más contaminado
    peor = df.loc[df["score_contaminacion"].idxmax()]
    col1.metric(
        label="⚠️ Más contaminado",
        value=peor["distrito"],
        delta=f"Score: {peor['score_contaminacion']:.1f}",
        delta_color="inverse"
    )

    # KPI 2: Distrito con mejor aire
    mejor = df.loc[df["score_contaminacion"].idxmin()]
    col2.metric(
        label="✅ Mejor calidad",
        value=mejor["distrito"],
        delta=f"Score: {mejor['score_contaminacion']:.1f}",
        delta_color="normal"
    )

    # KPI 3: Promedio PM2.5 Lima
    prom_pm25 = df["pm2_5"].mean()
    col3.metric(
        label="🌫️ PM2.5 Promedio Lima",
        value=f"{prom_pm25:.2f} µg/m³",
        delta=f"{(prom_pm25/5.0):.1f}x sobre OMS",
        delta_color="inverse"
    )

    # KPI 4: Distritos sobre estándar OMS
    sobre_oms = df["supera_oms_pm25"].sum()
    col4.metric(
        label="🚨 Sobre estándar OMS",
        value=f"{sobre_oms} distritos",
        delta=f"{sobre_oms/len(df)*100:.0f}% del total",
        delta_color="inverse"
    )

    # KPI 5: Distritos mostrados (con filtros)
    col5.metric(
        label="📍 Distritos seleccionados",
        value=f"{len(df_filtrado)} / {len(df)}",
        delta="Según filtros activos"
    )

    st.markdown("---")

# ── 8. Mapa interactivo ──────────────────────────────────────
def render_mapa(df_filtrado: pd.DataFrame):
    st.subheader("🗺️ Mapa de Calidad del Aire — Lima Metropolitana")

    if df_filtrado.empty:
        st.warning("⚠️ No hay datos con los filtros seleccionados.")
        return

    fig_mapa = px.scatter_mapbox(
        df_filtrado,
        lat="latitud",
        lon="longitud",
        color="nivel_aqi",
        color_discrete_map=COLORES_AQI,
        size="pm2_5",
        size_max=30,
        hover_name="distrito",
        hover_data={
            "latitud":             False,
            "longitud":            False,
            "nivel_aqi":           True,
            "aqi":                 True,
            "pm2_5":               ":.2f",
            "pm10":                ":.2f",
            "no2":                 ":.4f",
            "zona":                True,
            "score_contaminacion": ":.2f",
            "recomendacion":       True,
        },
        labels={
            "nivel_aqi":           "Nivel AQI",
            "pm2_5":               "PM2.5 (µg/m³)",
            "pm10":                "PM10 (µg/m³)",
            "no2":                 "NO₂ (µg/m³)",
            "zona":                "Zona",
            "score_contaminacion": "Score Contaminación",
            "recomendacion":       "Recomendación",
        },
        mapbox_style="carto-darkmatter",
        center={"lat": -12.05, "lon": -77.05},
        zoom=10,
        height=520,
        title=""
    )

    fig_mapa.update_layout(
        margin={"r": 0, "t": 0, "l": 0, "b": 0},
        legend=dict(
            title="Nivel AQI",
            orientation="v",
            x=0.01, y=0.99,
            bgcolor="rgba(22,33,62,0.8)",
            font=dict(color="white")
        )
    )

    st.plotly_chart(fig_mapa, use_container_width=True)
    st.caption("💡 Pasa el cursor sobre cada punto para ver detalles. El tamaño del punto representa el nivel de PM2.5.")

# ── 9. Ranking de distritos ──────────────────────────────────
def render_ranking(df_filtrado: pd.DataFrame, contaminante: str, top_n: int):
    st.subheader(f"🏆 Ranking de Distritos por {contaminante.upper()}")

    if df_filtrado.empty:
        st.warning("⚠️ No hay datos con los filtros seleccionados.")
        return

    df_top = df_filtrado.nlargest(top_n, contaminante)

    etiquetas = {
        "pm2_5": "PM2.5 (µg/m³)",
        "pm10":  "PM10 (µg/m³)",
        "no2":   "NO₂ (µg/m³)",
        "o3":    "O₃ (µg/m³)",
        "so2":   "SO₂ (µg/m³)",
        "co":    "CO (µg/m³)",
    }

    fig_bar = px.bar(
        df_top.sort_values(contaminante, ascending=True),
        x=contaminante,
        y="distrito",
        orientation="h",
        color="zona",
        color_discrete_map=COLORES_ZONA,
        text=contaminante,
        labels={
            contaminante: etiquetas.get(contaminante, contaminante),
            "distrito":   "Distrito",
            "zona":       "Zona"
        },
        height=max(350, top_n * 35),
        title=f"Top {top_n} distritos con mayor concentración de {contaminante.upper()}"
    )

    fig_bar.update_traces(texttemplate="%{text:.3f}", textposition="outside")
    fig_bar.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(gridcolor="rgba(255,255,255,0.1)"),
        legend=dict(title="Zona"),
        margin=dict(l=10, r=80, t=50, b=10)
    )

    st.plotly_chart(fig_bar, use_container_width=True)

# ── 10. Gráfico de contaminantes por zona ───────────────────
def render_por_zona(df_filtrado: pd.DataFrame, contaminante: str):
    st.subheader(f"📍 {contaminante.upper()} Promedio por Zona de Lima")

    if df_filtrado.empty:
        st.warning("⚠️ No hay datos con los filtros seleccionados.")
        return

    df_zona = (
        df_filtrado
        .groupby("zona")[contaminante]
        .agg(["mean", "max", "min"])
        .reset_index()
        .rename(columns={"mean": "Promedio", "max": "Máximo", "min": "Mínimo"})
        .sort_values("Promedio", ascending=False)
    )

    fig_zona = px.bar(
        df_zona,
        x="zona",
        y="Promedio",
        color="zona",
        color_discrete_map=COLORES_ZONA,
        error_y=df_zona["Máximo"] - df_zona["Promedio"],
        error_y_minus=df_zona["Promedio"] - df_zona["Mínimo"],
        text="Promedio",
        labels={"zona": "Zona", "Promedio": f"{contaminante.upper()} Promedio (µg/m³)"},
        title=f"Concentración promedio de {contaminante.upper()} por zona geográfica",
        height=400
    )

    fig_zona.update_traces(texttemplate="%{text:.3f}", textposition="outside")
    fig_zona.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
        yaxis=dict(gridcolor="rgba(255,255,255,0.1)"),
        margin=dict(l=10, r=10, t=50, b=10)
    )

    st.plotly_chart(fig_zona, use_container_width=True)

# ── 11. Comparador de contaminantes ─────────────────────────
def render_radar(df_filtrado: pd.DataFrame):
    st.subheader("🕸️ Perfil de Contaminantes por Distrito")

    if df_filtrado.empty:
        st.warning("⚠️ No hay datos con los filtros seleccionados.")
        return

    distritos_opciones = sorted(df_filtrado["distrito"].tolist())
    seleccionados = st.multiselect(
        "Selecciona hasta 4 distritos para comparar:",
        options=distritos_opciones,
        default=distritos_opciones[:3] if len(distritos_opciones) >= 3 else distritos_opciones,
        max_selections=4
    )

    if not seleccionados:
        st.info("Selecciona al menos un distrito para ver el gráfico radar.")
        return

    contaminantes_radar = ["pm2_5", "pm10", "no2", "o3", "so2"]
    etiquetas_radar     = ["PM2.5", "PM10", "NO₂", "O₃", "SO₂"]

    fig_radar = go.Figure()

    # Colores en formato rgba() para línea y relleno (con transparencia)
    colores_radar = [
        {"linea": "rgba(233,69,96,1.0)",  "relleno": "rgba(233,69,96,0.2)"},
        {"linea": "rgba(15,52,96,1.0)",   "relleno": "rgba(15,52,96,0.2)"},
        {"linea": "rgba(83,52,131,1.0)",  "relleno": "rgba(83,52,131,0.2)"},
        {"linea": "rgba(33,150,243,1.0)", "relleno": "rgba(33,150,243,0.2)"},
    ]

    for i, distrito in enumerate(seleccionados):
        fila = df_filtrado[df_filtrado["distrito"] == distrito].iloc[0]
        valores = [fila[c] for c in contaminantes_radar]
        valores.append(valores[0])  # cerrar el polígono

        color = colores_radar[i % len(colores_radar)]

        fig_radar.add_trace(go.Scatterpolar(
            r=valores,
            theta=etiquetas_radar + [etiquetas_radar[0]],
            fill="toself",
            name=distrito,
            line_color=color["linea"],
            fillcolor=color["relleno"]
        ))

    fig_radar.update_layout(
        polar=dict(
            radialaxis=dict(visible=True, gridcolor="rgba(255,255,255,0.2)"),
            angularaxis=dict(gridcolor="rgba(255,255,255,0.2)")
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", y=-0.1),
        height=450,
        title="Comparación de perfil de contaminantes entre distritos"
    )

    st.plotly_chart(fig_radar, use_container_width=True)

# ── 12. Tabla de datos detallada ─────────────────────────────
def render_tabla(df_filtrado: pd.DataFrame):
    st.subheader("📋 Datos Detallados por Distrito")

    columnas_mostrar = [
        "ranking_contaminacion", "distrito", "zona",
        "nivel_aqi", "categoria_riesgo",
        "pm2_5", "pm10", "no2", "o3",
        "score_contaminacion", "ratio_pm25_oms",
        "tiene_estacion", "poblacion"
    ]

    columnas_validas = [c for c in columnas_mostrar if c in df_filtrado.columns]
    df_tabla = df_filtrado[columnas_validas].sort_values(
        "ranking_contaminacion"
    ).reset_index(drop=True)

    # Renombrar columnas para mejor presentación
    rename_map = {
        "ranking_contaminacion": "Ranking",
        "distrito":              "Distrito",
        "zona":                  "Zona",
        "nivel_aqi":             "Nivel AQI",
        "categoria_riesgo":      "Riesgo Salud",
        "pm2_5":                 "PM2.5 (µg/m³)",
        "pm10":                  "PM10 (µg/m³)",
        "no2":                   "NO₂ (µg/m³)",
        "o3":                    "O₃ (µg/m³)",
        "score_contaminacion":   "Score",
        "ratio_pm25_oms":        "Ratio OMS PM2.5",
        "tiene_estacion":        "Est. Oficial",
        "poblacion":             "Población",
    }
    df_tabla = df_tabla.rename(columns=rename_map)

    st.dataframe(
        df_tabla,
        use_container_width=True,
        hide_index=True,
        height=400,
        column_config={
            "Score": st.column_config.ProgressColumn(
                "Score Contaminación",
                min_value=0,
                max_value=10,
                format="%.2f"
            ),
            "Ratio OMS PM2.5": st.column_config.NumberColumn(
                "Ratio OMS PM2.5",
                format="%.1fx",
                help="Veces que supera el estándar OMS de PM2.5 (5 µg/m³)"
            ),
            "Población": st.column_config.NumberColumn(
                "Población",
                format="%d hab."
            ),
            "Est. Oficial": st.column_config.CheckboxColumn(
                "Estación Oficial",
                help="Tiene estación de monitoreo SENAMHI/MINAM"
            ),
        }
    )

    # Botón de descarga
    csv_descarga = df_tabla.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Descargar tabla como CSV",
        data=csv_descarga,
        file_name="airelima_datos.csv",
        mime="text/csv"
    )

# ── 13. Panel educativo sobre el AQI ────────────────────────
def render_educativo():
    with st.expander("ℹ️ ¿Qué es el AQI y cómo interpretarlo?", expanded=False):
        st.markdown("""
        ### 🌫️ Índice de Calidad del Aire (AQI)

        El **AQI (Air Quality Index)** es una escala numérica que indica qué tan limpio
        o contaminado está el aire y qué efectos puede tener en la salud.

        | Valor AQI | Nivel | Color | Recomendación |
        |-----------|-------|-------|---------------|
        | 1 | Bueno | 🟢 | Condiciones ideales para actividades al aire libre |
        | 2 | Aceptable | 🟡 | Personas muy sensibles deben limitar esfuerzo prolongado |
        | 3 | Moderado | 🟠 | Niños y adultos mayores deben reducir actividad exterior |
        | 4 | Malo | 🔴 | Toda la población puede verse afectada |
        | 5 | Muy malo | 🟣 | Alerta sanitaria — evite salir al exterior |

        ### 🧪 Contaminantes monitoreados
        - **PM2.5** — Partículas finas (< 2.5 µm). Estándar OMS: 5 µg/m³ anual
        - **PM10** — Partículas gruesas (< 10 µm). Estándar OMS: 15 µg/m³ anual
        - **NO₂** — Dióxido de nitrógeno. Principalmente de vehículos
        - **O₃** — Ozono troposférico. Se forma por reacciones fotoquímicas
        - **SO₂** — Dióxido de azufre. Principalmente de industria y combustibles
        - **CO** — Monóxido de carbono. Gas inodoro producido por combustión incompleta

        ### 📊 Fuentes de datos utilizadas
        1. **OpenWeatherMap Air Pollution API** — Datos de contaminantes en tiempo real
        2. **SENAMHI / MINAM (Portal Datos Abiertos)** — Red de estaciones oficiales
        3. **INEI / Municipalidad de Lima** — Datos geográficos y demográficos
        """)

# ── 14. Footer ───────────────────────────────────────────────
def render_footer(df: pd.DataFrame):
    st.markdown("---")
    col1, col2, col3 = st.columns(3)

    with col1:
        st.caption("🎓 **AireLima** — Proyecto Aplicativo")
        st.caption("Lenguaje de Ciencia de Datos II (4364)")
        st.caption("CIBERTEC 2026")

    with col2:
        st.caption(f"📅 Última actualización de datos:")
        if "fecha_consulta" in df.columns:
            fecha = pd.to_datetime(df["fecha_consulta"]).max()
            st.caption(f"   {fecha.strftime('%d/%m/%Y %H:%M')}")

    with col3:
        st.caption("👤 Autor: Jonathan Jorch Delgado Paima")
        st.caption("📊 Registros en dataset: 25 distritos")
        st.caption("🔗 Fuentes: OpenWeatherMap · SENAMHI · INEI")

# ── 15. App principal ────────────────────────────────────────
def main():
    # Cargar datos
    df = cargar_datos()

    # Header
    render_header()

    # Sidebar con filtros
    df_filtrado, contaminante, top_n = render_sidebar(df)

    # Alerta si el filtro deja pocos datos
    if len(df_filtrado) == 0:
        st.error("⚠️ Los filtros seleccionados no devuelven resultados. Ajusta los filtros en el panel izquierdo.")
        return
    elif len(df_filtrado) < 5:
        st.warning(f"⚠️ Solo hay {len(df_filtrado)} distritos con los filtros actuales. Los gráficos pueden verse limitados.")

    # KPIs
    render_kpis(df, df_filtrado)

    # Mapa
    render_mapa(df_filtrado)

    # Fila 1: Ranking + Por Zona
    col1, col2 = st.columns([1, 1])
    with col1:
        render_ranking(df_filtrado, contaminante, top_n)
    with col2:
        render_por_zona(df_filtrado, contaminante)

    # Radar comparativo
    render_radar(df_filtrado)

    # Tabla de datos
    render_tabla(df_filtrado)

    # Panel educativo
    render_educativo()

    # Footer
    render_footer(df)

# ── 16. Punto de entrada ─────────────────────────────────────
if __name__ == "__main__":
    main()
