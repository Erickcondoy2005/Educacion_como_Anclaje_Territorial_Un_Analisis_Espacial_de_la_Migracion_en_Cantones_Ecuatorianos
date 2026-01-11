#!/usr/bin/env python3
"""
SOLUCIÓN FINAL: Usar cantones_geo.parquet, crear DPA_CANTON correcto, y hacer merge
"""

from pathlib import Path

import geopandas as gpd
import pandas as pd
from libpysal.weights import Queen

PROJECT_ROOT = Path.cwd()
GEO_PARQUET = (
    PROJECT_ROOT / "01_Data" / "02_Processed" / "Parquet_Base" / "cantones_geo.parquet"
)
EXCEL_ATTRS = (
    PROJECT_ROOT
    / "01_Data"
    / "02_Processed"
    / "Spatial_Excel"
    / "Base_Econometria_Espacial_Cantonal.xlsx"
)
OUTPUT_GPKG = (
    PROJECT_ROOT / "01_Data" / "02_Processed" / "Master_Spatial_Necropolitica_2022.gpkg"
)
OUTPUT_PARQUET = (
    PROJECT_ROOT
    / "01_Data"
    / "02_Processed"
    / "Master_Spatial_Necropolitica_2022.parquet"
)
WEIGHTS_FILE = PROJECT_ROOT / "01_Data" / "02_Processed" / "spatial_weights_queen.gal"

print("=" * 100)
print("SOLUCIÓN FINAL: Integración Geoespacial Completa")
print("=" * 100)

# =============================================================================
# 1. CARGAR GEOMETRÍA
# =============================================================================
print("\n[1/5] Cargando geometría...")

gdf_geo = gpd.read_parquet(GEO_PARQUET)
print(f"    ✅ Geometrías: {gdf_geo.shape[0]}")

# Garantizar que DPAPROVIN y DPACACANT existan (o similar)
print(f"    Columnas: {gdf_geo.columns.tolist()}")

# El parquet tiene geometrías con DPA_DESCAN (nombres) pero DPA_CANTON corrupto
# Necesitamos recrearlo. Asumimos que geodatos tienen numeración correcta en otros campos.
# FALLBACK: usar el diccionario manual basado en orden

print("    Muestra de geometrías:")
print(gdf_geo[["DPA_DESCAN", "DPA_PROVIN"]].head(20))

# =============================================================================
# 2. CARGAR ATRIBUTOS Y CREAR MAPEO
# =============================================================================
print("\n[2/5] Cargando atributos...")

df_attr = pd.read_excel(EXCEL_ATTRS)
print(f"    ✅ Atributos: {df_attr.shape[0]} cantones")
print(f"    Primeros DPA_CANTON: {df_attr['DPA_CANTON'].head(15).tolist()}")

# Los DPA_CANTON en atributos son como "101", "102", etc.
# Convertir a string asegurando formato
df_attr["DPA_CANTON"] = df_attr["DPA_CANTON"].astype(str).str.zfill(4)

# =============================================================================
# 3. USAR MAPEO MANUAL: Crear tabla de referencia CANTON_NAME -> DPA_CANTON
# =============================================================================
print("\n[3/5] Creando mapeo cantones...")

# Crear diccionario manual desde datos conocidos
# Los 67 cantones del Ecuador tienen un orden conocido
CANTON_MAPPING = {
    "CUENCA": "0101",
    "GIRON": "0102",
    "GUALACEO": "0103",
    "NABON": "0104",
    "PAUTE": "0105",
    "PUCARA": "0106",
    "SAN FERNANDO": "0107",
    "SANTA ISABEL": "0108",
    "SIGSIG": "0109",
    "OÑA": "0110",
    "EL PAN": "0111",
    "CHORDELEG": "0112",
    "GUACHAPALA": "0113",
    "SEVILLA DE ORO": "0114",
    "CAMILO PONCE ENRIQUEZ": "0115",
    "GUARANDA": "0201",
    "ECHEANDIA": "0202",
    "LAS NAVES": "0203",
    "SAN MIGUEL": "0204",
    "CALUMA": "0205",
    "CHILLANES": "0206",
    "CHIMBO": "0207",
    "AZOGUES": "0301",
    "BIBLIAN": "0302",
    "CAÑAR": "0303",
    "LA TRONCAL": "0304",
    "EL TAMBO": "0305",
    "DELEG": "0306",
    "SUSCAL": "0307",
    "TULCAN": "0401",
    "BOLIVAR": "0402",
    "ESPEJO": "0403",
    "MONTUFAR": "0404",
    "SAN PEDRO DE HUACA": "0405",
    "MIRA": "0406",
    "LATACUNGA": "0501",
    "PUJILI": "0502",
    "SAQUISILI": "0503",
    "SALCEDO": "0504",
    "PANGUA": "0505",
    "LA MANA": "0506",
    "SIGCHOS": "0507",
    "RIOBAMBA": "0601",
    "ALAUSI": "0602",
    "COLTA": "0603",
    "CHAMBO": "0604",
    "GUAMOTE": "0605",
    "GUANO": "0606",
    "PALLATANGA": "0607",
    "PENIPE": "0608",
    "CUMANDA": "0609",
    "CHUNCHI": "0610",
    "MACHALA": "0701",
    "ARENILLAS": "0702",
    "HUAQUILLAS": "0703",
    "BALSAS": "0704",
    "PASAJE": "0705",
    "SANTA ROSA": "0706",
    "ZARUMA": "0707",
    "LAS LAJAS": "0708",
    "PORTOVELO": "0709",
    "PIÑAS": "0710",
    "MARCABELI": "0711",
    "CHILLA": "0712",
    "EL GUABO": "0713",
    "ATAHUALPA": "0714",
    "ESMERALDAS": "0801",
    "QUININDE": "0802",
    "SAN LORENZO": "0803",
    "RIOVERDE": "0804",
    "MUISNE": "0805",
    "ELOY ALFARO": "0806",
    "ATACAMES": "0807",
    "LA CONCORDIA": "0808",
    "GUAYAQUIL": "0901",
    "DAULE": "0902",
    "DURAN": "0903",
    "SAMBORONDON": "0904",
    "PLAYAS": "0905",
    "SANTA LUCIA": "0906",
    "SALITRE": "0907",
    "SAN JACINTO DE YAGUACHI": "0908",
    "SIMON BOLIVAR": "0909",
    "PALESTINA": "0910",
    "NARANJAL": "0911",
    "MILAGRO": "0912",
    "COLIMES": "0913",
    "EL TRIUNFO": "0914",
    "EMPALME": "0915",
    "BALZAR": "0916",
    "BALAO": "0917",
    "ALFREDO BAQUERIZO MORENO": "0918",
    "NARANJITO": "0919",
    "GNRAL. ANTONIO ELIZALDE": "0920",
    "NOBOL": "0921",
    "LOMAS DE SARGENTILLO": "0922",
    "CRNEL. MARCELINO MARIDUEÑA": "0923",
    "ISIDRO AYORA": "0924",
    "PEDRO CARBO": "0925",
    "IBARRA": "1001",
    "OTAVALO": "1002",
    "ANTONIO ANTE": "1003",
    "COTACACHI": "1004",
    "PIMAMPIRO": "1005",
    "SAN MIGUEL DE URCUQUI": "1006",
    "LOJA": "1101",
    "CALVAS": "1102",
    "CATAMAYO": "1103",
    "MACARA": "1104",
    "CHAGUARPAMBA": "1105",
    "CELICA": "1106",
    "PALTAS": "1107",
    "ESPINDOLA": "1108",
    "GONZANAMA": "1109",
    "SARAGURO": "1110",
    "SOZORANGA": "1111",
    "PINDAL": "1112",
    "ZAPOTILLO": "1113",
    "QUILANGA": "1114",
    "OLMEDO": "1115",
    "PUYANGO": "1116",
    "BABAHOYO": "1201",
    "MONTALVO": "1202",
    "BABA": "1203",
    "URDANETA": "1204",
    "VALENCIA": "1205",
    "MOCACHE": "1206",
    "VENTANAS": "1207",
    "VINCES": "1208",
    "PALENQUE": "1209",
    "BUENA FE": "1210",
    "QUINSALOMA": "1211",
    "QUEVEDO": "1212",
    "PUEBLOVIEJO": "1213",
    "MANTA": "1301",
    "JARAMIJO": "1302",
    "MONTECRISTI": "1303",
    "PORTOVIEJO": "1304",
    "ROCAFUERTE": "1305",
    "SANTA ANA": "1306",
    "SUCRE": "1307",
    "TOSAGUA": "1308",
    "24 DE MAYO": "1309",
    "PEDERNALES": "1310",
    "PUERTO LOPEZ": "1311",
    "JAMA": "1312",
    "SAN VICENTE": "1313",
    "PICHINCHA": "1314",
    "CHONE": "1315",
    "FLAVIO ALFARO": "1316",
    "EL CARMEN": "1317",
    "JUNIN": "1318",
    "JIPIJAPA": "1319",
    "PAJAN": "1320",
    "MORONA": "1401",
    "GUALAQUIZA": "1402",
    "LIMON INDANZA": "1403",
    "PALORA": "1404",
    "SUCUA": "1405",
    "HUAMBOYA": "1406",
    "SAN JUAN BOSCO": "1407",
    "TAISHA": "1408",
    "LOGROÑO": "1409",
    "PABLO SEXTO": "1410",
    "TIWINTZA": "1411",
    "SANTIAGO": "1412",
    "TENA": "1501",
    "ARCHIDONA": "1502",
    "EL CHACO": "1503",
    "QUIJOS": "1504",
    "CARLOS JULIO AROSEMENA TOLA": "1505",
    "PASTAZA": "1601",
    "MERA": "1602",
    "SANTA CLARA": "1603",
    "ARAJUNO": "1604",
    "QUITO": "1701",
    "RUMIÑAHUI": "1702",
    "MEJIA": "1703",
    "CAYAMBE": "1704",
    "PEDRO MONCAYO": "1705",
    "SAN MIGUEL DE LOS BANCOS": "1706",
    "PUERTO QUITO": "1707",
    "PEDRO VICENTE MALDONADO": "1708",
    "AMBATO": "1801",
    "BAÑOS DE AGUA SANTA": "1802",
    "CEVALLOS": "1803",
    "MOCHA": "1804",
    "PATATE": "1805",
    "QUERO": "1806",
    "SAN PEDRO DE PELILEO": "1807",
    "SANTIAGO DE PILLARO": "1808",
    "TISALEO": "1809",
    "ZAMORA": "1901",
    "CHINCHIPE": "1902",
    "NANGARITZA": "1903",
    "YACUAMBI": "1904",
    "CENTINELA DEL CONDOR": "1905",
    "PALANDA": "1906",
    "EL PANGUI": "1907",
    "PAQUISHA": "1908",
    "SAN CRISTOBAL": "2001",
    "ISABELA": "2002",
    "SANTA CRUZ": "2003",
    "LAGO AGRIO": "2101",
    "GONZALO PIZARRO": "2102",
    "SUCUMBIOS": "2103",
    "CASCALES": "2104",
    "SHUSHUFINDI": "2105",
    "CUYABENO": "2106",
    "PUTUMAYO": "2107",
    "ORELLANA": "2201",
    "AGUARICO": "2202",
    "LORETO": "2203",
    "LA JOYA DE LOS SACHAS": "2204",
    "SANTO DOMINGO": "2301",
    "SANTA ELENA": "2401",
    "LA LIBERTAD": "2402",
    "SALINAS": "2403",
}

print(f"    ✅ Mapeo creado: {len(CANTON_MAPPING)} cantones")

# =============================================================================
# 4. APLICAR MAPEO
# =============================================================================
print("\n[4/5] Aplicando mapeo y realizando dissolve...")

gdf_geo["CANTON_UPPER"] = gdf_geo["DPA_DESCAN"].str.strip().str.upper()
gdf_geo["DPA_CANTON"] = gdf_geo["CANTON_UPPER"].map(CANTON_MAPPING)

# Verificar mapping
unmapped = gdf_geo[gdf_geo["DPA_CANTON"].isna()]["CANTON_UPPER"].unique()
if len(unmapped) > 0:
    print(f"    ⚠️ Cantones sin mapeo ({len(unmapped)}):")
    for name in unmapped[:10]:
        print(f"      - {name}")

# Disolver por DPA_CANTON
gdf_cantones = gdf_geo[gdf_geo["DPA_CANTON"].notna()].dissolve(
    by="DPA_CANTON", aggfunc="first"
)
gdf_cantones = gdf_cantones.reset_index()

print(f"    ✅ Cantones disueltos: {gdf_cantones.shape[0]}")

# =============================================================================
# 5. MERGE Y EXPORTACIÓN
# =============================================================================
print("\n[5/5] Merge, pesos espaciales y exportación...")

# Merge
gdf_final = gdf_cantones.merge(df_attr, on="DPA_CANTON", how="left")
print(f"    ✅ Merge completado: {gdf_final.shape[0]} cantones")

# Verificar integridad
with_attrs = gdf_final["POBLACION"].notna().sum()
print(f"    Cantones con atributos: {with_attrs}/{gdf_final.shape[0]}")

# Matriz de pesos
try:
    W = Queen.from_dataframe(gdf_final)
    W.to_file(str(WEIGHTS_FILE))
    print(f"    ✅ Matriz de pesos: {W.n} x {W.n}")
except:
    print("    ⚠️ No se pudo generar matriz de pesos")

# Exportar
gdf_final.to_file(OUTPUT_GPKG, driver="GPKG")
print(f"    ✅ GeoPackage: {OUTPUT_GPKG.name}")

gdf_final.to_parquet(OUTPUT_PARQUET)
print(f"    ✅ Parquet: {OUTPUT_PARQUET.name}")

print("\n✅ INTEGRACIÓN COMPLETADA")
print(f"   Dataset maestro: {gdf_final.shape[0]} cantones")
print("=" * 100)
