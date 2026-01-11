
# Copilot instructions for PROJ_Necropolitica_Migracion_2026 (EC-QUANT STANDARD)

**CRITICAL PROTOCOL:**

1. **Plan First:** Before generating code, you MUST propose a detailed architectural plan. Do not code impulsively.
2. **Introspection over Assumption:** Do NOT hardcode column names (e.g., 'I01'). Use introspection (`df.columns`, `df.dtypes`) to map columns dynamically based on semantic patterns/labels inside the .sav file.
3. **Auto-Healing:** Scripts must be robust. If a DPA_CANTON is missing, the code should attempt spatial imputation or logging without crashing the pipeline.
4. **Visual Quant Standard:** All outputs must be publication-ready (LaTeX/PDF context).

---

Purpose: Actionable guidance for the `necropolitica` module within the Capital Workstation.

Key concepts & Data Flow

- **Source:** Raw `.sav` in `01_Data/01_Raw/`.
- **Introspection Layer:** Scan `.sav` metadata to map variable labels to canonical keys (Population, Homicide, Suicide) dynamically.
- **Transformation:** `01_Data/02_Processed/Parquet_Base/` → Aggregation by `DPA_CANTON`.
- **Output:** `Stata_Final/Master_Necropolitica_2022.dta`.

Project Layout (Modular Architecture)

- `necropolitica/` (Core Logic - Must be imported, never run as script):
  - `io.py`: Dynamic loaders. Must handle `pyreadstat` metadata to identify columns.
  - `ids.py`: Geo-spatial sovereignty. Ensures `DPA_CANTON` aligns with official shapefiles.
  - `transform.py`: Aggregation logic. Must handle missing data via auto-healing (e.g., zero-fill with warning log).
  - `spatial.py`: Integration with `geopandas` for Moran's I/LISA analysis.

Execution Context

- Scripts in `02_Scripts/` are intended to be triggered by the central `main.py` orchestrator (e.g., `python main.py lab --sim necropolitica`).
- Direct execution is for debugging only.

---

## REGLA DE SALIDA: ORGANIZACIÓN DEL PROYECTO

**PROHIBIDO crear archivos en la raíz del proyecto.**

Estructura de directorios para outputs:
- **Reportes, guías y documentación:** → `05_Docs/00_Agent_Logs/`
- **Datos procesados y tablas:** → `03_Output/` (+ subdirectorios: `Figures/`, `Tables/`, `Logs/`)
- **Scripts y código:** → `02_Scripts/`
- **Configuración:** → `.github/` (solo este directorio permite archivos en raíz)

Raíz del proyecto debe contener SOLO:
- `.gitignore`
- `README.md`
- `requirements.txt`
- Archivos de configuración esencial (.env, setup.cfg, etc.)

**Acción al completar tareas:** Todos los archivos de reporte/documentación generados deben ser movidos inmediatamente a `05_Docs/00_Agent_Logs/` o subdirectorios apropiados en `03_Output/`.

(Manten el resto de tus instrucciones técnicas sobre dependencias y tests, ya que son correctas para el nivel bajo).
