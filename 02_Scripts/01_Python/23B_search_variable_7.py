#!/usr/bin/env python3
"""
SCRIPT 23B: BÚSQUEDA DE VARIABLE #7 (Internet, Vehículo, Computadora)
Misión 2: Encontrar variable de Nivel Socioeconómico/Activos
"""

import re

import pandas as pd

print("=" * 80)
print("MISIÓN 2: BÚSQUEDA DE VARIABLE #7 - NIVEL SOCIOECONÓMICO")
print("=" * 80)

excel_path = "01_Data/01_Raw/DICCIONARIO_BDD_CANTON_CLEAN.xlsx"

# Leer todas las hojas
hojas = pd.read_excel(excel_path, sheet_name=None)

print("\n[1] Buscando patrones: 'Internet', 'Vehículo/Auto', 'Computadora'...\n")

# Patrones de búsqueda (case-insensitive)
patrones = {
    "Internet": r"internet|conectividad|servicios?\s+de\s+internet",
    "Vehículo": r"veh[íi]culo|auto|automó|transporte\s+personal|carro",
    "Computadora": r"computadora|computador|pc|laptop|ordenador|máquina\s+de\s+calcular",
}

resultados = []

for nombre_hoja, df in hojas.items():
    print(f"\n📄 Hojas: {nombre_hoja} ({df.shape[0]} variables)")
    print("-" * 70)

    # Buscar en múltiples columnas
    for idx, row in df.iterrows():
        codigo = str(row.get("CÓDIGO DE VARIABLE", "")).strip()
        nombre = str(row.get("NOMBRE DE LA VARIABLE", "")).strip()
        pregunta = str(row.get("PREGUNTA", "")).strip()
        categorias = str(row.get("CATEGORÍAS\n(Código y etiqueta)", "")).strip()

        # Combinar texto para búsqueda
        texto_completo = (nombre + " " + pregunta + " " + categorias).lower()

        for patron_nombre, patron_regex in patrones.items():
            if re.search(patron_regex, texto_completo, re.IGNORECASE):
                resultado = {
                    "Hoja": nombre_hoja,
                    "Código": codigo,
                    "Nombre": nombre,
                    "Tipo_Búsqueda": patron_nombre,
                    "Pregunta": pregunta[:80] if pregunta else "N/A",
                    "Categorías": categorias[:100] if categorias else "N/A",
                }
                resultados.append(resultado)

                print(f"\n✓ ENCONTRADO ({patron_nombre}):")
                print(f"  Código:    {codigo}")
                print(f"  Nombre:    {nombre}")
                print(f"  Pregunta:  {pregunta[:100]}...")
                print(f"  Categorías: {categorias[:150]}...")

if not resultados:
    print("\n⚠️  NO se encontraron variables con los patrones especificados.")
    print("\nBuscando todas las variables de 'Hogar' que NO sean identificadores...")

    df_hogar = hojas.get("2. Hogar", pd.DataFrame())
    print("\nTotas las variables en '2. Hogar':\n")
    for idx, row in df_hogar.iterrows():
        codigo = str(row.get("CÓDIGO DE VARIABLE", "")).strip()
        nombre = str(row.get("NOMBRE DE LA VARIABLE", "")).strip()

        # Excluir variables de identificación
        if codigo and "I0" not in codigo and codigo not in ["I10", "INH"]:
            print(f"  {codigo:<8} | {nombre}")
else:
    print(f"\n{'=' * 80}")
    print(f"RESUMEN DE BÚSQUEDA: {len(resultados)} variable(s) encontrada(s)")
    print(f"{'=' * 80}")
    for r in resultados:
        print(f"\n[{r['Tipo_Búsqueda']}] Código: {r['Código']} | Hoja: {r['Hoja']}")
        print(f"  Nombre: {r['Nombre']}")
        print(f"  Categorías: {r['Categorías']}")

print("\n" + "=" * 80)
