import os
import sys
from pathlib import Path


def main():
    # Delegar verificación de dependencias a la librería `necropolitica.io`
    try:
        from necropolitica.io import convert_sav_dir
    except Exception as e:
        print(f"CRITICAL: no se pudo cargar el módulo de IO: {e}")
        sys.exit(1)

    # 2. Configuración de Rutas
    PROJECT_ROOT = Path.cwd()

    # Validación de seguridad
    if not (PROJECT_ROOT / "01_Data").exists():
        print(f"ERROR DE UBICACIÓN: Estás ejecutando desde: {PROJECT_ROOT}")
        print(
            "Debes situar la terminal en la carpeta raíz del proyecto 'PROJ_Necropolitica_Migracion_2026'"
        )
        sys.exit(1)

    INPUT_DIR = PROJECT_ROOT / "01_Data" / "01_Raw"
    OUTPUT_DIR = PROJECT_ROOT / "01_Data" / "02_Processed" / "Parquet_Base"

    print("--------------------------------------------------")
    print(f"📍 PROYECTO: {PROJECT_ROOT.name}")
    print(f"📂 INPUT:    {INPUT_DIR}")
    print(f"📂 OUTPUT:   {OUTPUT_DIR}")
    print("--------------------------------------------------")

    # 3. Infraestructura
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    if not INPUT_DIR.exists():
        print("❌ CRITICAL: No existe carpeta 01_Raw en este proyecto.")
        sys.exit(1)

    # 4. Búsqueda
    sav_files = list(INPUT_DIR.rglob("*.sav"))
    if not sav_files:
        print(f"❌ ALERTA: No encontré archivos .sav en {INPUT_DIR}")
        sys.exit(1)

    print(f"✅ Archivos detectados: {len(sav_files)}\n")

    # 5. Ejecución (Conversión)
    # Delegar a necropolitica.io.convert_sav_dir para permitir reuso como módulo
    try:
        from necropolitica.io import convert_sav_dir

        convert_sav_dir(INPUT_DIR, OUTPUT_DIR, chunksize=100000)
    except Exception as e:
        print(f"CRITICAL: fallo en la conversión: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
