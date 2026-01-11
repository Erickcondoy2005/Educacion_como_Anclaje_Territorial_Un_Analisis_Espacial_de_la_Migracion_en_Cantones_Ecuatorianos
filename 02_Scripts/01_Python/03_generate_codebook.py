"""
SCRIPT SOBERANO 03: GENERADOR DE LITERATURA TÉCNICA (CODEBOOK)
--------------------------------------------------------------
Propósito:  Genera el Manual de Uso y Diccionario de Variables para el
            entregable final. Documenta la limpieza de zonas 90xx y 0808.
Input:      Ninguno (Información hardcodeada del protocolo).
Output:     Manual_Tecnico_Base_Espacial.qmd (en 04_Docs)
Autor:      Arquitectura de Datos V5.4
Fecha:      2026-01-08
"""

import os
from datetime import datetime
from pathlib import Path

# =============================================================================
# CONFIGURACIÓN
# =============================================================================
PROJECT_ROOT = Path.cwd()
OUTPUT_DIR = PROJECT_ROOT / "04_Docs"
OUTPUT_FILE = OUTPUT_DIR / "Manual_Tecnico_Base_Espacial.qmd"

# Información del Proyecto
FECHA = datetime.now().strftime("%Y-%m-%d")
AUTOR = "Erick (ECS Quantitative)"
TITULO = "Diccionario de Variables y Protocolo de Construcción de Datos"
SUBTITULO = "Proyecto: Necropolítica y Migración (Censo 2022)"


def generate_markdown_content():
    """Construye el contenido del QMD con formato académico."""

    md = f"""---
title: "{TITULO}"
subtitle: "{SUBTITULO}"
author: "{AUTOR}"
date: "{FECHA}"
format:
  pdf:
    documentclass: scrartcl
    number-sections: true
    colorlinks: true
  html:
    theme: cosmo
---

# 1. Descripción General del Dataset

La base de datos entregada (`Base_Econometria_Espacial_Cantonal_V2_Clean.xlsx`) consolida información demográfica, socioeconómica y de violencia a nivel **Cantonal (N=220)**.

Los datos provienen del **Censo de Población y Vivienda 2022 (INEC)** y han sido sometidos a un proceso de *Ensamblaje Algorítmico* para calcular tasas agregadas a partir de microdatos individuales.

# 2. Diccionario de Variables (Codebook)

| Variable (Excel) | Etiqueta Descriptiva | Tipo | Construcción / Fórmula |
| :--- | :--- | :--- | :--- |
| **DPA_CANTON** | Identificador Cantonal | Texto | Código oficial (Ej: `0101`). Llave primaria para mapas. |
| **POBLACION** | Población Total | Num | Conteo total de personas censadas en el cantón. |
| **TASA_VIOLENCIA_x1000** | Tasa de Necropolítica | Num | $\\frac{{\\text{{Hogares con Muerte Violenta}}}}{{\\text{{Total Hogares}}}} \\times 1000$ |
| **TASA_MIGRACION_x100** | Tasa de Emigración Reciente | Num | $\\frac{{\\text{{Hogares con Migrantes post-2020}}}}{{\\text{{Total Hogares}}}} \\times 100$ |
| **EDAD_PROMEDIO** | Edad Media | Num | Promedio simple de la edad de la población. |
| **ANIOS_ESCOLARIDAD** | Capital Humano | Num | Promedio de años de escolaridad aprobados. |
| **DEFICIT_VIVIENDA_RATE** | Pobreza Multidimensional (Proxy) | Num | Proporción de viviendas con déficit habitacional (0-1). |
| **LATITUD / LONGITUD** | Coordenadas Centroide | Num | Centro geométrico del polígono (WGS 84 UTM 17S). |

# 3. Protocolo de Depuración Espacial (Nota Técnica)

Para garantizar la integridad matemática de la **Matriz de Pesos Espaciales ($W$)**, se aplicó un filtro de "Auto-Curación" (Auto-Healing) sobre la cartografía base.

## 3.1. Zonas Excluidas
Se eliminaron las siguientes unidades espaciales por **ausencia de datos censales** o inconsistencias cartográficas históricas:

1.  **Zonas No Delimitadas (Códigos 90xx):**
    * `9001` - Las Golondrinas
    * `9003` - Manga del Cura
    * `9004` - El Piedrero
    * *Razón:* No constituyen GADs cantonales con asignación censal directa en la base procesada.

2.  **Inconsistencia Histórica:**
    * `0808` - La Concordia (Cartografía Antigua).
    * *Razón:* El Censo 2022 registra a La Concordia bajo el código `2302` (Santo Domingo), mientras que la cartografía base (`nxcantones.shp`) mantiene el código obsoleto de Esmeraldas. Al no existir cruce ("match") de datos para `0808`, se excluye para evitar valores perdidos (`NaN`).

## 3.2. Resultado Final
* **Total Cantones Procesados:** 224
* **Total Cantones Validados (N):** 220
* **Integridad:** 100% (Sin valores perdidos).

---
*Generado automáticamente por ECS Quantitative Data Pipeline v5.4*
"""
    return md


def main():
    print(f">>> GENERANDO DOCUMENTACIÓN TÉCNICA ({FECHA}) <<<")

    # 1. Verificar directorio
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # 2. Generar contenido
    content = generate_markdown_content()

    # 3. Escribir archivo
    try:
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            f.write(content)

        print("✅ DOCUMENTO CREADO EXITOSAMENTE:")
        print(f"   Archivo: {OUTPUT_FILE.name}")
        print(f"   Ruta:    {OUTPUT_FILE}")
        print("\n[INSTRUCCIÓN SIGUIENTE]:")
        print("   1. Abre el archivo .qmd en VS Code.")
        print("   2. Si tienes la extensión 'Quarto', haz clic en el botón 'Preview'.")
        print("   3. O haz clic derecho -> 'Export to PDF'.")

    except Exception as e:
        print(f"❌ ERROR al escribir el archivo: {e}")


if __name__ == "__main__":
    main()
