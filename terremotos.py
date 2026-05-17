# Importa la librería Streamlit para construir la interfaz web e interactiva del dashboard
import streamlit as st

# Importa la librería requests para hacer peticiones HTTP y consumir la API externa de terremotos
import requests

# Importa Plotly Express para crear los gráficos interactivos (histograma y barras) de forma sencilla
import plotly.express as px

# Importa Pandas para estructurar, limpiar y filtrar los datos en tablas bidimensionales (DataFrames)
import pandas as pd

# Importa el objeto datetime de la librería estándar para manejar y formatear fechas y horas
from datetime import datetime

# Importa la librería time para pausar la ejecución del script (generar el delay de la automatización)
import time

# Configura las propiedades iniciales de la página web (debe ser la primera directiva de Streamlit en ejecutarse)
st.set_page_config(
    page_title="Dashboard Terremotos - Tiempo Real",  # Define el título que se verá en la pestaña del navegador
    page_icon="",  # Define el emoticono que aparecerá como favicon en la pestaña de la web
    layout="wide",  # Configura la interfaz en modo ancho para aprovechar toda la pantalla en lugar de un contenedor centrado
)

# Define una constante con los segundos de espera (1 minuto) para el bucle de actualización automática
INTERVALO_SEGUNDOS = 60  

# Guarda la URL de la API pública de USGS que devuelve los terremotos de los últimos 7 días en formato GeoJSON
URL = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_week.geojson"

# Lista estática de strings con nombres de regiones geográficas que alimentará las opciones del componente multiselect
REGIONES = ["Africa", "Alaska", "Antarctica", "Asia", "Atlantic", "California", "Canada",
            "Caribbean", "Europe", "Hawaii", "Indian Ocean", "Mexico", "Middle East",
            "New Zealand", "Pacific", "South America", "United States"]

# Declara la función encargada de conectarse a internet, descargar los datos crudos y estructurarlos
def obtener_terremotos():
    """Llama a la API de USGS y devuelve un DataFrame limpio con los terremotos de la última semana.
    Si la API falla (sin internet o error del servidor), devuelve None.
    """
    try:
        # Realiza una petición GET a la API con un tiempo límite de espera de 10 segundos para evitar bloqueos
        r = requests.get(URL, timeout=10)
        
        # Evalúa el código de estado HTTP; levanta una excepción automáticamente si es diferente de 200 (error)
        r.raise_for_status()  
        
        # Transforma la respuesta en formato string/texto de la API a un diccionario nativo de Python usando JSON
        raw = r.json()

        # Inicializa una lista vacía para almacenar los diccionarios limpios que representarán cada fila del dataset
        filas = []
        
        # Itera sobre cada elemento (terremoto) dentro de la lista de características extraída del JSON original
        for feature in raw["features"]:
            # Guarda en 'p' el sub-diccionario que contiene las propiedades principales del sismo (magnitud, lugar, etc.)
            p = feature["properties"]
            
            # Guarda en 'coords' la lista que contiene la longitud, latitud y profundidad en el nodo geometry
            coords = feature["geometry"]["coordinates"]
            
            # Añade un nuevo diccionario limpio con los campos necesarios a nuestra lista de filas
            filas.append({
                "magnitud":  p["mag"],  # Extrae el valor numérico de la magnitud del terremoto
                "lugar": p["place"] if p["place"] else "Desconocido",  # Extrae la ubicación; usa un valor por defecto si viene nulo
                "tiempo": datetime.utcfromtimestamp(p["time"] / 1000).strftime("%Y-%m-%d %H:%M"),  # Pasa de milisegundos Unix a fecha legible año-mes-día hora:min
                "longitud": coords[0],  # Extrae la coordenada de longitud (primer elemento de la lista coordinates)
                "latitud": coords[1],  # Extrae la coordenada de latitud (segundo elemento de la lista coordinates)
                "tsunami": p["tsunami"],  # Extrae la bandera indicativa (0 o 1) de si se generó alerta de tsunami
            })

        # Convierte la lista de diccionarios en un objeto DataFrame bidimensional de Pandas
        df = pd.DataFrame(filas)
        
        # Elimina del DataFrame cualquier registro que tenga un valor vacío o nulo en la columna de magnitud
        df = df.dropna(subset=["magnitud"])          
        
        # Fuerza a que toda la columna de magnitud contenga tipos numéricos flotantes para poder operar matemáticamente
        df["magnitud"] = df["magnitud"].astype(float)
        
        # Devuelve el DataFrame procesado y listo para ser utilizado en los filtros y componentes visuales
        return df

    # Captura cualquier excepción o error que ocurra en el bloque try (fallos de conexión, JSON corrupto, etc.)
    except Exception as e:
        # Imprime el mensaje de error directamente en la terminal de ejecución para tareas de depuración
        print(f"Error al llamar a la API: {e}")
        
        # Devuelve un valor nulo indicando que la extracción de datos no se pudo completar correctamente
        return None


# --- Inicializar session state ---
# Comprueba si la clave "df_terremotos" no existe todavía en el diccionario de estado de la sesión actual
if "df_terremotos" not in st.session_state:
    # Almacena el DataFrame resultante de la API en el session_state para mantener los datos persistentes entre rescritos de página
    st.session_state["df_terremotos"] = obtener_terremotos()
    
    # Registra la hora exacta en formato hora:minuto:segundo del momento en el que se descargaron los datos
    st.session_state["ultima_carga"] = datetime.now().strftime("%H:%M:%S")

# Asigna a una variable el DataFrame guardado en el estado de la sesión para trabajar con él de forma local
df_raw = st.session_state["df_terremotos"]

# --- Control de errores de conexión ---
# Comprueba si el DataFrame local es None, lo que significa que la llamada a la función falló previamente
if df_raw is None:
    # Muestra un componente visual de alerta de error en la interfaz web del dashboard informando al usuario
    st.error("No se pudo conectar con la API de USGS. Reintentando...")
    
    # Pausa la ejecución del script el tiempo marcado por la constante antes de intentar la reconexión
    time.sleep(INTERVALO_SEGUNDOS)
    
    # Fuerza a Streamlit a reiniciar todo el flujo del script desde la línea 1 para volver a intentar la descarga
    st.rerun()

# --- Título ---
# Despliega un encabezado principal H1 en la interfaz web usando texto y un emoticono en formato Markdown
st.title("Dashboard Terremotos — Tiempo Real (USGS)")

# Añade un texto secundario en formato pequeño y gris indicando la autoría y la hora de la última actualización
st.caption(f"Fuente: USGS Earthquake Hazards Program · Última actualización: {st.session_state['ultima_carga']}")

# Dibuja una línea horizontal en toda la anchura de la interfaz para separar visualmente las secciones
st.divider()

# --- Controles interactivos ---
# Divide el espacio horizontal de la aplicación en 2 columnas con una proporción de tamaño relativo de 1 a 2
col_ctrl1, col_ctrl2 = st.columns([1, 2])

# Abre el contexto de trabajo de la primera columna (la más estrecha de la izquierda)
with col_ctrl1:
    # Genera un componente interactivo de tipo deslizador doble y asigna sus límites a dos variables locales
    mag_min, mag_max = st.slider(
        "Filtrar por magnitud:",  # Etiqueta de texto explicativa sobre el control interactivo
        min_value=0.0,  # Límite inferior absoluto del rango permitido en el slider
        max_value=10.0,  # Límite superior absoluto del rango permitido en el slider
        value=(0.0, 10.0),  # Posición inicial por defecto de los dos selectores del slider (rango completo)
        step=0.5,  # Incremento mínimo permitido al arrastrar los selectores del rango
    )

# Abre el contexto de trabajo de la segunda columna (la más ancha de la derecha)
with col_ctrl2:
    # Genera un componente de selección múltiple que permite escoger elementos de una lista predefinida
    regiones_sel = st.multiselect(
        "Filtrar por región (deja vacío para ver todas):",  # Mensaje indicativo para el usuario del dashboard
        options=REGIONES,  # Lista con las opciones de texto disponibles para ser seleccionadas en el desplegable
        default=[],  # Configura el componente para que empiece completamente vacío de forma predeterminada
    )

# Vuelve a dibujar una línea horizontal divisoria para delimitar la sección de los componentes de control
st.divider()

# --- Aplicar filtros al DataFrame ---
# Realiza una copia independiente en memoria del DataFrame original para no alterar los datos fuente del session_state
df = df_raw.copy()

# Sobrescribe el DataFrame 'df' aplicando un filtro booleano que valida que las magnitudes estén dentro del rango del slider
df = df[(df["magnitud"] >= mag_min) & (df["magnitud"] <= mag_max)]

# Evalúa si la lista de regiones seleccionadas en el multiselect no se encuentra vacía
if regiones_sel:
    # Une los nombres de la lista usando el carácter "|" para crear una expresión regular con operadores lógicos "OR"
    patron = "|".join(regiones_sel)
    
    # Filtra las filas manteniendo únicamente los registros donde la columna "lugar" contenga alguna de las regiones del patrón
    df = df[df["lugar"].str.contains(patron, case=False, na=False)]

# --- KPIs — calculados a partir de los datos filtrados ---
# Divide horizontalmente la interfaz en 3 columnas de idéntico tamaño para alojar los paneles de indicadores
kpi1, kpi2, kpi3 = st.columns(3)

# Dibuja el primer KPI numérico en la primera columna mostrando el recuento total de filas (sismos que cumplen el filtro)
kpi1.metric("Total de terremotos", f"{len(df)}")

# Dibuja el segundo KPI numérico calculando el valor máximo de la columna magnitud; si no hay datos, muestra un guion largo
kpi2.metric("Magnitud máxima", f"{df['magnitud'].max():.1f}" if not df.empty else "—")

# Dibuja el tercer KPI sumando todos los valores de alerta de tsunami (1) para conocer el volumen total con alerta activa
kpi3.metric("Con alerta de tsunami", f"{int(df['tsunami'].sum())}" if not df.empty else "—")

# Añade otra línea de separación física antes de comenzar con la distribución de los componentes gráficos
st.divider()

# --- Gráficos ---
# Divide horizontalmente el espacio del dashboard en 2 columnas iguales para renderizar los gráficos en paralelo
col_izq, col_der = st.columns(2)

# Abre el contexto de ejecución para construir el bloque visual dentro de la columna de la izquierda
with col_izq:
    # Crea un objeto de gráfico tipo histograma interactivo de Plotly utilizando el DataFrame filtrado actual
    fig_hist = px.histogram(
        df,  # El DataFrame que contiene los datos a graficar
        x="magnitud",  # Define la columna que se agrupará y distribuirá a lo largo del eje horizontal X
        nbins=20,  # Especifica el número objetivo de barras o intervalos de agrupación para el histograma
        title="Distribución de terremotos por magnitud",  # Configura el texto del título principal del gráfico
        labels={"magnitud": "Magnitud", "count": "Número de terremotos"},  # Renombra las etiquetas de los ejes de forma limpia
        template="plotly_dark",  # Aplica una plantilla estética visual de modo oscuro nativa de Plotly
        color_discrete_sequence=["orangered"],  # Asigna un color naranja-rojizo plano para pintar las barras del gráfico
    )
    # Actualiza propiedades de diseño del gráfico, en este caso forzando el título del eje vertical Y de forma explícita
    fig_hist.update_layout(yaxis_title="Número de terremotos")
    
    # Renderiza e incrusta el objeto del gráfico interactivo de Plotly dentro de la interfaz web de Streamlit
    st.plotly_chart(fig_hist, use_container_width=True)

# Abre el contexto de ejecución para construir el bloque visual dentro de la columna de la derecha
with col_der:
    # Ordena el DataFrame filtrado descendentemente por magnitud y extrae exclusivamente las primeras 10 filas
    top10 = df.sort_values("magnitud", ascending=False).head(10)
    
    # Crea un objeto de gráfico interactivo de barras utilizando el subconjunto de datos de los 10 sismos más fuertes
    fig_barras = px.bar(
        top10,  # El DataFrame con las 10 filas seleccionadas previamente
        x="magnitud",  # Asigna la magnitud al eje horizontal X (determinará la longitud de la barra)
        y="lugar",  # Asigna la columna lugar al eje vertical Y (creando un formato de visualización horizontal)
        orientation="h",  # Configura explícitamente la orientación del gráfico para que las barras sean horizontales
        title="Top 10 terremotos más fuertes",  # Configura el texto del título principal de este bloque gráfico
        labels={"magnitud": "Magnitud", "lugar": "Lugar"},  # Renombra las etiquetas visibles de los ejes coordenados
        template="plotly_dark",  # Mantiene la coherencia visual aplicando la plantilla estética oscura
        color="magnitud",  # Indica a Plotly que varíe el color de cada barra en función del valor numérico de su magnitud
        color_continuous_scale="Reds",  # Aplica una escala cromática de gradientes que va desde tonos claros a rojos intensos
    )
    # Configura el diseño: ordena el eje Y para que la barra más larga quede arriba y oculta la barra de escala de color
    fig_barras.update_layout(yaxis={"categoryorder": "total ascending"}, coloraxis_showscale=False)
    
    # Renderiza e incrusta el gráfico de barras horizontales optimizándolo para ocupar el ancho total de su columna
    st.plotly_chart(fig_barras, use_container_width=True)

# --- Automatización: recarga la API cada minuto ---
# Pausa de manera síncrona la ejecución de todo el script durante el tiempo definido por INTERVALO_SEGUNDOS (60s)
time.sleep(INTERVALO_SEGUNDOS)

# Una vez superado el tiempo de pausa, sobreescribe los datos del session_state volviendo a llamar a la función de la API
st.session_state["df_terremotos"] = obtener_terremotos()

# Actualiza la variable de sesión guardando la nueva hora exacta del sistema en la que concluyó la recarga de datos
st.session_state["ultima_carga"] = datetime.now().strftime("%H:%M:%S")

# Ejecuta una interrupción inmediata de Streamlit que destruye la vista actual y reinicia el script completo desde la línea 1
st.rerun()