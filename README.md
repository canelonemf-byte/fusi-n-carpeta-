# España sin petróleo

Aplicación publicada con Streamlit para visualizar la transición energética y la descarbonización de España.

## Ejecutar localmente

```powers
python -m pip install -r requirements.txt
streamlit run app.py
```

## Validar el proyecto

```powers
python validate_dataset.py
```

La aplicación lee el catálogo único de proyectos desde `data/proyectos.csv` y el inventario desde `data/table_20260925.csv`.

## Publicar en Streamlit Community Cloud

1. Subir la rama al repositorio de GitHub.
2. Crear una aplicación nueva en Streamlit Community Cloud.
3. Seleccionar el repositorio y la rama.
4. Usar `app.py` como archivo principal.
5. Instalar las dependencias desde `requirements.txt`.
