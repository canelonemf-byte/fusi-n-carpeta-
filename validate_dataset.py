#!/usr/bin/env python3
"""
Script de validación técnica y de calidad de datos para el proyecto:
"Despliegue de Herramientas de Descontaminación Petrolera en España"

Valida:
1. Estructura y sintaxis de app.py.
2. Esquema estricto de 9 columnas en el archivo CSV de proyectos.
3. Rango de coordenadas WGS84 (Latitud/Longitud) dentro de España.
4. Formatos de números, fechas ISO 8601 y presencia de fuentes primarias.
5. Ejecución de pruebas unitarias automatizadas (unittest).
"""

import sys
import os
import py_compile
import unittest
from datetime import datetime
import pandas as pd

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

# Definición del esquema obligatorio de 9 campos
REQUIRED_COLUMNS = [
    "Proyecto",
    "Latitud",
    "Longitud",
    "Tecnología",
    "Capacidad",
    "Inversión_MEUR",
    "Estado",
    "Fuente",
    "Fecha_consulta"
]

# Rangos geográficos aproximados de España (península, islas Canarias, Baleares, Ceuta y Melilla)
LAT_MIN, LAT_MAX = 27.0, 44.0
LON_MIN, LON_MAX = -19.0, 5.0

def validate_app_syntax(app_path: str) -> bool:
    """Verifica que app.py no tenga errores de sintaxis Python."""
    print(f"🔍 Comprobando sintaxis Python de '{app_path}'...")
    if not os.path.exists(app_path):
        print(f"  ❌ Archivo no encontrado: {app_path}")
        return False
    try:
        py_compile.compile(app_path, doraise=True)
        print("  ✅ Sintaxis de app.py correcta.")
        return True
    except py_compile.PyCompileError as e:
        print(f"  ❌ Error de sintaxis en '{app_path}': {e}")
        return False

def validate_csv_dataset(csv_path: str) -> bool:
    """Valida la integridad y calidad del esquema de datos CSV."""
    print(f"\n🔍 Comprobando archivo de datos '{csv_path}'...")

    if not os.path.exists(csv_path):
        print(f"  ❌ Archivo no encontrado: {csv_path}")
        return False

    try:
        df = pd.read_csv(csv_path, encoding="utf-8-sig")
    except Exception as e:
        print(f"  ❌ Error al leer el archivo CSV: {e}")
        return False

    errors = []

    # 1. Comprobación de columnas
    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        errors.append(f"Faltan las siguientes columnas obligatorias: {missing_cols}")

    if errors:
        for err in errors:
            print(f"  ❌ {err}")
        return False

    # 2. Comprobación de filas vacías
    if df.empty:
        errors.append("El dataset está vacío (0 registros).")

    # 3. Validación campo a campo
    for idx, row in df.iterrows():
        line_num = idx + 2  # Contando cabecera CSV

        # Validar campos no vacíos
        for col in ["Proyecto", "Tecnología", "Capacidad", "Estado", "Fuente"]:
            val = str(row[col]).strip()
            if not val or val.lower() == "nan":
                errors.append(f"Línea {line_num}: El campo '{col}' no puede estar vacío.")

        # Validar Latitud
        try:
            lat = float(row["Latitud"])
            if not (LAT_MIN <= lat <= LAT_MAX):
                errors.append(f"Línea {line_num}: Latitud {lat} fuera del rango válido para España [{LAT_MIN}, {LAT_MAX}].")
        except ValueError:
            errors.append(f"Línea {line_num}: Latitud '{row['Latitud']}' no es un número válido.")

        # Validar Longitud
        try:
            lon = float(row["Longitud"])
            if not (LON_MIN <= lon <= LON_MAX):
                errors.append(f"Línea {line_num}: Longitud {lon} fuera del rango válido para España [{LON_MIN}, {LON_MAX}].")
        except ValueError:
            errors.append(f"Línea {line_num}: Longitud '{row['Longitud']}' no es un número válido.")

        # Validar Inversión (MEUR)
        try:
            inv = float(row["Inversión_MEUR"])
            if inv < 0:
                errors.append(f"Línea {line_num}: Inversión_MEUR {inv} no puede ser negativa.")
        except ValueError:
            errors.append(f"Línea {line_num}: Inversión_MEUR '{row['Inversión_MEUR']}' no es un número válido.")

        # Validar Fecha_consulta (ISO YYYY-MM-DD)
        fecha_str = str(row["Fecha_consulta"]).strip()
        try:
            datetime.strptime(fecha_str, "%Y-%m-%d")
        except ValueError:
            errors.append(f"Línea {line_num}: Fecha_consulta '{fecha_str}' debe tener formato ISO YYYY-MM-DD.")

    if errors:
        print(f"  ❌ Se encontraron {len(errors)} errores en la validación del CSV:")
        for err in errors:
            print(f"     - {err}")
        return False

    print(f"  ✅ Dataset validado correctamente ({len(df)} registros procesados sin errores).")
    return True

def run_unit_tests() -> bool:
    """Ejecuta la suite de pruebas unitarias automatizadas."""
    print("\n🔍 Ejecutando batería de pruebas unitarias (unittest)...")
    loader = unittest.TestLoader()
    start_dir = os.path.dirname(os.path.abspath(__file__))
    suite = loader.discover(start_dir=start_dir, pattern="test_*.py")
    runner = unittest.TextTestRunner(verbosity=1)
    result = runner.run(suite)
    if result.wasSuccessful():
        print("  ✅ Todas las pruebas unitarias pasaron con éxito.")
        return True
    else:
        print(f"  ❌ Fallaron {len(result.failures) + len(result.errors)} pruebas unitarias.")
        return False

def find_first_existing(paths):
    for p in paths:
        if os.path.exists(p):
            return p
    return paths[0]

def main():
    print("==================================================")
    print("   SUITE DE VALIDACIÓN Y CONTROL DE CALIDAD CI/CD ")
    print("==================================================\n")

    app_path = find_first_existing(["app.py", "/workspace/scratch/app.py", "/workspace/artifacts/app.py"])
    app_ok = validate_app_syntax(app_path)

    csv_path = find_first_existing(["data/proyectos.csv", "proyectos.csv"])
    csv_ok = validate_csv_dataset(csv_path)

    tests_ok = run_unit_tests()

    print("\n--------------------------------------------------")
    if app_ok and csv_ok and tests_ok:
        print("🎉 ¡TODAS LAS VALIDACIONES HAN PASADO CON ÉXITO!")
        print("--------------------------------------------------")
        sys.exit(0)
    else:
        print("💥 SE ENCONTRARON ERRORES DE INTEGRIDAD O SINTAXIS.")
        print("--------------------------------------------------")
        sys.exit(1)

if __name__ == "__main__":
    main()
