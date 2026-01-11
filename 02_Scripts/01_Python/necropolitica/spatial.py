"""Spatial utilities for necropolitica: aggregation, merging with shapefile and export."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import pandas as pd

try:
    import geopandas as gpd  # type: ignore
except Exception:
    gpd = None  # type: ignore


def collapse_individual_to_canton(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate individual-level DataFrame to canton-level statistics similar to existing script."""
    df_spatial = (
        df.groupby("DPA_CANTON")
        .agg(
            POBLACION=("DPA_CANTON", "count"),
            TASA_HOGARES_VIOLENTOS=("VICTIMA_VIOLENCIA", "mean"),
            TASA_MIGRACION_HOGARES=("HOGAR_MIGRANTE", "mean"),
            EDAD_PROMEDIO=("EDAD", "mean"),
            ANIOS_ESCOLARIDAD=("ESCOLARIDAD", "mean"),
            DEFICIT_VIVIENDA_RATE=("DEFICIT_VIVIENDA", "mean"),
        )
        .reset_index()
    )

    df_spatial["TASA_VIOLENCIA_x1000"] = df_spatial["TASA_HOGARES_VIOLENTOS"] * 1000
    df_spatial["TASA_MIGRACION_x100"] = df_spatial["TASA_MIGRACION_HOGARES"] * 100
    return df_spatial


def merge_with_shapefile(
    df_spatial: pd.DataFrame, shapefile_path: Path, key_col_hint: Optional[str] = None
) -> "gpd.GeoDataFrame":
    """Read shapefile and merge with df_spatial on DPA key.

    Returns a GeoDataFrame with merged attributes. Raises if geopandas or shapefile missing.
    """
    if gpd is None:
        raise RuntimeError("geopandas is required for merging with shapefiles")

    gdf = gpd.read_file(shapefile_path)

    # Try to guess key column
    if key_col_hint and key_col_hint in gdf.columns:
        key_col = key_col_hint
    else:
        key_col = next(
            (c for c in gdf.columns if "DPA_CANTO" in c or "DPA_CANTON" in c), None
        )
    if not key_col:
        raise RuntimeError("Could not find DPA key column in shapefile")

    gdf[key_col] = gdf[key_col].astype(str).str.strip()
    df_spatial["DPA_CANTON"] = df_spatial["DPA_CANTON"].astype(str).str.strip()

    gdf_final = gdf.merge(
        df_spatial, left_on=key_col, right_on="DPA_CANTON", how="left"
    )
    return gdf_final


def export_clean_excel(
    gdf: "gpd.GeoDataFrame", out_path: Path, dropna_on: str = "POBLACION"
) -> None:
    """Export cleaned Excel from merged GeoDataFrame; drops rows with NaN on `dropna_on` and writes centroids."""
    if gpd is None:
        raise RuntimeError("geopandas is required for exporting shapefile-based Excel")

    out_path.parent.mkdir(parents=True, exist_ok=True)

    gdf_clean = gdf.dropna(subset=[dropna_on]).copy()
    gdf_clean["LONGITUD"] = gdf_clean.geometry.centroid.x
    gdf_clean["LATITUD"] = gdf_clean.geometry.centroid.y

    df_export = pd.DataFrame(gdf_clean.drop(columns="geometry"))
    df_export.to_excel(out_path, index=False)


def convert_shapefile_to_parquet(
    shp_path: Path,
    out_geo_parquet: Path,
    out_wkt_parquet: Path,
    out_excel: Optional[Path] = None,
    overwrite: bool = False,
) -> dict:
    """Read a shapefile, normalize DPA, compute centroids and WKT, and write both GeoParquet and WKT-Parquet + Excel.

    Returns a dict with paths written and count of features.
    """
    if gpd is None:
        raise RuntimeError("geopandas is required to convert shapefiles to parquet")

    if not shp_path.exists():
        raise FileNotFoundError(shp_path)

    gdf = gpd.read_file(shp_path)

    # Find candidate DPA column
    candidates = [
        c
        for c in gdf.columns
        if "DPA" in c.upper() or "CANT" in c.upper() or "COD" in c.upper()
    ]
    if not candidates:
        raise RuntimeError("Could not find a suitable DPA/Canton column in shapefile")

    dpa_col = candidates[0]

    # Sanity check: print sample of original DPA candidates
    sample_vals = gdf[dpa_col].head(10).tolist()
    print(f"DEBUG: candidate DPA column: {dpa_col}")
    print(f"DEBUG: sample original values ({dpa_col}): {sample_vals}")


def compute_dpa(series: "pd.Series") -> "pd.Series":
    """Extract digits from a series and return zero-padded 4-digit strings."""
    s = series.astype(str).str.strip()
    digits = s.str.extract(r"(\d+)")[0].fillna("")
    padded = digits.str.zfill(4)
    return padded

    gdf["DPA_CANTON"] = compute_dpa(gdf[dpa_col])

    # Sanity check: sample of computed DPA and unique counts
    comp_sample = gdf["DPA_CANTON"].head(10).tolist()
    unique_vals = gdf["DPA_CANTON"].unique()
    print(f"DEBUG: computed DPA sample: {comp_sample}")
    print(f"DEBUG: unique DPA values (up to 20): {list(unique_vals)[:20]}")

    # If mapping produced only '0000', raise error to avoid silent corruption
    if len(unique_vals) == 1 and unique_vals[0] == "0000":
        raise RuntimeError(
            "DPA mapping produced only '0000' values. Verify source column and mapping logic."
        )

    # Centroids
    try:
        centroids = gdf.geometry.centroid
        gdf["CENTROID_X"] = centroids.x
        gdf["CENTROID_Y"] = centroids.y
    except Exception:
        gdf["CENTROID_X"] = pd.NA
        gdf["CENTROID_Y"] = pd.NA

    # WKT
    try:
        gdf["WKT"] = gdf.geometry.apply(
            lambda geom: geom.wkt if geom is not None else None
        )
    except Exception:
        gdf["WKT"] = None

    # Add metadata: source filename and creation timestamp
    import datetime

    gdf["source_file"] = Path(shp_path).name
    gdf["created_at"] = datetime.datetime.utcnow().isoformat() + "Z"

    # Add CRS metadata as explicit columns so it persists when writing Parquet
    try:
        crs_obj = gdf.geometry.crs
        crs_str = crs_obj.to_string() if crs_obj is not None else None
        crs_epsg = crs_obj.to_epsg() if crs_obj is not None else None
    except Exception:
        crs_str = None
        crs_epsg = None

    gdf["crs"] = crs_str
    gdf["crs_epsg"] = crs_epsg

    # DROP problematic/legacy columns that cause confusion (e.g., DPA_ANIO from INEC)
    # The cartography has been validated as 2022; remove DPA_ANIO to avoid misleading consumers
    if "DPA_ANIO" in gdf.columns:
        gdf = gdf.drop(columns=["DPA_ANIO"])  # type: ignore

    # Save outputs: GeoParquet and WKT-Parquet, plus Excel if requested
    out_geo_parquet.parent.mkdir(parents=True, exist_ok=True)
    out_wkt_parquet.parent.mkdir(parents=True, exist_ok=True)
    if out_excel:
        out_excel.parent.mkdir(parents=True, exist_ok=True)

    if out_geo_parquet.exists() and not overwrite:
        raise FileExistsError(f"File exists: {out_geo_parquet}")

    # Save GeoParquet (geometry preserved if pyarrow/geopandas supports it)
    try:
        gdf.to_parquet(str(out_geo_parquet), index=False)
    except Exception:
        # fallback: write attributes only
        gdf.drop(columns="geometry", errors="ignore").to_parquet(
            str(out_geo_parquet), index=False
        )

    # Save WKT parquet (no geometry column)
    df_wkt = gdf.drop(columns="geometry", errors="ignore").copy()
    df_wkt.to_parquet(str(out_wkt_parquet), index=False)

    # Excel export
    if out_excel:
        df_wkt.to_excel(str(out_excel), index=False)

    return {
        "geo_parquet": str(out_geo_parquet),
        "wkt_parquet": str(out_wkt_parquet),
        "excel": str(out_excel) if out_excel else None,
        "count": int(len(gdf)),
    }


def plot_gdf(
    gdf_in,
    out_png: Optional[Path] = None,
    figsize=(10, 10),
    show_centroids: bool = True,
):
    """Plot a GeoDataFrame and optionally save to PNG. Pure module-level function.

    Parameters:
    - gdf_in: GeoDataFrame with geometry or CENTROID_X/Y
    - out_png: optional Path to save PNG
    - figsize: figure size
    - show_centroids: plot centroid markers if coordinates available
    """
    try:
        import matplotlib.pyplot as plt
    except Exception:
        raise RuntimeError("matplotlib is required for plotting the map")

    # Ensure we have a plottable GeoDataFrame. If geometry missing, try to reconstruct it from WKT or use centroids.
    has_geometry = hasattr(gdf_in, "geometry") and "geometry" in gdf_in.columns
    gdf_plot = gdf_in

    if not has_geometry:
        # Try to build geometry from WKT
        if "WKT" in gdf_in.columns:
            try:
                import geopandas as gpd
                from shapely import wkt

                geom_series = gdf_in["WKT"].apply(lambda w: wkt.loads(w) if w else None)
                gdf_plot = gpd.GeoDataFrame(gdf_in.copy(), geometry=geom_series)
            except Exception:
                gdf_plot = gdf_in
        else:
            gdf_plot = gdf_in

    # If geopandas GeoDataFrame plotting is available and geometry present, use it
    if hasattr(gdf_plot, "plot") and "geometry" in gdf_plot.columns:
        ax = gdf_plot.plot(figsize=figsize, edgecolor="black", linewidth=0.4)
    else:
        # Fallback: plot nothing but set up an axes for centroids or points
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=figsize)
        ax.set_axis_off()

    if show_centroids:
        if "CENTROID_X" in gdf_plot.columns and "CENTROID_Y" in gdf_plot.columns:
            gdf_cent = gdf_plot.dropna(subset=["CENTROID_X", "CENTROID_Y"])
            ax.scatter(gdf_cent["CENTROID_X"], gdf_cent["CENTROID_Y"], s=10, c="red")
        else:
            # Attempt to compute centroid from geometry series
            try:
                cent = gdf_plot.geometry.centroid
                ax.scatter(cent.x, cent.y, s=10, c="red")
            except Exception:
                pass

    # Save figure if requested
    if out_png:
        try:
            fig = ax.get_figure()
        except Exception:
            import matplotlib.pyplot as plt

            fig = plt.gcf()
        out_png.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(str(out_png), bbox_inches="tight", dpi=150)
        plt.close(fig)
    else:
        try:
            import matplotlib.pyplot as plt

            plt.close()
        except Exception:
            pass
