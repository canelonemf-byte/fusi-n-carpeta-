# fusi-n-carpeta-
proyecto 

Carpeta de fusión de fuentes sobre métricas warp y gravedad análoga. Las ideas de Jack Sarfatti se citan como obra suya (E0, autoeditadas); ver [NOTICE.md](NOTICE.md) y [REFERENCIAS.md](REFERENCIAS.md). El trabajo realizable hoy está en [PLAN_REALIZABLE.md](PLAN_REALIZABLE.md); el código de simulación vive en [pliegue](https://github.com/canelonemf-byte/pliegue).

Autor: Lázaro López Paz, El Prat de Llobregat, Barcelona, España, con asistencia de inteligencia artificial. ORCID: 0000-0001-8601-1963.

## España sin petróleo

La aplicación Streamlit para visualizar la transición energética y la descarbonización de España está en `app.py`.

### Ejecutar localmente

```powershell
python -m pip install -r requirements.txt
streamlit run app.py
```

### Validar el proyecto

```powershell
python validate_dataset.py
```

La aplicación usa un único catálogo en `data/proyectos.csv` y el inventario único en `data/table_20260925.csv`.
