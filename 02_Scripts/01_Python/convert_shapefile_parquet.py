"""CLI wrapper to convert shapefile to parquet using `necropolitica.spatial`"""

from pathlib import Path

from necropolitica.spatial import convert_shapefile_to_parquet


def main():
    root = Path.cwd()
    shp = root / "01_Data" / "01_Raw" / "nxcantones.shp"
    out_geo = (
        root / "01_Data" / "02_Processed" / "Parquet_Base" / "cantones_geo.parquet"
    )
    out_wkt = (
        root / "01_Data" / "02_Processed" / "Parquet_Base" / "cantones_wkt.parquet"
    )
    out_excel = (
        root / "01_Data" / "02_Processed" / "Spatial_Excel" / "Base_Cantones.xlsx"
    )

    res = convert_shapefile_to_parquet(
        shp, out_geo, out_wkt, out_excel=out_excel, overwrite=True
    )
    print("Conversion complete:", res)

    # Optional: plot map PNG and save next to Excel
    try:
        out_png = out_geo.with_name("cantones_map.png")
        import geopandas as gpd
        from necropolitica.spatial import plot_gdf

        gdf = gpd.read_parquet(str(out_geo))
        plot_gdf(gdf, out_png)
        print("Map saved:", out_png)
    except Exception as e:
        print("Warning: plotting skipped:", e)


if __name__ == "__main__":
    main()
