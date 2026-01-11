import os
import time
from pathlib import Path

import fiona
import geopandas as gpd

# =============================================================================
# CONFIGURACIÓN
# =============================================================================
PROJECT_ROOT = Path(
    "D:/01_Capital_Workstation/04_Ventures/01_Academic/PROJ_Necropolitica_Migracion_2026"
)
RAW_PATH = PROJECT_ROOT / "01_Data" / "01_Raw"
PROCESSED_PATH = PROJECT_ROOT / "01_Data" / "02_Processed" / "Geometria_Base"

# Entrada (El archivo gigante que descargaste)
# NOTA: Ajusta el nombre si descomprimiste el zip y se llama diferente.
INPUT_FILE = RAW_PATH / "BNCPV22.gpkg"

# Salidas
OUTPUT_PARQUET = PROCESSED_PATH / "Master_Cartografia_Cantones_2022.parquet"
OUTPUT_SHP_FOLDER = PROCESSED_PATH / "Shapefile_Docente"

# Crear directorios si no existen
os.makedirs(PROCESSED_PATH, exist_ok=True)
os.makedirs(OUTPUT_SHP_FOLDER, exist_ok=True)


def main():
    print(">>> INICIANDO PROTOCOLO ETL CARTOGRÁFICO <<<")

    if not INPUT_FILE.exists():
        print(f"❌ ERROR: No encuentro el archivo {INPUT_FILE}")
        print(
            "   Por favor mueve el archivo .gpkg descargado a la carpeta 01_Data/01_Raw"
        )
        return

    # 1. Exploración Introspectiva (Sin cargar todo a RAM)
    print(f"\n[1/4] Escaneando capas en {INPUT_FILE.name}...")
    layers = fiona.listlayers(INPUT_FILE)

    target_layer = None
    print(f"      Capas detectadas ({len(layers)}):")
    for layer in layers:
        print(f"      - {layer}")
        # Lógica heurística para encontrar cantones
        if "canton" in layer.lower() or "dpa_can" in layer.lower():
            target_layer = layer

    if not target_layer:
        print("\n⚠️ No detecté automáticamente la capa de cantones.")
        target_layer = input(
            ">> Escribe el nombre exacto de la capa a usar (de la lista arriba): "
        )
    else:
        print(f"      -> Capa objetivo identificada: '{target_layer}'")

    # 2. Carga y Limpieza
    print(f"\n[2/4] Cargando capa '{target_layer}' a memoria...")
    start_time = time.time()
    gdf = gpd.read_file(INPUT_FILE, layer=target_layer)

    # Estandarización de columnas (Upper case para evitar problemas)
    gdf.columns = [col.upper() for col in gdf.columns]

    # Validar Test de Estrés (La Concordia)
    # Buscamos en DPA_CANTON o similar
    col_id = "DPA_CANTON" if "DPA_CANTON" in gdf.columns else gdf.columns[0]  # Fallback

    check = gdf[gdf[col_id] == "2302"]
    if not check.empty:
        print("      ✅ VALIDACIÓN SOBERANA: La Concordia (2302) está presente.")
    else:
        print("      ⚠️ ALERTA: No se encontró el código 2302. Verifica manualmente.")

    # 3. Guardar GeoParquet (Tu Estándar)
    print("\n[3/4] Generando Activo GeoParquet (Optimizado)...")
    # Reproyectamos a WGS84 (Lat/Lon) si no lo está, estándar para web/análisis
    if gdf.crs != "EPSG:4326":
        print("      -> Reproyectando a WGS84 (EPSG:4326)...")
        gdf = gdf.to_crs("EPSG:4326")

    gdf.to_parquet(OUTPUT_PARQUET)
    file_size_mb = OUTPUT_PARQUET.stat().st_size / (1024 * 1024)
    print(f"      ✅ GUARDADO: {OUTPUT_PARQUET.name}")
    print(f"      📦 Peso Final: {file_size_mb:.2f} MB (Velocidad de lectura extrema)")

    # 4. Exportar Legacy (Para el Docente)
    print("\n[4/4] Generando Shapefile Legacy (Para compatibilidad)...")
    shp_filename = OUTPUT_SHP_FOLDER / "nxcantones_2022_legacy.shp"

    # Shapefile tiene límites con nombres de columnas largos y tipos de datos
    # Convertimos columnas complejas a string si es necesario
    try:
        gdf.to_file(shp_filename, driver="ESRI Shapefile")
        print(f"      ✅ GUARDADO: {shp_filename}")
        print("      ℹ️  Este es el archivo que usarás si el docente pide ver el mapa.")
    except Exception as e:
        print(f"      ⚠️ Error guardando Shapefile (probablemente nombres largos): {e}")

    print(f"\n>>> PROCESO COMPLETADO en {time.time() - start_time:.2f} segundos <<<")


if __name__ == "__main__":
    main()
