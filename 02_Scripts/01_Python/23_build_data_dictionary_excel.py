#!/usr/bin/env python3
"""
SCRIPT 23: DICCIONARIO MAESTRO - Extracción de metadatos desde Excel
Propósito: Construir la fuente de verdad (SOBERANÍA DE DATOS)

Lee DICCIONARIO_BDD_CANTON_CLEAN.xlsx
Consolida en DICCIONARIO_VARIABLES_MAESTRO.md
"""

from pathlib import Path

import pandas as pd

print("=" * 80)
print("SCRIPT 23: CONSTRUCCIÓN DICCIONARIO MAESTRO DESDE EXCEL")
print("=" * 80)

# ========================================
# [1] LEER ARCHIVO EXCEL
# ========================================
excel_path = "01_Data/01_Raw/DICCIONARIO_BDD_CANTON_CLEAN.xlsx"

print(f"\n[1] Leyendo Excel: {excel_path}")
try:
    wb = pd.ExcelFile(excel_path)
    print(f"✓ Hojas encontradas: {wb.sheet_names}")
except Exception as e:
    print(f"✗ Error al leer Excel: {e}")
    exit(1)

# ========================================
# [2] EXTRAER DATOS DE CADA HOJA
# ========================================
print("\n[2] Extrayendo datos de cada hoja...")

data_by_sheet = {}
for sheet_name in wb.sheet_names:
    df = pd.read_excel(excel_path, sheet_name=sheet_name)
    data_by_sheet[sheet_name] = df
    print(f"  • {sheet_name}: {df.shape[0]} filas, {df.shape[1]} columnas")
    print(f"    Columnas: {list(df.columns)[:5]}...")

# ========================================
# [3] GENERAR DICCIONARIO MAESTRO EN MARKDOWN
# ========================================
print("\n[3] Generando DICCIONARIO_VARIABLES_MAESTRO.md...")

output_path = "05_Docs/DICCIONARIO_VARIABLES_MAESTRO.md"
Path(output_path).parent.mkdir(parents=True, exist_ok=True)

markdown_lines = [
    "# Diccionario Maestro de Variables - CPV 2022 Ecuador",
    "",
    "**Fuente de Verdad Oficial**",
    "Generado desde: `DICCIONARIO_BDD_CANTON_CLEAN.xlsx`",
    "Fecha: 2026-01-10",
    "",
    "---",
    "",
]

# Procesar cada hoja
for sheet_name, df in data_by_sheet.items():
    markdown_lines.append(f"## {sheet_name}")
    markdown_lines.append("")

    # Normalizar nombres de columnas (buscar variaciones)
    cols = df.columns.str.lower()

    # Identificar columnas clave (con tolerancia a variaciones)
    codigo_col = None
    nombre_col = None
    pregunta_col = None
    categorias_col = None
    tipo_col = None
    formato_col = None

    for col in df.columns:
        col_lower = col.lower()
        if "código" in col_lower or "code" in col_lower:
            codigo_col = col
        elif "nombre" in col_lower and "variable" in col_lower:
            nombre_col = col
        elif "pregunta" in col_lower or "question" in col_lower:
            pregunta_col = col
        elif "categor" in col_lower or "value" in col_lower:
            categorias_col = col
        elif "tipo" in col_lower or "type" in col_lower:
            tipo_col = col
        elif "formato" in col_lower or "format" in col_lower:
            formato_col = col

    # Si no encuentra columnas, mostrar disponibles
    if not codigo_col:
        print(f"\n⚠️  {sheet_name}: Columnas disponibles:")
        for col in df.columns:
            print(f"     - {col}")
        markdown_lines.append("**Columnas disponibles:**")
        for col in df.columns:
            markdown_lines.append(f"- `{col}`")
        markdown_lines.append("")
        continue

    # Crear tabla markdown
    markdown_lines.append("| Código | Nombre | Pregunta | Categorías | Tipo |")
    markdown_lines.append("|--------|--------|----------|-----------|------|")

    for idx, row in df.iterrows():
        codigo = str(row.get(codigo_col, "")).strip() if codigo_col else ""
        nombre = str(row.get(nombre_col, "")).strip()[:50] if nombre_col else ""
        pregunta = str(row.get(pregunta_col, "")).strip()[:80] if pregunta_col else ""
        categorias = (
            str(row.get(categorias_col, "")).strip()[:100] if categorias_col else ""
        )
        tipo = str(row.get(tipo_col, "")).strip() if tipo_col else ""

        # Evitar filas vacías
        if not codigo or codigo == "nan":
            continue

        # Escapar pipes para markdown
        nombre = nombre.replace("|", "\\|")
        pregunta = pregunta.replace("|", "\\|")
        categorias = categorias.replace("|", "\\|")

        markdown_lines.append(
            f"| `{codigo}` | {nombre} | {pregunta} | {categorias} | {tipo} |"
        )

    markdown_lines.append("")

# Agregar índice final
markdown_lines.append("---")
markdown_lines.append("## Índice de Hojas")
markdown_lines.append("")
for sheet_name in data_by_sheet.keys():
    markdown_lines.append(
        f"- [{sheet_name}](#{sheet_name.lower().replace(' ', '-').replace('.', '')})"
    )

# Escribir archivo
with open(output_path, "w", encoding="utf-8") as f:
    f.write("\n".join(markdown_lines))

print(f"✓ Diccionario maestro guardado: {output_path}")

# ========================================
# [4] VALIDACIÓN: MOSTRAR HOJAS PROCESADAS
# ========================================
print("\n[4] Validación - Primeras 5 variables de '2. Hogar':")
if "2. Hogar" in data_by_sheet:
    df_hogar = data_by_sheet["2. Hogar"]
    print(f"\nDataFrame shape: {df_hogar.shape}")
    print(f"Columnas: {list(df_hogar.columns)}")
    print("\nPrimeras 5 filas:")
    print(df_hogar.head(5).to_string())
else:
    print("✗ Hoja '2. Hogar' no encontrada")
    print(f"Hojas disponibles: {list(data_by_sheet.keys())}")

print("\n" + "=" * 80)
print("✓ Script 23 completado exitosamente")
print("=" * 80)
