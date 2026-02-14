import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import timedelta
import io

# Configuración de página
st.set_page_config(page_title="Gestor de Proyectos", layout="wide")

# --- 1. ESTILOS CSS (Mejoras visuales) ---
st.markdown("""
    <style>
    /* Ajuste para que el título de la tabla esté pegado a la toolbar */
    .stDataFrame { margin-top: -10px; }
    /* Botón de descarga final grande y centrado */
    .stDownloadButton button {
        width: 100%;
        background-color: #28a745;
        color: white;
        font-weight: bold;
    }
    </style>
    """, unsafe_allow_html=True)

# --- 2. PANEL DE CONTROL SUPERIOR ---
# Aquí ponemos la configuración visual para que esté "a la altura" del inicio
with st.expander("🎨 Ajustes de Diseño (Fuentes y Tamaños)", expanded=False):
    col_s1, col_s2, col_s3, col_s4 = st.columns(4)
    with col_s1:
        fuente_tipo = st.selectbox("Fuente", ["Arial", "Roboto", "Times New Roman"], index=0)
    with col_s2:
        tamano_fuente = st.slider("Tamaño Texto", 10, 24, 14)
    with col_s3:
        es_negrita = st.checkbox("Negrita", value=True)
    with col_s4:
        grosor_barra = st.slider("Grosor Barras", 0.1, 1.0, 0.9)

# --- 3. ENCABEZADO DEL PROYECTO ---
st.markdown("### 🛠️ Configuración del Proyecto")
col1, col2, col3 = st.columns([2, 2, 1])
with col1:
    titulo = st.text_input("Título", "Implementación de Sistema")
with col2:
    empresa = st.text_input("Empresa", "Mi Empresa S.A.C.")
with col3:
    inicio_ref = st.date_input("Referencia Inicio", pd.to_datetime("today"))

st.divider()

# --- 4. DATOS Y VISTA ---
col_izq, col_der = st.columns([1, 3])

# COLUMNA IZQUIERDA: Selector de Vista
with col_izq:
    st.markdown("### 👁️ Vista")
    modo_vista = st.radio("Escala:", ["Días", "Semanas", "Meses"], label_visibility="collapsed")
    st.info("💡 Usa la rueda del mouse sobre el gráfico para hacer zoom.")

# COLUMNA DERECHA: Tabla de Datos
with col_der:
    # Título pegado a la tabla como pediste
    st.markdown("### 📝 Tabla de Actividades") 
    
    COLORES = {
        "Azul": "#007bff", "Rojo": "#dc3545", "Verde": "#28a745", 
        "Naranja": "#fd7e14", "Morado": "#6f42c1", "Negro": "#343a40"
    }

    if 'df_data' not in st.session_state:
        st.session_state.df_data = pd.DataFrame({
            'ID': ['1', '2', '3', '4'],
            'Actividad': ['Planificación', 'Diseño', 'Desarrollo', 'Pruebas'],
            'Duracion': [3, 5, 10, 4],
            'Predecesora': ['', '1', '2', '3'],
            'Color': ['Azul', 'Naranja', 'Verde', 'Rojo']
        })

    df_editado = st.data_editor(
        st.session_state.df_data,
        num_rows="dynamic",
        use_container_width=True,
        column_config={
            "Color": st.column_config.SelectboxColumn("Color", options=list(COLORES.keys()), required=True),
            "ID": st.column_config.TextColumn("ID", width="small"),
            "Duracion": st.column_config.NumberColumn("Días", min_value=1, max_value=365)
        }
    )

# --- 5. LÓGICA DE CÁLCULO ---
def procesar_cronograma(df, inicio_ref):
    tasks = df.to_dict('records')
    schedule = {}
    gantt_data = []
    fecha_base = pd.to_datetime(inicio_ref)

    for t in tasks:
        tid = str(t['ID'])
        try: dur = int(t['Duracion'])
        except: dur = 1
        pred = str(t['Predecesora']).strip()
        
        start = fecha_base
        if pred in schedule:
            start = schedule[pred]
        end = start + timedelta(days=dur)
        schedule[tid] = end
        
        gantt_data.append({
            'Tarea': f"{tid}. {t['Actividad']}",
            'Inicio': start,
            'Fin': end,
            'Color_Hex': COLORES.get(t['Color'], "#6c757d")
        })
    return pd.DataFrame(gantt_data)

# --- 6. GRÁFICO ---
if not df_editado.empty:
    df_final = procesar_cronograma(df_editado, inicio_ref)
    
    # Cálculos de rango para evitar espacios vacíos
    f_min = df_final['Inicio'].min()
    f_max = df_final['Fin'].max()
    
    st.markdown("---") # Separador visual antes del gráfico
    
    # Título HTML Integrado fuera del gráfico para que no se superponga
    fuente_titulo = "Times New Roman" if fuente_tipo == "Times New Roman" else "Arial"
    st.markdown(f"""
        <div style="text-align: center; font-family: {fuente_titulo}; margin-bottom: 20px;">
            <h1 style="margin:0; color: #2c3e50; font-size: 32px;">{titulo}</h1>
            <h3 style="margin:0; color: #7f8c8d; font-weight: normal;">{empresa}</h3>
        </div>
    """, unsafe_allow_html=True)
    
    fig = px.timeline(
        df_final, x_start="Inicio", x_end="Fin", y="Tarea",
        color="Color_Hex", color_discrete_map="identity"
    )
    
    # Configuración Eje Y
    fig.update_yaxes(
        autorange="reversed", title="",
        tickfont=dict(family=fuente_tipo, size=tamano_fuente, color="black", weight="bold" if es_negrita else "normal")
    )
    
    # Configuración Eje X
    estilo_fechas = dict(family="Arial Black", size=12, color="black")
    rango_x = [f_min, f_max] # Rango exacto
    
    common_x = dict(side="top", showgrid=True, gridcolor='#cccccc', gridwidth=1, tickfont=estilo_fechas, range=rango_x)

    if modo_vista == "Días":
        fig.update_xaxes(tickformat="%d\n%b", dtick="D1", **common_x)
    elif modo_vista == "Semanas":
        fig.update_xaxes(tickformat="Semana\n%V", dtick=604800000.0, **common_x)
    elif modo_vista == "Meses":
        fig.update_xaxes(tickformat="%B\n%Y", dtick="M1", **common_x)

    fig.update_layout(
        plot_bgcolor='white',
        height=100 + (len(df_final) * 45), # Altura automática
        bargap=1.0 - grosor_barra,
        margin=dict(t=50, b=10, l=10, r=10),
        showlegend=False,
        font=dict(family=fuente_tipo)
    )

    # GRÁFICO LIMPIO (Sin toolbar flotante)
    st.plotly_chart(
        fig, 
        use_container_width=True,
        config={'displayModeBar': False} # <--- ESTO OCULTA LOS ICONOS MOLESTOS
    )
    
    # --- 7. BOTÓN DE DESCARGA (AL FINAL) ---
    buffer = io.StringIO()
    fig.write_html(buffer, include_plotlyjs='cdn')
    html_bytes = buffer.getvalue().encode()
    
    col_vacio, col_boton, col_vacio2 = st.columns([1, 2, 1])
    with col_boton:
        st.download_button(
            label="💾 DESCARGAR GRÁFICO (HTML INTERACTIVO)",
            data=html_bytes,
            file_name="cronograma.html",
            mime="text/html"
        )