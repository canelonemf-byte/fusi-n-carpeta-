"""
Proyecto España: Transición Energética y Descarbonización
Aplicación unificada Streamlit para gestión de inventario documental,
mapa de proyectos energéticos georreferenciados, peticiones al MITECO, programa cuántico, metodología y aviso legal.
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import folium
import pandas as pd
import plotly.express as px
import streamlit as st

try:
    import streamlit_folium as stf
    HAS_STREAMLIT_FOLIUM = True
except ImportError:
    HAS_STREAMLIT_FOLIUM = False

# Configuración de página
st.set_page_config(
    page_title="España: Transición Energética",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_DIR = Path(__file__).resolve().parent
INVENTORY_PATH = BASE_DIR / "data" / "table_20260925.csv"
PROJECTS_PATH = BASE_DIR / "data" / "proyectos.csv"
PROJECTS_ALT_PATH = BASE_DIR / "proyectos_20_completos.csv"
PROJECTS_ALT_PATH_FALLBACK = BASE_DIR / "proyectos_ejemplo-v2.csv"

REQUIRED_INVENTORY_COLUMNS = {"Archivo", "Formato", "Uso"}
REQUIRED_PROJECT_COLUMNS = {
    "Proyecto", "Latitud", "Longitud", "Tecnología",
    "Capacidad", "Inversión_MEUR", "Estado", "Fuente", "Fecha_consulta"
}

# Mapeo estructurado de Peticiones MITECO y sus proyectos asociados
PETICIONES_MITECO = {
    "Petición 01": {
        "titulo": "Declaración de Infraestructura Crítica",
        "descripcion": "Declaración de interés general para agilizar licencias y tramitación prioritaria de proyectos de combustibles renovables.",
        "proyectos_relacionados": [
            "Moeve Huelva (Biocombustibles y H₂)",
            "Petronor Muskiz (H₂ y Descarbonización)",
            "Valle Andaluz del Hidrógeno (San Roque)",
            "BP Castellón (e-Metanol y H₂ verde)"
        ],
        "badge": "Prioridad Regulatoria",
        "icono": "🏛️"
    },
    "Petición 02": {
        "titulo": "Fondo Dual-Fuel de 500 M€",
        "descripcion": "Subvención directa para transformar 10.000 vehículos diésel pesados a sistema híbrido GNC/diésel en 18 meses.",
        "proyectos_relacionados": [
            "Fondo Dual-Fuel Conversión Flotas Diésel",
            "Adaptación Dual-Fuel Buques Marítimos Vigo"
        ],
        "badge": "500 M€ Directos",
        "icono": "🚚"
    },
    "Petición 03": {
        "titulo": "Programa Cuántico de 100 M€",
        "descripcion": "Programa a 3 años (100 M€) con IBM, NTT DATA, IDENER e ICIQ para simulación molecular de e-fuels y optimización logística de red.",
        "proyectos_relacionados": [
            "Programa Cuántico MITECO - Madrid"
        ],
        "badge": "100 M€ I+D",
        "icono": "⚛️"
    },
    "Petición 04": {
        "titulo": "Marco Regulatorio Estable",
        "descripcion": "Garantías jurídicas e incentivos de mercado para asegurar la viabilidad comercial del H₂ verde, e-fuels, SAF y amoníaco.",
        "proyectos_relacionados": [
            "Planta Amoníaco Verde Ferrol",
            "Proyecto e-Fuels Aviación Madrid-Barajas",
            "Hidrogeneras Corredor Mediterráneo Valencia",
            "Planta Biometano Agrícola Valladolid",
            "Red Logística e-Metanol Sevilla"
        ],
        "badge": "Garantía Jurídica",
        "icono": "⚖️"
    },
    "Petición 05": {
        "titulo": "Plan Estatal de Formación Profesional",
        "descripcion": "Capacitación técnica intensiva de soldadores de alta presión, tuberos y especialistas de obra civil para la construcción de plantas de H₂ y biocombustibles.",
        "proyectos_relacionados": [
            "Biorrefinería y SAF Puertollano",
            "Moeve Huelva (Biocombustibles y H₂)",
            "Petronor Muskiz (H₂ y Descarbonización)"
        ],
        "badge": "Capital Humano",
        "icono": "🎓"
    }
}


def classify_initiative_type(row: pd.Series) -> str:
    """Clasifica el tipo de iniciativa entre Planta Industrial, Conversión Flotas o I+D / Formación."""
    tech = str(row.get("Tecnología", "")).lower()
    proj = str(row.get("Proyecto", "")).lower()

    if "cuántica" in tech or "cuántico" in proj or "i+d" in tech:
        return "I+D e Innovación Tecnológica"
    elif "dual-fuel" in tech or "conversión" in tech or "flotas" in proj:
        return "Conversión de Flotas y Transporte"
    else:
        return "Planta de Producción Industrial"


def map_peticion_miteco(row: pd.Series) -> str:
    """Asigna la petición MITECO correspondiente según el proyecto."""
    proj = str(row.get("Proyecto", ""))
    for pet_id, pet_data in PETICIONES_MITECO.items():
        for rel_proj in pet_data["proyectos_relacionados"]:
            if rel_proj.lower() in proj.lower() or proj.lower() in rel_proj.lower():
                return f"{pet_id}: {pet_data['titulo']}"
    return "Petición 04: Marco Regulatorio Estable"


@st.cache_data(show_spinner=False)
def load_inventory(path: Path) -> pd.DataFrame:
    """Carga y valida el inventario documental del proyecto."""
    if not path.is_file():
        return pd.DataFrame([
            {"Archivo": "Propuesta_Espana_Sin_Petroleo_2026.pdf", "Formato": "PDF", "Uso": "Documento ejecutivo con gráficos"},
            {"Archivo": "mapa_proyectos_espana.html", "Formato": "HTML", "Uso": "Presentación interactiva (navegador)"},
            {"Archivo": "mapa_proyectos_espana.png", "Formato": "PNG", "Uso": "Imagen para insertar en Word/PPT"},
            {"Archivo": "propuesta.pdf", "Formato": "PDF", "Uso": "Versión tipográfica profesional (LaTeX)"},
        ])

    df = pd.read_csv(path, encoding="utf-8-sig")
    df.columns = df.columns.str.strip()
    return df


@st.cache_data(show_spinner=False)
def load_projects(primary_path: Path, alt_path: Path) -> pd.DataFrame | None:
    """Carga y valida el dataset de proyectos georreferenciados."""
    target_path = primary_path if primary_path.is_file() else (alt_path if alt_path.is_file() else (PROJECTS_ALT_PATH_FALLBACK if PROJECTS_ALT_PATH_FALLBACK.is_file() else None))
    if target_path is None:
        return None

    try:
        df = pd.read_csv(target_path, encoding="utf-8-sig")
        df.columns = df.columns.str.strip()
        df["Latitud"] = pd.to_numeric(df["Latitud"], errors="coerce")
        df["Longitud"] = pd.to_numeric(df["Longitud"], errors="coerce")
        df["Inversión_MEUR"] = pd.to_numeric(df["Inversión_MEUR"], errors="coerce").fillna(0.0)

        df = df.dropna(subset=["Latitud", "Longitud"])

        # Enriquecimiento dinámico con Tipo de Iniciativa y Petición MITECO
        df["Tipo_Iniciativa"] = df.apply(classify_initiative_type, axis=1)
        df["Peticion_MITECO"] = df.apply(map_peticion_miteco, axis=1)
        return df
    except (OSError, pd.errors.ParserError, UnicodeDecodeError, KeyError, ValueError) as exc:
        st.error(f"No se pudo cargar el catálogo de proyectos: {exc}")
        return None


def as_csv(dataframe: pd.DataFrame) -> bytes:
    """Convierte un DataFrame a CSV descargable UTF-8-SIG."""
    return dataframe.to_csv(index=False).encode("utf-8-sig")


def metric_card(label: str, value: str | int | float) -> None:
    """Muestra una métrica destacada."""
    if isinstance(value, (int, float)):
        val_str = f"{value:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".") if isinstance(value, float) else f"{value:,}".replace(",", ".")
    else:
        val_str = str(value)
    st.metric(label=label, value=val_str)


def render_projects_map(df_projects: pd.DataFrame) -> None:
    """Renderiza el mapa dinámico con marcadores interactivos por tecnología y tipo de iniciativa."""
    map_obj = folium.Map(
        location=[40.15, -3.70],
        zoom_start=6,
        tiles="OpenStreetMap",
        control_scale=True,
    )

    color_map = {
        "Biocombustible / H₂ verde": "green",
        "H₂ verde / Dual-Fuel": "blue",
        "Amoníaco NH₃ / H₂ verde": "purple",
        "H₂ verde / SAF": "orange",
        "Conversión Dual-Fuel GNC": "red",
        "Captura CO₂ Industrial": "darkred",
        "Biogás / Biometano": "darkgreen",
        "e-Metanol / H₂ verde": "cadetblue",
        "I+D Computación Cuántica": "black",
        "SAF / Biocombustible": "lightgreen",
        "Amoníaco NH₃ Logística": "purple",
        "H₂ verde": "blue",
        "Amoníaco NH₃": "purple",
        "e-Fuels / SAF": "orange",
        "Infraestructura H₂": "blue",
        "Biometano": "darkgreen",
        "Conversión Dual-Fuel Marítimo": "red",
        "e-Metanol Logística": "cadetblue",
        "e-Fuels Sintéticos": "orange"
    }

    icon_map = {
        "I+D e Innovación Tecnológica": "atom",
        "Conversión de Flotas y Transporte": "truck",
        "Planta de Producción Industrial": "industry"
    }

    for _, row in df_projects.iterrows():
        inv_text = f"{row['Inversión_MEUR']} M€" if row['Inversión_MEUR'] > 0 else "Por determinar (n.d.)"
        tipo_ini = row.get("Tipo_Iniciativa", "Planta Industrial")
        pet_mit = row.get("Peticion_MITECO", "Petición MITECO")

        popup_html = f"""
        <div style="font-family: sans-serif; width: 240px; line-height: 1.4;">
            <h4 style="margin: 0 0 5px 0; color: #1E3A8A;">{row['Proyecto']}</h4>
            <b>Tipo:</b> <span style="background-color:#E2E8F0; padding:2px 5px; border-radius:3px;">{tipo_ini}</span><br>
            <b>Tecnología:</b> {row['Tecnología']}<br>
            <b>Capacidad:</b> {row['Capacidad']}<br>
            <b>Inversión:</b> {inv_text}<br>
            <b>Estado:</b> {row['Estado']}<br>
            <b>MITECO:</b> {pet_mit.split(':')[0]}<br>
            <hr style="margin:6px 0; border: 0; border-top: 1px solid #ccc;">
            <small><b>Fuente:</b> <a href="{row['Fuente']}" target="_blank">Ver referencia</a> ({row['Fecha_consulta']})</small>
        </div>
        """

        icon_name = icon_map.get(tipo_ini, "bolt")
        marker_color = color_map.get(str(row["Tecnología"]).strip(), "cadetblue")

        folium.Marker(
            location=[row["Latitud"], row["Longitud"]],
            popup=folium.Popup(popup_html, max_width=280),
            tooltip=f"{row['Proyecto']} ({tipo_ini})",
            icon=folium.Icon(
                color=marker_color,
                icon=icon_name,
                prefix="fa",
            ),
        ).add_to(map_obj)

    if HAS_STREAMLIT_FOLIUM:
        stf.st_folium(map_obj, height=540, use_container_width=True, returned_objects=[])
    else:
        st.components.v1.html(map_obj._repr_html_(), height=540, scrolling=True)


def render_reference_map() -> None:
    """Renderiza mapa de referencia genérico cuando no hay proyectos georreferenciados."""
    map_object = folium.Map(
        location=[40.15, -3.70],
        zoom_start=5,
        tiles="OpenStreetMap",
        control_scale=True,
    )
    folium.Marker(
        location=[40.15, -3.70],
        tooltip="España",
        popup="Ámbito territorial de referencia del proyecto nacional",
        icon=folium.Icon(color="blue", icon="info-sign"),
    ).add_to(map_object)

    if HAS_STREAMLIT_FOLIUM:
        stf.st_folium(map_object, height=500, use_container_width=True, returned_objects=[])
    else:
        st.components.v1.html(map_object._repr_html_(), height=500, scrolling=True)


# --- Cargar datos ---
inventory = load_inventory(INVENTORY_PATH)
projects = load_projects(PROJECTS_PATH, PROJECTS_ALT_PATH)

# --- Interfaz Principal ---
st.title("⚡ España: Transición Energética y Descarbonización")
st.caption("Plataforma unificada para la gestión de proyectos energéticos, peticiones al MITECO e inventario documental.")

with st.sidebar:
    st.header("Navegación")
    page = st.radio(
        "Selecciona una sección",
        options=[
            "Resumen Ejecutivo",
            "Mapa de Proyectos",
            "5 Peticiones MITECO",
            "Formación Profesional",
            "I+D & Programa Cuántico",
            "Inventario Documental",
            "Metodología & Calidad",
            "Aviso Legal & PI",
        ],
        label_visibility="collapsed",
    )
    st.divider()
    st.caption("Estrategia 'España sin petróleo' · Septiembre 2026")

if page == "Resumen Ejecutivo":
    st.header("Resumen Ejecutivo")
    st.write(
        "El proyecto busca reducir la dependencia del petróleo en España (42 % del consumo final, 32,5 % de GEI) "
        "mediante la implantación escalonada de combustibles renovables (H₂ verde, SAF, e-fuels, biogás) "
        "y la adaptación de motores existentes."
    )

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        metric_card("Objetivo 2030", "30–40% Reducción")
    with col2:
        metric_card("Objetivo 2040", "70–80% Reducción")
    with col3:
        metric_card("Hoja de Ruta Total", "26.500 M€")
    with col4:
        metric_card("Proyectos Catalogados", "20 Proyectos")

    st.subheader("Visualización Estratégica")
    col_g1, col_g2 = st.columns(2)

    with col_g1:
        fases_df = pd.DataFrame([
            {"Fase": "Fase 1: Despliegue (2026–2027)", "Inversión_MEUR": 2500},
            {"Fase": "Fase 2: Escalado (2027–2030)", "Inversión_MEUR": 6000},
            {"Fase": "Fase 3: Madurez (2030–2035)", "Inversión_MEUR": 8000},
            {"Fase": "Fase 4: Autonomía (2035–2040)", "Inversión_MEUR": 10000},
        ])
        fig1 = px.bar(
            fases_df,
            x="Fase",
            y="Inversión_MEUR",
            color="Fase",
            text_auto=True,
            title="Presupuesto Estratégico por Fase (M€)",
            labels={"Inversión_MEUR": "M€"},
        )
        fig1.update_layout(showlegend=False, xaxis_title="", yaxis_title="Millones de €")
        st.plotly_chart(fig1, use_container_width=True)

    with col_g2:
        prod_df = pd.DataFrame([
            {"Vector": "Amoníaco verde (NH₃)", "Producción_t_ano": 1641236},
            {"Vector": "Biocombustibles", "Producción_t_ano": 750000},
            {"Vector": "Captura CO₂ Industrial", "Producción_t_ano": 500000},
            {"Vector": "Hidrógeno verde (H₂)", "Producción_t_ano": 336508},
            {"Vector": "Biogás / Biometano", "Producción_t_ano": 150000},
            {"Vector": "e-Metanol", "Producción_t_ano": 140000},
            {"Vector": "e-Fuels Sintéticos", "Producción_t_ano": 2000},
        ])
        fig2 = px.bar(
            prod_df,
            x="Producción_t_ano",
            y="Vector",
            orientation="h",
            color="Vector",
            text_auto=True,
            title="Capacidad de Producción por Vector Limpio (t/año)",
            labels={"Producción_t_ano": "t/año", "Vector": ""},
        )
        fig2.update_layout(showlegend=False, yaxis={'categoryorder':'total ascending'})
        st.plotly_chart(fig2, use_container_width=True)

elif page == "Mapa de Proyectos":
    st.header("Mapa de Proyectos Energéticos Georreferenciados")

    if projects is not None and not projects.empty:
        st.success(f"Se han cargado {len(projects)} proyectos energéticos e iniciativas verificadas con coordenadas geográficas.")

        # Filtros multicriterio
        col_f1, col_f2, col_f3 = st.columns(3)
        with col_f1:
            tipos_ini = sorted(projects["Tipo_Iniciativa"].unique())
            selected_tipos = st.multiselect("Tipo de Iniciativa", options=tipos_ini, default=tipos_ini)
        with col_f2:
            techs = sorted(projects["Tecnología"].unique())
            selected_techs = st.multiselect("Filtrar por Tecnología", options=techs, default=techs)
        with col_f3:
            peticiones = sorted(projects["Peticion_MITECO"].unique())
            selected_peticiones = st.multiselect("Filtrar por Petición MITECO", options=peticiones, default=peticiones)

        filtered_projects = projects[
            projects["Tipo_Iniciativa"].isin(selected_tipos) &
            projects["Tecnología"].isin(selected_techs) &
            projects["Peticion_MITECO"].isin(selected_peticiones)
        ]

        render_projects_map(filtered_projects)

        st.subheader("Tabla de Proyectos e Iniciativas Filtradas")
        st.dataframe(filtered_projects[["Proyecto", "Tipo_Iniciativa", "Tecnología", "Capacidad", "Inversión_MEUR", "Estado", "Peticion_MITECO"]], use_container_width=True, hide_index=True)
        st.download_button(
            "📥 Descargar Catálogo de Proyectos (CSV)",
            data=as_csv(filtered_projects),
            file_name="proyectos_descarbonizacion_filtrados.csv",
            mime="text/csv",
        )
    else:
        st.info("Mostrando mapa territorial de referencia. Para activar el mapa de proyectos dinámico, coloca `proyectos.csv` en la carpeta `data/`.")
        render_reference_map()

elif page == "5 Peticiones MITECO":
    st.header("🏛️ Las 5 Peticiones Clave al MITECO")
    st.markdown("Propuestas prioritarias dirigidas al Ministerio para la Transición Ecológica y el Reto Demográfico:")

    for pet_id, pet_info in PETICIONES_MITECO.items():
        with st.expander(f"{pet_info['icono']} {pet_id}: {pet_info['titulo']}  |  [{pet_info['badge']}]", expanded=True):
            st.write(f"**Descripción:** {pet_info['descripcion']}")
            st.write("**Proyectos vinculados en el catálogo:**")
            for proj in pet_info["proyectos_relacionados"]:
                st.markdown(f"- ⚡ *{proj}*")

elif page == "Formación Profesional":
    st.header("🎓 Petición MITECO 05: Plan Estatal de Formación Profesional")
    st.markdown(
        """
        ### Capacitación Técnica y Capital Humano
        Para garantizar la ejecución en plazo de la inversión de 26.500 M€, la propuesta exige al MITECO un plan estatal de capacitación intensiva en oficios industriales clave.

        #### Perfiles Profesionales Prioritarios:
        1. **Soldadores Especializados**: Soldadura de alta precisión para canalizaciones y tanques a alta presión (H₂ renovable, amoníaco e-fuels).
        2. **Tuberos Industriales (Pipefitters)**: Ensamblaje, trazado y mantenimiento de redes complejas de transporte de fluidos y gases sintéticos.
        3. **Técnicos de Obra Civil y Montaje**: Construcción especializada de hidrogeneras, biorrefinerías y plantas de electrólisis.

        #### Centros de Referencia y Demandas Industriales:
        * **Centro de Desarrollo de Puertollano**: Polo de innovación y formación práctica en tecnologías de hidrógeno.
        * **Demandas de la Industria**: Responde directamente a las necesidades de personal técnico expresadas por empresas como **Moeve** (complejo de Huelva) y **Petronor** (Muskiz).
        """
    )

elif page == "I+D & Programa Cuántico":
    st.header("⚛️ Petición MITECO 03: Programa Cuántico de 100 M€")
    st.markdown(
        """
        ### Computación Cuántica Aplicada a la Transición Energética
        Programa de investigación e innovación tecnológica a 3 años (100 M€) para resolver cuellos de botella científicos en la descarbonización.

        #### Consorcio Estratégico Propuesto:
        * **Participantes**: IBM, NTT DATA, IDENER, ICIQ y MITECO.

        #### Líneas de Investigación Aplicada:
        1. **Simulación Molecular y Catálisis**:
           - Diseño cuántico de catalizadores de alta eficiencia para la síntesis de **e-fuels, e-metanol y amoníaco verde (\\(\\text{NH}_3\\))**.
           - Reducción del coste energético en la captura y conversión de \\(\\text{CO}_2\\) industrial.
        2. **Optimización Logística de Red**:
           - Algoritmos cuánticos de ruteo para la distribución nacional de H₂ renovable y biocombustibles.
           - Balance dinámico de oferta y demanda entre centros de producción y corredores de transporte.

        #### Estado de Realización:
        Constituye una línea de innovación e investigación a medio plazo (3 años), concebida como motor de eficiencia para los 20 proyectos industriales del catálogo.
        """
    )

elif page == "Inventario Documental":
    st.header("📄 Inventario Documental del Proyecto")
    st.write("Consulta, filtra y exporta los recursos y documentos oficiales del repositorio.")

    formats = sorted(inventory["Formato"].unique()) if "Formato" in inventory.columns else []
    selected_formats = st.multiselect("Filtrar por Formato", options=formats, default=formats)

    search = st.text_input("Buscar documento o uso", placeholder="Ej.: propuesta, mapa, PDF...")

    filtered_inv = inventory.copy()
    if selected_formats and "Formato" in filtered_inv.columns:
        filtered_inv = filtered_inv[filtered_inv["Formato"].isin(selected_formats)]
    if search.strip():
        q = search.strip()
        filtered_inv = filtered_inv[
            filtered_inv["Archivo"].str.contains(q, case=False, na=False) |
            filtered_inv["Uso"].str.contains(q, case=False, na=False)
        ]

    st.dataframe(filtered_inv, use_container_width=True, hide_index=True)
    st.download_button(
        "📥 Descargar Inventario Filtrado",
        data=as_csv(filtered_inv),
        file_name="inventario_filtrado.csv",
        mime="text/csv",
    )

elif page == "Metodología & Calidad":
    st.header("📐 Metodología y Principios de Calidad")
    st.markdown(
        """
        ### Esquema Obligatorio para incorporación de proyectos
        Para que un proyecto energético sea incorporado al mapa oficial, cada registro debe contar con el siguiente esquema validado:

        | Columna | Tipo de Dato | Descripción y Uso |
        | :--- | :--- | :--- |
        | **Proyecto** | Texto | Nombre oficial de la instalación o iniciativa |
        | **Latitud** | Número | Coordenada WGS84 validada |
        | **Longitud** | Número | Coordenada WGS84 validada |
        | **Tecnología** | Texto | Ej. H₂ verde, SAF, Biogás, Dual-Fuel |
        | **Capacidad** | Texto | Cantidad, unidad y frecuencia (t/año, MW) |
        | **Inversión_MEUR** | Número | Inversión expresada en M€ |
        | **Estado** | Texto | Fase administrativa u operativa |
        | **Fuente** | URL / Ref | Enlace primario o documento público de verificación |
        | **Fecha_consulta** | Fecha ISO | Comprobación de la validez del dato (AAAA-MM-DD) |
        """
    )

elif page == "Aviso Legal & PI":
    st.header("⚖️ Aviso Legal, Propiedad Intelectual y Cumplimiento Normativo")
    st.markdown(
        """
        ### 1. Naturaleza del Proyecto y Autoría
        * **Carácter del Dossier**: Este proyecto es una propuesta técnica y estratégica de carácter ciudadano dirigida al Ministerio para la Transición Ecológica y el Reto Demográfico (MITECO). **No constituye una comunicación oficial, acto administrativo ni publicación gubernamental del Gobierno de España.**
        * **Autoría**: Iniciativa formulada por **Lázaro López Paz** (El Prat de Llobregat, Barcelona).

        ### 2. Uso Nominativo de Marcas y Propiedad Industrial
        * **Protección de Marcas**: Todas las marcas registradas, nombres comerciales, logotipos y denominaciones sociales mencionadas en esta plataforma y en su documentación (incluyendo, entre otras, **IBM®**, **NTT DATA®**, **IDENER**, **ICIQ**, **Moeve®**, **Petronor®**, **BP®** y **Repsol®**) pertenecen de manera exclusiva a sus respectivos titulares.
        * **Uso Informativo y Referencial**: Las citas a dichas entidades se realizan en estricta conformidad con el **uso nominativo de marcas con fines informativos y de propuesta institucional**, al amparo del **Artículo 37 de la Ley de Marcas 17/2001** de España y del **Reglamento (UE) 2017/1001** del Parlamento Europeo y del Consejo.
        * **Inexistencia de Vinculación Oficial**: La inclusión de estas entidades en las propuestas de consorcio de I+D (como el Programa Cuántico de 100 M€) responde a su condición de actores clave e instituciones candidatas para futuras convocatorias públicas, **sin que ello implique patrocinio, representación comercial, respaldo corporativo ni asociación comercial directa** con la presente aplicación.

        ### 3. Licencia de Código Abierto
        * **Software**: El código fuente de esta aplicación (`app.py`), las librerías de renderizado y los scripts de prueba asociados se distribuyen de forma gratuita bajo la **Licencia MIT (MIT License)**.
        * **Reutilización**: Se autoriza la copia, modificación, distribución y uso público o privado del código siempre que se conserve la nota de copyright correspondiente.

        ### 4. Fuentes de Datos
        * **Datos Públicos**: Los registros del catálogo de proyectos georreferenciados proceden de declaraciones públicas, notas de prensa corporativas, dossiers oficiales de acceso libre e información sectorial verificable.
        """
    )
